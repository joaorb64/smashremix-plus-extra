"""Validate portable text identities and exact native Mises package bytes."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.mises.source_contract import sha,content_sha,content_bytes
from scripts.mises.signature_data import IMPLEMENTED,SLOTS
from scripts.mises_pipeline import OUTPUTS


def verify(package):
    report=json.loads((package/'export-manifest.json').read_text())
    if set(report['files'])!=set(OUTPUTS) or report['custom_moves']!=list(IMPLEMENTED):raise ValueError('Incomplete Mises signature group')
    for name,entry in report['files'].items():
        path=package/name
        if not path.is_file() or content_sha(path)!=entry['sha256'] or len(content_bytes(path))!=entry['bytes']:raise ValueError('Active source/export mismatch: '+name)
    for name,expected in report['runtime_sources'].items():
        if content_sha(package/name)!=expected:raise ValueError('Active runtime source mismatch: '+name)
    lock=json.loads((package/'signature-source.json').read_text())
    for name,field in (('character.bin','native_model_sha256'),('main.bin','native_main_sha256'),('animations/IDLE.bin','idle_sha256')):
        if sha(package/name)!=lock[field]:raise ValueError('Original Mises body/main/idle changed')
    if content_sha(package/'profile.json')!=lock['profile_sha256']:raise ValueError('Original Mises profile changed')
    if sha(package/'mises.blend')!=report['source_blend_sha256']:raise ValueError('Editable source differs from exported group')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--package',type=Path,default=ROOT/'extra_characters/Mises');a=p.parse_args();r=verify(a.package.resolve())
    print(json.dumps(dict(character='Mises',matched_files=len(r['files']),clips=len(r['animation_reports']),body_idle_exact=True,custom_moves=r['custom_moves'])))
