#!/usr/bin/env python3
"""Gates for the sync's decisions, with the GitHub probe replaced by fixtures.
No network; nothing in the repository is written.

    python3 tests/test_sync.py
"""
from __future__ import annotations

import contextlib
import copy
import io
import json
import sys
import tempfile
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import sync  # noqa: E402

failures: list[str] = []


def expect(cond: bool, msg: str) -> None:
    if not cond:
        failures.append(msg)
        print(f"FAIL  {msg}")


state = json.loads((ROOT / "tools" / "upstream.json").read_text())
seen = {k: copy.deepcopy(state[k]) for k in ("head", "head_date", "license", "pushed_at",
                                              "releases", "watched", "files")}


def run(probe: dict, *flags: str) -> tuple[int, str]:
    """sync_once with `probe` as GitHub's answer and the state in a temp file."""
    with tempfile.TemporaryDirectory() as tmp:
        st = Path(tmp) / "upstream.json"
        st.write_text(json.dumps(state))
        saved = sync.UPSTREAM, sync.probe
        sync.UPSTREAM, sync.probe = st, (lambda old=None: copy.deepcopy(probe))
        out = io.StringIO()
        try:
            args = types.SimpleNamespace(probe_only="--probe-only" in flags,
                                         dry_run="--dry-run" in flags, force="--force" in flags,
                                         work=Path(tmp))
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
                code = sync.sync_once(args)
        finally:
            sync.UPSTREAM, sync.probe = saved
        expect(json.loads(st.read_text()) == state, "a probe or dry run wrote the state")
        return code, out.getvalue()


def changed(text: str) -> str:
    return [ln for ln in text.splitlines() if ln.startswith("changed=")][-1].split("=", 1)[1]


code, out = run(seen, "--probe-only")
expect(code == 0 and changed(out) == "false", f"unchanged upstream: {code} {changed(out)}")

moved = {**copy.deepcopy(seen), "head": "f" * 40}
code, out = run(moved, "--probe-only")
expect(code == 0 and changed(out) == "probe", "a new head must trigger the rebuild job")
d = sync.compare(state, moved)
expect(d["head"] and not d["files"], f"a new head with the same blobs is metadata only: {d}")

blob = copy.deepcopy(moved)
path = next(iter(blob["files"]))
blob["files"][path]["blob"] = "0" * 40
d = sync.compare(state, blob)
expect(d["files"] == [path], f"a changed blob must be a data change: {d}")
code, out = run(blob, "--dry-run")
expect(code == 0 and "would rebuild" in out, "dry run must report the rebuild")

rel = {**copy.deepcopy(seen), "releases": seen["releases"] + [{"tag": "2027.0",
                                                                "published_at": "x"}]}
expect(sync.compare(state, rel)["releases"], "a new release must be noticed")
code, out = run(rel, "--probe-only")
expect(changed(out) == "probe", "a new release must trigger a metadata refresh")

lic = {**copy.deepcopy(seen), "license": "CC-BY-4.0"}
code, out = run(lic, "--probe-only")
expect(code == 2 and changed(out) == "false", "a licence change must stop for review")

layout = {**copy.deepcopy(seen), "watched": seen["watched"] + ["geojson/new.geojson"]}
code, _out = run(layout, "--probe-only")
expect(code == 2, "a new GeoJSON file must stop for review")

gone = copy.deepcopy(seen)
gone["files"][path] = None
gone["watched"] = [p for p in seen["watched"] if p != path]
code, _out = run(gone, "--probe-only")
expect(code == 2, "a removed file of record must stop for review")

expect(sync.version_label("2026-12-24T21:57:00Z") == "2026-12-24T215700Z", "version_label")

if failures:
    raise SystemExit(1)
print("sync gates passed")
