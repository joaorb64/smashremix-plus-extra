"""Read-only verdict from the two complete retained native rate-control contexts.

The frozen observer's field named joint is joint_id, not the DObj* field.
This analysis neither re-executes CPU work nor claims that missing pointer data.
"""
import argparse
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
INPUT='d2f1028c7a21cd2b8da89b8969a3113aa3f9186adb3e3f51e99b653f93268ca7'
DRIVER='028ee4af0e72bbb0f5a3b498b626f910118a090687af135bf1d93892b78cdc80'


def need(ok,message):
    if not ok:raise ValueError(message)


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def inventory(p):
    return {x.relative_to(p).as_posix():sha(x)for x in sorted(p.rglob('*'))if x.is_file()}


def main():
    ap=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in('report','package','output'):ap.add_argument('--'+name,type=Path,required=True)
    a=ap.parse_args();a.report=a.report.resolve();a.package=a.package.resolve();a.output=a.output.resolve()
    need(not a.output.exists() and a.output.is_relative_to(ROOT/'artifacts/boris') and
         not a.output.is_relative_to(a.package),'Fresh ignored analysis report required')
    need(sha(a.report)==INPUT,'Exact retained two-context report required')
    raw=json.loads(a.report.read_bytes());before=inventory(a.package)
    need(raw['passed']is False and raw['diagnostic_completed']is False and
         raw['error']=="ValueError('Hitbox references a foreign/unrecorded body node')" and
         raw['all_inputs_unchanged']is True and all(raw['protections'].values()) and
         raw['source129_RAW']==before,'Expected untouched aggregate comparator refusal required')
    need(raw['helpers_RAW']['scripts/boris/probe_native_jab_blend_rate_control_v2.py']==DRIVER and
         sha(ROOT/'scripts/boris/probe_native_jab_blend_rate_control_v2.py')==DRIVER,
         'Exact unmodified native observation driver required')
    profile=json.loads((a.package/'profile.json').read_bytes())
    need(profile['engine']['common_start']==4 and len(profile['joints'])==26,
         'Actual Boris common-part index contract required')
    primary={p:sha(ROOT/p)for p in('artifacts/bomberman/research/native/fttypes.h',
        'artifacts/bomberman/research/native/ftmain.c','scripts/boris/probe_native_jab_chain_v4.py',
        'scripts/boris/native_jab_man_v2.py')}
    need(primary['artifacts/bomberman/research/native/ftmain.c']=='16b94385756eba833da25f09c35a5566d9196c4026b482698f862f06422757b8',
         'Primary attack producer/consumer source differs')
    contexts=raw['contexts'];need([c['role']for c in contexts]==['baseline129','private131'],'Two explicit matched roles required')
    normalized=[];summaries=[]
    for c in contexts:
        need(c['completed']is True and len(c['post_API_frames'])==4,'Complete observed contexts required')
        proof=c['body_domain_proof'];need(proof['enabled_source_indices']==list(range(25)) and
            proof['disabled_source_indices']==[25] and proof['live_body_count']==25,'Exact25 enabled/one disabled role required')
        api=c['API'];obs=c['API_write_observation'];writes=obs['actual_writes'];speed=set(api['actual_speed_addresses'])
        need(obs['native_call_returned'] and obs['interval_container_unchanged'] and
            obs['interval_maxlen']is None and obs['complete_interval_count']==30 and
            obs['original_history_restored'] and obs['original_bounded_tail_exact'] and
            writes==api['actual_writes'] and len(speed)==26 and
            api['full_FP_0_through_B1F_unchanged'] and api['pose_clock_script_AObj_unchanged'],
            'Complete protected native API write interval required')
        sp=api['return_SP']
        need(all(n==4 and (at in speed or sp-0x28<=at and at+n<=sp)for at,n in writes) and
            {at for at,n in writes if at in speed}==speed,'Exact speed fields/stack write footprint differs')
        cleanup=c['cleanup'];need(cleanup['native_destroy'] and cleanup['current_body_AObjs_returned_once']==225 and
            cleanup['global_active_after']==44 and cleanup['FP_pool_roundtrip'],'Actual native ownership/cleanup incomplete')
        rows=[]
        for row in c['frames']:
            body=row['body'];need([b['source_joint']for b in body]==list(range(25)) and
                [b['DObj']for b in body]==proof['entire_native_body_DFS'] and len({b['DObj']for b in body})==25,
                'Recorded actual body identity/topology changed')
            need({b['DObj']+0x78 for b in body}.issubset(speed),'API speed set omitted an actual body')
            hitrows=[]
            for h in row['hitboxes']:
                state,jid=h['state'],h['joint'];need(type(state)is int and state in(0,1,2,3) and type(jid)is int,
                    'Invalid observed attack state/index encoding')
                if jid==0:
                    need(state==0,'An active hitbox has no actual common-joint index')
                    source=None;name=None;node=None
                else:
                    source=jid-profile['engine']['common_start']
                    need(source in proof['enabled_source_indices'],'Active or retained nonzero joint index is outside the exact enabled domain')
                    name=profile['joints'][source]['name'];node=body[source]['DObj']
                if state!=0:need(name in('hand.L','hand.R'),'Actual active Slapper owner is not an authenticated hand')
                hitrows.append(dict(state=state,joint_id=jid,source_joint=source,source_name=name,
                    recorded_body_role_DObj=node,actual_attack_DObj_pointer_not_recorded=True,
                    inactive_payload_retained=state==0,damage=h['damage'],radius=h['radius']))
            rows.append(dict(iteration=row['iteration'],status=row['status'],clock=row['clock'],hitboxes=hitrows))
        normalized.append(rows[-4:])
        summaries.append(dict(role=c['role'],API_write_count=30,API_preserved_FP_pose_clock_scripts_and_AObjs=True,
            after_API={k:c['after_API'][k]for k in('status','clock','rate')},
            post_API=[{k:r[k]for k in('status','motion','clock','rate')}for r in c['post_API_frames']],
            normalized_post_API_hitboxes=rows[-4:],cleanup=cleanup))
    differences=[]
    fields=('status','motion','clock','rate','ground_velocity','air_velocity','kinetics','motion_flag1',
            'native_jab_input_count','jumps_used','status_total_tics')
    for step,(old,new)in enumerate(zip(contexts[0]['post_API_frames'],contexts[1]['post_API_frames']),1):
        for field in fields:
            if old[field]!=new[field]:differences.append(dict(step=step,field=field,baseline=old[field],private=new[field]))
        # IDs are the same typed engine domain across subjects; no pointer reinterpretation.
        aa=[{k:r[k]for k in('state','joint_id','damage','radius')}for r in normalized[0][step-1]['hitboxes']]
        bb=[{k:r[k]for k in('state','joint_id','damage','radius')}for r in normalized[1][step-1]['hitboxes']]
        if aa!=bb:differences.append(dict(step=step,field='typed_attack_state_joint_id_damage_radius',baseline=aa,private=bb))
    fallback=contexts[1]['actual_taken_fallbacks']
    need(not contexts[0]['actual_taken_fallbacks'] and len(fallback)==1 and
         fallback[0]['kind']=='_rate_fallback' and fallback[0]['site']==0x8059F57C and
         fallback[0]['taken']is True and fallback[0]['left']!=fallback[0]['right'],
         'Expected actual conditional rate fallback was not retained')
    signature=fallback[0]['actual_body_signature']
    need(len(signature)==25 and all(s['cursor']==0 and s['anim_wait_word']==0xFF7FFFFF and
         s['anim_frame_word']==0 and s['anim_speed_word']==0x40000000 for s in signature),
         'Actual all25 NULL/finished/frame0/rate2 witness differs')
    need([r['status']for r in contexts[0]['post_API_frames']]==[0xBF]*4 and
         [r['clock']for r in contexts[0]['post_API_frames']]==[4,6,8,10] and
         [r['status']for r in contexts[1]['post_API_frames']]==[0xA]*4 and
         [r['clock']for r in contexts[1]['post_API_frames']]==[0,1,2,3],
         'Exact measured status/clock counterexample differs')
    result=dict(schema='boris-native-rate2-retained-two-context-verdict-v1',analysis_completed=True,
        native_observations_valid_for_declared_scope=True,feature_baseline_equivalent=False,
        counterexample_confirmed=True,feature_or_public_accepted=False,
        original_aggregate_retained_false=True,input_report=str(a.report),input_report_SHA256=INPUT,
        input_driver_SHA256=DRIVER,helper_SHA256=sha(Path(__file__)),primary_and_producer_RAW=primary,
        joint_ABI=dict(attack_coll_base_FP_offset=0x294,joint_id_FP_offset=0x29C,
            actual_DObj_pointer_FP_offset=0x2A8,common_start=4,
            meaning='Saved joint field is s32 joint_id; actual DObj* is distinct and not present in retained snapshots.',
            source_roles={'engine10':'source6 hand.L','engine16':'source12 hand.R'},
            active_ID_domain_strict=True,inactive_stale_ID_payload_retained=True,
            actual_attack_DObj_pointer_field_equality_proved=False),
        contexts=summaries,differences=differences,actual_taken_fallback=fallback[0],
        conclusion='Real speed2 at JAB2clock2 causes temporary NULL-tween EOF/global0 before priming; the taken fallback returns to Wait and loses baseline BF timing/attack-state behavior. Reject this private runtime for adoption; no clock repair.',
        no_new_CPU_source_runtime_or_packet_execution=True,
        limitations=['Two +1 contexts/four GC only, not every rate or interrupted transition.',
            'Attack joint IDs/attack states are authenticated; unrecorded attack DObj* field is not asserted.',
            'No opponent collision/hittability, native display/GPU or live gameplay claim.'],
        canonical129_RAW=before)
    need(inventory(a.package)==before and sha(a.report)==INPUT and
         all(sha(ROOT/p)==h for p,h in primary.items()),'Read-only analysis inputs changed')
    result['all_consumed_inputs_unchanged']=True
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('xb')as f:f.write((json.dumps(result,indent=2)+'\n').encode())
    print(json.dumps(dict(output=str(a.output),SHA256=sha(a.output),analysis_completed=True,
        counterexample_confirmed=True,feature_accepted=False,difference_count=len(differences))))


if __name__=='__main__':main()
