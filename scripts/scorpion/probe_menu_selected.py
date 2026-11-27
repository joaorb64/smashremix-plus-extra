"""Read-only selected0..1 source/native and zero-weight IK twist diagnosis."""
import argparse,json,math,os
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.scorpion.source_contract import PACKAGE,sha
from scripts.scorpion.pose import copy_pose,apply_pose
from scripts.scorpion.menu_pose import pose as construct
from scripts.scorpion.audit_specials import matrix,worlds
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.blitz_humanoid.rig import runtime_world_matrices


def angle(a,b):return math.acos(float(np.clip((np.trace(a[:3,:3].T@b[:3,:3])-1)/2,-1,1)))


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use coordinator existing lease')
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--study-dir',type=Path,required=True);parser.add_argument('--output-dir',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]);study=args.study_dir.resolve();out=args.output_dir.resolve()
    if out.exists():raise FileExistsError('Preserve earlier diagnosis')
    author=json.loads((study/'authoring.json').read_text(encoding='utf-8'));source=Path(author['candidate'])
    if sha(source)!=author['candidate_sha256']or any(sha(PACKAGE/n)!=v for n,v in author['canonical_package_sha256'].items()):raise ValueError('Frozen source/canonical inputs changed')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene
    profile=json.loads((PACKAGE/'profile.json').read_text(encoding='utf-8'));A=np.eye(4);A[:3,:3]=profile['authoring_to_runtime'];Ai=np.linalg.inv(A)
    rest=[np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local))for j in profile['joints']];bind=[np.asarray(m)for m in runtime_world_matrices(profile)]
    tracks=decode_tracks((study/'animations/MENU_SELECTED.bin').read_bytes(),26)
    def clear():
        rig.animation_data.action=None
        for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
    def sample(name,tick):
        clear();action=bpy.data.actions[name];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
        whole=math.floor(tick);scene.frame_set(whole,subframe=tick-whole);bpy.context.view_layer.update()
        return capture()
    def capture():
        w=[A@np.asarray(rig.pose.bones[j['name']].matrix)@rest[j['index']]@Ai@bind[j['index']]for j in profile['joints']]
        return dict(world=w,local=[w[j['index']]if j['parent']is None else np.linalg.inv(w[j['parent']])@w[j['index']]for j in profile['joints']],
            source_euler={j['name']:list(rig.pose.bones[j['name']].rotation_euler)for j in profile['joints']},
            source_basis={j['name']:[list(r)for r in rig.pose.bones[j['name']].matrix_basis]for j in profile['joints']})
    bindings=json.loads((PACKAGE/'animation_sources.json').read_text(encoding='utf-8'))['bindings'];sample(bindings['IDLE']['action'],0);idle=copy_pose(rig);rig.animation_data.action=None;apply_pose(rig,idle)
    guide=dict(spine_rotation=rig.pose.bones['spine'].matrix.to_quaternion(),arms={})
    for side in'LR':
        upper,lower,hand=[rig.pose.bones[n+'.'+side]for n in('upper_arm','forearm','hand')];offset=hand.head-upper.head;direction=offset.normalized();pole=lower.head-upper.head;pole-=direction*pole.dot(direction)
        guide['arms'][side]=dict(offset=offset.copy(),pole=pole.normalized())
    integer={t:sample('SCORPION_MENU_SELECTED',t)for t in(0,1)};rows=[]
    for tick in(0.,.000001,.25,.5,.75,1.):
        baked=sample('SCORPION_MENU_SELECTED',tick);native=worlds(tracks,tick,profile)
        rig.animation_data.action=None;construct(rig,idle,'MENU_SELECTED',tick,guide);direct=capture()
        for i in(4,5,6,10,11,12):
            j=profile['joints'][i];local_native=matrix(unpack_pose(tracks[i].sample(tick)))
            rows.append(dict(frame=tick,joint=i,bone=j['name'],source_baked_local=baked['local'][i].tolist(),
                native_local=local_native.tolist(),source_direct_ik_local=direct['local'][i].tolist(),
                native_packed_channels=list(tracks[i].sample(tick)),source_baked_euler=baked['source_euler'][j['name']],
                source_direct_euler=direct['source_euler'][j['name']],source_baked_basis=baked['source_basis'][j['name']],
                direct_ik_vs_baked_rotation_radians=angle(direct['local'][i],baked['local'][i]),
                direct_ik_vs_source0_rotation_radians=angle(direct['local'][i],integer[0]['local'][i]),
                source_baked_vs_native_rotation_radians=angle(baked['local'][i],local_native),
                source_integer0_to1_rotation_radians=angle(integer[0]['local'][i],integer[1]['local'][i])))
    if sha(source)!=author['candidate_sha256']or any(sha(PACKAGE/n)!=v for n,v in author['canonical_package_sha256'].items()):raise ValueError('Read-only diagnosis mutated source inputs')
    out.mkdir(parents=True)
    (out/'selected-interval.json').write_text(json.dumps(dict(pass_all=True,measurement_only=True,source_sha256=sha(source),helper_sha256=sha(Path(__file__)),rows=rows,source_saved=False,canonical165_unchanged=True),indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(measurement_complete=True,rows=len(rows),source_sha256=sha(source))))

if __name__=='__main__':main()
