"""Fetch only exact pinned archived source files; never execute external code."""
import argparse
import hashlib
import json
from pathlib import Path
import urllib.request

ROOT=Path(__file__).resolve().parents[2]


def fetch(destination):
    lock=json.loads((Path(__file__).with_name('source-lock.json')).read_text())
    destination.mkdir(parents=True,exist_ok=True)
    for record in lock['files']:
        path=destination/record['local']
        if not path.exists():
            with urllib.request.urlopen(record['url'],timeout=45) as response:data=response.read(1000000)
            if len(data)!=record['bytes'] or hashlib.sha256(data).hexdigest()!=record['sha256']:
                raise ValueError(f'Source download differs: {path.name}')
            path.write_bytes(data)
        if path.stat().st_size!=record['bytes'] or hashlib.sha256(path.read_bytes()).hexdigest()!=record['sha256']:
            raise ValueError(f'Existing source differs; preserve it: {path}')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--destination',type=Path,default=ROOT/'artifacts/rodman/source')
    fetch(p.parse_args().destination)
