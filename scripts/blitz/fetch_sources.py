"""Fetch or verify the complete revision-and-hash-pinned Blitz authoring kit.

Run explicitly once before source authoring. Ordinary exports and builds only
read the saved .blend, and never invoke this network preparation command.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
LOCK = Path(__file__).with_name("source-lock.json")


def fetch_entry(entry, output, verify_only=False, refresh=False):
    repository, relative = entry["repository"], Path(entry["path"])
    if repository not in ("nflblitz2000", "midwayvideo") or relative.is_absolute() or ".." in relative.parts:
        raise ValueError("Invalid pinned source path")
    target = output / repository / relative
    expected = entry["sha256"]
    if target.is_file() and not refresh:
        data = target.read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(f"Pinned source hash mismatch; preserve and inspect {target}")
    else:
        if verify_only:
            raise FileNotFoundError(f"Missing pinned source: {target}")
        request = urllib.request.Request(entry["url"], headers={"User-Agent": "BlitzCharacterResearch/1.0"})
        data = urllib.request.urlopen(request, timeout=60).read()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(f"Downloaded bytes differ from pinned hash: {entry['path']}")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    if len(data) != entry["bytes"]:
        raise ValueError(f"Pinned source byte count differs: {target}")
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/blitz/source")
    parser.add_argument("--verify-only", action="store_true")
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    if args.verify_only and args.refresh:
        parser.error("--verify-only and --refresh are mutually exclusive")
    lock = json.loads(LOCK.read_text(encoding="utf-8"))
    for entry in lock["files"]:
        expected_url = f"https://raw.githubusercontent.com/historicalsource/{entry['repository']}/{entry['revision']}/{entry['path']}"
        if entry["url"] != expected_url or len(entry["revision"]) != 40 or len(entry["sha256"]) != 64:
            raise ValueError("Source lock must pin an exact historicalsource revision and SHA256")
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
        paths = list(executor.map(lambda entry: fetch_entry(entry, args.output, args.verify_only, args.refresh), lock["files"]))
    if not args.verify_only:
        (args.output / "manifest.json").write_text(json.dumps(lock, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(dict(schema="blitz-source-verification-v1", files=len(paths),
                          bytes=sum(entry["bytes"] for entry in lock["files"]),
                          verified=True, network_requested=not args.verify_only,
                          output=str(args.output.resolve()))))


if __name__ == "__main__":
    main()
