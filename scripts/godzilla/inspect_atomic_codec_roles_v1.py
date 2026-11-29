"""Held source4 codec role/reference preflight; never writes animation bytes."""
import argparse,hashlib,json,os,struct,sys,traceback
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
import figatree as FT
import jointanim as JA


def need(value,message):
    if not value:raise ValueError(message)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))


def measure(ready):
    for key in('helper_sha256','actual_input_RAW_sha256'):
        for p,h in ready[key].items():need(sha(ROOT/p)==h,'Exact input changed: '+p)
    actual=ready['actual_source4_prerequisites']
    for name in('author','source578','source_root','transport578','transport_root','transport_npz'):
        row=actual[name];need(isinstance(row,dict)and isinstance(row.get('path'),str)and isinstance(row.get('sha256'),str),
            'Held until actual source4 full578/root and whole-owner578/archive/root: '+name)
        need(sha(ROOT/row['path'])==row['sha256'],'Actual prerequisite SHA differs: '+name)
    author=read(ROOT/actual['author']['path']);source=read(ROOT/actual['source578']['path']);transport=read(ROOT/actual['transport578']['path'])
    need(author['schema']=='godzilla-original32-coherent-source4-author-v2'and author['pass_author_readback']and
         author['source_Actions']==4 and author['helper_sha256']==sha(ROOT/'scripts/godzilla/atomic_coherent_source_v2.py'),
         'Exact actual V2 producer required')
    need(source['pass_source_only']and len(source['rows'])==578 and len(source['joins'])==4 and len(source['holds'])==50 and
         source['author_sha256']==actual['author']['sha256']and source['candidate_sha256']==author['candidate_sha256']==sha(author['candidate'])and
         source['helper_sha256']==sha(ROOT/'scripts/godzilla/atomic_coherent_source_v2.py'),'Actual complete source578 required')
    source_root=read(ROOT/actual['source_root']['path'])
    need(source_root.get('actual_source4_author_sha256')==actual['author']['sha256']and
         source_root.get('actual_source4_audit_sha256')==actual['source578']['sha256']and
         source_root.get('accepted_for_coherent_source4_whole_owner_transport_only')is True,'Actual source578 root scope required')
    need(transport['measurements_completed']and transport['source_rows']==578 and transport['source_to_existing28_continuous_anchor_transport_meets_world2']and
         not transport['rigorous_existing_rigid_owner_counterexamples']and transport['actual_author_sha256']==actual['author']['sha256']and
         transport['actual_source578_sha256']==actual['source578']['sha256']and transport['archive_sha256']==actual['transport_npz']['sha256']and
         transport['actual_source_root_sha256']==actual['source_root']['sha256']and
         transport['helper_sha256']==sha(ROOT/'scripts/godzilla/measure_atomic_coherent_transport_v2.py'),
         'Actual complete whole-owner578 result required')
    root=read(ROOT/actual['transport_root']['path'])
    need(root.get('accepted_for_source4_unbound_codec_role_preparation_only')is True and
         root.get('actual_transport_sha256')==actual['transport578']['sha256'],'Exact root scope for next unbound codec preparation')
    proof=read(ROOT/'artifacts/godzilla/actual-main-model-v1/actual-main-model.json');c=proof['candidate']
    own=MF.load(c['main'],c['character'],main_int_head=c['main_internal_head'],main_ext_head=c['main_external_head'],char_int_head=c['character_internal_head'])
    need(len(own.details['hi']['joints'])==len(own.details['lo']['joints'])==32,'Actual28 deformation+4 render descriptors required')
    bank=read(ROOT/'artifacts/godzilla/native-alias32-bank-v1/render-alias-bank.json');groups={};records=[]
    for key,r in bank['resources'].items():
        if key.startswith('0000-'):continue
        need(sha(r['binary'])==r['binary_sha256'],'Original alias bank packet changed: '+key)
        data=Path(r['binary']).read_bytes();array,links=FT.pointer_array(data,r['internal_head']);order=FT.joint_order(own,r['flags'])
        need(order==r['expanded_joint_order']and len(array)==len(order)==r['new_pointer_count'],
             'Actual Main/flags/parser order differs from measured alias bank: '+key)
        null=[g for g,p in zip(order,array)if p is None]
        need(all(g in null for g in(32,33,34,35)),'Render aliases require actual NULL programs')
        g=groups.setdefault(r['flags'],dict(count=0,order=order,always_NULL=set(order),sometimes_NULL=set()))
        need(g['order']==order,'Same flags have differing actual orders');g['count']+=1;g['always_NULL']&=set(null);g['sometimes_NULL']|=set(null)
        records.append(dict(resource=key,flags=r['flags'],pointer_count=len(array),NULL_game_roles=null,sha256=r['binary_sha256']))
    need(len(records)==156,'All156 original resources required')
    archive=np.load(ROOT/actual['transport_npz']['path'],allow_pickle=False);targets=archive['native_target_world'];expected=archive['source_world']
    need(targets.shape==(578,28,4,4)and expected.shape==(578,1094,3),'Complete actual reference shapes required')
    fit=read(ROOT/'artifacts/godzilla/native-axis-fit-v3/native-fit-study.json');joints=fit['joints'];rows=[]
    for j in joints:
        i=j['index'];p=j['parent'];local=targets[:,i]if p is None else np.linalg.inv(targets[:,p])@targets[:,i]
        own_local=JA.matrix(JA.rest_values(own.details['hi']['joints'][i]))
        delta=np.max(np.abs(local-own_local),axis=(1,2));previous=None;reconstruction=0.
        for matrix in local:
            pose=JA.decompose(matrix,previous);reconstruction=max(reconstruction,float(np.abs(JA.matrix(pose)-matrix).max()));previous=pose
        rows.append(dict(body=i,game=i+4,parent=p,local_target_vs_actual_Main_rest_max=float(delta.max()),
            worst_source_row=int(delta.argmax()),target_TRS_reconstruction_error=reconstruction,
            protected_helper=i in(5,14,27),ordinary_stable_NULL=i+4 in groups[0]['always_NULL']))
    for value in groups.values():value['always_NULL']=sorted(value['always_NULL']);value['sometimes_NULL']=sorted(value['sometimes_NULL'])
    return dict(schema='godzilla-source4-all156-actual-codec-role-preflight-v1',measurement_completed=True,
        actual_prerequisites=actual,all156=records,flags_groups={hex(k):v for k,v in groups.items()},source578_local_rows=rows,
        ordinary_unbound_carrier_candidate=dict(flags=0,parser='native16',actual_pointer_count=len(groups[0]['order']),
            game_joint_order=groups[0]['order'],TransN_present=1 in groups[0]['order'],
            stable_NULL_game_roles=groups[0]['always_NULL'],not_a_gameplay_binding=True),
        source72_fps60_Size2_5_unchanged=True,packet_or_Main_or_model_or_source_written=False,
        no_NULL_role_reclassification_or_native_mode_matrix_write=True,
        codec_or_NULL_feasibility_positive=None,actual_two_packets=None,actual_native_prefix=None)


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--readiness',type=Path,required=True)
    ap.add_argument('--readiness-sha256',required=True);ap.add_argument('--output-dir',type=Path,required=True);a=ap.parse_args()
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root sole existing lease required')
    need(sha(a.readiness)==a.readiness_sha256,'Exact actual-literal readiness required')
    need(not a.output_dir.exists(),'Preserve all attempts')
    ready=read(a.readiness)
    # No output directory is created before the actual prerequisites pass.
    result=measure(ready);a.output_dir.mkdir(parents=True)
    (a.output_dir/'codec-role-preflight.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':main()
