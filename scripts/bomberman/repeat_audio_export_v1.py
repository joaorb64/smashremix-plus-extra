"""Qualify two public exports of the explicitly selected Hero audio source."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman.audio_contract_v1 import check_source,runtime,INPUTS,SOUND


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def inventory(folder):
    return {p.relative_to(folder).as_posix():sha(p) for p in sorted(folder.rglob('*')) if p.is_file()}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-package',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1' or a.output.exists():
        raise ValueError('Existing sole lease and fresh repeat output required')
    source=a.source_package.resolve();before=inventory(source)
    old=json.loads((source/'source-manifest.json').read_bytes())
    contract=check_source(source,old)
    if contract is None:raise ValueError('Explicit qualified audio source required')
    a.output.mkdir(parents=True)
    for name in ('first','repeat'):
        argv=[sys.executable,'-B',str(ROOT/'scripts/bomberman/export.py'),'--source-package',str(source),'--output',str((a.output/name).resolve())]
        print(json.dumps(dict(step=name,argv=argv)),flush=True)
        with (a.output/(name+'.stdout.log')).open('wb') as out,(a.output/(name+'.stderr.log')).open('wb') as err:
            result=subprocess.run(argv,cwd=ROOT,stdout=out,stderr=err,timeout=1200)
        if result.returncode:raise RuntimeError('Public audio export failed; preserve '+str(a.output))
    first=a.output/'first/Bomberman';second=a.output/'repeat/Bomberman'
    one=json.loads((first/'source-manifest.json').read_bytes());two=json.loads((second/'source-manifest.json').read_bytes())
    if set(one['files'])!=set(two['files']):raise ValueError('Repeat output domains differ')
    differences=[name for name,digest in one['files'].items() if sha(first/name)!=digest or sha(second/name)!=digest]
    exact_manifest=(first/'source-manifest.json').read_bytes()==(second/'source-manifest.json').read_bytes()
    protected=[name for name in old['files'] if name not in ('config.yaml','BombermanSpecial.asm') and not name.startswith(('audio_source/','sounds/'))]
    if any(sha(first/name)!=sha(source/name) for name in protected):raise ValueError('Audio pass changed a protected model/motion/root/output')
    for name in ('first','repeat'):
        execution=json.loads((a.output/name/'export.json').read_bytes())
        if execution['public_producer_selection']['producer']!='scripts.bomberman.export_v11':raise ValueError('Public path did not select V11')
        if check_source(a.output/name/'Bomberman',one)!=contract:raise ValueError('Exported audio identity differs')
    expected=runtime((ROOT/'scripts/bomberman/runtime/BombermanSpecial_fireball_v3.asm').read_bytes())
    if (first/'BombermanSpecial.asm').read_bytes()!=expected:raise ValueError('Exact symbolic one-shot runtime required')
    if (first/'sounds'/f'{SOUND}.aifc').read_bytes()!=(source/'audio_source'/INPUTS[1]).read_bytes():raise ValueError('Stock playback input differs')
    packets=list((source/'animations').glob('*.bin'))
    if len(packets)!=196 or any(sha(first/'animations'/q.name)!=sha(q) for q in packets):raise ValueError('Motion packet identity differs')
    passed=not differences and exact_manifest and before==inventory(source)
    report=dict(schema='bomberman-public-Hero-audio-repeat-v1',passed=passed,managed_files=len(one['files']),
        source_sha256=one['blend_sha256'],protected_outputs=len(protected),all196_motion_packets_RAW_exact=True,
        differences=differences,manifest_RAW_exact=exact_manifest,source_package_RAW_unchanged=before==inventory(source),
        first_manifest_sha256=sha(first/'source-manifest.json'),second_manifest_sha256=sha(second/'source-manifest.json'),
        audio_profile=contract['marker'],compiled_or_native_playback_accepted=False,installed=False)
    (a.output/'repeat.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report),flush=True)
    if not passed:raise ValueError('Public audio repeat differs')


if __name__=='__main__':main()
