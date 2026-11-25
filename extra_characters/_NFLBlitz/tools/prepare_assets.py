"""Fetch a pinned, minimal Blitz authoring kit into ignored local artifacts.

Run with py -3 extra_characters/_NFLBlitz/tools/prepare_assets.py.
Nothing from the supplied ROM is uploaded or modified.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT = Path(__file__).resolve().parents[3]
SOURCE_REV = "89f840d58d152a2a9f230cb8d0cdffbd554c8ded"
TOOLS_REV = "1792293aaaea00a919b59e8c05716978e85b4333"
FILES = [
    "models/plyr498.h", "models/plyr266.h", "models/skeleton.h",
    "models/models.mak", "models/medball2.sdl", "models/phelm.sdl",
    "anim/Runs.wan", "anim/Tackles.wan", "anim/Qb.wan",
    "anim/misc.wan", "anim/misc2.wan", "anim/MAKEFILE", "anim/seattle.mak",
    "img3d/armhnd.tga", "img3d/hedshu.tga", "img3d/BEAjerfh.tga",
    "img3d/BEAlghlh.tga", "img3d/BEAsvmkh.tga",
    "img3d/BEAHLOD.wms",
    "lib/ani3d/pipe3D.c", "include/ani3d.h", "plyrseq.c",
]


def fetch(job: tuple[str, str, str], destination: Path) -> dict:
    repo, revision, relative = job
    url = f"https://raw.githubusercontent.com/historicalsource/{repo}/{revision}/{relative}"
    target = destination / repo / relative
    request = urllib.request.Request(url, headers={"User-Agent": "BlitzCharacterResearch/1.0"})
    data = urllib.request.urlopen(request, timeout=60).read()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    return {"repository": repo, "revision": revision, "path": relative,
            "url": url, "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts/blitz/source")
    args = parser.parse_args()
    jobs = [("nflblitz2000", SOURCE_REV, path) for path in FILES]
    jobs.append(("midwayvideo", TOOLS_REV, "tools/wan2seq/wan2seq.c"))
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        entries = list(pool.map(lambda job: fetch(job, args.output), jobs))
    manifest = {"schema": "blitz-local-source-v1", "files": entries,
                "provenance": "Archived Blitz 2000 arcade assets, not extracted from the N64 ROM.",
                "redistribution": "No license grant inferred. Donor downloads and derivatives stay local."}
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"Fetched {len(entries)} pinned files ({sum(x['bytes'] for x in entries):,} bytes).")
    print(args.output / "manifest.json")


if __name__ == "__main__":
    main()
