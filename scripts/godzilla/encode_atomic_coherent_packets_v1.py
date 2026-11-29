"""Uninstalled source4 finite72 native16 LINEAR trial; no scene/Main edits.

Body choice is explicit and reversible. Actual new-byte578 audit and native
prefix remain mandatory; encoding alone grants no motion/NULL/cache acceptance.
"""
import argparse,hashlib,json,os,struct,sys,traceback
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
import jointanim as JA
import figatree as FT

PROGRAM_BODIES=(2,3,4,7,8,11,12,15)
PROTECTED=(0,1,5,14,17,22,27)


def need(value,message):
    if not value:raise ValueError(message)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))


def prerequisites(ready):
    for name in('helper_sha256','actual_input_RAW_sha256'):
        for p,h in ready[name].items():need(sha(ROOT/p)==h,'Frozen input changed: '+p)
    actual=ready['actual_source4_prerequisites'];records={}
    for name in('author','source578','source_root','transport578','transport_root','transport_npz'):
        row=actual[name];need(isinstance(row,dict)and isinstance(row.get('path'),str)and isinstance(row.get('sha256'),str),'Actual source prerequisite missing: '+name)
        need(sha(ROOT/row['path'])==row['sha256'],'Actual source prerequisite changed: '+name)
        if name!='transport_npz':records[name]=read(ROOT/row['path'])
    author,source,transport=records['author'],records['source578'],records['transport578']
    need(author['schema']=='godzilla-original32-coherent-source4-author-v2'and author['pass_author_readback']and
         author['source_Actions']==4 and sha(author['candidate'])==author['candidate_sha256']and
         author['helper_sha256']==sha(ROOT/'scripts/godzilla/atomic_coherent_source_v2.py'),'Actual saved V2 source4 required')
    need(source['pass_source_only']and source['author_sha256']==actual['author']['sha256']and
         source['candidate_sha256']==author['candidate_sha256']and(len(source['rows']),len(source['joins']),len(source['holds']))==(578,4,50),
         'Actual complete source578 required')
    need(records['source_root']['actual_source4_author_sha256']==actual['author']['sha256']and
         records['source_root']['actual_source4_audit_sha256']==actual['source578']['sha256']and
         records['source_root']['accepted_for_coherent_source4_whole_owner_transport_only'],'Exact source root scope')
    need(transport['measurements_completed']and transport['source_rows']==578 and transport['source_to_existing28_continuous_anchor_transport_meets_world2']and
         not transport['rigorous_existing_rigid_owner_counterexamples']and transport['actual_author_sha256']==actual['author']['sha256']and
         transport['actual_source578_sha256']==actual['source578']['sha256']and transport['archive_sha256']==actual['transport_npz']['sha256']and
         transport['helper_sha256']==sha(ROOT/'scripts/godzilla/measure_atomic_coherent_transport_v2.py'),'Actual whole-owner578 archive required')
    need(records['transport_root']['actual_transport_sha256']==actual['transport578']['sha256']and
         records['transport_root']['accepted_for_source4_unbound_codec_role_preparation_only'],'Exact continuous-only transport root')
    subjects=ready['actual_codec_subjects'];role_records={}
    for name in('role_report','role_root'):
        row=subjects[name];need(isinstance(row,dict)and sha(ROOT/row['path'])==row['sha256'],'Actual role receipt/root required: '+name)
        role_records[name]=read(ROOT/row['path'])
    role=role_records['role_report'];review=role_records['role_root']
    need(role['measurement_completed']and len(role['all156'])==156 and
         review['actual_role_report_sha256']==subjects['role_report']['sha256']and review['accepted_for_unbound_source4_packet_trial_only'],
         'Actual all156 NULL/real-Main role review required')
    return author,transport,role


def encode(ready,out):
    author,transport,role=prerequisites(ready);actual=ready['actual_source4_prerequisites']
    archive=np.load(ROOT/actual['transport_npz']['path'],allow_pickle=False);targets=archive['native_target_world']
    need(targets.shape==(578,28,4,4),'All source578 actual28 targets required')
    fit=read(ROOT/'artifacts/godzilla/native-axis-fit-v3/native-fit-study.json');joints=fit['joints']
    model=read(ROOT/'artifacts/godzilla/actual-main-model-v1/actual-main-model.json');c=model['candidate']
    own=MF.load(c['main'],c['character'],main_int_head=c['main_internal_head'],main_ext_head=c['main_external_head'],char_int_head=c['character_internal_head'])
    order=FT.joint_order(own,0);carrier=role['ordinary_unbound_carrier_candidate']
    need(order==carrier['game_joint_order']and len(order)==carrier['actual_pointer_count']==30 and not carrier['TransN_present'],
         'Actual flags0/native16/order30 required, no32/TransN assumption')
    stable=set(carrier['stable_NULL_game_roles']);need(not{j+4 for j in PROGRAM_BODIES}&stable and not set(PROGRAM_BODIES)&set(PROTECTED),'No protected/stableNULL program')
    result={};binaries={}
    for number,slot in enumerate(('GROUND','AIR')):
        wanted=targets[number*289:(number+1)*289];local={}
        for joint in joints:
            i,p=joint['index'],joint['parent'];local[i]=wanted[:,i]if p is None else np.linalg.inv(wanted[:,p])@wanted[:,i]
        scripts=[];records=[]
        for game in order:
            body=game-4
            if body not in PROGRAM_BODIES:scripts.append(None);continue
            poses=[];previous=None;reconstruction=0.
            for tick in range(73):
                matrix=local[body][tick*4];pose=JA.decompose(matrix,previous);previous=pose
                reconstruction=max(reconstruction,float(np.abs(JA.matrix(pose)-matrix).max()));poses.append(pose)
            need(reconstruction<=2e-5,'Original local TRS reconstruction bound, never a NULL-rest threshold')
            values={t:[pose[JA.NAMES[t]]for pose in poses]for t in(0,1,2,4,5,6,7,8,9)}
            for t,seq in values.items():
                words=[FT._q(v,FT.VALUE_SCALE[FT._kind(t)])for v in seq]
                need(all(-32768<=w<=32767 for w in words),'Actual native16 signed range exceeded')
                need(words[0]==words[-1]and len(set(words[66:]))==1,'Finite initial/neutral hold packed words differ; no endpoint patch')
                if t<3:need(all(abs(b-a)<=np.pi for a,b in zip(seq,seq[1:])),'Unchanged180-degree per-tick rotation-path guard')
            script=FT.encode_linear(values,list(range(73)),loop=False)
            scalar,end=FT.simulate16(script,0,79);need(end==72 and len(scalar)==79,'Actual finite72 writer clock differs')
            scripts.append(script);records.append(dict(body=body,game=game,source_integer_ticks=73,maximum_TRS_reconstruction=reconstruction,program_sha256=hashlib.sha256(script).hexdigest()))
        binary=FT.write_file(scripts);array,links=FT.pointer_array(binary,FT.first_pointer_head(binary));head=min(links)
        need(len(binary)<=0x3FFFC and len(array)==30 and all(p is None for g,p in zip(order,array)if g in stable or g-4 not in PROGRAM_BODIES),
             'Actual File cap/NULL/root/helper/alias requirement failed')
        need(set(links)=={4*i for i,p in enumerate(array)if p is not None}and all(f%4==t%4==0 and t<len(binary)and max(f,t)<=0x3FFFC for f,t in links.items()),
             'Actual native16 relocation fields/cap differ')
        binaries[slot]=binary;result[slot]=dict(path=(out/(slot+'.bin')).relative_to(ROOT).as_posix(),sha256=hashlib.sha256(binary).hexdigest(),
            bytes=len(binary),internal_head=head,external_head=0x3FFFC,flags=0,duration=72,loop=False,source_programs=records,
            explicit_program_bodies=list(PROGRAM_BODIES),NULL_game_roles=[g for g,p in zip(order,array)if p is None])
    out.mkdir(parents=True)
    for slot,data in binaries.items():(out/(slot+'.bin')).write_bytes(data)
    return dict(schema='godzilla-source4-unbound-two-packet-encoding-v1',encoding_completed=True,source_rows=578,logical_duration=72,source_fps=60,flags=0,
        actual_author_sha256=actual['author']['sha256'],actual_source578_sha256=actual['source578']['sha256'],
        actual_transport_sha256=actual['transport578']['sha256'],actual_transport_archive_sha256=actual['transport_npz']['sha256'],
        actual_role_report_sha256=ready['actual_codec_subjects']['role_report']['sha256'],packets=result,
        source_NULL_reference_residuals_are_not_TRS_threshold_waiver=True,independent_new_byte578_audit=None,source4_full_visual=None,
        native_File_player_kinetics_firing_contact_or_GPU=None,source_Main_model_profile_or_original156_written=False,helper_sha256=sha(__file__))


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--readiness',type=Path,required=True);ap.add_argument('--readiness-sha256',required=True);ap.add_argument('--output-dir',type=Path,required=True);a=ap.parse_args()
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1'and sha(a.readiness)==a.readiness_sha256,'Exact root lease/readiness required')
    out=a.output_dir.resolve();need(not out.exists()and(ROOT/'artifacts')in out.parents,'Fresh external trial directory required')
    result=encode(read(a.readiness),out);(out/'two-packet-encoding.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':main()
