#!/usr/bin/env python3
"""Write the STAC metadata, styles and READMEs under catalog/.

    python3 tools/make_catalog.py [--data-dir ../gem-active-faults-work/publish]
                                  [--archive ID:LABEL:KEY:PATH ...]

Inputs:
  tools/gaf.py              facts about the upstream database, the palette
  tools/upstream.json       what the last sync saw on GitHub, and the commit built
  tools/build_report.json   what the last build measured
  <data-dir>/<id>/...       the built files, for file:size and file:checksum.
                            Without --data-dir the sizes and checksums already
                            in the JSON are kept.
  --archive                 an earlier file tools/sync.py staged under
                            versions/<LABEL>/ (KEY is data or pmtiles)

Generated, never hand-edited: catalog.json, every collection.json, every
styles/*.json and every README.md. The AGENTS.md files are hand-written and
this script never touches them. Running it twice changes nothing.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import gaf  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
CAT = ROOT / "catalog"
SLUG = "gem-active-faults"
PUBLIC = f"https://data.source.coop/portolan-mirrors/{SLUG}"
HOSTING = f"https://source.coop/portolan-mirrors/{SLUG}"
REPO = f"https://github.com/portolan-mirrors/{SLUG}"
BROWSER = "https://browser.portolan-sdi.org/#/external/"
CONTACT = "nissim@radiant.earth"
SCHEMA = "https://schemas.portolan-sdi.org/portolan/v0.3.0/schema.json"
FILE_EXT = "https://stac-extensions.github.io/file/v2.1.0/schema.json"
TABLE_EXT = "https://stac-extensions.github.io/table/v1.2.0/schema.json"
WEBMAP_EXT = "https://stac-extensions.github.io/web-map-links/v1.3.0/schema.json"
SCI_EXT = "https://stac-extensions.github.io/scientific/v1.0.0/schema.json"
ROOT_TITLE = "GEM Global Active Faults Database (GEM GAF-DB)"
CITE_TITLE = "Styron and Pagani (2020), The GEM Global Active Faults Database, Earthquake Spectra"
BASEMAP_CREDIT = ("Esri World Light Gray Base basemap: Esri, HERE, Garmin, (c) OpenStreetMap "
                  "contributors, and the GIS user community")
SHARE_ALIKE = (f"[CC BY-SA 4.0]({gaf.LICENSE_URL}), the licence of the upstream repository "
               "(`LICENSE.txt`, the README and GitHub's licence metadata; the contributing guide "
               "names and links CC BY 4.0 instead, and this mirror follows `LICENSE.txt`). It is "
               "share-alike: the converted files, the styles, the fault layer of the thumbnails "
               "and this catalog's metadata and documentation are adapted from the database and "
               "are shared under CC BY-SA 4.0 too. Credit GEM with the citation below. The "
               f"thumbnails draw the faults over the {BASEMAP_CREDIT}; that basemap is Esri's, "
               "under Esri's terms, and not covered by CC BY-SA.")
COMMON_KEYWORDS = ["active faults", "faults", "neotectonics", "seismic hazard", "earthquakes",
                   "slip rate", "fault traces", "global", "GEM Foundation", "GAF-DB"]

PROVIDERS = [
    {"name": "GEM Foundation (Global Earthquake Model), Richard Styron and Marco Pagani",
     "description": "Compiles the GEM Global Active Faults Database from regional and global "
                    "fault datasets (the upstream README lists them) and publishes it on GitHub "
                    "under CC BY-SA 4.0.",
     "roles": ["producer", "licensor"],
     "url": gaf.REPO_URL},
    {"name": "Portolan Mirrors",
     "description": "Converts the two GeoJSON files of record to GeoParquet and PMTiles, splits "
                    "the (most-likely, min, max) tuples into numbers, writes the documentation, "
                    "styles and thumbnails, and hosts the mirror on Source Cooperative. This "
                    "catalog is a derivative of the database and is shared under the same "
                    "licence, CC BY-SA 4.0.",
     "roles": ["processor", "host"],
     "url": REPO,
     "email": CONTACT},
]

# Per collection: title, description, keywords, default style, README prose.
TEXT = {
    "active-faults-harmonized": {
        "title": "GEM Global Active Faults, harmonized traces",
        "short": "harmonized",
        "description": (
            "The GEM Global Active Faults Database after harmonization, the step in which GEM "
            "removes a dataset's faults where a more comprehensive regional dataset covers the "
            "same area ([contributing guide]({contrib})); this is the version the GAF-DB "
            "article's abstract counts at \"∼13,500 faults\". Lines "
            "with slip type, dip, rake, seismogenic depths and slip rates, compiled from "
            "regional and global datasets by the [GEM Foundation]({product}). GeoParquet with "
            "PMTiles, converted by this mirror from `{path}` at commit "
            "[`{short_sha}`]({commit_url}); every "
            "source value is kept and each `(most-likely, min, max)` tuple is also split into "
            "three numeric columns. CC BY-SA 4.0. Read the [agent guide](AGENTS.md) before you "
            "query: GEM states no unit for depths, and the quality codes have two conflicting "
            "definitions."),
        "keywords": ["harmonized"],
        "more": "More recipes, including faults within 50 km of a city, are in the "
                "[agent guide](AGENTS.md).",
        "default": "slip-type",
        "world": (
            "Each line is the surface trace of a fault that GEM considers active and of "
            "seismogenic concern: a structure that can host damaging earthquakes. GEM maps each "
            "structure as one unbranched line that \"represents a full rupture on that fault or "
            "fault segment\", and leaves out structures too small to cause damaging earthquakes "
            "or obviously subsidiary to larger ones ([contributing guide]({contrib})). The "
            "attributes say how the fault moves (slip type and rake), how it dips, how deep it "
            "releases seismic energy and how fast it slips, each as a most-likely value with a "
            "range where the source gives one. GEM assembles the database \"primarily as a part of "
            "GEM's global Probabilistic Seismic Hazard Modeling efforts, although we hope that "
            "the data find wide use in research, education and general interest among many "
            "users\" (upstream README)."),
    },
    "active-faults": {
        "title": "GEM Global Active Faults, all compiled traces (before harmonization)",
        "short": "all compiled traces",
        "description": (
            "Every fault trace of the regional and global datasets that make up the GEM Global "
            "Active Faults Database, before harmonization: where two datasets map the same "
            "area, both sets of traces are here, so faults can appear twice. Use the "
            "[harmonized collection](../active-faults-harmonized/collection.json) for one trace "
            "per fault, and this one to compare the constituent datasets. The database is "
            "compiled by the [GEM Foundation]({product}); this mirror converted it to "
            "GeoParquet with PMTiles from `{path}` at commit [`{short_sha}`]({commit_url}). "
            "Every source value is kept and each "
            "`(most-likely, min, max)` tuple is also split into three numeric columns. "
            "CC BY-SA 4.0. Read the [agent guide](AGENTS.md) before you query."),
        "keywords": ["fault compilation", "constituent datasets"],
        "more": "The [agent guide](AGENTS.md) has the recipes for overlaps and for the traces "
                "harmonization removed. For distances to a place, use the harmonized "
                "collection's [agent guide](../active-faults-harmonized/AGENTS.md).",
        "default": "source-dataset",
        "world": (
            "The same kind of lines as the harmonized collection, the surface traces of active "
            "faults of seismogenic concern, but as the constituent datasets map them, before GEM "
            "chooses one dataset per area. GEM's [contributing guide]({contrib}) explains the "
            "choice: a comprehensive regional dataset that covers an area better is "
            "incorporated, and GEM will \"basically remove the existing faults from the region "
            "during the data harmonization step\". This collection keeps those removed traces, "
            "so it shows where datasets overlap and how they differ."),
    },
}

TYPE_MAP = {"VARCHAR": "string", "INTEGER": "int32", "BIGINT": "int64", "DOUBLE": "float64",
            "VARCHAR[]": "list<string>", "BLOB": "binary", "GEOMETRY": "binary"}

QUALITY = ("Coded integer, stored as text as in the source. The upstream README: \"`1` is most "
           "certain, `2` is moderately uncertain, and `3` is highly uncertain\"; the "
           "contributing guide gives another scale, \"`0` is well known, `1` less so, and `2` "
           "very poorly known\". Values in this version: {codes}. See the agent guide.")
NO_UNIT = "GEM states no unit; km is an assumption (see the agent guide)."
RATE_UNIT = ("mm/yr: the attribute tables give no unit, but GEM's contributing guide writes "
             "slip rates in mm/yr (\"an estimated 0.1 mm/yr slip rate\"); see the agent guide.")

COLS = {
    "source_index": "Added by this mirror. The feature's 0-based position in the source "
                    "GeoJSON. Unique within this version; not stable across upstream versions.",
    "average_dip": "Source column, tuple. Dip of the fault (the README table calls it `dip`, "
                   "\"Dip\"), degrees from horizontal by the usual convention, so 0 to 90; a "
                   "couple of source range bounds (a minimum or a maximum) exceed 90 and are "
                   "copied as published.",
    "average_rake": "Source column, tuple. \"Slip rake of fault\", degrees; the README: "
                    "\"`Rake` is in Aki-Richards convention\".",
    "catalog_id": "Source column. \"Global ID\" (README), the constituent dataset's prefix and "
                  "the fault's id in it. Not unique: some ids repeat (see the agent guide).",
    "catalog_name": "Source column. The constituent dataset the trace comes from (the README's "
                    "\"Constituent Datasets\" table lists them, under other spellings).",
    "dip_dir": "Source column. \"Dip direction\" (README): a compass direction (`W`, `NE`, ...), "
               "`VERTICAL`/`V`, or a number (an azimuth in degrees, not documented upstream).",
    "lower_seis_depth": "Source column, tuple. \"Lower depth of sesmic [sic] release\" "
                        "(contributing guide). " + NO_UNIT,
    "name": "Source column. The fault's name (the README table: \"Name of fault zone\").",
    "net_slip_rate": "Source column, tuple. Net slip rate on the fault. Not in the README table; "
                     "the README says slip rate fields other than `shortening_rate` are "
                     "\"magnitudes, i.e. are always positive\". " + RATE_UNIT,
    "slip_type": "Source column. \"Kinematic type\" (README), such as `Reverse`, `Dextral` or "
                 "`Sinistral-Normal`; a combined type joins two senses with a hyphen.",
    "upper_seis_depth": "Source column, tuple. \"Upper depth of sesmic [sic] release\" "
                        "(contributing guide). " + NO_UNIT,
    "reference": "Source column. \"Paper used\" (README): the publication behind the trace.",
    "epistemic_quality": "Source column. \"Certainty that fault exists here\" (README). " + QUALITY,
    "accuracy": "Source column, number as text. \"Denominator of map scale\": the README's "
                "example, \"a fault that was mapped in GIS at a 1/40,000 (or 1:40,000) scale will "
                "have an accuracy of `40000`\".",
    "activity_confidence": "Source column. \"Certainty of neotectonic activity\" (README). " + QUALITY,
    "fs_name": "Source column. Not in the README table, whose nearest attribute is `fz_name` "
               "(\"Name of fault zone\"). Values name a larger structure, such as `Denali fault` "
               "for the trace `Farewell section`.",
    "last_movement": "Source column. \"Date of last earthquake\" (README). Free text: a year, "
                     "or a tuple-like range such as `(,15000,)` whose unit and reference year "
                     "GEM does not document. Not split.",
    "downthrown_side_dir": "Source column. Not in the README table and undocumented upstream; "
                           "a compass direction or a number. Compare `downthrown_side_id`.",
    "vert_sep_rate": "Source column, tuple. Vertical separation rate (the README table lists "
                     "`vert_slip_rate`, \"Vertial [sic] slip rate\"). " + RATE_UNIT,
    "strike_slip_rate": "Source column, tuple. \"Strike slip rate on fault\" (README), stated "
                        "upstream to be a positive magnitude, although some values are negative "
                        "(see the agent guide). " + RATE_UNIT,
    "exposure_quality": "Source column. \"How well exposed (visible) fault is\" (README). " + QUALITY,
    "shortening_rate": "Source column, tuple. The README: \"the horizontal contraction rate "
                       "(heave) of a fault (such as a GPS measurement); this is not the dip "
                       "slip rate. Extension across a fault is negative.\" " + RATE_UNIT,
    "notes": "Source column. \"Any relevant info\" (README).",
    "downthrown_side_id": "Source column. \"direction of downthrown side\" (README). Many rows "
                          "hold the text `None`.",
    "unparsed_tuple_columns": "Added by this mirror. The tuple columns of this row whose value "
                              "is not a `(most-likely, min, max)` tuple (for example free text, "
                              "or a missing parenthesis); their three numeric columns are null. "
                              "Null when every tuple parsed.",
    "geometry": "The fault trace, a LineString in OGC:CRS84 (longitude, latitude) as the source "
                "has it. {z} traces carry a third coordinate, kept as published.",
    "bbox": "Added by this mirror. The trace's bounding box (GeoParquet 1.1 covering), for "
            "fast spatial filters.",
}
PART_TEXT = {"most_likely": "most-likely value", "min": "minimum", "max": "maximum"}
for _c in gaf.TUPLE_COLUMNS:
    for _p in gaf.PARTS:
        COLS[f"{_c}_{_p}"] = (f"Added by this mirror. The {PART_TEXT[_p]} of `{_c}`, parsed "
                              "from the tuple; null where that part is empty, NA, nan or "
                              "None, or the value did not parse (`unparsed_tuple_columns`).")

SOURCE_COLOURS = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b", "#e377c2",
                  "#7f7f7f", "#bcbd22", "#17becf", "#aec7e8", "#ffbb78", "#98df8a", "#ff9896",
                  "#c5b0d5", "#c49c94", "#f7b6d2", "#393b79", "#dbdb8d", "#9edae5"]
RATE_STEPS = [(None, "#bdbdbd", "no net slip rate"), (0, "#fee08b", "under 0.1"),
              (0.1, "#fdae61", "0.1 to 1"), (1, "#f46d43", "1 to 5"),
              (5, "#d73027", "5 to 10"), (10, "#7f0000", "10 or more")]
RATE_BREAKS = [0, 0.1, 1, 5, 10]


def multihash(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return "1220" + h.hexdigest()


def file_info(path: Path) -> dict:
    return {"file:size": path.stat().st_size, "file:checksum": multihash(path)}


def browser(url: str) -> str:
    return BROWSER + url.removeprefix("https://")


def nav_links(json_url: str, title: str) -> list[dict]:
    return [
        {"rel": "alternate", "href": browser(json_url), "type": "text/html",
         "title": f"{title} in the Portolan data browser"},
        {"rel": "vcs", "href": REPO, "type": "text/html", "title": "Source repository"},
        {"rel": "issues", "href": REPO + "/issues", "type": "text/html", "title": "Issue tracker"},
        {"rel": "about", "href": HOSTING, "type": "text/html",
         "title": "Hosting page on Source Cooperative"},
    ]


def nav_line(json_url: str) -> str:
    return (f"[Open in data browser]({browser(json_url)}) · [Source repository]({REPO}) · "
            f"[Report a problem]({REPO}/issues) · [Hosting repository]({HOSTING})")


def dump(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(obj, indent=2, ensure_ascii=False) + "\n"
    if not path.exists() or path.read_text() != text:
        path.write_text(text)


def write_text(path: Path, text: str) -> None:
    if not path.exists() or path.read_text() != text:
        path.write_text(text)


def commit_url(sha: str) -> str:
    return f"{gaf.REPO_URL}/commit/{sha}"


def blob_url(sha: str, path: str) -> str:
    return f"{gaf.REPO_URL}/blob/{sha}/{path}"


def fmt(text: str, cid: str, rep: dict, up: dict) -> str:
    sha = up["commit"]
    return text.format(contrib=gaf.CONTRIBUTING, product=gaf.GEM_PRODUCT,
                       path=rep[cid]["source"]["path"], short_sha=sha[:7],
                       commit_url=commit_url(sha))


def common_links(cid: str, title: str, rep: dict, up: dict) -> list[dict]:
    url = f"{PUBLIC}/{cid}/collection.json"
    src = rep[cid]["source"]
    return [
        {"rel": "root", "href": "../catalog.json", "type": "application/json", "title": ROOT_TITLE},
        {"rel": "parent", "href": "../catalog.json", "type": "application/json", "title": ROOT_TITLE},
        {"rel": "self", "href": url, "type": "application/json", "title": title},
        {"rel": "describedby", "href": "./README.md", "type": "text/markdown",
         "title": "Collection README"},
        {"rel": "agents", "href": "./AGENTS.md", "type": "text/markdown",
         "title": "Collection agent guide"},
        {"rel": "via", "href": blob_url(up["commit"], src["path"]), "type": "text/html",
         "title": f"{src['path']} at commit {up['commit'][:7]} in "
                  f"{gaf.OWNER_REPO} (original source)"},
        {"rel": "license", "href": gaf.LICENSE_URL, "type": "text/html", "title": gaf.LICENSE_NAME},
        {"rel": "cite-as", "href": gaf.PAPER_URL, "type": "text/html", "title": CITE_TITLE},
        {"rel": "related", "href": gaf.GEM_PRODUCT, "type": "text/html",
         "title": "GEM Foundation: Active Faults Database product page"},
        *nav_links(url, title),
    ]


def sci_fields() -> dict:
    return {"sci:doi": gaf.PAPER_DOI, "sci:citation": gaf.CITATION}


def kept(old_assets: dict, key: str) -> dict:
    a = old_assets.get(key, {})
    if "file:checksum" not in a:
        raise SystemExit(f"no previous checksum for {key}; pass --data-dir")
    return {k: a[k] for k in ("file:size", "file:checksum")}


def versions(old_assets: dict, archives: dict) -> dict:
    """Earlier versions: kept from the previous JSON, plus the ones tools/sync.py
    archived in this run (archives[key] = (label, path)). Never removed. The
    GeoParquet's archive is `version-<label>`, the PMTiles' `version-<label>-pmtiles`."""
    out = {k: a for k, a in old_assets.items() if k.startswith("version-")}
    media = {"data": "application/vnd.apache.parquet", "pmtiles": "application/vnd.pmtiles"}
    for key in ("data", "pmtiles"):
        if key not in archives:
            continue
        label, path = archives[key]
        info = file_info(path)
        name = f"version-{label}" if key == "data" else f"version-{label}-{key}"
        prev = out.get(name)
        if prev and prev.get("file:checksum") != info["file:checksum"]:
            raise SystemExit(f"{key}: {name} already records a different file")
        out[name] = {
            "href": f"./versions/{label}/{path.name}", "type": media[key],
            "title": f"Earlier version: the data revision of {label}, replaced by a later sync",
            "description": "The file served before a sync replaced it. Never overwritten.",
            "roles": ["archive"], **info}
    return dict(sorted(out.items()))


def thumb_asset(cdir: Path, title: str) -> dict:
    if not (cdir / "thumbnail.png").exists():
        return {}
    return {"thumbnail": {"href": "./thumbnail.png", "type": "image/png",
                          "title": f"{title}: default style over a light basemap",
                          "description": "Rendered by tools/thumbnail.py from the published "
                                         "PMTiles, whole-world frame, drawn over the "
                                         f"{BASEMAP_CREDIT} (Esri's terms, not CC BY-SA).",
                          "roles": ["thumbnail"], **file_info(cdir / "thumbnail.png")}}


# --- styles --------------------------------------------------------------------
WIDTH = ["interpolate", ["linear"], ["zoom"], 0, 0.7, 4, 1.1, 8, 1.8, 12, 2.6]


def line_style(cid: str, name: str, desc: str, colour: list, width=None) -> dict:
    return {"version": 8, "name": name,
            "metadata": {"portolan:collection": cid, "description": desc},
            "sources": {cid: {"type": "vector", "url": f"pmtiles://../{cid}.pmtiles",
                              "attribution": f"{gaf.ATTRIBUTION}, CC BY-SA 4.0"}},
            "layers": [{"id": "faults", "type": "line", "source": cid, "source-layer": cid,
                        "layout": {"line-cap": "round", "line-join": "round"},
                        "paint": {"line-color": colour, "line-width": width or WIDTH,
                                  "line-opacity": 0.9}}]}


def styles(cid: str, rep: dict) -> list[tuple[str, str, str, dict]]:
    """(id, title, description, style) for each style, from the measured values,
    so every match label exists in this collection's data."""
    r = rep[cid]
    slip = [s for s, _n in r["slip_types"] if s]
    slip_match = ["match", ["get", "slip_type"]]
    for s in slip:
        slip_match += [s, gaf.slip_colour(s)]
    slip_match.append(gaf.NO_TYPE)
    slip_desc = ("Slip type (`slip_type`) in GEM's own colours, from `misc/fault_colors.cpt` in "
                 "the upstream repository: blue dextral, purple sinistral, red normal and "
                 "spreading ridges, black reverse, thrust and subduction thrusts, yellow "
                 "unspecified strike-slip, grey folds. A combined type takes the colour of its "
                 "first term, as GEM's palette does. Grey also where `slip_type` is empty.")
    rate = ["step", ["coalesce", ["get", "net_slip_rate_most_likely"], -1], RATE_STEPS[0][1]]
    for lo, (_l, col, _t) in zip(RATE_BREAKS, RATE_STEPS[1:]):
        rate += [lo, col]
    width = ["interpolate", ["linear"], ["zoom"],
             0, ["step", ["coalesce", ["get", "net_slip_rate_most_likely"], -1],
                 0.4, 1, 0.9, 5, 1.4],
             8, ["step", ["coalesce", ["get", "net_slip_rate_most_likely"], -1],
                 1, 1, 2, 5, 3.2]]
    rate_desc = ("Most-likely net slip rate (`net_slip_rate_most_likely`, parsed from "
                 "`net_slip_rate`) in five classes: under 0.1, 0.1 to 1, 1 to 5, 5 to 10, and 10 "
                 "or more mm/yr (the unit of GEM's contributing guide); faster faults are drawn "
                 "darker and wider. Grey where no net slip rate is given.")
    names = [n for n, _c in r["catalog_names"] if n]
    if len(names) > len(SOURCE_COLOURS):
        raise SystemExit(f"{cid}: {len(names)} constituent datasets, {len(SOURCE_COLOURS)} "
                         "colours; extend SOURCE_COLOURS")
    src_match = ["match", ["get", "catalog_name"]]
    for n, col in zip(names, SOURCE_COLOURS):
        src_match += [n, col]
    src_match.append("#000000")
    src_desc = ("The constituent dataset each trace comes from (`catalog_name`), one colour each. "
                "Where datasets overlap, the colours show which one GEM's harmonization kept "
                "(in the harmonized collection) or both (in the compilation).")
    return [
        ("slip-type", "Faults by slip type (GEM colours)", slip_desc,
         line_style(cid, "Active faults by slip type", slip_desc, slip_match)),
        ("slip-rate", "Faults by net slip rate", rate_desc,
         line_style(cid, "Active faults by net slip rate", rate_desc, rate, width)),
        ("source-dataset", "Faults by constituent dataset", src_desc,
         line_style(cid, "Active faults by constituent dataset", src_desc, src_match)),
    ]


def col_type(t: str) -> str:
    if t.startswith("STRUCT"):
        return "struct"
    return TYPE_MAP[t.split("(")[0]]


def table_columns(r: dict) -> list[dict]:
    out = []
    for name, t in r["columns"]:
        if name not in COLS:
            raise SystemExit(f"column {name} has no description in tools/make_catalog.py COLS")
        if name == "geometry":
            desc = COLS[name].format(z=f"{r['rows_with_z']:,}")
        elif name in r["codes"]:
            desc = COLS[name].format(codes=", ".join(
                f"`{v}` ({n:,})" if v is not None else f"empty ({n:,})" for v, n in r["codes"][name]))
        else:
            desc = COLS[name]
        out.append({"name": name, "type": col_type(t), "description": desc})
    return out


def collection(cid: str, rep: dict, up: dict, data_dir: Path | None, archives: dict) -> dict:
    t = TEXT[cid]
    r = rep[cid]
    cdir = CAT / cid
    old = json.loads((cdir / "collection.json").read_text()) if (cdir / "collection.json").exists() else {}
    old_assets = old.get("assets", {})
    title = t["title"]

    def info(key: str, name: str) -> dict:
        if data_dir is not None:
            return file_info(data_dir / cid / name)
        return kept(old_assets, key)

    style_list = styles(cid, rep)
    style_assets = {}
    for sid, stitle, sdesc, style in style_list:
        path = cdir / "styles" / f"{sid}.json"
        dump(path, style)
        roles = ["style", "default"] if sid == t["default"] else ["style"]
        style_assets[f"style-{sid}"] = {
            "href": f"./styles/{sid}.json", "type": "application/vnd.mapbox.style+json",
            "title": stitle, "description": sdesc, "roles": roles, **file_info(path)}
    pm_title = f"{title}, PMTiles (layer: {cid})"
    src = r["source"]
    when = src["last_commit_date"]
    assets = {
        "data": {"href": f"./{cid}.parquet", "type": "application/vnd.apache.parquet",
                 "title": f"{title}, GeoParquet (every source column, plus the parsed tuples)",
                 "description": "Every trace and every source value of the GeoJSON, rows in "
                                "Hilbert order, with a bbox covering column and the numeric "
                                "columns split from each tuple.",
                 "roles": ["data"], **info("data", f"{cid}.parquet"),
                 "table:primary_geometry": "geometry", "table:row_count": r["rows"]},
        "pmtiles": {"href": f"./{cid}.pmtiles", "type": "application/vnd.pmtiles",
                    "title": pm_title,
                    "description": "Vector tiles, zoom 0 to 10, for the styles below. No trace "
                                   "is dropped to fit a tile; at the lowest zooms traces "
                                   "shorter than about 600 m vanish, and the "
                                   f"{r['rows_outside_web_mercator']:,} traces north of Web "
                                   "Mercator's 85.05° limit are not in the tiles. Carries " +
                                   ", ".join(f"`{c}`" for c in r["tile_columns"]) + ".",
                    "roles": ["visual"], **info("pmtiles", f"{cid}.pmtiles"),
                    "pmtiles:layers": [cid]},
        **style_assets,
        **thumb_asset(cdir, title),
        "source": {"href": f"{gaf.RAW}/{up['commit']}/{src['path']}",
                   "type": "application/geo+json",
                   "title": f"{src['path']} at commit {up['commit'][:7]} (GitHub)",
                   "description": "The GeoJSON file of record this collection was converted "
                                  f"from, pinned to the commit built. Its git blob is "
                                  f"`{src['blob']}`.",
                   "roles": ["source"], "file:size": src["size"],
                   "file:checksum": "1220" + src["sha256"]},
        **versions(old_assets, archives),
    }
    coll = {
        "type": "Collection",
        "stac_version": "1.1.0",
        "stac_extensions": [SCHEMA, FILE_EXT, TABLE_EXT, WEBMAP_EXT, SCI_EXT],
        "id": cid,
        "title": title,
        "description": fmt(t["description"], cid, rep, up),
        "license": gaf.LICENSE_ID,
        "keywords": COMMON_KEYWORDS + t["keywords"],
        "providers": PROVIDERS,
        "attribution": gaf.ATTRIBUTION,
        **sci_fields(),
        "extent": {"spatial": {"bbox": [r["bbox"]]},
                   "temporal": {"interval": [[when, when]]}},
        "updated": up["synced"],
        "gem:source_commit": up["commit"],
        "gem:source_updated": when,
        "assets": assets,
        "links": common_links(cid, title, rep, up) + [
            {"rel": "pmtiles", "href": f"./{cid}.pmtiles", "type": "application/vnd.pmtiles",
             "title": pm_title, "pmtiles:layers": [cid]}],
        "table:columns": table_columns(r),
        "table:row_count": r["rows"],
    }
    dump(cdir / "collection.json", coll)
    return coll


# --- READMEs -------------------------------------------------------------------
def citation_block(up: dict) -> str:
    """GEM's citation, and what the GitHub releases (archived on Zenodo) cover,
    from the releases the last probe saw."""
    text = (f"Cite the database as GEM asks (upstream README, \"Citation\"):\n\n> {gaf.CITATION}\n\n"
            f"The publication: <{gaf.PAPER_URL}>. The repository's GitHub releases are archived "
            f"on Zenodo under the concept DOI [10.5281/zenodo.1404387]({gaf.ZENODO_CONCEPT}).")
    rel = sorted(up.get("releases") or [], key=lambda r: r["published_at"])
    if not rel:
        return text + " The repository has no release; cite the article and the commit.\n"
    last = rel[-1]
    if last["published_at"] < up["commit_date"]:
        return text + (f" The newest release, {last['tag']} ({last['published_at'][:10]}), is "
                       "older than the commit mirrored here, so cite the article and the "
                       "commit.\n")
    return text + (f" The newest release, {last['tag']} ({last['published_at'][:10]}), was "
                   "published after the commit mirrored here, so it may hold other data; cite "
                   "the article and the commit.\n")


def provenance(cid: str, rep: dict, up: dict) -> str:
    src = rep[cid]["source"]
    return (f"- Source: [`{src['path']}`]({blob_url(up['commit'], src['path'])}) in "
            f"[{gaf.OWNER_REPO}]({gaf.REPO_URL}), commit [`{up['commit'][:7]}`]"
            f"({commit_url(up['commit'])}) of {up['commit_date'][:10]}; the file last changed in "
            f"commit [`{src['last_commit'][:7]}`]({commit_url(src['last_commit'])}) on "
            f"{src['last_commit_date'][:10]}. git blob `{src['blob']}`, sha256 `{src['sha256']}`.\n"
            "- Conversion: [`tools/build_data.py`](" + REPO + "/blob/main/tools/build_data.py). "
            "Values copied unchanged as text; each tuple also split into three DOUBLE columns by "
            "[`tools/gaf.py`](" + REPO + "/blob/main/tools/gaf.py) `parse_tuple`; geometry "
            "unchanged; PMTiles by tippecanoe.\n"
            f"- Metadata last regenerated from GitHub's state: {up['checked']}. The weekly sync "
            "probe records nothing when upstream is unchanged, and rebuilds when the file's "
            f"blob changes ([`tools/sync.py`]({REPO}/blob/main/tools/sync.py)).\n")


def columns_table(coll: dict) -> str:
    rows = ["| Column | Type | Description |", "|---|---|---|"]
    for c in coll["table:columns"]:
        rows.append(f"| `{c['name']}` | {c['type']} | {c['description']} |")
    return "\n".join(rows)


def datasets_section(cid: str, rep: dict) -> str:
    """The per-dataset counts: plain for the harmonized database, and for the
    compilation, what harmonization kept of each dataset."""
    if cid == "active-faults-harmonized":
        rows = "\n".join(f"| {n} | {c:,} |" for n, c in rep[cid]["catalog_names"])
        return ("Traces per constituent dataset (`catalog_name`), measured at build time:\n\n"
                "| Dataset | Traces |\n|---|---|\n" + rows)
    rows = "\n".join(f"| {n} | {t:,} | {k:,} | {t - k:,} |"
                      for n, t, k in rep[cid]["harmonization"])
    return ("What GEM's harmonization kept of each constituent dataset (`catalog_name`): its "
            "traces here, and its traces in the harmonized collection, measured at build time:"
            "\n\n| Dataset | Traces | Kept | Removed |\n|---|---|---|---|\n" + rows)


def quickstart(cid: str, data: str) -> str:
    if cid == "active-faults-harmonized":
        return f"""DuckDB, straight from the bucket. The five fastest-slipping mapped faults (the
`Bird 2003` plate-boundary model left out, since its segments are unnamed plate boundaries):

```sql
SELECT name, catalog_name, slip_type, net_slip_rate
FROM read_parquet('{data}')
WHERE net_slip_rate_most_likely IS NOT NULL AND catalog_name <> 'Bird 2003'
ORDER BY net_slip_rate_most_likely DESC
LIMIT 5;
```"""
    harm = f"{PUBLIC}/active-faults-harmonized/active-faults-harmonized.parquet"
    return f"""DuckDB, straight from the bucket. How many traces harmonization removed from each
dataset (the table above):

```sql
WITH f AS (SELECT catalog_name, count(*) AS n FROM read_parquet('{data}') GROUP BY 1),
     h AS (SELECT catalog_name, count(*) AS n FROM read_parquet('{harm}') GROUP BY 1)
SELECT catalog_name, f.n AS traces, coalesce(h.n, 0) AS kept, f.n - coalesce(h.n, 0) AS removed
FROM f LEFT JOIN h USING (catalog_name)
ORDER BY removed DESC, catalog_name;
```"""


HARM_README = "../active-faults-harmonized/README.md"


def tuple_section(cid: str, tup: str) -> str:
    table = ("| Column | Non-empty text (placeholders such as `None` included) | Parsed with a number "
             "| Not a tuple |\n"
             "|---|---|---|---|\n" + tup)
    if cid == "active-faults-harmonized":
        return ("## The tuple columns\n\n"
                "Eight columns hold `(most-likely, min, max)` tuples as text, as GEM writes them. "
                "Each is kept, and split into `<column>_most_likely`, `<column>_min` and "
                "`<column>_max` (DOUBLE). A part that is empty, `NA`, `nan` or `None` becomes "
                "null. A value that is not a three-part tuple (free text, a missing parenthesis, "
                "two parts) gives three nulls and is named in `unparsed_tuple_columns`. Counts at "
                "build time:\n\n" + table)
    return ("## The tuple columns\n\n"
            f"Split as in the harmonized collection ([how]({HARM_README}#the-tuple-columns)). "
            "The removed traces add values the harmonized file lacks; counts at build time:"
            "\n\n" + table)


def limitations(cid: str) -> str:
    if cid == "active-faults-harmonized":
        return """- GEM states no unit for the seismogenic depths (slip rates are mm/yr only by its
  contributing guide's wording), and its two definitions of the quality codes conflict. The [agent guide](AGENTS.md) gives what the values show.
- `min` and `max` are not always on either side of the most-likely value, for rake, dip and
  slip rates. A range that wraps across ±180° explains only a few of the rake cases; the rest
  are errors or an undocumented convention in the source. They are copied as published (the
  [agent guide](AGENTS.md) counts them).
- The upstream schema differs from the README's attribute table: `average_dip`, `net_slip_rate`,
  `vert_sep_rate`, `fs_name`, `downthrown_side_dir` and `catalog_name` are not in it.
- `catalog_id` is not unique."""
    return f"""- Where datasets overlap, a fault is here two or more times, once per dataset, so counts,
  lengths and nearest-fault answers overstate. Use the harmonized collection for those.
- GEM documents the harmonization only as a principle (the contributing guide); which traces
  it removed is measurable here, the reason for each is not.
- `catalog_id` is not unique, so an id join cannot say which of a repeated id's rows
  harmonization kept.
- The units, tuple and schema caveats of the harmonized collection apply
  ([its limitations]({HARM_README}#known-limitations))."""


def schema_section(cid: str, coll: dict, rep: dict) -> str:
    other = "active-faults-harmonized"
    if cid != other and rep[cid]["columns"] == rep[other]["columns"]:
        return (f"The same {len(rep[cid]['columns'])} columns as the harmonized collection, with the "
                f"same meanings: see [its schema]({HARM_README}#schema). This collection's "
                "`collection.json` lists them under `table:columns`.")
    return columns_table(coll)


def collection_readme(cid: str, coll: dict, rep: dict, up: dict) -> str:
    t = TEXT[cid]
    r = rep[cid]
    url = f"{PUBLIC}/{cid}/collection.json"
    data = f"{PUBLIC}/{cid}/{cid}.parquet"
    style_rows = "\n".join(f"| {a['title']}{' (default)' if 'default' in a['roles'] else ''} | "
                           f"{a['description']} |"
                           for k, a in coll["assets"].items() if k.startswith("style-"))
    tup = "\n".join(f"| `{c}` | {v['values']:,} | {v['parsed']:,} | {v['unparsed']:,} |"
                    for c, v in r["tuples"].items())
    return f"""# {coll['title']}

{nav_line(url)}

{coll['description']}

## What the data shows

{fmt(t['world'], cid, rep, up)}

This version has **{r['rows']:,} fault traces** (`table:row_count`), from the file as it was at
commit `{up['commit'][:7]}` (last changed {r['source']['last_commit_date'][:10]}). The upstream
repository has had no push since {up['pushed_at'][:10]}. GEM describes coverage as "most of the
deforming continental regions on earth with the exceptions of the Malay Archipelago, Madagascar,
Canada, and a few other regions" (upstream README).

{datasets_section(cid, rep)}

## Quickstart

{quickstart(cid, data)}

{t['more']}

## Files

| Asset | File |
|---|---|
| GeoParquet | [`{cid}.parquet`]({data}) |
| PMTiles | [`{cid}.pmtiles`]({PUBLIC}/{cid}/{cid}.pmtiles) |
| Source GeoJSON | [`{r['source']['path']}`]({coll['assets']['source']['href']}) |

## Styles

| Style | What it shows |
|---|---|
{style_rows}

{tuple_section(cid, tup)}

## Known limitations

{limitations(cid)}

## Schema

{schema_section(cid, coll, rep)}

## Provenance

{provenance(cid, rep, up)}
## License and citation

CC BY-SA 4.0, share-alike, like the whole catalog: see the root README's
[license and citation](../README.md#license-and-citation) for the terms and GEM's citation.
"""


def root(colls: list[dict], rep: dict, up: dict) -> None:
    url = f"{PUBLIC}/catalog.json"
    desc = ("Mirror of the [GEM Global Active Faults Database]({repo}) (GEM GAF-DB, Styron and "
            "Pagani 2020): the surface traces of active faults of seismogenic concern across most "
            "deforming continental regions, with slip type, dip, rake, seismogenic depths and slip "
            "rates. Two collections, the harmonized database and the full compilation before "
            "harmonization, as GeoParquet with PMTiles, converted from the GeoJSON files of record "
            "at commit [`{short}`]({commit}). Licensed CC BY-SA 4.0, which is share-alike: this "
            "catalog is shared under the same licence. Start with the [agent guide](AGENTS.md)."
            ).format(repo=gaf.REPO_URL, short=up["commit"][:7], commit=commit_url(up["commit"]))
    cat = {
        "type": "Catalog",
        "stac_version": "1.1.0",
        "stac_extensions": [SCHEMA],
        "id": SLUG,
        "title": ROOT_TITLE,
        "description": desc,
        "license": gaf.LICENSE_ID,
        "updated": up["synced"],
        "links": [
            {"rel": "root", "href": "./catalog.json", "type": "application/json", "title": ROOT_TITLE},
            {"rel": "self", "href": url, "type": "application/json", "title": ROOT_TITLE},
            {"rel": "describedby", "href": "./README.md", "type": "text/markdown",
             "title": "Catalog README"},
            {"rel": "agents", "href": "./AGENTS.md", "type": "text/markdown",
             "title": "Catalog agent guide"},
            {"rel": "icon", "href": "./_assets/icon.png", "type": "image/png",
             "title": "Fault trace across offset ground (catalog icon, not a publisher logo)"},
            {"rel": "via", "href": f"{gaf.REPO_URL}/tree/{up['commit']}", "type": "text/html",
             "title": f"{gaf.OWNER_REPO} at commit {up['commit'][:7]} (original source)"},
            {"rel": "license", "href": gaf.LICENSE_URL, "type": "text/html", "title": gaf.LICENSE_NAME},
            {"rel": "cite-as", "href": gaf.PAPER_URL, "type": "text/html", "title": CITE_TITLE},
            *[{"rel": "child", "href": f"./{c['id']}/collection.json", "type": "application/json",
               "title": c["title"]} for c in colls],
            *nav_links(url, ROOT_TITLE),
        ],
    }
    dump(CAT / "catalog.json", cat)
    rows = "\n".join(
        f"| [{c['title']}]({browser(f'{PUBLIC}/{c['id']}/collection.json')}) | "
        f"{c['table:row_count']:,} | [README]({c['id']}/README.md) · [agent guide]({c['id']}/AGENTS.md) |"
        for c in colls)
    readme = f"""# {ROOT_TITLE}

{nav_line(url)}

{desc}

## Collections

| Collection | Traces | Docs |
|---|---|---|
{rows}

Use the harmonized collection unless you are comparing the constituent datasets: in the
compilation, faults mapped by two datasets appear twice.

## The source

GEM publishes the database on GitHub, [{gaf.OWNER_REPO}]({gaf.REPO_URL}), in GeoJSON, GeoPackage,
GMT, KML and shapefile. The README names GeoJSON "the version of record as it is tracked best with
version control", so this mirror converts the two GeoJSON files. It is pinned to commit
[`{up['commit'][:7]}`]({commit_url(up['commit'])}) of {up['commit_date'][:10]}; the repository has
had no push since {up['pushed_at'][:10]}. A weekly job compares the branch head and the files'
git blobs with that commit and rebuilds when they change. GEM's [product page]({gaf.GEM_PRODUCT})
and [web viewer]({gaf.VIEWER}) describe the database.

## License and citation

License: {SHARE_ALIKE}

{citation_block(up)}
## Contact

The mirror is maintained in [{REPO.removeprefix('https://github.com/')}]({REPO}). Report a problem
in its [issue tracker]({REPO}/issues), or write to {CONTACT}. Questions about the data itself go to
GEM (the upstream README names richard.styron at globalquakemodel.org).
"""
    write_text(CAT / "README.md", readme)


def parse_archives(values: list[str]) -> dict:
    out: dict = {}
    for v in values:
        cid, label, key, path = v.split(":", 3)
        if cid not in gaf.COLLECTION_IDS or key not in ("data", "pmtiles"):
            raise SystemExit(f"bad --archive {v}")
        out.setdefault(cid, {})[key] = (label, Path(path))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--data-dir", type=Path)
    ap.add_argument("--archive", action="append", default=[])
    args = ap.parse_args()
    rep = json.loads((ROOT / "tools" / "build_report.json").read_text())
    up = json.loads((ROOT / "tools" / "upstream.json").read_text())
    if rep["commit"] != up["commit"]:
        raise SystemExit(f"tools/build_report.json was built from {rep['commit']}, "
                         f"tools/upstream.json records {up['commit']}; rebuild first")
    for cid in gaf.COLLECTION_IDS:
        if rep[cid]["source"]["blob"] != up["files"][rep[cid]["source"]["path"]]["blob"]:
            raise SystemExit(f"{cid}: the build report's source blob is not the one "
                             "tools/upstream.json records")
    archives = parse_archives(args.archive)
    colls = [collection(cid, rep, up, args.data_dir, archives.get(cid, {}))
             for cid in gaf.COLLECTION_IDS]
    for c in colls:
        write_text(CAT / c["id"] / "README.md", collection_readme(c["id"], c, rep, up))
    root(colls, rep, up)
    print("catalog written")


if __name__ == "__main__":
    main()
