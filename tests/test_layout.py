#!/usr/bin/env python3
"""Layout, item-mirror, licence, provenance and style gates for every collection.

1. The root links exactly the collections in tools/gaf.py.
2. Single-file collections (one GeoParquet) expose it as a collection-level
   `data` asset with no items (PORTO-CORE-017); they carry their data at
   collection level, so they are exempt from the item mirror. A collection
   with item links MUST publish `items.parquet` with role `collection-mirror`
   (PORTO-FMT-040, PORTO-FMT-041); the test fails if one is missing.
3. The root and every collection carry CC-BY-SA-4.0 (share-alike), the
   licence link and the cite-as link to the article GEM asks users to cite;
   every collection carries GEM's citation verbatim.
4. Each collection's source asset and via link name its GeoJSON file at the
   commit tools/upstream.json pins, and the source asset's size and checksum
   are those of the file the build converted (tools/build_report.json).
5. Each collection has a PMTiles link with layers, exactly one default style,
   a thumbnail; every style's sources point at the collection's PMTiles, every
   source-layer is one of its layers, every `match` label exists in the data
   and every populated value has a branch (the legend rule). Sibling
   collections have different default styles.
6. Every data, source, style, thumbnail and archive asset has file:size and
   file:checksum (PTL-AST-003); for files in git both must match the file. With
   LAYOUT_DATA_DIR=<publish dir> the data files are checked too.

    python3 tests/test_layout.py
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import gaf  # noqa: E402

CAT = ROOT / "catalog"
failures: list[str] = []


def fail(msg: str) -> None:
    failures.append(msg)
    print(f"FAIL  {msg}")


def load(p: Path) -> dict:
    return json.loads(p.read_text())


report = load(ROOT / "tools" / "build_report.json")
up = load(ROOT / "tools" / "upstream.json")
DATA_DIR = Path(os.environ["LAYOUT_DATA_DIR"]).resolve() if os.environ.get("LAYOUT_DATA_DIR") else None
root = load(CAT / "catalog.json")
children = sorted((CAT / link["href"]).resolve() for link in root["links"] if link["rel"] == "child")
expected = sorted((CAT / c / "collection.json").resolve() for c in gaf.COLLECTION_IDS)
if children != expected:
    fail(f"root child links {children} are not exactly {expected}")
if report.get("commit") != up["commit"]:
    fail(f"build report commit {report.get('commit')} is not the pinned {up['commit']}")


def links(obj: dict) -> set[tuple[str, str]]:
    return {(link["rel"], link["href"]) for link in obj["links"]}


def check_licence(obj: dict, where: str) -> None:
    if obj.get("license") != gaf.LICENSE_ID:
        fail(f"{where}: license {obj.get('license')!r}, expected {gaf.LICENSE_ID}")
    if ("license", gaf.LICENSE_URL) not in links(obj):
        fail(f"{where}: no license link to {gaf.LICENSE_URL}")
    if ("cite-as", gaf.PAPER_URL) not in links(obj):
        fail(f"{where}: no cite-as link to {gaf.PAPER_URL}")


check_licence(root, "catalog.json")


def multihash(path: Path) -> str:
    return "1220" + hashlib.sha256(path.read_bytes()).hexdigest()


LIVE_DATA_ROLES = {"data", "visual", "collection-mirror"}
SAFE_PART = re.compile(r"[A-Za-z0-9._-]+")


def check_files(assets: dict, where: str, base: Path, data: bool = False) -> None:
    """Every file asset declares file:size and file:checksum; for a file in
    git (style, thumbnail) both must match the file on disk. With data=True,
    `base` is a local build and every current data file must exist there."""
    for key, a in assets.items():
        roles = set(a.get("roles", []))
        for f in ("file:size", "file:checksum"):
            if f not in a:
                fail(f"{where}: asset {key} has no {f}")
        if "source" in roles:
            if roles != {"source"}:
                fail(f"{where}: asset {key} combines the source role with others")
            continue  # checked against the build report below
        href = a.get("href", "")
        parts = href.split("/")
        if parts[0] != "." or len(parts) < 2 or not all(
                SAFE_PART.fullmatch(p) and p not in (".", "..") for p in parts[1:]):
            fail(f"{where}: asset {key} href {href!r} is not a ./ path inside its folder")
            continue
        local = base / href
        if data:
            if not (roles & LIVE_DATA_ROLES):
                continue
            if not local.is_file():
                fail(f"{where}: asset {key} ({href}) is missing from the local build")
                continue
        if local.is_file() and "file:checksum" in a:
            if a.get("file:size") != local.stat().st_size or a["file:checksum"] != multihash(local):
                fail(f"{where}: asset {key} file:size/file:checksum do not match {href}")


defaults_seen: dict[str, str] = {}
for path_in_repo, cid in gaf.FILES.items():
    path = CAT / cid / "collection.json"
    coll = load(path)
    if coll["id"] != cid:
        fail(f"{path}: id {coll['id']!r}")
    check_licence(coll, cid)
    if coll.get("sci:citation") != gaf.CITATION or coll.get("sci:doi") != gaf.PAPER_DOI:
        fail(f"{cid}: sci:citation / sci:doi differ from tools/gaf.py")
    if coll.get("gem:source_commit") != up["commit"]:
        fail(f"{cid}: gem:source_commit is not the pinned commit")
    assets = coll["assets"]
    check_files(assets, cid, path.parent)
    if DATA_DIR:
        check_files(assets, f"{cid} (data)", DATA_DIR / cid, data=True)

    src = assets.get("source", {})
    rep = report[cid]
    if src.get("href") != f"{gaf.RAW}/{up['commit']}/{path_in_repo}":
        fail(f"{cid}: source asset {src.get('href')} is not {path_in_repo} at the pinned commit")
    if (src.get("file:size") != rep["source"]["size"]
            or src.get("file:checksum") != "1220" + rep["source"]["sha256"]):
        fail(f"{cid}: source asset differs from the file the build converted")
    if rep["source"]["blob"] != up["files"][path_in_repo]["blob"]:
        fail(f"{cid}: the build converted blob {rep['source']['blob']}, upstream.json pins "
             f"{up['files'][path_in_repo]['blob']}")
    if ("via", f"{gaf.REPO_URL}/blob/{up['commit']}/{path_in_repo}") not in links(coll):
        fail(f"{cid}: no via link to {path_in_repo} at the pinned commit")

    items = [link for link in coll["links"] if link["rel"] == "item"]
    data = [k for k, a in assets.items() if "data" in a.get("roles", [])]
    if items:
        mirror = [a for a in assets.values() if "collection-mirror" in a.get("roles", [])
                  and a["href"] == "./items.parquet"]
        if not mirror:
            fail(f"{cid}: has {len(items)} items but no items.parquet collection-mirror asset")
    elif data != ["data"]:
        fail(f"{cid}: single-file collection needs exactly one collection-level data asset, has {data}")
    if assets.get("data", {}).get("table:row_count") != rep["rows"]:
        fail(f"{cid}: data table:row_count is not the build's {rep['rows']}")
    if "thumbnail" not in assets:
        fail(f"{cid}: no thumbnail asset")

    pm = [link for link in coll["links"] if link["rel"] == "pmtiles"]
    if len(pm) != 1 or not pm[0].get("pmtiles:layers"):
        fail(f"{cid}: needs one pmtiles link with pmtiles:layers")
        continue
    layers = set(pm[0]["pmtiles:layers"])
    styles = {k: a for k, a in assets.items() if "style" in a.get("roles", [])}
    defaults = [k for k, a in styles.items() if "default" in a["roles"]]
    if len(defaults) != 1:
        fail(f"{cid}: {len(defaults)} default styles")
    else:
        defaults_seen[cid] = defaults[0]
    present = {"slip_type": {s for s, _n in rep["slip_types"] if s},
               "catalog_name": {s for s, _n in rep["catalog_names"] if s}}
    for key, a in styles.items():
        style = load(path.parent / a["href"])
        for name, s in style["sources"].items():
            if s.get("url") != f"pmtiles://../{cid}.pmtiles":
                fail(f"{cid}/{key}: source {name} url {s.get('url')}")
        for layer in style["layers"]:
            if layer.get("source-layer") not in layers:
                fail(f"{cid}/{key}: layer {layer['id']} reads {layer.get('source-layer')!r}, "
                     f"not one of {sorted(layers)}")
            expr = layer.get("paint", {}).get("line-color")
            if not isinstance(expr, list) or expr[0] != "match":
                continue
            column = expr[1][1]
            labels = set(expr[2:-1:2])
            for lb in sorted(labels - present[column]):
                fail(f"{cid}/{key}: legend lists {lb!r}, which the data does not have")
            for lb in sorted(present[column] - labels):
                fail(f"{cid}/{key}: {lb!r} has no colour")
    print(f"ok    {cid}")

if len(set(defaults_seen.values())) != len(defaults_seen):
    fail(f"sibling collections share a default style: {defaults_seen}")

if failures:
    raise SystemExit(1)
print("layout, item-mirror, licence, provenance and style gates passed")
