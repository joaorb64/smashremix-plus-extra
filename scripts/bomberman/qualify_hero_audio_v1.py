"""Serial matched audio/resource/actor qualification through existing helpers."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('capture','audio-readback','resource','preview','graph-baseline'):
        p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--resume-baseline-context-correction',action='store_true')
    p.add_argument('--resume-native-warm-File-correction',action='store_true',dest='resume_warm')
    p.add_argument('--resume-named-physics-graph',action='store_true',dest='resume_physics')
    a=p.parse_args();cap=a.capture;out=cap/'qualification-v1'
    if sum((a.resume_warm,a.resume_baseline_context_correction,a.resume_physics))>1:raise ValueError('One explicit correction at a time')
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1' or (out.exists() and not (a.resume_baseline_context_correction or a.resume_warm or a.resume_physics)):raise ValueError('Existing lease and fresh qualification required')
    build=json.loads((cap/'build.json').read_bytes());audio=json.loads(a.audio_readback.read_bytes())
    if sha(cap/'ssb64asm_extra.z64')!=build['rom_sha256'] or not audio['passed'] or audio['ROM_sha256']!=build['rom_sha256'] or not audio['allows_full_nominal_sample']:
        raise ValueError('Matching audio chain/timer proof required')
    if not (a.resume_baseline_context_correction or a.resume_warm or a.resume_physics):
        out.mkdir();shutil.copyfile(a.audio_readback,cap/'audio-readback.json')
    elif sha(a.audio_readback)!=sha(cap/'audio-readback.json'):
        raise ValueError('Resume audio identity changed')
    common=['--rom',str(cap/'ssb64asm_extra.z64'),'--symbols',str(cap/'symbols.log')]
    jobs=[
        ('callbacks', 'scripts/bomberman/runtime/check_hero_audio_v4.py',common+['--layout',str(cap/'inputs/bomb_fx_layout.asm'),'--audio-readback',str(cap/'audio-readback.json'),'--output',str(out/'callbacks.json')]),
        ('sprites','tests/test_bomberman_sprite_runtime.py',common+['--out',str(out/'sprites.json')]),
        ('grab-bindings','scripts/bomberman/audit_grab_bindings_v1.py',['--capture',str(cap),'--predecessor-rom',str(ROOT/'artifacts/bomberman/SmashRemix-EXTRA-Bomberman-v1.z64'),'--output',str(out/'grab-bindings.json')]),
        ('resource-boot','scripts/bomberman/runtime/audit_capture.py',['--capture',str(cap),'--output',str(out/'resource-boot.json')]),
        ('motion-heap','scripts/bomberman/runtime/verify_native_heap.py',common+['--candidate-dir',str(cap/'inputs'),'--output',str(out/'motion-heap.json')]),
        ('gfx-state','scripts/bomberman/runtime/check_fireball_gfx_state_v3.py',['--resource',str(a.resource),'--output',str(out/'gfx-state.json')]),
        ('native25-local','scripts/bomberman/probe_grab_native25_v3.py',['--capture',str(cap),'--mode','integer','--output',str(out/'native25-local')]),
        ('owned-graph','scripts/bomberman/audit_aux_roots_v1.py',['--capture',str(cap),'--baseline',str(a.graph_baseline),'--output',str(cap/'owned-aux-graph-v1.json')]),
        ('CSS-budget','scripts/bomberman/probe_aux_css_budget_v1.py',['--capture',str(cap),'--output',str(cap/'native-CSS-budget-v1.json')]),
        ('native-suit-assets','scripts/bomberman/audit_suit_native_assets_v1.py',['--capture',str(cap),'--preview',str(a.preview),'--palettes',str(cap/'inputs/palettes'),'--output',str(cap/'native-suit-assets-v1.json')]),
        ('native-materials','scripts/bomberman/probe_native_suit_materials_v10.py',['--capture',str(cap),'--asset-report',str(cap/'native-suit-assets-v1.json'),'--output',str(cap/'native-materials-v10.json')]),
        ('fresh-actor','scripts/bomberman/probe_fresh_actor_v5.py',['--capture',str(cap),'--output',str(cap/'fresh-actor-v5')]),
        ('source-throw','scripts/bomberman/probe_native_source_throw_v1.py',['--capture',str(cap),'--output',str(cap/'native-source-throw')]),
        ('owner-cap','scripts/bomberman/probe_native_owner_cap_v1.py',['--capture',str(cap),'--output',str(cap/'native-owner-cap')]),
        ('owner-self-hit','scripts/bomberman/probe_native_owner_selfhit_v1.py',['--capture',str(cap),'--output',str(cap/'native-owner-selfhit')]),
    ]
    report=dict(schema='bomberman-matched-Hero-audio-qualification-v1',passed=False,rom_sha256=build['rom_sha256'],steps=[],audio_readback_sha256=sha(cap/'audio-readback.json'),GPU_or_user_gameplay_accepted=False)
    start=0
    if a.resume_physics:
        previous=cap/'audio-qualification-before-named-physics-graph.json'
        if previous.exists():raise ValueError('Named physics graph correction already consumed')
        prior=json.loads((cap/'audio-qualification.json').read_bytes())
        manifest=json.loads((cap/'inputs/source-manifest.json').read_bytes())
        from scripts.bomberman.physics_contract_v1 import check_source
        if check_source(cap/'inputs',manifest)is None or prior['passed']or prior['rom_sha256']!=build['rom_sha256']or len(prior['steps'])!=8 or prior['steps'][-1]['step']!='owned-graph'or prior['steps'][-1]['exit_code']!=1:raise ValueError('Only the exact named-profile graph failure may resume')
        if 'Compiled old Main payload changed beyond external next links'not in(out/'owned-graph.stderr.log').read_text():raise ValueError('Unexpected graph failure')
        for row,(name,relative,_)in zip(prior['steps'][:7],jobs[:7]):
            if row['step']!=name or row['exit_code']or not row['helper_unchanged']or row['helper_sha256']!=sha(ROOT/relative):raise ValueError('Retained matched helper changed')
        shutil.copyfile(cap/'audio-qualification.json',previous)
        for suffix in('stdout.log','stderr.log','helper.snapshot'):shutil.copyfile(out/('owned-graph.'+suffix),out/('owned-graph.before-named-physics.'+suffix))
        report.update(steps=prior['steps'][:7],retained_same_ROM_groups=7,named_source_physics_context_correction='Exact validated config push_range_width72 projection; all other Main bytes and dependency checks retained',previous_receipt_sha256=sha(previous));start=7
    if a.resume_baseline_context_correction:
        previous=cap/'audio-qualification-before-baseline-context-correction.json'
        if previous.exists():raise ValueError('This one explicit baseline-context correction was already consumed')
        prior=json.loads((cap/'audio-qualification.json').read_bytes())
        if prior['passed'] or prior['rom_sha256']!=build['rom_sha256'] or len(prior['steps'])!=10 or prior['steps'][-1]['step']!='native-suit-assets' or prior['steps'][-1]['exit_code']!=1:
            raise ValueError('Only the retained stale original-decode baseline failure may resume')
        for row,(name,relative,_) in zip(prior['steps'][:9],jobs[:9]):
            if row['step']!=name or row['exit_code'] or not row['helper_unchanged'] or row['helper_sha256']!=sha(ROOT/relative):
                raise ValueError('A retained matching passed helper changed')
        shutil.copyfile(cap/'audio-qualification.json',previous)
        for suffix in ('stdout.log','stderr.log','helper.snapshot'):
            shutil.copyfile(out/('native-suit-assets.'+suffix),out/('native-suit-assets.before-context-correction.'+suffix))
        report.update(steps=prior['steps'][:9],retained_same_ROM_groups=9,baseline_context_correction='Current pre-audio267 source/decode pair for audio-only geometry preservation',previous_receipt_sha256=sha(previous))
        start=9
    if a.resume_warm:
        previous=cap/'audio-qualification-before-native-warm-File-correction.json'
        if previous.exists():raise ValueError('The explicit warm File correction was already consumed')
        prior=json.loads((cap/'audio-qualification.json').read_bytes())
        failed=json.loads((cap/'fresh-actor-v4/actor.json').read_bytes())
        if prior['passed'] or prior['rom_sha256']!=build['rom_sha256'] or len(prior['steps'])!=12 or prior['steps'][-1]['step']!='fresh-actor' or prior['steps'][-1]['exit_code']!=1:
            raise ValueError('Only the retained warm cached-File sizing failure may resume')
        if not failed['constructor_executed'] or failed['phase']!='native-separate-bomb-File-co-resident' or failed['registers'][2]!='0x0':
            raise ValueError('Failed actor did not reach the exact cached zero-size observation')
        for row,(name,relative,_) in zip(prior['steps'][:11],jobs[:11]):
            if row['step']!=name or row['exit_code'] or not row['helper_unchanged'] or row['helper_sha256']!=sha(ROOT/relative):raise ValueError('A retained passed helper changed')
        shutil.copyfile(cap/'audio-qualification.json',previous)
        for suffix in ('stdout.log','stderr.log','helper.snapshot'):
            shutil.copyfile(out/('fresh-actor.'+suffix),out/('fresh-actor.before-warm-correction.'+suffix))
        report.update(steps=prior['steps'][:11],retained_same_ROM_groups=11,
            baseline_context_correction=prior['baseline_context_correction'],
            native_File_fixture_correction='Zero-size cached resource requires exact native cache/publication/relocation/nonpointer identity, no extra load',previous_receipt_sha256=sha(previous))
        start=11
    def save():(cap/'audio-qualification.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    save()
    for index,(name,relative,args) in enumerate(jobs):
        if index<start:continue
        helper=ROOT/relative;digest=sha(helper);argv=[sys.executable,'-B',str(helper),*args]
        shutil.copyfile(helper,out/(name+'.helper.snapshot'))
        print(json.dumps(dict(step=name,argv=argv)),flush=True)
        with (out/(name+'.stdout.log')).open('wb') as stdout,(out/(name+'.stderr.log')).open('wb') as stderr:
            result=subprocess.run(argv,cwd=ROOT,stdout=stdout,stderr=stderr,timeout=1200)
        report['steps'].append(dict(step=name,helper_sha256=digest,helper_unchanged=sha(helper)==digest,exit_code=result.returncode));save()
        if result.returncode or sha(helper)!=digest:raise RuntimeError('Matched audio qualification failed: '+name)
        if index==6:
            seven=dict(schema='bomberman-matched-Hero-audio-seven-groups-v1',passed=True,rom_sha256=build['rom_sha256'],symbols_sha256=build['symbols_sha256'],steps=report['steps'][:7])
            (out/'qualification.json').write_text(json.dumps(seven,indent=2)+'\n',encoding='utf-8')
    report['passed']=True;save();print(json.dumps(dict(passed=True,groups=len(jobs),ROM_sha256=build['rom_sha256'])),flush=True)


if __name__=='__main__':main()
