"""Bounded read-only saved-scene/native-FK transport and return diagnosis.

Uses the actual failed preferred variant unchanged. Loaded-scene-only trials
never save a source/model, retune scale/merges or execute native CPU code.
"""
import argparse
import os
from pathlib import Path
import sys
import traceback

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.trex import native33_selected as S
from scripts.dragonite.diagnose_native_bind_v1 import PrimaryLookup,local_matrix
import numpy as np

FAILED_SHA='e030b798f87179f89f5d1fb44982087fb3506f7bceb28350dbeb266c4c2dde46'
ROM=ROOT/'artifacts/subzero/builds/20261127-225356-018341/ssb64asm_extra.z64'
ROM_SHA='6874c45f14439c993f31564793461757fd21fa438ac8bbd758f4e33956026bf3'


def require(candidate):
    proof=S.read(candidate/'selected-native33-fit.json');profile=S.read(candidate/'profile.json')
    S.need(S.sha(candidate/'selected-native33-fit.json')==FAILED_SHA and proof['measurements_completed'] and
        not proof['pass_selected866_combined_world2'] and profile['variant']=='WORLD100_SIZE025' and profile['own_Size']==.25 and
        S.sha(proof['candidate'])==proof['candidate_sha256'] and S.sha(candidate/'profile.json')==proof['profile_sha256'] and
        S.sha(candidate/'source-native33-quarters.npz')==proof['quarter_archive_sha256'],
        'Exact actual failed preferred WORLD100/Size.25 source/33 fit required')
    return proof,profile


def return_witness(candidate):
    proof,profile=require(candidate);rows=profile['joints']
    archive=np.load(candidate/'source-native33-quarters.npz');channels=archive['native_local_channels']
    rest=np.asarray([[r['bind_local_values'][k]for k in S.JA.EDITABLE]for r in rows]);result={};cursor=0
    S.need(S.sha(ROM)==ROM_SHA,'Actual captured native lookup source changed');lookup=PrimaryLookup(ROM.read_bytes())
    for slot,spec in S.SPECS.items():
        count=spec['duration']*4+1;packet=proof['clips'][slot];path=candidate/'animations'/(slot+'.bin')
        S.need(S.sha(path)==packet['sha256'],'Actual preserved native32 packet changed')
        decoded=S.decoded_clip(path.read_bytes(),packet['internal_head'],rest,spec['duration']*8+5)
        first=S.fk(rows,decoded[0]);best=None
        selected=[count-1]if spec['loop']else range(spec['return_tick']*4,len(decoded))
        for q in selected:
            matrix=S.fk(rows,decoded[q]);delta=np.abs(matrix-first);index=np.unravel_index(delta.argmax(),delta.shape)
            if best is None or float(delta[index])>best['difference']:
                source_q=min(q,count-1);joint=int(index[0]);component=tuple(index[1:]);source0=channels[cursor];source1=channels[cursor+source_q]
                best=dict(tick=q/4,joint=joint,name=rows[joint]['name'],matrix_component=list(map(int,component)),difference=float(delta[index]),
                    first_value=float(first[index]),return_value=float(matrix[index]),
                    native_Float32_ULP_at_first=float(abs(np.spacing(np.float32(first[index])))),
                    source64_matrix_difference=float(np.abs(S.fk64(rows,source1)-S.fk64(rows,source0)).max()),
                    source_Float32_matrix_difference=float(np.abs(S.fk(rows,source1)-S.fk(rows,source0)).max()),
                    decoded64_matrix_difference=float(np.abs(S.fk64(rows,decoded[q])-S.fk64(rows,decoded[0])).max()),
                    local_source_channel_deltas={k:float(b-a)for k,a,b in zip(S.JA.EDITABLE,source0[joint],source1[joint])},
                    local_decoded_channel_deltas={k:float(b-a)for k,a,b in zip(S.JA.EDITABLE,decoded[0,joint],decoded[q,joint])})
        spins=[]
        for name in ('TrexRotaryL_Spin','TrexRotaryR_Spin'):
            joint=next(r['index']for r in rows if r['name']==name)
            for q in [0,min(count-1,spec.get('return_tick',spec['duration'])*4),count-1]:
                angles=[]
                for axis,angle in zip(('rx','ry','rz'),decoded[q,joint,:3]):
                    angle32=float(np.float32(angle))
                    angles.append(dict(axis=axis,angle_Float32=angle32,word=S.struct.pack('>f',angle32).hex(),
                        primary_sin_bin=lookup.value(angle32)[1],primary_cos_bin=lookup.value(angle32,True)[1]))
                spins.append(dict(role=name,tick=q/4,actual_packet_decoded_channel_words_and_primary_ROM_bins=angles))
        result[slot]=dict(worst=best,existing_matrix_guard=2e-5,passes_existing_guard=best['difference']<=2e-5,
            actual_packet_sha256=S.sha(path),rotation_ROM_bin_evidence=spins,native_CPU_executed=False,
            note='Actual packet reader/native ROM table evidence only; native33 constructor/player/matrix modes remain pending.')
        cursor+=count
    return dict(schema='trex-preferred-native33-actual-return-source-Float32-codec-ROM-diagnosis-v1',
        failed_receipt_sha256=FAILED_SHA,native_CPU_executed=False,scale_merges_limits_or_source_changed=False,clips=result)


def actual_cloud(bpy,objects,ledger):
    values={};graph=bpy.context.evaluated_depsgraph_get()
    for obj in objects:
        evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh()
        try:values[obj.name]=np.asarray([list(evaluated.matrix_world@v.co)for v in mesh.vertices])
        finally:evaluated.to_mesh_clear()
    return np.asarray([values['Native33_'+r['object']][r['vertex']]for r in ledger])


def pose_diagnosis(candidate,output):
    import bpy
    from mathutils import Matrix
    proof,profile=require(candidate);rows=profile['joints'];archive=np.load(candidate/'source-native33-quarters.npz')
    channels=archive['native_local_channels'];owners=archive['owner_indices'];local=archive['int16_vertices'];size=profile['own_Size']
    ledger_path=ROOT/'artifacts/trex/native33-feasibility-v2/original35-and-proposed31-owner-ledger.json'
    ledger=S.read(ledger_path);ledger=ledger['vertices']if isinstance(ledger,dict)and 'vertices'in ledger else ledger
    S.need(len(ledger)==1388,'Actual original1388 owner/mesh/vertex ledger required')
    native_names=['Native33_'+name for name in dict.fromkeys(r['object']for r in ledger)]
    samples=[('IDLE',0.),('IDLE',30.25),('IDLE',120.),('FIVE_GUN',0.),('FIVE_GUN',20.25),('FIVE_GUN',80.5),('FIVE_GUN',96.)]
    observations=[]
    for trial in ('baseline','explicit_action_slots','mesh_parent_contract','both','named_rest_basis_and_parent'):
        bpy.ops.wm.open_mainfile(filepath=proof['candidate'],load_ui=False)
        bpy.context.view_layer.update()
        rig=bpy.data.objects['TrexOwnNativeRig33'];objects=[bpy.data.objects[n]for n in native_names]
        rig_before=dict(matrix_world=np.asarray(rig.matrix_world).tolist(),matrix_basis=np.asarray(rig.matrix_basis).tolist(),
            matrix_parent_inverse=np.asarray(rig.matrix_parent_inverse).tolist(),parent_type=rig.parent_type,
            parent=None if rig.parent is None else rig.parent.name,source_bone_order=[b.name for b in rig.data.bones],
            expected_row_order=[r['name']for r in rows])
        object_before={o.name:dict(parent=None if o.parent is None else o.parent.name,parent_type=o.parent_type,parent_bone=o.parent_bone,
            matrix_basis=np.asarray(o.matrix_basis).tolist(),matrix_parent_inverse=np.asarray(o.matrix_parent_inverse).tolist(),
            matrix_world=np.asarray(o.matrix_world).tolist(),armature_modifiers=[dict(name=m.name,target=None if m.object is None else m.object.name)
                for m in o.modifiers if m.type=='ARMATURE'])for o in objects}
        if trial in ('mesh_parent_contract','both','named_rest_basis_and_parent'):
            for obj in objects:obj.parent_type='OBJECT';obj.parent_bone='';obj.matrix_parent_inverse=Matrix.Identity(4);obj.matrix_basis=Matrix.Identity(4)
        rest={r['name']:np.asarray(rig.data.bones[r['name']].matrix_local)for r in rows}
        rest_errors={r['name']:float(np.abs(rest[r['name']]-np.asarray(r['bind_world_native'])).max())for r in rows}
        for slot,tick in samples:
            action=bpy.data.actions['TREX_NATIVE33_'+slot];rig.animation_data.action=action
            if trial!='baseline'and trial!='mesh_parent_contract'and action.slots:rig.animation_data.action_slot=action.slots[0]
            bpy.context.scene.frame_set(int(tick),subframe=tick%1);bpy.context.view_layer.update()
            offset=0 if slot=='IDLE'else S.SPECS['IDLE']['duration']*4+1;index=offset+round(tick*4)
            expected=S.fk(rows,channels[index]);math_cloud=S.cloud(expected,owners,local,size)
            if trial=='named_rest_basis_and_parent':
                rig.animation_data.action=None
                for row in rows:
                    i,parent=row['index'],row['parent'];local_target=expected[i]if parent is None else np.linalg.inv(expected[parent])@expected[i]
                    rest_local=rest[row['name']]if parent is None else np.linalg.inv(rest[rows[parent]['name']])@rest[row['name']]
                    rig.pose.bones[row['name']].matrix_basis=Matrix((np.linalg.inv(rest_local)@local_target).tolist())
                bpy.context.view_layer.update()
            pose=np.asarray([np.asarray(rig.pose.bones[r['name']].matrix)for r in rows]);error=np.abs(pose-expected)
            key=np.unravel_index(error.argmax(),error.shape);actual=actual_cloud(bpy,objects,ledger)
            delta=np.linalg.norm(actual-math_cloud,axis=1);v=int(delta.argmax())
            worst_row=rows[key[0]];parent=worst_row['parent'];name=worst_row['name'];bone=rig.pose.bones[name]
            expected_local=expected[key[0]]if parent is None else np.linalg.inv(expected[parent])@expected[key[0]]
            actual_rest_local=rest[name]if parent is None else np.linalg.inv(rest[rows[parent]['name']])@rest[name]
            expected_basis=np.linalg.inv(actual_rest_local)@expected_local
            curve_prefix=bone.path_from_id()
            evaluated_curves=[dict(path=c.data_path,index=c.array_index,value=float(c.evaluate(tick)))for c in S.curves(action)if c.data_path.startswith(curve_prefix+'.')]
            observations.append(dict(trial=trial,slot=slot,tick=tick,maximum_pose_armature_matrix_error=float(error[key]),
                worst_pose_role=rows[key[0]]['name'],worst_pose_component=list(map(int,key[1:])),
                expected_pose_matrix=expected[key[0]].tolist(),actual_pose_matrix=pose[key[0]].tolist(),
                expected_basis_from_actual_named_rest=expected_basis.tolist(),actual_basis=np.asarray(bone.matrix_basis).tolist(),
                exact_stored_curve_evaluation=evaluated_curves,
                maximum_saved_mesh_vs_same_Float32_FK_world=float(delta[v]),worst_vertex=v,source_object=ledger[v]['object'],source_vertex=ledger[v]['vertex'],
                actual_point=actual[v].tolist(),expected_point=math_cloud[v].tolist(),
                current_action=None if rig.animation_data.action is None else rig.animation_data.action.name,
                selected_action_slot=None if rig.animation_data.action_slot is None else rig.animation_data.action_slot.handle,
                available_slots=[dict(name=s.identifier,handle=s.handle)for s in action.slots]))
        observations.append(dict(trial=trial,initial_rig=rig_before,initial_objects=object_before,
            actual_rest_world_errors=rest_errors,bone_order_matches_declared=rig_before['source_bone_order']==rig_before['expected_row_order']))
    return dict(schema='trex-native33-saved-scene-transport-readonly-diagnosis-v1',native_CPU_executed=False,
        source_saved=False,candidate_or_original_bytes_modified=False,source_fit_or_mapping_changed=False,
        measured_samples=7,read_only_loaded_scene_trials=5,observations=observations,
        trial_changes_discarded_without_save=True,repair_or_body_fit_qualified=False)


def main():
    S.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator sole existing resource helper required')
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('candidate','readiness','output'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);a.output.mkdir(parents=True,exist_ok=False)
    ready=S.read(a.readiness)
    S.need(all(S.sha(ROOT/k)==h for k,h in ready['helper_sha256'].items()) and all(S.sha(k)==h for k,h in ready['actual_input_RAW_sha256'].items()),
           'Frozen exact source/failed candidate/helpers required')
    try:
        S.write(a.output/'return-witness.json',return_witness(a.candidate))
        result=pose_diagnosis(a.candidate,a.output)
        S.need(all(S.sha(k)==h for k,h in ready['actual_input_RAW_sha256'].items()),'Read-only witness changed a protected source/candidate/input')
        result.update(completed=True,helper_sha256=S.sha(__file__),failed_receipt_sha256=FAILED_SHA)
        S.write(a.output/'scene-witness.json',result)
    except BaseException:
        (a.output/'exception.txt').write_text(traceback.format_exc(),encoding='utf-8');raise


if __name__=='__main__':main()
