"""Short all20 entry/player samples and exact original AV boundary controls.

Four real native stale controls are repeated with the same AV player. This
receipt cannot qualify the fresh243/full1690 or any compiled75 fighter.
"""
import argparse
import copy
import json
import os
from pathlib import Path
import sys
import traceback
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.rodman import crouch_contract as C
from scripts.rodman.crouch_native_player_av_v11 import CrouchPlayback
from scripts.rodman.crouch_av_service_v11 import validate_submission,RESOURCE,native_callsite,COMMAND
from scripts.rodman.probe_crouch_stale_witness import stale_controls
from scripts.rodman.crouch_av_service_v11 import report as effect_report, validate_effect_request, context_contract
from scripts.rodman.kit_native_fixture import O,body_pose,fault_context
from scripts.blitz_humanoid.animation import unpack_pose
from scripts.rodman import crouch_native_lookup_v10 as LOOKUP

SCOPE=dict(source_clips=20,source_resource_payloads=23,entry_body_samples=40,native_stale_controls=4,
    AV_wrong_caller_resource_command_controls=3,effect13_empty_pool_paths=1,effect_negative_controls=5)


def need(ok,message):
    if not ok:raise ValueError(message)


def require_entry_witness(path,expected_sha,source_export_sha):
    value=C.read(path)
    need(C.sha(path)==expected_sha and value['schema']=='rodman-source20-native-entry-AV-effect13-stale24-v11'
        and value['pass_all']and value['actual_scope']==SCOPE and value['source_export_sha256']==source_export_sha,
        'Actual passed same-source entry20/stale24/AV short witness required')
    need(not value['complete_native_gate']and not value['actual_new_compiled75_verified']
        and len(value['entry_rows'])==40 and len(value['stale_rows'])==4 and len(value['AV_negative_controls'])==3,
        'Short entry evidence cannot become full or compiled authority')
    need(len(value['effect_contexts'])==20 and len(value['effect_negative_controls'])==5 and
        sum(len(r['requests'])for r in value['effect_contexts'])==1 and
        all(r['actual_scratch_after']==r['actual_free_count_after']==0 and
            r['explicit_empty_headless_cosmetic_pool'] and not r['actual_effect_or_particle_residency_verified'] and
            not r['GPU_verified']for r in value['effect_contexts']),
        'Actual exact effect13/empty-pool/store-clear paths required; no residency/GPU authority')
    for key,name in [('helper_sha256','probe_crouch_entry20_v11.py'),('source_player_sha256','crouch_native_player_av_v11.py'),
        ('AV_helper_sha256','crouch_av_service_v11.py'),('typed_environment_helper_sha256','crouch_battle_stale_v3.py'),
        ('lookup_helper_sha256','crouch_native_lookup_v10.py')]:
        need(value[key]==C.sha(ROOT/'scripts/rodman'/name),'Changed actual entry20 helper chain: '+name)
    return value


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing sole coordinator lease required')
    p=argparse.ArgumentParser(description=__doc__)
    for name in('capture','export','reference','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--source-export-sha256',required=True);a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(schema='rodman-source20-native-entry-AV-effect13-stale24-v11',pass_all=False,entry_rows=[],stale_rows=[],
        AV_calls=[],AV_negative_controls=[],effect_contexts=[],effect_negative_controls=[],complete_native_gate=False,actual_new_compiled75_verified=False,
        actual_fresh243_or1690_verified=False,GPU_or_live_gameplay_verified=False)
    x=None;c=None;active=None
    def save():(out/'native-entry20.json').write_bytes(C.encode(result))
    try:
        exported=a.export.resolve();proof=C.read(exported/'crouch-proof-base.json');before=C.inventory(ROOT/'extra_characters/Rodman')
        need(before==proof['predecessor63_RAW'],'Current qualified63 must remain unchanged')
        x=CrouchPlayback(a.capture.resolve(),exported,proof,a.reference.resolve(),out,a.source_export_sha256)
        c=x.fixture();result['native_empty_stale_environment']=c.battle_stale_environment
        result['stale_rows']=stale_controls(x,c);save()
        landing_record=None
        for slot,row in proof['animations'].items():
            action=next(a for a,r in x.rows.items()if r['slot']==slot);active=dict(slot=slot,action=action)
            save();c=x.fixture(action)
            for tick in(0,1):
                if tick:x.advance(c,callbacks=False)
                expected=np.asarray([unpack_pose(x.tracks[slot][i].sample(tick))for i in range(25)])
                error=float(np.abs(np.asarray(body_pose(c))-expected).max());need(error<=1e-4,'Actual source entry/body sample differs')
                need(c.float_at(O+0x78)==tick,'Actual native entry clock changed; no clock assignment is supplied')
                result['entry_rows'].append(dict(slot=slot,action=action,tick=tick,actual25_TRS_error=error,
                    actual_native_clock=c.float_at(O+0x78),source_payload_sha256=row['sha256']))
            result['AV_calls'].extend(dict(call,subject_slot=slot)for call in c.original_AV_device_calls)
            result['effect_contexts'].append(dict(subject_slot=slot,**effect_report(c)))
            if slot=='LANDING_SPECIAL':
                need(len(c.original_AV_device_calls)==1,'Retained native landing must submit its one original FGM73')
                landing_record=copy.deepcopy(c.original_AV_device_calls[0])
            else:need(not c.original_AV_device_calls,'Unknown original audio route needs separate primary evidence')
            save()
        need(landing_record is not None,'Actual all20 load must include original landing submission')
        actual_effect=[r for r in result['effect_contexts']if r['requests']]
        need(len(actual_effect)==1 and actual_effect[0]['subject_slot']=='LANDING_SPECIAL',
            'Exactly one original landing effect13 through native empty-pool handling required')
        original_effect=actual_effect[0]['requests'][0]
        for key,value in [('caller',0x800DFBC0),('effect_id',14),('owner',O+4),('source_command',0x98003800),('declared_free_count',1)]:
            bad=copy.deepcopy(original_effect);bad[key]=value
            try:validate_effect_request(x,bad,actual_effect[0]['contract'])
            except ValueError:result['effect_negative_controls'].append(dict(changed_field=key,rejected=True,native_execution_performed=False))
            else:raise ValueError('Effect context accepted an undeclared native request/capacity')

        for key,value in [('caller',native_callsite(x)+4),('resource',RESOURCE+1),('source_command',COMMAND+1)]:
            bad=copy.deepcopy(landing_record);bad[key]=value
            try:validate_submission(x,bad)
            except ValueError:result['AV_negative_controls'].append(dict(changed_field=key,rejected=True,native_execution_performed=False))
            else:raise ValueError('Original AV boundary accepted an unsupported submission')
        need(len(result['entry_rows'])==40 and len({r['slot']for r in result['entry_rows']})==20
            and len(x.source_resources)==23 and len(result['AV_calls'])==1,'Every20 entry/23 source payload/exact one native audio call required')
        need(C.inventory(ROOT/'extra_characters/Rodman')==before,'Read-only entry witness changed canonical63')
        result.update(pass_all=True,actual_scope=SCOPE,source_sha256=C.SOURCE,source_export_sha256=a.source_export_sha256,
            helper_sha256=C.sha(__file__),source_player_sha256=C.sha(ROOT/'scripts/rodman/crouch_native_player_av_v11.py'),
            AV_helper_sha256=C.sha(ROOT/'scripts/rodman/crouch_av_service_v11.py'),
            lookup_helper_sha256=C.sha(LOOKUP.__file__),actual_lookup_mapping_contract=x.native_lookup_mapping_contract,
            typed_environment_helper_sha256=C.sha(ROOT/'scripts/rodman/crouch_battle_stale_v3.py'),
            actual_native_staling_functions_untrapped=True,
            boundary='All20 source entries/tick1, native stale24/get/update/damage4, exact original landing FGM73 device and native effect13 empty-pool NULL/store-clear path; full60 bank samples/243/1690/compiled75/98heap/boot/cosmetic residency/GPU pending')
        save();print(C.encode(dict(pass_all=True,actual_scope=SCOPE)).decode(),flush=True)
    except BaseException:
        result.update(exception=traceback.format_exc(),active_subject=active)
        actual=getattr(x,'last_fixture_cpu',None)if x is not None else c
        if actual is not None:
            result['native_error_context']=getattr(actual,'actual_fault_context',None)or fault_context(actual,'actual source20 failed fixture before assignment')
            result['failed_fixture_subject']=getattr(x,'last_fixture_subject',active)
            result['failed_fixture_AV_calls']=getattr(actual,'original_AV_device_calls',[])
            result['failed_effect_context']=dict(contract=getattr(actual,'effect_context_contract',None),requests=getattr(actual,'effect_requests',[]),native_counts=dict(getattr(actual,'effect_native_counts',{})),scratch_writes=getattr(actual,'effect_scratch_writes',[]))
        save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
