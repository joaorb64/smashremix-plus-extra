"""Actual-current181 correction/forgery controls; no native or Blender credit."""
import argparse
import copy
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.scorpion.source_contract import PACKAGE,sha,content_sha
from scripts.scorpion.verify_specials import verify,logical_bytes
from scripts.scorpion.spear_damage_contract import corrected_manifest,real_predecessor


def write_manifest(folder,value):
    (folder/'source-manifest.json').write_bytes((json.dumps(value,indent=2)+'\n').encode('utf-8'))


def controls(package):
    package=Path(package);current=verify(package,stage=True)
    if not corrected_manifest(current):raise ValueError('Actual generated current-v17 package required')
    names=set(current['matched_outputs'])|set(current['reference_files'])|{'source-manifest.json'}
    if len(names)!=181:raise ValueError('Complete actual current181 required')
    passed=['actual_current181_and_real_historical181']
    with tempfile.TemporaryDirectory(prefix='scorpion-growth-guard-controls-')as folder:
        stage=Path(folder)/'current';stage.mkdir()
        for name in names:
            target=stage/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(package/name,target)
        before={name:(stage/name).read_bytes()for name in names}
        def reject(label):
            try:verify(stage,stage=True)
            except ValueError:passed.append(label)
            else:raise AssertionError('Accepted forbidden current correction: '+label)
        def rehash(manifest,name):
            manifest['matched_outputs'][name]=dict(sha256=content_sha(stage/name),raw_stage_sha256=sha(stage/name),bytes=len(logical_bytes(stage/name)))
            write_manifest(stage,manifest)
        manifest=copy.deepcopy(current);path=stage/'projectile_data.asm'
        payload=path.read_bytes();changed=payload.replace(b'0x19014050',b'0x19018050')
        if payload==changed:raise ValueError('Actual generated growth/damage row missing')
        path.write_bytes(changed);manifest['projectile_data_sha256']=sha(path);rehash(manifest,'projectile_data.asm')
        reject('self_rehashed_damage_change_rejected')
        path.write_bytes(before['projectile_data.asm']);write_manifest(stage,current)
        manifest=copy.deepcopy(current);path=stage/'character.bin';payload=bytearray(path.read_bytes());payload[-1]^=1;path.write_bytes(payload)
        manifest['character_sha256']=sha(path);rehash(manifest,'character.bin')
        reject('self_rehashed_body_change_rejected')
        path.write_bytes(before['character.bin']);write_manifest(stage,current)
        manifest=copy.deepcopy(current);manifest['spear_damage_correction']['old_manifest_text']+=' '
        write_manifest(stage,manifest);reject('historical_manifest_rebase_rejected');write_manifest(stage,current)
        missing=stage/'animations/NSP_GROUND.bin';missing.unlink()
        reject('missing_own_animation_rejected');missing.write_bytes(before['animations/NSP_GROUND.bin'])
        extra=stage/'undeclared-product.bin';extra.write_bytes(b'unknown')
        reject('unknown_product_rejected');extra.unlink()
        verify(stage,stage=True);old=real_predecessor(stage);saved=(old/'projectile_data.asm').read_bytes()
        try:
            (old/'projectile_data.asm').write_bytes(saved+b' ')
            reject('modified_materialized_predecessor_rejected')
        finally:(old/'projectile_data.asm').write_bytes(saved)
        if any((stage/name).read_bytes()!=raw for name,raw in before.items()):
            raise AssertionError('Guard controls failed to restore their own temporary subjects')
    return dict(schema='scorpion-current-spear-growth-guard-controls-v1',pass_all=True,
        actual_controls=len(passed),controls=passed,native_damage_or_pull_verified=False)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--package',type=Path,default=PACKAGE)
    parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing lease required')
    if args.output.exists():raise FileExistsError('Preserve prior controls')
    report=controls(args.package);args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(report))


if __name__=='__main__':main()
