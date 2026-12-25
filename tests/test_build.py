#!/usr/bin/env python3
"""Unit gates for the conversion: the tuple parser, GEM's palette rule, the
git blob check and the feature guards. No network, no data files.

    python3 tests/test_build.py
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import gaf  # noqa: E402

failures: list[str] = []


def expect(cond: bool, msg: str) -> None:
    if not cond:
        failures.append(msg)
        print(f"FAIL  {msg}")


# The tuple grammar, on the forms the two files actually contain.
CASES = {
    "(1.55,0.8,2.22)": ((1.55, 0.8, 2.22), False),
    "(38,,)": ((38.0, None, None), False),
    " ( 0.2 , 0.01 , 1. ) ": ((0.2, 0.01, 1.0), False),
    "(NA,NA,NA)": ((None, None, None), False),
    "(nan,,)": ((None, None, None), False),
    "(,15000,)": ((None, 15000.0, None), False),
    "(-1.5e1,,)": ((-15.0, None, None), False),
    "None": ((None, None, None), False),
    "": ((None, None, None), False),
    None: ((None, None, None), False),
    "(90,)": ((None, None, None), True),
    "50,70,40)": ((None, None, None), True),
    "(0.2., 0.01, 1.)": ((None, None, None), True),
    "A huge range of rates from many studies": ((None, None, None), True),
    "(1,2,3,4)": ((None, None, None), True),
}
for value, want in CASES.items():
    got = gaf.parse_tuple(value)
    expect(got == want, f"parse_tuple({value!r}) = {got}, expected {want}")

# GEM's cpt, and the first-term rule for types the cpt does not list.
for slip, colour in {"Dextral": "#0000ff", "Reverse-Dextral": "#000000",
                     "Dextral-Reverse": "#0000ff", "Reverse-Strike-Slip": "#000000",
                     "Normal-Strike-Slip": "#e31a1c", "Dextral-Oblique": "#0000ff",
                     "Blind Thrust": "#000000", "Strike-Slip": "#d9d900",
                     "Spreading_Ridge": "#e31a1c"}.items():
    expect(gaf.slip_colour(slip) == colour, f"slip_colour({slip!r}) = {gaf.slip_colour(slip)}")
expect(gaf.slip_colour("Oblique") is None, "an unknown slip type must have no colour")

import build_data  # noqa: E402

with tempfile.TemporaryDirectory() as tmp:
    f = Path(tmp) / "x"
    f.write_bytes(b"hello\n")
    # `git hash-object` of "hello\n"
    expect(build_data.git_blob_sha(f) == "ce013625030ba8dba906f756967f9e9ca394464a",
           "git_blob_sha does not match git hash-object")

    def fc(features, **extra) -> Path:
        p = Path(tmp) / "fc.geojson"
        p.write_text(json.dumps({"type": "FeatureCollection", "features": features, **extra}))
        return p

    line = {"type": "LineString", "coordinates": [[0, 0], [1, 1]]}
    ok = {"type": "Feature", "properties": {"catalog_id": "A_1", "net_slip_rate": "(1,0.5,2)",
                                            "average_dip": "(90,)"}, "geometry": line}
    rows, facts = build_data.read_features(fc([ok]))
    expect(rows[0]["net_slip_rate_most_likely"] == 1.0 and rows[0]["net_slip_rate_max"] == 2.0,
           "read_features did not split net_slip_rate")
    expect(rows[0]["unparsed_tuple_columns"] == ["average_dip"],
           f"unparsed_tuple_columns {rows[0]['unparsed_tuple_columns']}")
    expect(rows[0]["source_index"] == 0 and rows[0]["name"] is None, "source_index or a null")
    expect(facts["tuples"]["average_dip"]["unparsed"] == 1, "unparsed count")

    for bad, why in [
        ([{**ok, "properties": {**ok["properties"], "new_col": "x"}}], "a new property"),
        ([{**ok, "geometry": {"type": "Point", "coordinates": [0, 0]}}], "a point"),
        ([{**ok, "properties": {"catalog_id": ""}}], "an empty catalog_id"),
        ([{**ok, "properties": {**ok["properties"], "accuracy": 40000}}], "a number property"),
    ]:
        try:
            build_data.read_features(fc(bad))
        except SystemExit:
            continue
        expect(False, f"read_features accepted {why}")
    try:
        build_data.read_features(fc([ok], crs={"type": "name", "properties": {"name": "EPSG:3857"}}))
        expect(False, "read_features accepted a projected CRS")
    except SystemExit:
        pass

if failures:
    raise SystemExit(1)
print("build gates passed")
