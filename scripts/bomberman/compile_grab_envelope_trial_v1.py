"""Compile a private R110 gameplay catch-envelope study; never install/export it."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman import hurt_audio_contract_v2 as V2
from scripts.bomberman import hurt_audio_contract_v1 as V1
from tests.blitz_mips import CompiledRom, symbols
from tests.css_native_files import compiled_file_table
from scripts.bomberman.runtime.verify_native_heap import relocation_size

ROM = '751ea04c2087aa9a533e06106de943e444efede1b0ec8e6cd3d4133fe09a7094'
SYMBOLS = '88aa0dfa4ee4c9fffbdc3ca52f90a551ec13abf0dc41167b0f62f4dbb0fe2e86'
PROFILE = 'grab_envelope_source/profile.json'
EVENT = 'Bomberman.BombermanGrabsData.grab_native_v1'
OLD = b'Moveset.HITBOX(16,0,0,3,2,1,30,1,1,0,0,0,0,0,0,100,281,0,1)'
NEW = OLD.replace(b',1,30,1,', b',1,110,1,')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('owned-capture','private-baseline','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    a = parser.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1' or a.output.exists():
        raise ValueError('Existing sole lease and fresh private trial required')
    baseline=V2.chain(a.private_baseline.absolute())
    owned_capture=V2.chain(a.owned_capture.absolute())
    if sha(baseline/'ssb64asm_extra.z64')!=ROM or sha(baseline/'symbols.log')!=SYMBOLS:
        raise ValueError('Exact qualified R30 ROM/symbols required')
    canonical = ROOT/'extra_characters/Bomberman'
    guarded = V2.guard_v2(canonical)
    if V2.guard_v2(owned_capture/'inputs').source_files!=guarded.source_files:
        raise ValueError('Actual adopted complete275 predecessor required')
    if sha(owned_capture/'ssb64asm_extra.z64')!=ROM:
        raise ValueError('Adopted-source compiled projection differs')
    before = dict(guarded.source_files)
    source = before['grabs_data.asm']
    if source.count(OLD)!=1 or NEW==OLD:
        raise ValueError('Exact source-owned original R30 catch event required')
    delays={n:sha(ROOT/n)for n in ('src/InputDelay.asm','smashremix/src/InputDelay.asm')}
    if len(set(delays.values()))!=1:
        raise ValueError('Canonical InputDelay differs')
    out=V2.chain(a.output.absolute(),missing=True)
    if not out.is_relative_to(ROOT/'artifacts/bomberman'):raise ValueError('Private output must stay in own artifacts')
    for protected in(canonical,baseline,owned_capture):
        if out==protected or out.is_relative_to(protected)or protected.is_relative_to(out):raise ValueError('Private output overlaps a protected input')
    out.mkdir(parents=True,exist_ok=False)
    package=inputs=cap=report=None
    try:
        space=out/'workspace';space.mkdir();cap=out/'capture';cap.mkdir()
        package=space/'extra_characters/Bomberman';package.mkdir(parents=True)
        for name,raw in before.items():
            dest=package.joinpath(*V2.relative(name));dest.parent.mkdir(parents=True,exist_ok=True)
            with dest.open('xb')as stream:stream.write(raw)
        profile=dict(schema='bomberman-private-gameplay-catch-envelope-study-v1',
            motion='GRAB_NATIVE_V1',action=0xA6,search_window=dict(start=8,end_exclusive=11),joint=16,center=[3,2,1],
            source_visual_glove_radius=30,gameplay_catch_radius=110,
            actor_root_physics_push_width_pose_and_capture_logic_unchanged=True,
            source_writer='scripts/bomberman/compile_grab_envelope_trial_v1.py',
            parent275_RAW={n:V1.sha(b)for n,b in before.items()},
            original_grabs_RAW_base64=base64.b64encode(source).decode(),
            original_manifest_RAW_base64=base64.b64encode(before['source-manifest.json']).decode(),
            public_source_export_qualified=False,canonical_adoption_selected=False)
        changed=source.replace(OLD,NEW)
        (package/'grabs_data.asm').write_bytes(changed)
        (package/'grab_envelope_source').mkdir()
        (package/PROFILE).write_bytes(V1.encode(profile))
        manifest=json.loads(before['source-manifest.json'])
        manifest['files']['grabs_data.asm']=V1.sha(changed)
        manifest['files'][PROFILE]=sha(package/PROFILE)
        manifest['private_grab_envelope_trial']=dict(profile=PROFILE,profile_sha256=sha(package/PROFILE),
            schema=profile['schema'],gameplay_radius=110,source_glove_radius=30,
            inherited_hurt_role_provenance_only=True,public_V2_whole_source_guard_not_applicable=True)
        (package/'source-manifest.json').write_bytes(V1.encode(manifest))
        inputs=V2.snapshot(package,276)
        if len(inputs)!=276 or {n for n in inputs if inputs.get(n)!=before.get(n)}!={PROFILE,'grabs_data.asm','source-manifest.json'}:
            raise ValueError('Private catch study exceeded its three-path domain')
        shutil.copytree(package,cap/'inputs')
        for name in ('smashremix','extra_resources','extra_imports','extra_graphics','extra_music','extra_toggles','extra_stages'):
            subprocess.run(['cmd.exe','/d','/c','mklink','/J',str(space/name),str(ROOT/name)],check=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        started=datetime.now(timezone.utc);steps=[]
        for name,argv in [('append',[sys.executable,'-B',str(ROOT/'character_appender.py'),'--single_character','Bomberman']),
                          ('assemble',['cmd.exe','/d','/c',str(ROOT/'patch_extra.bat')])]:
            with(cap/(name+'.stdout.log')).open('wb')as stdout,(cap/(name+'.stderr.log')).open('wb')as stderr:
                # Sole outer heavy_resource owns the complete process tree/deadline.
                # No inner venv/cmd timeout can orphan its actual worker.
                result=subprocess.run(argv,cwd=space,check=True,stdout=stdout,stderr=stderr,
                    creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
            steps.append(dict(step=name,exit_code=result.returncode));print(json.dumps(steps[-1]),flush=True)
        for name,dest in [('ssb64asm_extra.z64','ssb64asm_extra.z64'),('logfile.log','symbols.log'),('output.log','output.log')]:
            if datetime.fromtimestamp((space/name).stat().st_mtime,timezone.utc)<started:
                raise ValueError('Stale private build output')
            shutil.copyfile(space/name,cap/dest)
        for name in ('File.asm','Character.asm','CharacterSelect.asm','TagTeam.asm','FGM.asm'):
            shutil.copyfile(space/'src'/name,cap/name)
        shutil.copytree(space/'build/extra_characters/Bomberman',cap/'package')
        old=CompiledRom(baseline/'ssb64asm_extra.z64');new=CompiledRom(cap/'ssb64asm_extra.z64')
        old_labels=symbols(baseline/'symbols.log');new_labels=symbols(cap/'symbols.log')
        event=old_labels[EVENT];field=event+0x18
        if (new_labels[EVENT]!=event or old.block(field,2)!=b'\x00\x3c' or new.block(field,2)!=b'\x00\xdc'):
            raise ValueError('Actual compiled source event is not the declared R30-to-R110 halfword')
        allowed={*range(0x10,0x18),old.offset(field),old.offset(field)+1}
        if len(old.data)!=len(new.data):raise ValueError('Private event-only study changed ROM size')
        diff=[i for i,(x,y)in enumerate(zip(old.data,new.data))if x!=y]
        if set(diff)-allowed or not set(diff)-set(range(0x10,0x18)):
            raise ValueError('Actual ROM changed outside the catch halfword and header CRC')
        if sha(cap/'symbols.log')!=SYMBOLS:
            raise ValueError('Event-only study changed compiled symbols')
        old_table,new_table=compiled_file_table(old),compiled_file_table(new)
        if len(old_table)!=len(new_table):raise ValueError('Native File domain changed')
        for i,(x,y)in enumerate(zip(old_table,new_table)):
            if (x.data,x.idx,x.tbl,x.res)!=(y.data,y.idx,y.tbl,y.res):
                raise ValueError('Packed File changed in event-only study: '+str(i))
        ft=new_labels['Character.BOMBERMAN_character_struct'];own=new.fighter_id(ft)
        printed=re.findall(r'^BOMBERMAN ID: (0x[0-9A-Fa-f]+)',(cap/'output.log').read_text(errors='replace'),re.M)
        if len(printed)!=1 or int(printed[0],16)!=own:raise ValueError('Actual scoped fighter ID differs')
        report=dict(schema='bomberman-private-gameplay-catch-envelope-compiled-trial-v1',passed=False,
            fighter_id=hex(own),rom=str(cap/'ssb64asm_extra.z64'),rom_sha256=sha(cap/'ssb64asm_extra.z64'),
            symbols_sha256=sha(cap/'symbols.log'),baseline_ROM_sha256=ROM,
            source_manifest_sha256=sha(cap/'inputs/source-manifest.json'),source_inputs_sha256={n:V1.sha(b)for n,b in inputs.items()},
            exact_candidate_contract=profile,ROM_difference_offsets=diff,catch_radius_halfword_address=hex(field),
            all_packed_Files_RAW_exact=len(new_table),body_and_all196_packets_RAW_unchanged=True,
            canonical_package_unchanged=False,steps=steps,public_export_or_native_or_gameplay_qualified=False,installed=False)
        (cap/'build.json').write_bytes(V1.encode(report))
        # Derive the actual new graph; the old receipt only provides a comparison.
        closure=[];visiting=set();seen=set()
        def visit(fid):
            if fid in visiting:raise ValueError('Candidate File cycle')
            if fid in seen:return
            visiting.add(fid)
            for(child,)in struct.iter_unpack('>H',new_table[fid].idx):visit(child)
            visiting.remove(fid);seen.add(fid);closure.append(fid)
        main=new.word(ft);visit(main);size=relocation_size(new_table,main)
        prior=json.loads((baseline/'owned-aux-graph-v1.json').read_bytes())
        if prior.get('passed')is not True or prior.get('rom_sha256')!=ROM:raise ValueError('Matching passed baseline graph required')
        if closure!=[int(x,16)for x in prior['forward_closure_ids']] or size!=prior['new_aligned_closure_bytes']:
            raise ValueError('Derived candidate dependency closure differs')
        graph=dict(schema='bomberman-event-only-fresh-compiled-dependency-graph-v1',passed=True,
            rom_sha256=report['rom_sha256'],forward_closure_ids=[hex(x)for x in closure],new_aligned_closure_bytes=size,
            source_baseline_graph_sha256=sha(baseline/'owned-aux-graph-v1.json'),all_packed_Files_verified_RAW_exact=len(new_table),
            native_cache_or_publication_qualified=False)
        (cap/'owned-aux-graph-v1.json').write_bytes(V1.encode(graph))
        if V2.guard_v2(canonical).source_files!=before or V2.snapshot(package,276)!=inputs or any(sha(ROOT/n)!=h for n,h in delays.items()):
            raise ValueError('Private trial changed canonical/source inputs')
        report.update(passed=True,canonical_package_unchanged=True,actual_dependency_graph_sha256=sha(cap/'owned-aux-graph-v1.json'))
        (cap/'build.json').write_bytes(V1.encode(report))
        print(json.dumps({k:report[k]for k in ('fighter_id','rom_sha256','ROM_difference_offsets','all_packed_Files_RAW_exact')}),flush=True)
    finally:
        primary=sys.exc_info()[1];errors=[];checks={}
        try:checks['canonical275_RAW_exact']=dict(V2.guard_v2(canonical).source_files)==before
        except Exception as error:errors.append('canonical: '+repr(error))
        try:checks['canonical_InputDelay_RAW_exact']=all(sha(ROOT/n)==h for n,h in delays.items())
        except Exception as error:errors.append('InputDelay: '+repr(error))
        if inputs is not None:
            try:checks['private276_source_RAW_exact']=V2.snapshot(package,276)==inputs
            except Exception as error:errors.append('private input: '+repr(error))
        protection=dict(schema='bomberman-private-catch-trial-final-protection-v1',checks=checks,errors=errors,
            primary_exception=repr(primary)if primary is not None else None,
            private_snapshot_frozen=inputs is not None,
            passed=not errors and all(checks.values()))
        if not protection['passed']and report is not None:
            report.update(passed=False,final_protection=protection)
            try:(cap/'build.json').write_bytes(V1.encode(report))
            except Exception as error:errors.append('failed build receipt: '+repr(error))
        try:
            V2.chain(out)
            (out/'final-protection.json').write_bytes(V1.encode(protection))
        except Exception as error:
            print('Protection receipt unavailable: '+repr(error),file=sys.stderr)
            if primary is None:raise
        if not protection['passed']and primary is None:raise ValueError('Private trial protection check failed: '+repr(protection))



if __name__=='__main__':main()
