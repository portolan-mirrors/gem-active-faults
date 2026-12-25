#!/usr/bin/env python3
"""Build both collections from the two GeoJSON files of record, at the upstream
commit tools/upstream.json pins.

    python3 tools/build_data.py --work ../gem-active-faults-work [--fresh]

Downloads go to <work>/src/<commit>/ (reused unless --fresh, or unless a cached
file fails its check). Each download must have the git blob SHA-1 that
tools/upstream.json records for that path at that commit, so the bytes are
exactly the ones the commit holds.

Per file (tools/gaf.py FILES names the collection):

1. Read the FeatureCollection with Python's json module. Every property is a
   string in the source and stays one, value for value.
2. Add `source_index` (the feature's 0-based position in the file) and, for
   each `(most-likely, min, max)` tuple column, three DOUBLE columns
   `<column>_most_likely`, `<column>_min` and `<column>_max`
   (tools/gaf.py parse_tuple). `unparsed_tuple_columns` lists the tuple
   columns of a row whose value was not a tuple.
3. Write GeoParquet 1.1 with DuckDB: geometry unchanged (the source is
   OGC:CRS84; 240 traces carry a Z of 0, kept), a bbox covering column, rows
   in Hilbert order then by source_index, ZSTD.
4. Tile a column subset with tippecanoe into PMTiles (2D, Web Mercator).

Guards stop the build: a geometry that is not a LineString, a property not in
tools/gaf.py SOURCE_COLUMNS (it needs a researched description first), a
slip type with no colour in GEM's palette, a row count that differs from the
feature count, or a catalog_id that is missing.

Outputs are built in a private staging directory and promoted into
<work>/publish/<collection>/ only after both collections built, with
tools/build_report.json (counts, content hashes, bbox, columns, value
distributions, source checksums), which tools/make_catalog.py and
tools/sync.py read.
"""
from __future__ import annotations

import argparse
import contextlib
import fcntl
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import gaf  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "tools" / "build_report.json"
UPSTREAM = ROOT / "tools" / "upstream.json"
INCOMPLETE = ".promotion-incomplete"
LOCK = ".build.lock"

# The coded quality columns, whose values the build report counts.
QUALITY_COLUMNS = ("epistemic_quality", "activity_confidence", "exposure_quality")
# Columns carried in the tiles: enough for the styles and a useful popup.
TILE_COLUMNS = ["source_index", "catalog_id", "catalog_name", "name", "fs_name", "slip_type",
                "dip_dir", "average_dip", "net_slip_rate", "net_slip_rate_most_likely",
                "average_dip_most_likely"]
# No trace is dropped for feature-count or tile-size limits: a fault map with
# faults missing at world zoom would misinform. What can still vanish is a
# trace shorter than one tile unit, because tippecanoe removes a line whose
# points snap to one unit. --low-detail=16 makes that unit about 600 m at zoom
# 0 (9.8 km at the default 12), so only the shortest traces are missing at the
# lowest zooms. Zoom 10 with the default detail of 12 gives a unit of about
# 10 m, finer than the finest mapping scale in `accuracy` (1:20,000 has a
# positional precision of tens of metres); clients overzoom beyond it. Web
# Mercator ends at 85.05 degrees, so traces north of it are not in the tiles.
TIPPECANOE = ["-Z0", "-z10", "--no-feature-limit", "--no-tile-size-limit", "--low-detail=16"]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git_blob_sha(path: Path) -> str:
    """The SHA-1 git gives a file's bytes as a blob (what the tree API lists)."""
    h = hashlib.sha1()
    h.update(f"blob {path.stat().st_size}\0".encode())
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def lit(value) -> str:
    """A SQL string literal."""
    return "'" + str(value).replace("'", "''") + "'"


def check(cond: bool, msg: str) -> None:
    if not cond:
        raise SystemExit(f"guard failed: {msg}")


def fetch(work: Path, commit: str, path: str, blob: str, fresh: bool = False) -> Path:
    """The file at `path` in `commit`, checked against its git blob SHA-1."""
    dest = work / "src" / commit / path
    if dest.exists() and not fresh and git_blob_sha(dest) == blob:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    url = f"{gaf.RAW}/{commit}/{path}"
    print(f"download {url}", flush=True)
    tmp = dest.with_name(dest.name + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": gaf.USER_AGENT})
    with urllib.request.urlopen(req, timeout=300) as r, tmp.open("wb") as f:
        shutil.copyfileobj(r, f, 1 << 20)
    got = git_blob_sha(tmp)
    if got != blob:
        tmp.unlink()
        raise SystemExit(f"{path} at {commit}: blob {got}, tools/upstream.json records {blob}")
    tmp.replace(dest)
    return dest


def connect(memory: str = "4GB"):
    import duckdb
    con = duckdb.connect()
    con.execute(f"SET memory_limit={lit(memory)}")
    con.execute("INSTALL spatial; LOAD spatial")
    con.execute("SET geometry_always_xy = true")
    return con


def table_hash(con, path: Path) -> str:
    """Order-independent hash of a built Parquet file's rows, geometry
    normalized (automated-catalog-updates skill). Equal rows hash the same
    even when the bytes differ. tools/sync.py compares it."""
    inner = (f"SELECT * EXCLUDE (bbox) REPLACE (ST_AsWKB(ST_Normalize(geometry)) AS geometry) "
             f"FROM read_parquet({lit(path)})")
    return con.execute(f"SELECT sum(hash(t)::HUGEINT)::VARCHAR || ':' || count(*) "
                       f"FROM ({inner}) t").fetchone()[0]


def read_features(src: Path) -> tuple[list[dict], dict]:
    """Rows (properties, parsed tuples, GeoJSON geometry text) and the facts
    the guards and the report need."""
    doc = json.loads(src.read_text(encoding="utf-8"))
    check(doc.get("type") == "FeatureCollection", f"{src.name}: not a FeatureCollection")
    crs = (doc.get("crs") or {}).get("properties", {}).get("name")
    check(crs in (None, "urn:ogc:def:crs:OGC:1.3:CRS84"), f"{src.name}: CRS {crs}")
    rows, unknown = [], Counter()
    failures, parsed, present = Counter(), Counter(), Counter()
    for i, feat in enumerate(doc["features"]):
        props = feat.get("properties") or {}
        geom = feat.get("geometry") or {}
        check(geom.get("type") == "LineString", f"{src.name} feature {i}: {geom.get('type')}")
        for k, v in props.items():
            if k not in gaf.SOURCE_COLUMNS:
                unknown[k] += 1
            check(v is None or isinstance(v, str), f"{src.name} feature {i}: {k} is {type(v)}")
        row = {"source_index": i}
        row.update({c: props.get(c) for c in gaf.SOURCE_COLUMNS})
        bad = []
        for c in gaf.TUPLE_COLUMNS:
            nums, failed = gaf.parse_tuple(props.get(c))
            for part, n in zip(gaf.PARTS, nums):
                row[f"{c}_{part}"] = n
            if props.get(c) is not None and props[c].strip():
                present[c] += 1
            if failed:
                bad.append(c)
                failures[c] += 1
            elif any(n is not None for n in nums):
                parsed[c] += 1
        row["unparsed_tuple_columns"] = bad or None
        row["geometry"] = json.dumps(geom)
        rows.append(row)
    check(not unknown, f"{src.name}: properties not in tools/gaf.py SOURCE_COLUMNS: "
                       f"{dict(unknown)}; describe them first")
    check(all(r["catalog_id"] for r in rows), f"{src.name}: a feature has no catalog_id")
    facts = {"features": len(doc["features"]),
             "tuples": {c: {"values": present[c], "parsed": parsed[c], "unparsed": failures[c]}
                        for c in gaf.TUPLE_COLUMNS}}
    return rows, facts


def write_geoparquet(con, dest: Path) -> list[float]:
    """Write table `faults` as GeoParquet 1.1, Hilbert order, bbox covering."""
    ext = con.execute("""SELECT min(ST_XMin(geometry)), min(ST_YMin(geometry)),
                                max(ST_XMax(geometry)), max(ST_YMax(geometry)) FROM faults""").fetchone()
    types = sorted({"LineString Z" if z else "LineString" for (z,) in con.execute(
        "SELECT DISTINCT ST_HasZ(geometry) FROM faults").fetchall()})
    geo = {"version": "1.1.0", "primary_column": "geometry",
           "columns": {"geometry": {
               "encoding": "WKB", "geometry_types": types,
               "bbox": [float(v) for v in ext],
               "covering": {"bbox": {k: ["bbox", k] for k in ("xmin", "ymin", "xmax", "ymax")}}}}}
    # No "crs" key: GeoParquet's default, OGC:CRS84, is what the source declares.
    con.execute(f"""
        COPY (
          SELECT * EXCLUDE (geometry), ST_AsWKB(geometry) AS geometry,
                 struct_pack(xmin := ST_XMin(geometry), ymin := ST_YMin(geometry),
                             xmax := ST_XMax(geometry), ymax := ST_YMax(geometry)) AS bbox
          FROM faults
          ORDER BY ST_Hilbert(geometry, ST_Extent(ST_MakeEnvelope(-180, -90, 180, 90))), source_index
        ) TO {lit(dest)} (FORMAT parquet, COMPRESSION zstd, ROW_GROUP_SIZE 2048,
                          GEOPARQUET_VERSION 'NONE', KV_METADATA {{geo: {lit(json.dumps(geo))}}})""")
    return [round(float(v), 6) for v in ext]


def tile(con, src: Path, dest: Path, layer: str) -> None:
    fgb = dest.with_name(f"{layer}.fgb")
    con.execute(f"""
        COPY (SELECT {', '.join(TILE_COLUMNS)}, ST_Force2D(geometry) AS geometry
              FROM read_parquet({lit(src)}))
        TO {lit(fgb)} (FORMAT gdal, DRIVER 'FlatGeobuf', SRS 'EPSG:4326')""")
    try:
        subprocess.run(["tippecanoe", "-o", str(dest), "--force", "-q", "-l", layer,
                        *TIPPECANOE, str(fgb)], check=True)
    finally:
        fgb.unlink(missing_ok=True)


def build_one(con, src: Path, cid: str, out: Path) -> dict:
    import pyarrow as pa
    rows, facts = read_features(src)
    cols = (["source_index"] + gaf.SOURCE_COLUMNS
            + [f"{c}_{p}" for c in gaf.TUPLE_COLUMNS for p in gaf.PARTS]
            + ["unparsed_tuple_columns", "geometry"])
    schema = pa.schema(
        [("source_index", pa.int32())] + [(c, pa.string()) for c in gaf.SOURCE_COLUMNS]
        + [(f"{c}_{p}", pa.float64()) for c in gaf.TUPLE_COLUMNS for p in gaf.PARTS]
        + [("unparsed_tuple_columns", pa.list_(pa.string())), ("geometry", pa.string())])
    con.register("arrow_rows", pa.Table.from_pylist(rows, schema=schema))
    select = ", ".join(c for c in cols if c != "geometry")
    con.execute(f"CREATE OR REPLACE TABLE faults AS SELECT {select}, "
                "ST_GeomFromGeoJSON(geometry) AS geometry FROM arrow_rows")
    con.unregister("arrow_rows")
    n, bad = con.execute("SELECT count(*), count(*) FILTER (WHERE geometry IS NULL "
                         "OR ST_IsEmpty(geometry) OR ST_GeometryType(geometry)::VARCHAR "
                         "<> 'LINESTRING') FROM faults").fetchone()
    check(n == facts["features"], f"{cid}: {n} rows from {facts['features']} features")
    check(bad == 0, f"{cid}: {bad} empty or non-LineString geometries")
    slip = dict(con.execute("SELECT coalesce(slip_type, ''), count(*) FROM faults "
                            "GROUP BY 1 ORDER BY 2 DESC, 1").fetchall())
    no_colour = [s for s in slip if s and gaf.slip_colour(s) is None]
    check(not no_colour, f"{cid}: slip types {no_colour} have no colour in GEM's palette; "
                         "extend tools/gaf.py and review the styles")
    d = out / cid
    d.mkdir(parents=True, exist_ok=True)
    pq = d / f"{cid}.parquet"
    bbox = write_geoparquet(con, pq)
    z = con.execute("SELECT count(*) FILTER (WHERE ST_HasZ(geometry)) FROM faults").fetchone()[0]
    rate = con.execute(f"""SELECT count(*) FILTER (WHERE net_slip_rate_most_likely IS NULL),
                              {', '.join(f"count(*) FILTER (WHERE net_slip_rate_most_likely >= {lo})"
                                         for lo in (0.1, 1, 5, 10))}
                           FROM faults""").fetchone()
    report = {
        "rows": n,
        "bbox": bbox,
        "row_hash": table_hash(con, pq),
        "columns": [[r[0], r[1]] for r in con.execute(
            f"DESCRIBE SELECT * FROM read_parquet({lit(pq)})").fetchall()],
        "geometry_types": sorted({"LineString Z", "LineString"} if z else {"LineString"}),
        "rows_with_z": z,
        # Entirely north or south of Web Mercator's limit, so absent from the tiles.
        "rows_outside_web_mercator": con.execute(
            "SELECT count(*) FROM faults WHERE ST_YMin(geometry) > 85.0511 "
            "OR ST_YMax(geometry) < -85.0511").fetchone()[0],
        "slip_types": [[k or None, v] for k, v in slip.items()],
        "catalog_names": [list(r) for r in con.execute(
            "SELECT catalog_name, count(*) FROM faults GROUP BY 1 ORDER BY 2 DESC, 1").fetchall()],
        "net_slip_rate_classes": {"none": rate[0], "ge_0.1": rate[1], "ge_1": rate[2],
                                  "ge_5": rate[3], "ge_10": rate[4]},
        "tuples": facts["tuples"],
        # Values of the coded quality columns, as text, null last.
        "codes": {c: [list(r) for r in con.execute(
            f"SELECT {c}, count(*) FROM faults GROUP BY 1 ORDER BY 1 NULLS LAST").fetchall()]
            for c in QUALITY_COLUMNS},
        "tile_columns": TILE_COLUMNS,
        "tippecanoe": TIPPECANOE,
    }
    # Quiet when it passes; on a failure, show which check failed before the
    # staging directory (and the file) is removed.
    gpio = subprocess.run(["gpio", "check", "all", str(pq)], capture_output=True, text=True)
    if gpio.returncode != 0:
        print(gpio.stdout, gpio.stderr, sep="\n", file=sys.stderr)
        raise SystemExit(f"guard failed: {cid}: gpio check all failed on the GeoParquet")
    tile(con, pq, d / f"{cid}.pmtiles", cid)
    return report


@contextlib.contextmanager
def locked(work: Path):
    """One build at a time, for its whole run. tools/upload_data.py holds the
    same lock shared, so it never reads a tree being promoted."""
    work.mkdir(parents=True, exist_ok=True)
    with (work / LOCK).open("a") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


def run(work: Path, upstream: dict, fresh: bool = False, report_path: Path = REPORT) -> dict:
    """Download and build both collections from the commit `upstream` records,
    then promote them and write the report. The caller holds locked(work)."""
    commit = upstream["commit"]
    publish = work / "publish"
    con = connect()
    staging = Path(tempfile.mkdtemp(prefix=".build-", dir=work))
    report: dict = {"commit": commit}
    try:
        for path, cid in gaf.FILES.items():
            info = upstream["files"][path]
            src = fetch(work, commit, path, info["blob"], fresh)
            print(f"== {cid} from {path}", flush=True)
            rep = build_one(con, src, cid, staging)
            rep["source"] = {"path": path, "blob": info["blob"], "size": src.stat().st_size,
                             "sha256": sha256(src), "last_commit": info["last_commit"],
                             "last_commit_date": info["last_commit_date"]}
            report[cid] = rep
            print(f"   ok {cid}: {rep['rows']} rows", flush=True)
        # What harmonization kept of each constituent dataset of the compilation:
        # traces per catalog_name in each file. Not an id join: catalog_id
        # repeats, and harmonization dropped some rows of a repeated id.
        full, harm = (staging / c / f"{c}.parquet" for c in ("active-faults",
                                                              "active-faults-harmonized"))
        rows = con.execute(f"""
            WITH f AS (SELECT catalog_name, count(*) AS n FROM read_parquet({lit(full)}) GROUP BY 1),
                 h AS (SELECT catalog_name, count(*) AS n FROM read_parquet({lit(harm)}) GROUP BY 1)
            SELECT catalog_name, coalesce(f.n, 0), coalesce(h.n, 0)
            FROM f FULL JOIN h USING (catalog_name)
            ORDER BY coalesce(f.n, 0) - coalesce(h.n, 0) DESC, 1""").fetchall()
        bad = [r for r in rows if r[2] > r[1]]
        if bad:
            raise SystemExit(f"guard failed: harmonized traces exceed the compilation for {bad}")
        report["active-faults"]["harmonization"] = [list(r) for r in rows]
        fd, tmp_name = tempfile.mkstemp(prefix=".build_report-", suffix=".json",
                                        dir=report_path.parent)
        tmp_report = Path(tmp_name)
        try:
            with open(fd, "w") as fh:
                fh.write(json.dumps(report, indent=1, sort_keys=True) + "\n")
            publish.mkdir(parents=True, exist_ok=True)
            (publish / INCOMPLETE).write_text("promotion in progress\n")
            for cid in gaf.COLLECTION_IDS:
                for f in sorted((staging / cid).rglob("*")):
                    if f.is_file():
                        dest = publish / cid / f.relative_to(staging / cid)
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        f.replace(dest)
            tmp_report.replace(report_path)
            (publish / INCOMPLETE).unlink()
        finally:
            tmp_report.unlink(missing_ok=True)
    finally:
        shutil.rmtree(staging, ignore_errors=True)
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--work", type=Path, required=True, help="work dir (holds src/ and publish/)")
    ap.add_argument("--fresh", action="store_true", help="download again even if cached")
    args = ap.parse_args()
    upstream = json.loads(UPSTREAM.read_text())
    work = args.work.resolve()
    with locked(work):
        run(work, upstream, args.fresh)
    print(f"wrote {REPORT}")


if __name__ == "__main__":
    main()
