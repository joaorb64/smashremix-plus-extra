"""Measured donor-frame proposal; no model decode/raster/native/source execution.

Validate all consumed C9 affine words first. Then derive one full-frame
prototype from a historical Mario joint-origin grasp and Hero visible glove
centres. Victim rotations and ground Y remain frozen; no pose is replaced.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

import numpy as np

ROOT=Path(__file__).absolute().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman import study_owned_grab_step58_grasp_pivot_v2 as V
from scripts.bomberman.analyze_capture_alignment_expected_v1 import alignment_from_actual_matrix
from tests.blitz_mips import CompiledRom
from tests.css_native_files import compiled_file_table
import model_files as MF
import jointattrs as J

OWN=V.BASE.OWN;ROUTE=V.BASE.ROUTE;NATIVE=ROOT/'artifacts/bomberman'
MARIO=NATIVE/'native-grab-owner-controls-20261208-v1/mario-stationary/actor.json'
MARIO_SHA='5d1ba8d5544eccbdc74a46ebb024ccf5e08f4a527892ac724e26368044e3e19f'
BASELINE=NATIVE/'owned-grab-step58-grasp-pivot-design-20261208-v2/grasp-pivot-design.json'
BASELINE_SHA='20875ee8cbd48fe76f19c3ea98bc616e169c8f75b762025b7391f4602746e7ae'


def sha(raw):return hashlib.sha256(raw).hexdigest()
def f32(value):return struct.unpack('>f',struct.pack('>f',float(value)))[0]
def vec(raw,offset=0):return np.array(struct.unpack_from('>3f',raw,offset))
def affine(raw):
    m=np.array(struct.unpack('>16f',raw)).reshape(4,4);a=np.eye(4);a[:3,:3]=m[:3,:3].T;a[:3,3]=m[3,:3];return a
def local(t,r,s):
    m=np.eye(4);m[:3,:3]=MF.rot_zyx(*r)*s;m[:3,3]=t;return m


def validate_frame(snapshot):
    chain=snapshot['actual_owner_joint_ancestor_chain'];heavy,parent=chain[:2]
    h=bytes.fromhex(heavy['DObj_header_RAW']);p=bytes.fromhex(parent['Parts_RAW'])
    cached=bytes.fromhex(heavy['Parts_RAW'])[0x50:0x90];actual=bytes.fromhex(snapshot['matrix_after_actual_C9A38_RAW'])
    OWN.need(int.from_bytes(h[0x14:0x18],'big')==parent['DObj']and np.array_equal(vec(h,0x30),np.zeros(3))
        and np.array_equal(vec(h,0x40),np.ones(3)),'This baseline requires its actual identity local heavy rotation/scale')
    scale=1.
    for node in chain:
        values=vec(bytes.fromhex(node['DObj_header_RAW']),0x40)
        OWN.need(values[0]==values[1]==values[2]and values[0]>0,'Actual uniform ancestor scales required, never presumed')
        scale=f32(scale*values[0])
    parent_words=struct.unpack('>16f',p[0x50:0x90]);cache=struct.unpack('>16f',cached);got=struct.unpack('>16f',actual);t=vec(h,0x1C)
    rebuilt={i*4+j:parent_words[i*4+j]for i in range(3)for j in range(3)}
    for j in range(3):
        q=[f32(t[i]*parent_words[i*4+j])for i in range(3)]
        rebuilt[12+j]=f32(parent_words[12+j]+f32(f32(q[0]+q[1])+q[2]))
    OWN.need(all(cache[k]==v for k,v in rebuilt.items()),'Parent cache/local TRS did not reconstruct full heavy cache')
    frame={k:f32(v/scale)if k<12 else v for k,v in rebuilt.items()}
    OWN.need(all(got[k]==v for k,v in frame.items()),'Complete12-consumed-word C9 baseline reconstruction differs')
    signs=[dict(index=k,reconstructed=struct.pack('>f',v).hex(),actual=actual[k*4:k*4+4].hex())
           for k,v in frame.items()if struct.pack('>f',v)!=actual[k*4:k*4+4]]
    OWN.need(all(frame[x['index']]==0 and got[x['index']]==0 for x in signs),'Nonzero word mismatch cannot be masked')
    return dict(tick=snapshot['tick'],victim_GObj=snapshot['victim_GObj'],stack=snapshot['stack'],
        consumed_orientation9_and_translation3_numerically_exact=True,all_nonzero_words_exact=True,
        signed_zero_differences=signs,measured_uniform_scale=scale,
        unconsumed_fourth_column_words=[actual[i*4:i*4+4].hex()for i in(3,7,11,15)])


def donor_frame(rom,table,mario):
    st=rom.word(0x80116E10);mi,ci=rom.word(st),rom.word(st+12);me,ce=table[mi],table[ci]
    main,char=(bytes(e.extract('data'))for e in(me,ce));head=lambda h:0x3FFFC if h is None else h
    f=MF.Fighter(main,char,MF.chain(main,head(me.tbl)),MF.chain(main,head(me.res)),MF.chain(char,head(ce.tbl)),MF.attributes_offset(main))
    cp=f.ptr_main(f.attr+MF.A_COMMONPARTS);arr=f.ptr_main(cp[1]);joints=MF.read_skeleton(char,f.char_int,arr[1]);f.details['hi']=dict(joints=joints)
    OWN.need(mi==203 and ci==296 and J.joint_attrs(f)['item_heavy']==28 and[28,4,1,0]in J.joint_attrs(f)['hidden'],
        'Actual original-Mario native capture-pivot semantics differ')
    event=next(e for e in mario['events']if e['kind']=='SetStatus'and e['args'][1]==168)
    rows={v[0]:v for v in event['local_pose_after']};OWN.need(set(rows)=={0,*range(4,29)},'Complete actually-recorded Mario retained pose required')
    def read(row):return local(*(vec(bytes.fromhex(v))for v in row[2:5]))
    world={0:read(rows[0])}
    for joint in joints:world[joint.index+4]=world[0 if joint.parent is None else joint.parent+4]@read(rows[joint.index+4])
    scale=vec(bytes.fromhex(rows[0][4]));OWN.need(scale[0]==scale[1]==scale[2]>0,'Measured donor root scale required')
    midpoint=(world[10][:3,3]+world[16][:3,3])/2
    delta=np.linalg.inv(world[0][:3,:3])@(world[28][:3,3]-midpoint)
    rotation=np.linalg.inv(world[0][:3,:3])@world[28][:3,:3]
    OWN.need(np.max(abs(rotation.T@rotation-np.eye(3)))<1e-12,'Donor frame carries unintended physical scale')
    return delta,rotation,float(scale[0]),dict(Main_File=mi,model_File=ci,Main_sha256=sha(main),model_sha256=sha(char),
        historical_ROM_sha256=mario['rom_sha256'],historical_pose_event=event['id'],
        landmarks='Actual Mario game10/game16 JOINT ORIGINS, not mesh/sprite/palm centroids',
        joint_origin_midpoint_world=midpoint.tolist(),heavy_world=world[28].tolist(),
        delta_in_actual_actor_model_coordinates=delta.tolist(),unit_rotation_in_actual_actor_coordinates=rotation.tolist(),
        actual_uniform_root_scale=float(scale[0]),fresh_donor_C9_or_visible_glove_mesh_proof=False)


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False);p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    cap,out=OWN.chain(a.capture),OWN.chain(a.output,missing=True);OWN.need(not out.exists()and out.is_relative_to(NATIVE),'Fresh own artifact output required')
    plan_raw=V.BASE.PLAN.read_bytes();OWN.need(sha(plan_raw)==V.BASE.PLAN_SHA,'Frozen actual cross-size readset required');plan=json.loads(plan_raw)
    paths={ROOT/n:h for n,h in plan['input_sha256'].items()};paths.update({MARIO:MARIO_SHA,BASELINE:BASELINE_SHA})
    raw={f:f.read_bytes()for f in paths};OWN.need(all(sha(raw[f])==h for f,h in paths.items()),'Actual native/donor/baseline evidence differs')
    for f in paths:
        OWN.need(not(out==f.parent or out.is_relative_to(f.parent)or f.parent.is_relative_to(out)),'Output overlaps input')
    subject=V.BASE.BASE.SUBJECT.read_subject(cap,expected_rom_sha256=plan['ROM_sha256'],expected_symbols_sha256=plan['symbols_sha256'])
    native={case:(json.loads(raw[NATIVE/f'owned-grab-step58-native-{case}-20261208-v1/lower-grab-control.json']),
                  json.loads(raw[NATIVE/f'owned-grab-step58-native-{case}-20261208-v1/actor.json']))for case in plan['cases']}
    validations=[validate_frame(s)for c,_a in native.values()for s in c['capture_alignment_snapshots']]
    OWN.need(len(validations)==46,'All46 actual full-frame baselines must pass before prediction')
    mario=json.loads(raw[MARIO]);OWN.need(mario['passed']is True and mario['control_actor_owner_kind']==0,'Historical native Mario reference must pass')
    d,rotation,donor_scale,donor=donor_frame(subject.rom,subject.table,mario)
    # Actual processed Hero pair; no source-RAW/processed-HUD equality claim.
    main_id=subject.report['actual_File_aliases']['BOMBERMAN_MAIN'];model_id=subject.report['actual_File_aliases']['BOMBERMAN_CHARACTER']
    me,ce=subject.table[main_id],subject.table[model_id];head=lambda h:0x3FFFC if h is None else h
    f=MF.load(cap/'package/main.bin',cap/'package/character.bin',head(me.tbl),head(me.res),head(ce.tbl))
    sprites=V.BASE.VIEW.R.AttachedSprites(cap/'package',f);centers={j:np.r_[c,1.]for j,c,_pieces in sprites.parts}
    graph,_info=ROUTE.observed_graph();graph._owned_descriptor_counts={model_id:25};proposals=[];selection=[]
    for case,(control,actor)in native.items():
        events={e['id']:e for e in actor['events']}
        for row in control['paired_pose_snapshots']:
            if row['tick']not in V.BASE.TICKS:continue
            owner=row['actors']['owner'];target=row['actors']['target'];pose,worlds,_details=ROUTE.observed_pose(graph,owner,f)
            s=V.select_direct(control['capture_alignment_snapshots'],row['tick'],events,selection)[0]
            root_node=s['actual_owner_joint_ancestor_chain'][-1];root_cache=affine(bytes.fromhex(root_node['Parts_RAW'])[0x50:0x90])
            parent_node=s['actual_owner_joint_ancestor_chain'][1];parent_cache=affine(bytes.fromhex(parent_node['Parts_RAW'])[0x50:0x90])
            scale=vec(bytes.fromhex(root_node['DObj_header_RAW']),0x40);OWN.need(scale[0]==scale[1]==scale[2]>0,'Measured Hero root scale required')
            root_unit=root_cache[:3,:3]/scale[0];OWN.need(np.max(abs(root_unit.T@root_unit-np.eye(3)))<1e-12,'Measured native actor basis is not unit orthogonal')
            right=(pose[0][12]@centers[12])[:3];left=(pose[0][6]@centers[6])[:3]
            right_model=(np.linalg.inv(root_cache)@np.r_[right,1.])[:3];left_goal_model=right_model*np.array([-1.,1.,1.])
            left_goal=(root_cache@np.r_[left_goal_model,1.])[:3];mid_goal=(right+left_goal)/2
            scale_ratio=float(scale[0]/donor_scale)
            anchor=mid_goal+(root_unit@(d*donor_scale))*scale_ratio
            unit_rotation=root_unit@rotation
            actual=bytes.fromhex(s['matrix_after_actual_C9A38_RAW']);candidate=bytearray(actual)
            for i in range(3):
                for j in range(3):struct.pack_into('>f',candidate,4*(i*4+j),float(unit_rotation[j,i]))
            struct.pack_into('>3f',candidate,0x30,*map(float,anchor))
            value=alignment_from_actual_matrix(bytes(candidate),bytes.fromhex(s['victim_neighbor_RAW']),bytes.fromhex(s['victim_TopN_RAW']))
            actual_root=vec(bytes.fromhex(target['dobjs'][str(target['TopN'])]['translate']));root=np.array(value['transformed_point']);root[1]=actual_root[1]
            goal_wrist=left_goal-(pose[0][6][:3,:3]@centers[6][:3]);lengths=[float(np.linalg.norm(pose[0][b,:3,3]-pose[0][a,:3,3]))for a,b in((4,5),(5,6))]
            reach=float(np.linalg.norm(goal_wrist-pose[0][4,:3,3]))
            proposals.append(dict(case=case,tick=row['tick'],source_action=V.BASE.BASE.source_role(owner)[0],source_clock=V.BASE.BASE.source_role(owner)[1],
                actual_right_visible_glove_center=right.tolist(),actual_left_visible_glove_center=left.tolist(),
                proposed_left_glove_support_goal=left_goal.tolist(),new_arm_pose_NOT_solved=True,
                left_reach_current_wrist_orientation=dict(segment_lengths=lengths,goal_distance=reach,reserve=sum(lengths)-reach),
                measured_actor_frame=root_cache.tolist(),measured_hero_to_donor_uniform_scale_ratio=scale_ratio,
                candidate_heavy_local_translation=(np.linalg.inv(parent_cache)@np.r_[anchor,1.])[:3].tolist(),
                candidate_heavy_local_unit_rotation=(np.linalg.inv(parent_cache[:3,:3]/scale[0])@unit_rotation).tolist(),
                actual_C9_RAW=actual.hex(),candidate_C9_RAW=bytes(candidate).hex(),
                actual_victim_root=actual_root.tolist(),hypothetical_XZ_only_victim_root=root.tolist(),hypothetical_root_delta=(root-actual_root).tolist(),
                victim_rotation_RAW_frozen=target['dobjs'][str(target['TopN'])]['rotate'],victim_all_local_rotations_frozen=True,
                t18_hook_or_inherited_facing_remains_separate=row['tick']==18))
    OWN.need(len(proposals)==15,'All three sizes/five carriers required')
    report=dict(schema='bomberman-one-donor-two-hand-full-frame-proposal-v1',passed=True,baseline_C9_all46=validations,donor=donor,proposals=proposals,
        coordinate_definitions=['Mario landmarks are actually recorded hand-joint origins; Hero landmarks are the actual compiled sprite-centre controls under observed FK. They are not asserted equivalent surfaces.',
            'Actor basis/scale come from actual native TopN Parts.world and header scale, not an assumed1.12 or arbitrary world axis.',
            'Hero free-support goal is the sagittal mirror of the unchanged right visible glove centre, in that measured actor frame. It is a new source acting goal, not an existing solved pose.',
            'The one donor relation uses actor-model units; measured world-scale retarget ratio is reported explicitly. No bone, physical or gameplay scale is changed.',
            'All victim rotations/facing and Y remain frozen. Proposed frame affects only exact hypothetical helper X/Z output. No victim-yaw change is inferred.'],
        no_source_pose_or_native_result_changed=True,no_geometry_or_visual_feasibility_accepted=True,
        future_source_design='If one host check supports visible grasp, append a new balanced Grab/Pull pair to preserved58 history. Keep rightR30 contact/body/root/feet fixed; solve the free left support arm with fixed lengths, author the full heavy frame from the declared relation, retain exact active plateau/join. A8 retains the explicit NEW held endpoint; A9/AA and abort handoffs must be independently qualified before binding/adoption.',
        limits=['Donor visible palm/mesh surface and donor C9 cache were not recorded; its relation is a measured joint-landmark source hypothesis, not a universal glove contract.',
            'This is unencoded F32-frame input math, not a source save, packet, native helper execution, visible grasp or gameplay proof.',
            'Left wrist orientation is held at its current value only for the preliminary reach bound; no IK/arm pose has been created.',
            'Inheritedt18 facing and the package hook remain unchanged. No angle/offset sweep or per-victim tuning is allowed.'],
        input_sha256={str(f):h for f,h in paths.items()},helper_sha256=sha(Path(__file__).read_bytes()))
    OWN.need(all(f.read_bytes()==b for f,b in raw.items()),'Native evidence changed')
    out.mkdir();dest=out/'proposal.json';dest.write_bytes(OWN.encode(report));print(json.dumps(dict(passed=True,baseline_frames=46,proposals=15,path=str(dest),sha256=sha(dest.read_bytes()))))


if __name__=='__main__':main()
