"""Read-only same-native-cell source wrist diagnostic for one packed grab-recovery outlier."""
import argparse
import hashlib
import itertools
import json
import os
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Euler,Vector
import numpy as np

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose,pack_pose
from scripts.drmundo.native_recovery import worlds


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared lease')
    ap=argparse.ArgumentParser();ap.add_argument('--blend',type=Path,required=True);ap.add_argument('--evidence-dir',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.output.exists():raise FileExistsError('Keep prior diagnostic evidence')
    before=hashlib.sha256(args.blend.read_bytes()).hexdigest();bpy.ops.wm.open_mainfile(filepath=str(args.blend.resolve()),load_ui=False);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene
    profile=json.loads((ROOT/'extra_characters/DrMundo/profile.json').read_text());proof=json.loads((args.evidence_dir/'packed-grab-evidence-failed.json').read_text());rest=runtime_world_matrices(profile)
    from scripts.drmundo.native_recovery import triangles
    from scripts.blitz_humanoid.profile import target
    model=(ROOT/'extra_characters/DrMundo/character.bin').read_bytes();field=profile['descriptor']['high_offset']+12*profile['descriptor']['stride_bytes']+4
    faces=triangles(model,target(model,field),profile['donor']['character']['table_head'])
    points=np.asarray(sorted({tuple(p)for tri in faces for p,c in tri}),float);size=proof['geometry']['default_actor_size'];conversion=Matrix(profile['authoring_to_runtime']).to_4x4();inv=conversion.inverted();rows=[]
    def world(index):
        b=rig.pose.bones[profile['joints'][index]['name']];return conversion@rig.matrix_world@b.matrix@b.bone.matrix_local.inverted()@inv@rest[index]
    for slot,tick in [('THROW_B',35)]:
        rig.animation_data.action=None
        for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
        action=bpy.data.actions['DRMUNDO_'+slot];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];scene.frame_set(tick);bpy.context.view_layer.update();basis={b.name:b.matrix_basis.copy()for b in rig.pose.bones};rig.animation_data.action=None
        for b in rig.pose.bones:b.matrix_basis=basis[b.name]
        bpy.context.view_layer.update();parent=world(11);initial=world(12);local=parent.inverted()@initial;translation,rotation,scale=local.decompose();hand=rig.pose.bones['hand.R']
        payload=(args.evidence_dir/'animations'/(slot+'.bin')).read_bytes();packed=tuple(round(v)for v in decode_tracks(payload,26)[12].sample(tick));values=unpack_pose(packed);reference=Euler(values[:3],'XYZ');native=np.asarray(worlds(profile,payload,tick)[12]);native_points=points@native[:3,:3].T+native[:3,3]
        def difference(matrix):
            m=np.asarray(matrix);return float(np.linalg.norm(points@m[:3,:3].T+m[:3,3]-native_points,axis=1).max())*size
        candidates=[]
        for deltas in itertools.product((-.49/512,0,.49/512),repeat=3):
            angles=Euler(tuple(v+d for v,d in zip(values[:3],deltas)),'XYZ');desired=parent@Matrix.LocRotScale(translation,angles.to_quaternion(),scale)
            hand.matrix=rig.matrix_world.inverted()@inv@desired@rest[12].inverted()@conversion@hand.bone.matrix_local;hand.location=(0,0,0);hand.scale=(1,1,1);bpy.context.view_layer.update()
            actual=world(12);actual_local=parent.inverted()@actual;t,q,s=actual_local.decompose();a=actual_local.to_euler('XYZ',reference);encoded=tuple(pack_pose((*a,*t,*s)))
            if encoded!=packed:continue
            candidates.append(dict(native_cell_offsets=list(deltas),maximum_actual_packed_vertex_delta_native=difference(actual),source_hand_basis=[list(r)for r in hand.matrix_basis],source_hand_euler=list(hand.matrix_basis.to_euler('XYZ')),source_rotation_delta_degrees=float(basis['hand.R'].to_quaternion().rotation_difference(hand.matrix_basis.to_quaternion()).angle*180/np.pi),same_native_local_pose=True))
        if not candidates:raise ValueError('No unchanged-native quantization-cell candidates')
        best=min(candidates,key=lambda r:r['maximum_actual_packed_vertex_delta_native']);rows.append(dict(slot=slot,tick=tick,actual_points=len(points),original_maximum_vertex_delta_native=difference(initial),original_source_hand_basis=[list(r)for r in basis['hand.R']],original_source_world=[list(r)for r in initial],actual_native_world=native.tolist(),native_local_packed=list(packed),best=best,candidates=candidates))
    if hashlib.sha256(args.blend.read_bytes()).hexdigest()!=before:raise ValueError('Read-only diagnostic changed source')
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(dict(source_sha256=before,source_saved=False,rows=rows,all_best_below_2_native=all(r['best']['maximum_actual_packed_vertex_delta_native']<=2 for r in rows)),indent=2)+'\n');print(json.dumps(dict(rows=len(rows),best=[r['best']['maximum_actual_packed_vertex_delta_native']for r in rows])))


if __name__=='__main__':main()
