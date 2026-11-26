"""Strict portable matched-set identity; fresh stages also retain raw hashes."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.scorpion.source_contract import PACKAGE,sha,content_sha
from scripts.scorpion.specials_data import ALL_SLOTS
from scripts.scorpion.spear_lifecycle_update import RUNTIME_UPDATES,validate_ledger


def logical_bytes(path):
    path=Path(path);data=path.read_bytes()
    return data.replace(b'\r\n',b'\n') if path.suffix.lower() in {'.asm','.json','.txt','.yaml','.yml','.md'} else data


def verify(package,*,stage=False,allow_runtime_updates=()):
    package=Path(package);manifest=json.loads((package/'source-manifest.json').read_text());source=json.loads((package/'special-source.json').read_text())
    updates=set(allow_runtime_updates)
    if updates-set(RUNTIME_UPDATES) or stage and updates:raise ValueError('Only explicit canonical runtime refresh is allowed before export; stages remain strict')
    validate_ledger(source,manifest)
    if manifest['schema']!='scorpion-mk4-matched-specials-v4' or set(manifest['animations'])!=set(ALL_SLOTS):raise ValueError('Incomplete Scorpion signature set')
    if not manifest['original_body_spears_callout_exact'] or manifest['triangles']!=741:raise ValueError('Selected source contract changed')
    expected={'main.bin','character.bin','scorpion.blend','main.asm','moves_data.asm','projectile_data.asm','specials_data.asm','flame_data.asm','ScorpionSpecial.asm','ScorpionFlame.asm',
        'animation_sources.json','signature-contract.json','special-source.json',*(f'animations/{n}.bin' for n in ALL_SLOTS)}
    if set(manifest['matched_outputs'])!=expected:raise ValueError('Partial/unexpected matched output inventory')
    for name,row in manifest['matched_outputs'].items():
        path=package/name
        if name in updates:
            if not path.is_file() or not path.read_text().strip():raise ValueError('Missing explicit runtime-update source')
            continue
        if not path.is_file() or content_sha(path)!=row['sha256'] or len(logical_bytes(path))!=row['bytes']:raise ValueError('Matched file identity differs: '+name)
        if stage and sha(path)!=row['raw_stage_sha256']:raise ValueError('Fresh stage raw bytes differ: '+name)
    required=({'profile.json','config.yaml','ScorpionSpear.asm','falcon_runtime.asm','main_reqlist.txt','character_reqlist.txt','audio_sources.json','sounds/get_over_here.wav',
        *manifest['source_assets'],*source['preserved_package_content_sha256']})-expected
    if set(manifest['reference_files'])!=required:raise ValueError('Missing copied profile/config/audio/source reference')
    for name,row in manifest['reference_files'].items():
        if name in updates:
            if not (package/name).is_file() or not (package/name).read_text().strip():raise ValueError('Missing explicit reference-runtime update')
            continue
        path=package/name;data=path.read_bytes() if row['raw_source_asset'] else logical_bytes(path)
        if hashlib.sha256(data).hexdigest()!=row['sha256'] or len(data)!=row['bytes']:raise ValueError('Copied reference identity differs: '+name)
        if stage and sha(path)!=row['raw_stage_sha256']:raise ValueError('Fresh reference raw bytes differ: '+name)
    for name,value in manifest['runtime_sources'].items():
        if name in updates:continue
        if content_sha(package/name)!=value:raise ValueError('Runtime source differs: '+name)
    for name,value in source['preserved_package_content_sha256'].items():
        if name in updates:continue
        if content_sha(package/name)!=value:raise ValueError('Original source/spear/callout changed: '+name)
    for name,value in manifest['source_assets'].items():
        if sha(package/name)!=value:raise ValueError('Exact selected upstream asset bytes changed: '+name)
    for name,field in (('main.bin','main_sha256'),('character.bin','character_sha256')):
        if sha(package/name)!=manifest[field]:raise ValueError('Native body/main changed')
    if sha(package/'scorpion.blend')!=manifest['blend_sha256'] or manifest['blend_sha256']!=source['candidate_sha256']:raise ValueError('Editable/native source mismatch')
    if sha(package/'sounds/get_over_here.wav')!=manifest['voice_sha256']:raise ValueError('Original authentic callout changed')
    return manifest


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--package',type=Path,default=PACKAGE);p.add_argument('--stage',action='store_true');a=p.parse_args();r=verify(a.package.resolve(),stage=a.stage)
    print(json.dumps(dict(character='Scorpion',matched_outputs=len(r['matched_outputs'])+1,references=len(r['reference_files']),clips=len(r['animations']),original_body_spears_callout_exact=True)))
