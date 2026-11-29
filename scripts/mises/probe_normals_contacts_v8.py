"""Constructor-coupled physical contacts; cold42/480 remains separate evidence.

Actual full V5 input is prerequisite. Short3+3 precedes full168/126. Native
tags, constructor0/1 clocks, geometry and stale results are never supplied.
"""
import argparse
import copy
import json
import math
import os
from pathlib import Path
import sys
import traceback
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.mises.normals_native_context_v3 import NormalPlayer,ATTACKS,PINS,O,need,sha,body_pose,fault_context
from scripts.mises.probe_normals_contacts import book_point,victim,HIT
from scripts.mises.normal41_player_v3 import startup_snapshot,snapshot_digest,clone_precontact_actor
from scripts.mises.constructed_normal_contacts import cold_component,construct,advance_to,stale_record,require_physical_stale_result,WORD_WITNESS
from scripts.mises.normal_status_lifecycle import FIELD_AUDIT
from tests.blitz_mips import word_float

INPUT_FULL='1c35d46c92baa987c366f3dfc673ec0cb6f906ffa4e50ab83cbd0753f9190296'
STALE_SHORT='2bc818e77d5aee8d4d919ad9159bd9b7799c405705d982edd76389fdd29dbe4f'
SCHEMA='mises-native-constructor-coupled-book-Size-own11-v8'


def validate_input(path,expected):
    proof=json.loads(Path(path).read_bytes())
    need(expected==INPUT_FULL==sha(path)and proof['pass_all']and proof['phase']=='full'
        and proof['schema']=='mises-prospective-own7-native-input-constructors-v5-A0C-stale24'
        and [len(proof[k])for k in('input_rows','body_rows','combo_rows','end_rows')]==[18,450,6,14]
        and proof['helper_sha256']==sha(ROOT/'scripts/mises/probe_normals_input_v5.py')
        and proof['player_sha256']==sha(ROOT/'scripts/mises/normals_native_context_v3.py')
        and proof['actual_stale_witness_sha256']==STALE_SHORT and proof['true_A0C_lifecycle_verified']
        and proof['typed_stale_environment_helper_sha256']==sha(ROOT/'scripts/mises/battle_stale_environment.py'),
        'Actual reviewed typed24 full18/450/6/14 source input proof required')
    return proof


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing sole coordinator lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--phase',choices=('smoke','full'),required=True)
    p.add_argument('--input-proof',type=Path,required=True);p.add_argument('--input-sha256',required=True)
    p.add_argument('--contact-smoke-proof',type=Path);p.add_argument('--contact-smoke-sha256')
    p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args();out=a.output_dir.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(schema=SCHEMA,phase=a.phase,pass_all=False,cold_component_startups=[],constructed_startups=[],
        surface_rows=[],victim_rows=[],physical_contact_scope_complete=False,complete_native_gate=False,
        installed=False,new_compiled_File_verified=False,native_fighter_or_GPU_qualified=False,live_gameplay_verified=False)
    c=None;subject=None;active=None
    def save():(out/'native-normals-contacts.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        proof=validate_input(a.input_proof,a.input_sha256)
        if a.phase=='full':
            need(a.contact_smoke_proof is not None and a.contact_smoke_sha256 is not None
                and sha(a.contact_smoke_proof)==a.contact_smoke_sha256,'Actual same-helper coupled3+3 smoke required before full42')
            smoke=json.loads(a.contact_smoke_proof.read_bytes())
            need(smoke['schema']==SCHEMA and smoke['phase']=='smoke'and smoke['pass_all']
                and smoke['helper_sha256']==sha(__file__)and smoke['input_proof_sha256']==INPUT_FULL
                and smoke['constructed_helper_sha256']==sha(ROOT/'scripts/mises/constructed_normal_contacts.py')
                and [len(smoke[k])for k in('surface_rows','victim_rows','cold_component_startups','constructed_startups')]==[3,3,1,1]
                and smoke['actual_constructor_coupled_contact_tags_verified']
                and smoke['cold_component_only_not_physical_authority'],
                'Old cold0/0 or another helper cannot authorize constructed contacts')
            result['actual_coupled_smoke_sha256']=a.contact_smoke_sha256
        subject=NormalPlayer(out)
        need(sha(out/'normal-events.bin')==proof['actual_BASS_event_sha256'],'Same actual source event assembly required')
        idle=subject.fixture(0xA,1,1.);idle_values=np.asarray(body_pose(idle))
        need(np.array_equal(idle_values,subject.expected_pose('IDLE',0)),'Actual own Idle victim pose differs')
        result.update(input_proof_sha256=INPUT_FULL,actual_input_pins={str(p):h for p,h in PINS.items()},
            actual_events_sha256=proof['actual_BASS_event_sha256'],actual_stale_witness_sha256=STALE_SHORT,
            field_audit_sha256=FIELD_AUDIT,actual_motion_tag_word_witness_sha256=WORD_WITNESS,
            lifecycle_helper_sha256=sha(ROOT/'scripts/mises/normal_status_lifecycle.py'),
            typed_stale_environment_helper_sha256=sha(ROOT/'scripts/mises/battle_stale_environment.py'),
            victim_attributes_sha256=__import__('hashlib').sha256(subject.attributes).hexdigest(),
            own_default_Size=subject.size,actual_book_faces=48)
        poison=subject.labels['Size.fix_damage_._poison']
        need([subject.rom.word(poison-off)for off in(8,4)]==[0x3C183F33,0x3C183FA6],'Actual native Size coefficients changed')
        facings,factors,slots=((1,),(1.,),('JAB_1',))if a.phase=='smoke'else((-1,1),(.5,1.,2.),ATTACKS)
        for facing in facings:
            for factor in factors:
                for slot in slots:
                    spec=ATTACKS[slot];active=dict(slot=slot,facing=facing,Size=factor,gate='separate-cold-body-component')
                    cold=cold_component(subject,slot,facing,factor);result['cold_component_startups'].append(cold);save()
                    active=dict(slot=slot,facing=facing,Size=factor,gate='actual-native-constructed-startup')
                    c,record=construct(subject,slot,facing,factor);advance_to(subject,c,record,spec['on'])
                    snapshot=startup_snapshot(c);baseline=clone_precontact_actor(c,snapshot)
                    need(startup_snapshot(baseline)==snapshot,'Constructed startup clone differs before physical mutation')
                    record['actual_first_active_snapshot_sha256']=snapshot_digest(snapshot)
                    result['constructed_startups'].append(record)
                    for tick in range(spec['on'],spec['off']):
                        if tick>spec['on']:advance_to(subject,c,record,tick)
                        active=dict(slot=slot,facing=facing,Size=factor,tick=tick,gate='actual-constructed-book-surface')
                        center,radius,outside=book_point(subject,c)
                        coefficient=1. if factor==1 else word_float((subject.rom.word(poison-(8 if factor<1 else 4))&65535)<<16)
                        expected_damage=round(float(np.float32(spec['damage'])*np.float32(coefficient)))
                        need(c.read(HIT+0xC)==expected_damage and abs(radius-math.trunc(subject.book['hitbox_radius']*2*factor)/2)<=1e-4,
                            'Unchanged native Size damage/radius differs')
                        result['surface_rows'].append(dict(**active,actual_center=center.tolist(),actual_radius=radius,
                            actual_damage=expected_damage,actual_book_surface_maximum_outside=outside,
                            actual_constructor_tags=copy.deepcopy(record['actual_owner_tags'])))
                    # Freeze the advance-to-first-active count independently;
                    # later surface updates do not become extra startup samples.
                    record['explicit_advance_calls_to_first_active']=spec['on']-int(record['actual_final_postconstructor_clock'])
                    for control in('hit','miss','sweep'):
                        active=dict(slot=slot,facing=facing,Size=factor,control=control,gate='actual-constructed-own11')
                        c=clone_precontact_actor(baseline,snapshot);before=stale_record(c)
                        center,radius,outside=book_point(subject,c);row=victim(subject,c,idle_values,center,radius,control)
                        from scripts.mises.constructed_normal_contacts import check_hit_tags
                        tags=check_hit_tags(c);after=require_physical_stale_result(c,tags,control,before)
                        need(startup_snapshot(baseline)==snapshot,'A physical control changed original constructed startup')
                        result['victim_rows'].append(dict(active,**row,actual_parsed_motion_tags=tags,
                            actual_empty_stale_before=before,actual_stale_after=after,actual_native_constructor_requests=record['actual_constructor_requests'],
                            actual_first_active_snapshot_sha256=snapshot_digest(snapshot),original_startup_unchanged_after_case=True));save()
        n=1 if a.phase=='smoke' else 42
        need([len(result[k])for k in('cold_component_startups','constructed_startups','surface_rows','victim_rows')]==
            ([1,1,3,3]if a.phase=='smoke'else[42,42,168,126]),'All separate cold and constructed physical rows required')
        cold_samples=sum(r['actual_native_samples']for r in result['cold_component_startups'])
        ctor_calls=sum(r['actual_constructor_calls']for r in result['constructed_startups'])
        advances=sum(r['explicit_advance_calls_to_first_active']for r in result['constructed_startups'])
        need((cold_samples,ctor_calls,advances)==((9,1,7)if a.phase=='smoke'else(480,54,396)),
            'Actual cold480, native ctor54 and explicit first-active advance396 counts must stay distinct')
        subject.unchanged()
        result.update(pass_all=True,helper_sha256=sha(__file__),player_sha256=sha(ROOT/'scripts/mises/normals_native_context_v3.py'),
            constructed_helper_sha256=sha(ROOT/'scripts/mises/constructed_normal_contacts.py'),
            preserved_physical_helper_sha256=sha(ROOT/'scripts/mises/probe_normals_contacts.py'),
            actual_constructor_coupled_contact_tags_verified=True,cold_component_only_not_physical_authority=True,
            actual_cold_native_samples=cold_samples,actual_native_constructor_calls=ctor_calls,
            actual_explicit_advances_to_first_active=advances,actual_independent_physical_controls=3*n,
            all_control_clones_independent=True,all_original_startups_unchanged_after_each_control=True,
            physical_contact_scope_complete=a.phase=='full',
            boundaries=['Cold42/480 is retained separately. Only real constructor-coupled startup supplies physical168/126 and actual hit/stale tag/queue evidence.',
                'Actual native constructor/rowMotionID/stat/A0C, body/parser, point/Size, own11 copy/halving, collision/search/damage/staling/stat/group execute.',
                'Resource/DObj/cache construction, controlled translation/sweep, independent availability and verified AV devices remain explicit services.',
                'No supplied initializer/tag/post-clock; no source, event, source2 bound, collider, queue result or native count changes.',
                'No installed41, actual new19 compiled Files, public29, native98 heap/boot, knockback, GPU or manual gameplay acceptance.'])
        save();print(json.dumps(dict(pass_all=True,phase=a.phase,cold_samples=cold_samples,native_constructor_calls=ctor_calls,
            first_active_advances=advances,surfaces=len(result['surface_rows']),victims=len(result['victim_rows']))),flush=True)
    except BaseException:
        result.update(exception=traceback.format_exc(),active_case=active,
            error_context=None if c is None else getattr(c,'actual_fault_context',None)or fault_context(c,'Mises constructed contact successor'))
        save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
