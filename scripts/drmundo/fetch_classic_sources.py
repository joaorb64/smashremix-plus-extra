"""Acquire only the pinned pre-rework Mundo mesh and original diffuse pixels."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import sys
from urllib.request import Request,urlopen

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.drmundo.classic import LOCK,source_identity


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=ROOT/'artifacts/drmundo/classic-11.11/source')
    args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    lock=json.loads(LOCK.read_text())
    for name,record in lock['files'].items():
        path=args.output/name
        if path.exists():continue
        data=urlopen(Request(record['url'],headers={'User-Agent':'SmashRemixSourceResearch/1.0'}),timeout=30).read()
        if hashlib.sha256(data).hexdigest()!=record['sha256']:raise ValueError('Classic download differs from pinned source')
        path.write_bytes(data)
    source_identity(args.output)
    (args.output/'source-manifest.json').write_text(json.dumps(lock,indent=2)+'\n')
    print('Verified pinned patch11.11 classic source mesh and diffuse; no model export performed')


if __name__=='__main__':main()
