"""Reproduce the acquired CC0 mesh source without running downloaded code."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import urllib.request
import zipfile

ROOT=Path(__file__).resolve().parents[2]


def fetch(destination):
    lock=json.loads(Path(__file__).with_name('source-lock.json').read_text())
    destination.mkdir(parents=True,exist_ok=True);archive=destination/'Spartan_Achilles.zip'
    if not archive.exists():
        with urllib.request.urlopen(lock['archive_url'],timeout=45) as response:data=response.read(8000000)
        if len(data)!=lock['archive_bytes'] or hashlib.sha256(data).hexdigest()!=lock['archive_sha256']:
            raise ValueError('Downloaded archive differs from the inspected source')
        archive.write_bytes(data)
    data=archive.read_bytes()
    if len(data)!=lock['archive_bytes'] or hashlib.sha256(data).hexdigest()!=lock['archive_sha256']:
        raise ValueError('Preserve existing archive; it differs from the source lock')
    with zipfile.ZipFile(io.BytesIO(data)) as source:
        for name,record in lock['files'].items():
            content=source.read(lock['archive_prefix']+name)
            if len(content)!=record['bytes'] or hashlib.sha256(content).hexdigest()!=record['sha256']:
                raise ValueError(f'Source member differs: {name}')
            path=destination/name
            if path.exists() and path.read_bytes()!=content:raise ValueError(f'Preserve changed source: {path}')
            path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(content)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--destination',type=Path,default=ROOT/'artifacts/achilles/source')
    fetch(p.parse_args().destination)
