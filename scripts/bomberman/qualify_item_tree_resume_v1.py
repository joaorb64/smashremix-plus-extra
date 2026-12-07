"""Retain five passed same-ROM groups; finish the corrected tree-aware Gfx and native25 gates."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('capture','resource','preview'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args();cap=a.capture;out=cap/'qualification-v1';receipt=out/'qualification.json'
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise ValueError('Existing shared lease required')
    old=json.loads(receipt.read_bytes());build=json.loads((cap/'build.json').read_bytes())
    if sha(cap/'ssb64asm_extra.z64')!=old['rom_sha256'] or old['rom_sha256']!=build['rom_sha256'] or old['passed']:
        raise ValueError('Exact matching failed/incomplete receipt required')
    expected=['callbacks','sprites','grab-bindings','resource-boot','motion-heap']
    if [x['step'] for x in old['steps']]!=expected+['gfx-state'] or old['steps'][-1]['exit_code']!=1:
        raise ValueError('Only the explicit old-root Gfx failure may be resumed')
    helpers=['scripts/bomberman/runtime/check_hero_fireball_v3.py','tests/test_bomberman_sprite_runtime.py',
             'scripts/bomberman/audit_grab_bindings_v1.py','scripts/bomberman/runtime/audit_capture.py',
             'scripts/bomberman/runtime/verify_native_heap.py']
    for row,helper in zip(old['steps'][:5],helpers):
        if row['exit_code'] or not row['helper_unchanged'] or row['helper_sha256']!=sha(ROOT/helper):
            raise ValueError('A retained passed group helper changed')
    before=out/'qualification-before-Gfx-tree-correction.json'
    if before.exists():raise ValueError('Fresh resume required')
    before.write_bytes(receipt.read_bytes())
    report=dict(old,passed=False,steps=old['steps'][:5],resumed_same_ROM_from_sha256=sha(before),
        retained_passed_groups=expected,fixture_correction='Resolve actual child flight DL under strict serialized native Item tree identity')
    def save():receipt.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    jobs=[('gfx-state',ROOT/'scripts/bomberman/runtime/check_fireball_gfx_state_v3.py',
        ['--resource',str(a.resource),'--output',str(out/'gfx-state.json')]),
        ('native25-local',ROOT/'scripts/bomberman/probe_grab_native25_v3.py',
        ['--capture',str(cap),'--mode','integer','--output',str(out/'native25-local')])]
    save()
    for name,helper,args in jobs:
        digest=sha(helper)
        with (out/(name+'.tree-v3.stdout.log')).open('wb') as stdout,(out/(name+'.tree-v3.stderr.log')).open('wb') as stderr:
            proc=subprocess.run([sys.executable,'-B',str(helper),*args],cwd=ROOT,stdout=stdout,stderr=stderr,timeout=900)
        report['steps'].append(dict(step=name,helper_sha256=digest,helper_unchanged=sha(helper)==digest,exit_code=proc.returncode))
        save()
        if proc.returncode or sha(helper)!=digest:raise RuntimeError('Remaining matched gate failed: '+name)
    report['passed']=True;save()
    helper=ROOT/'scripts/bomberman/audit_suit_native_assets_v1.py'
    args=[sys.executable,'-B',str(helper),'--capture',str(cap),'--preview',str(a.preview),'--palettes',str(cap/'inputs/palettes'),'--output',str(cap/'native-suit-assets-v1.json')]
    with (cap/'native-suit-assets.tree.stdout.log').open('wb') as stdout,(cap/'native-suit-assets.tree.stderr.log').open('wb') as stderr:
        proc=subprocess.run(args,cwd=ROOT,stdout=stdout,stderr=stderr,timeout=900)
    if proc.returncode:raise RuntimeError('Matching native suit asset gate failed')
    (cap/'suit-qualification-v1.json').write_text(json.dumps(dict(schema='bomberman-tree-aware-matched-suit-qualification-v1',passed=True,rom_sha256=build['rom_sha256'],
        seven_groups_sha256=sha(receipt),native_assets_sha256=sha(cap/'native-suit-assets-v1.json'),native_GPU_or_gameplay_accepted=False),indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=True,seven_groups=7,same_ROM_five_groups_retained=True)),flush=True)


if __name__=='__main__':main()
