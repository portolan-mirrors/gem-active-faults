#!/usr/bin/env python3
"""Keep the mirror in step with GEMScienceTools/gem-global-active-faults.

The upstream repository has had no push since June 2021, so the job is cheap
and almost always does nothing. Change detection reads git itself: a commit
SHA and the blob SHA-1 of each file of record are exact, so no download is
needed to know whether the data changed.

probe (every run, 3 GitHub API requests, plus one per changed file)
    GET the branch head (commit SHA and date), the recursive tree at that
    commit (the blob SHA-1 of every file), the repository (its licence) and
    the releases list. Compare with tools/upstream.json.

    unchanged          -> exit 0, changed=false.
    licence changed    -> exit 2: the licence is checkpointed by a person. The
                          report job opens an issue.
    files added to or  -> exit 2: a changed set of GeoJSON files is a new
    removed from          layout and needs a reviewed catalog version.
    geojson/
    head or a release  -> the files of record have the same blobs: record
    moved, same blobs     the new head and releases, regenerate the metadata
                          and publish it (changed=metadata).
    a blob changed     -> changed=probe from --probe-only; the rebuild runs.

rebuild (only when a file of record changed, or with --force)
    1. tools/build_data.py (in process, under its lock) at the new head,
       downloads checked against the new blob SHA-1s. Its guards stop the run
       on a new property, a new kind of slip type or a non-LineString trace.
    2. Compare each collection's content hash (rows, geometry normalized)
       and source blob with the previous tools/build_report.json. Equal: the
       bucket keeps its files, and only the record of the check changes.
    3. For each changed collection, download the published GeoParquet and
       PMTiles, check each against its file:checksum in collection.json, and
       stage it under <collection>/versions/<previous data sync>/. The
       workflow writes archives create-only, before any new file.
    4. tools/make_catalog.py with the new files and the archives, then
       tools/thumbnail.py if a chiitiler server is up (the previous
       thumbnails stay when it is not), then tools/make_catalog.py again for
       the thumbnail checksums.
    5. Stage the new data (built in <work>/sync/publish), hard-linked, under
       <work>/stage-data. The workflow
       uploads archives, then data, then metadata.

    On a failure the generated catalog files, tools/build_report.json and
    tools/upstream.json are restored, so a retry sees the same change.

    python3 tools/sync.py --probe-only
    python3 tools/sync.py --work ../gem-active-faults-work [--force] [--dry-run]

In GitHub Actions it writes `changed=` to $GITHUB_OUTPUT: `false`, `probe`
(from --probe-only: run the rebuild), `metadata` (publish and commit metadata
only) or `true` (publish archives, data and metadata).

Set GITHUB_TOKEN (Actions does) to lift the unauthenticated API limit of 60
requests an hour.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import build_data  # noqa: E402
import gaf  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
UPSTREAM = ROOT / "tools" / "upstream.json"
REPORT = ROOT / "tools" / "build_report.json"
CATALOG = ROOT / "catalog"
PUBLIC = "https://data.source.coop/portolan-mirrors/gem-active-faults"


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def api(path: str):
    headers = {"Accept": "application/vnd.github+json", "User-Agent": gaf.USER_AGENT,
               "X-GitHub-Api-Version": "2022-11-28"}
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(f"{gaf.API}{path}", headers=headers)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def probe(old: dict | None = None) -> dict:
    """What GitHub says now. A file's last commit is looked up only when its
    blob differs from `old` (or there is no `old`)."""
    head = api(f"/commits/{gaf.BRANCH}")
    sha = head["sha"]
    tree = api(f"/git/trees/{sha}?recursive=1")
    if tree.get("truncated"):
        raise SystemExit("the tree listing is truncated; the probe cannot see every file")
    blobs = {e["path"]: {"blob": e["sha"], "size": e["size"]}
             for e in tree["tree"] if e["type"] == "blob"}
    watched = sorted(p for p in blobs if p.split("/", 1)[0] in gaf.WATCHED_DIRS)
    repo = api("")
    releases = [{"tag": r["tag_name"], "published_at": r["published_at"]}
                for r in api("/releases?per_page=100")]
    files = {}
    for path in gaf.FILES:
        if path not in blobs:
            files[path] = None
            continue
        prev = ((old or {}).get("files") or {}).get(path) or {}
        info = dict(blobs[path])
        if prev.get("blob") == info["blob"] and prev.get("last_commit"):
            info.update(last_commit=prev["last_commit"], last_commit_date=prev["last_commit_date"])
        else:
            q = urllib.parse.urlencode({"sha": sha, "path": path, "per_page": 1})
            c = api(f"/commits?{q}")[0]
            info.update(last_commit=c["sha"], last_commit_date=c["commit"]["committer"]["date"])
        files[path] = info
    return {
        "head": sha,
        "head_date": head["commit"]["committer"]["date"],
        "license": (repo.get("license") or {}).get("spdx_id"),
        "pushed_at": repo.get("pushed_at"),
        "releases": sorted(releases, key=lambda r: r["tag"]),
        "watched": watched,
        "files": files,
    }


def compare(old: dict, new: dict) -> dict:
    """What moved between the recorded state and a probe."""
    return {
        "files": sorted(p for p in gaf.FILES
                        if new["files"][p] is not None
                        and (old["files"].get(p) or {}).get("blob") != new["files"][p]["blob"]),
        "missing": sorted(p for p in gaf.FILES if new["files"][p] is None),
        "layout": sorted(set(old["watched"]) ^ set(new["watched"])),
        "license": old.get("license") != new["license"],
        "head": old["head"] != new["head"],
        "releases": old.get("releases") != new["releases"],
    }


def output(**kv) -> None:
    gh = os.environ.get("GITHUB_OUTPUT")
    for k, v in kv.items():
        print(f"{k}={v}")
        if gh:
            with open(gh, "a") as f:
                f.write(f"{k}={v}\n")


def multihash(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return "1220" + h.hexdigest()


def generated_files() -> list[Path]:
    """The catalog files tools/make_catalog.py and tools/thumbnail.py write.
    The hand-written AGENTS.md guides are never touched by a rollback."""
    out = [CATALOG / "catalog.json", CATALOG / "README.md"]
    for cid in gaf.COLLECTION_IDS:
        d = CATALOG / cid
        out += [d / "collection.json", d / "README.md", d / "thumbnail.png"]
        out += sorted((d / "styles").glob("*.json")) if (d / "styles").exists() else []
    return [p for p in out if p.exists()]


def version_label(stamp: str) -> str:
    """2026-12-24T21:57:00Z -> 2026-12-24T215700Z (two syncs a day never share a key)."""
    return stamp.replace(":", "")


def download(url: str, dest: Path) -> str | None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": gaf.USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=300) as r, dest.open("wb") as f:
            shutil.copyfileobj(r, f, 1 << 20)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            dest.unlink(missing_ok=True)
            return None
        raise
    return multihash(dest)


def archive_current(cid: str, label: str, stage: Path) -> list[str]:
    """Stage the published GeoParquet and PMTiles of `cid` under
    versions/<label>/, each checked against its file:checksum. A live file
    that differs stops the run: something wrote to the bucket that this job
    did not record (a retry of a failed run included, because a PMTiles
    rebuild is not byte-for-byte repeatable). Recover by hand."""
    coll = json.loads((CATALOG / cid / "collection.json").read_text())
    args = []
    for key in ("data", "pmtiles"):
        a = coll["assets"][key]
        rel = a["href"].removeprefix("./")
        dest = stage / cid / "versions" / label / rel
        live = download(f"{PUBLIC}/{cid}/{rel}", dest)
        if live != a["file:checksum"]:
            raise SystemExit(f"{cid}/{rel}: the bucket serves {live}, collection.json records "
                             f"{a['file:checksum']}. Something else wrote to the bucket, or an "
                             "earlier sync published and failed to commit. Stop and recover "
                             "by hand.")
        args += ["--archive", f"{cid}:{label}:{key}:{dest}"]
    return args


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--probe-only", action="store_true")
    ap.add_argument("--work", type=Path, default=ROOT.parent / "gem-active-faults-work")
    ap.add_argument("--force", action="store_true", help="rebuild even if no file changed")
    ap.add_argument("--dry-run", action="store_true", help="report and stop before building")
    args = ap.parse_args()
    if args.probe_only or args.dry_run:
        return sync_once(args)  # writes nothing
    # Hold the build lock for the whole run: the state is read, the change
    # decided, the data built and any rollback done under it.
    with build_data.locked(args.work.resolve()):
        return sync_once(args)


def sync_once(args) -> int:
    old = json.loads(UPSTREAM.read_text())
    new = probe(old)
    diff = compare(old, new)
    print(json.dumps({"recorded_head": old["head"], "head": new["head"], **diff}, indent=1))
    if diff["license"] or diff["layout"] or diff["missing"]:
        if diff["license"]:
            print(f"The repository licence changed from {old.get('license')!r} to "
                  f"{new['license']!r}. A person must review it.", file=sys.stderr)
        if diff["layout"] or diff["missing"]:
            print("The GeoJSON files changed: " + ", ".join(diff["layout"] + diff["missing"]) +
                  ". A changed set of files needs a reviewed catalog version.", file=sys.stderr)
        output(changed="false")
        return 2
    data = bool(diff["files"] or args.force)
    anything = data or diff["head"] or diff["releases"]
    if args.probe_only:
        output(changed="probe" if anything else "false")
        return 0
    if not anything:
        print("upstream unchanged; nothing to do")
        output(changed="false")
        return 0
    if args.dry_run:
        what = (f"rebuild from {diff['files'] or 'every file (--force)'}" if data
                else "record the new head or releases, metadata only")
        print(f"dry run: would {what}")
        output(changed="false")
        return 0
    stamp = now()
    state = {**old, **{k: new[k] for k in ("head", "head_date", "license", "pushed_at",
                                           "releases", "watched")},
             "checked": stamp, "synced": stamp}
    saved = {p: p.read_text() for p in (REPORT, UPSTREAM)}
    snapshot = {p: p.read_bytes() for p in generated_files()}
    try:
        if not data:
            print("the head or the releases moved but no file of record changed; "
                  "refreshing the metadata")
            UPSTREAM.write_text(json.dumps(state, indent=1) + "\n")
            subprocess.run([sys.executable, str(ROOT / "tools" / "make_catalog.py")], check=True)
            output(changed="metadata")
            return 0
        return rebuild(args.work.resolve(), state, new, stamp)
    except BaseException:
        for path, text in saved.items():
            path.write_text(text)
        for path in generated_files():
            if path not in snapshot:
                path.unlink()
        for path, blob in snapshot.items():
            if not path.exists() or path.read_bytes() != blob:
                path.write_bytes(blob)
        print("sync failed: the generated catalog files, tools/build_report.json and "
              "tools/upstream.json restored", file=sys.stderr)
        raise


def rebuild(work: Path, state: dict, new: dict, stamp: str) -> int:
    old_report = json.loads(REPORT.read_text())
    candidate = {**state, "commit": new["head"], "commit_date": new["head_date"],
                 "files": new["files"]}
    # Into a work dir of its own, so a rebuild that changes nothing leaves the
    # files in <work>/publish (which match the catalog's checksums) alone.
    build = work / "sync"
    with build_data.locked(build):
        report = build_data.run(build, candidate, fresh=True)
    changed = [c for c in gaf.COLLECTION_IDS
               if report[c]["row_hash"] != old_report[c]["row_hash"]
               or report[c]["source"]["blob"] != old_report[c]["source"]["blob"]]
    if not changed:
        # Same rows from the same blobs (a forced rebuild): the bucket keeps
        # serving the files built before, so keep the report that describes them.
        REPORT.write_text(json.dumps(old_report, indent=1, sort_keys=True) + "\n")
        UPSTREAM.write_text(json.dumps(state, indent=1) + "\n")
        print("rebuilt, same content; recording the check, metadata only")
        subprocess.run([sys.executable, str(ROOT / "tools" / "make_catalog.py")], check=True)
        output(changed="metadata")
        return 0
    # Both collections are built from one commit, and each names it in its
    # source asset, so a change to either republishes both (the files are a
    # few megabytes).
    changed = list(gaf.COLLECTION_IDS)
    candidate["data_synced"] = stamp
    stage, data_stage = work / "stage-archive", work / "stage-data"
    for d in (stage, data_stage):
        if d.exists():
            shutil.rmtree(d)
    label = version_label(state.get("data_synced") or state["synced"])
    archive_args = []
    for cid in changed:
        archive_args += archive_current(cid, label, stage)
    UPSTREAM.write_text(json.dumps(candidate, indent=1) + "\n")
    catalog = [sys.executable, str(ROOT / "tools" / "make_catalog.py"),
               "--data-dir", str(build / "publish")]
    subprocess.run(catalog + archive_args, check=True)
    thumb = subprocess.run([sys.executable, str(ROOT / "tools" / "thumbnail.py"),
                            "--data-dir", str(build / "publish")])
    if thumb.returncode != 0:
        print("thumbnail render failed or no server; the previous thumbnails stay")
    subprocess.run(catalog, check=True)
    for cid in changed:
        for f in sorted((build / "publish" / cid).glob("*")):
            if f.is_file():
                dest = data_stage / cid / f.name
                dest.parent.mkdir(parents=True, exist_ok=True)
                os.link(f, dest)
    print(f"staged {', '.join(changed)}: archives in {stage}, new files in {data_stage}")
    print("upload them in this order, then commit and merge the metadata:\n"
          f"  python3 tools/upload_data.py --confirm --create-only --data-dir {stage}\n"
          f"  python3 tools/upload_data.py --confirm --force --data-dir {data_stage}")
    output(changed="true", collections=",".join(changed))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
