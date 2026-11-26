"""Make a separately named, ignored classic-rest feasibility candidate only.

Never installs or writes canonical scene/profile. Native IDs, hierarchy, setup,
locked/compatibility joints, bindings and Action timing remain unchanged. The
candidate transports existing local angular motion onto measured classic rest
axes; a full inherited-resource retarget remains separate pending work.
"""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import LONG_BONES,expected_bone_matrices
from scripts.blitz_humanoid.export_animation import export_action
from scripts.drmundo.fit_classic_source import action_snapshot,main as fit_source


def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def local(bind):
    x,y,z=bind['rotation_radians']
    return Matrix.Translation(bind['translation'])@Matrix.Rotation(z,4,'Z')@Matrix.Rotation(y,4,'Y')@Matrix.Rotation(x,4,'X')@Matrix.Diagonal((*bind['scale'],1))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('source','textures','output-dir','inherited-poses'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--surface-recipe',choices=('original','cut-collars','cut-collars-v3','cut-collars-v4'),default='original')
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=args.output_dir.resolve()
    if not folder.is_relative_to((ROOT/'artifacts/drmundo').resolve()):raise ValueError('Feasibility output must remain ignored under artifacts/drmundo')
    if folder.exists():raise FileExistsError('Use a fresh separately named candidate directory')
    source_scene=Path(bpy.data.filepath).resolve();canonical=ROOT/'extra_characters/DrMundo/drmundo.blend'
    profile_path=ROOT/'extra_characters/DrMundo/profile.json';scene_hash=digest(canonical);profile_hash=digest(profile_path)
    if source_scene!=canonical.resolve():raise ValueError('Start from preserved canonical source, never a rejected fitted derivative')
    profile=load_profile(profile_path);proposal=copy.deepcopy(profile);rig=bpy.data.objects['HumanoidRig']
    actions_before=action_snapshot();old_native={a.name:export_action(profile,rig,a,loop=a.name=='DRMUNDO_IDLE')[0] for a in bpy.data.actions}
    rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    bpy.context.scene.frame_set(0);old={b.name:b.matrix_local.copy() for b in rig.data.bones}
    # Measured source influence/position anatomy; SKL unavailable. Units are
    # original source centimeters with sourceY up and sourceZ forward.
    markers={'pelvis':(0,95,10),'spine':(0,132,10),'neck':(0,174,27),'head':(0,195,35)}
    for side,sign in (('L',1),('R',-1)):
        for base,point in {'shoulder':(53,153,0),'upper_arm':(53,153,0),'forearm':(80,108,0),
                'hand':(99,64,0),'hip':(17,63,17),'thigh':(17,63,17),'shin':(17,35,15),
                'ankle':(20,12,8),'foot':(20,12,8)}.items():markers[base+'.'+side]=(point[0]*sign,point[1],point[2])
        if args.surface_recipe in ('cut-collars-v3','cut-collars-v4'):
            for base in ('ankle','foot'):markers[base+'.'+side]=(sign*17,32,15)
    positions={name:Vector((x*.01,-z*.01,y*.01)) for name,(x,y,z) in markers.items()}
    desired={};following={'upper_arm':'forearm','forearm':'hand','thigh':'shin','shin':'foot'}
    for joint in profile['joints']:
        name=joint['name'];parent=joint['parent'];matrix=old[name].copy()
        if name in positions:matrix.translation=positions[name]
        elif parent is not None:
            parent_name=profile['joints'][parent]['name'];matrix=desired[parent_name]@old[parent_name].inverted()@matrix
        base=name.split('.')[0]
        if base in following:
            child=following[base]+'.'+name[-1];before=old[child].translation-old[name].translation
            after=positions[child]-positions[name]
            rotation=before.normalized().rotation_difference(after.normalized())@old[name].to_quaternion()
            matrix=Matrix.LocRotScale(matrix.translation,rotation,(1,1,1))
        desired[name]=matrix
    conversion=Matrix(profile['authoring_to_runtime']).to_4x4();native_world=[]
    for joint in proposal['joints']:
        name=joint['name'];matrix=desired[name];rotation=conversion.to_quaternion()@matrix.to_quaternion()
        if name.startswith(LONG_BONES):rotation=rotation@Matrix.Rotation(math.pi/2,3,'Z').to_quaternion()
        world=Matrix.LocRotScale(conversion@matrix.translation,rotation,(1,1,1))
        parent=joint['parent'];native_world.append(world);relative=world if parent is None else native_world[parent].inverted()@world
        position,rotation,scale=relative.decompose()
        joint['bind_local']=dict(translation=list(position),rotation_radians=list(rotation.to_euler('XYZ')),scale=[1,1,1])
    # Everything outside these explicit rest transforms is byte-structure equal.
    check=copy.deepcopy(proposal)
    for a,b in zip(check['joints'],profile['joints']):a['bind_local']=copy.deepcopy(b['bind_local'])
    if check!=profile:raise ValueError('Candidate changed native ABI beyond rest transforms')
    bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
    bpy.ops.object.mode_set(mode='EDIT')
    for name,matrix in desired.items():rig.data.edit_bones[name].matrix=matrix
    bpy.ops.object.mode_set(mode='OBJECT');bpy.context.view_layer.update()
    expected=expected_bone_matrices(proposal)
    error=max(abs(rig.data.bones[j['name']].matrix_local[r][c]-expected[j['index']][r][c])
              for j in proposal['joints'] for r in range(4) for c in range(4))
    if error>2e-5:raise ValueError('Candidate rig/profile disagree: '+str(error))
    if action_snapshot()!=actions_before:raise ValueError('Original editable Actions changed during rest transport')
    new_native={a.name:export_action(proposal,rig,a,loop=a.name=='DRMUNDO_IDLE')[0] for a in bpy.data.actions}
    rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    bpy.context.scene.frame_set(0);folder.mkdir(parents=True)
    candidate_profile=folder/'classic-rest-proposal-profile.json';candidate_profile.write_text(json.dumps(proposal,indent=2)+'\n')
    (folder/'original-profile.json').write_bytes(profile_path.read_bytes())
    intermediate=folder/'classic-rest-only.blend';bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(intermediate))
    poses=json.loads(args.inherited_poses.read_text());retarget=copy.deepcopy(poses)
    for clip in retarget['clips'].values():
        for sample in clip['samples']:
            transformed=[]
            for joint,old_joint,trs in zip(proposal['joints'],profile['joints'],sample['local_trs']):
                old_rest=local(old_joint['bind_local']);new_rest=local(joint['bind_local'])
                rx,ry,rz,tx,ty,tz,sx,sy,sz=trs;rotation=(Matrix.Rotation(rz,3,'Z')@Matrix.Rotation(ry,3,'Y')@Matrix.Rotation(rx,3,'X')).to_quaternion()
                rotation=new_rest.to_quaternion()@old_rest.to_quaternion().inverted()@rotation
                factor=new_rest.translation.length/old_rest.translation.length if old_rest.translation.length>1e-6 else 1
                position=new_rest.translation+(Vector((tx,ty,tz))-old_rest.translation)*factor
                transformed.append([*rotation.to_euler('XYZ'),*position,sx,sy,sz])
            sample['local_trs']=transformed
    retarget.update(retargeted=True,source='feasibility retarget of actual packed clips: same local angular deltas, rest-relative translations scaled per segment; native timing unchanged',
        original_profile_sha256=profile_hash,profile_sha256=digest(candidate_profile))
    (folder/'retargeted-inherited-poses.json').write_text(json.dumps(retarget,indent=2)+'\n')
    saved_argv=sys.argv
    try:
        sys.argv=['blender','--','--source',str(args.source),'--textures',str(args.textures),
            '--output',str(folder/'classic-rest-feasibility.blend'),'--evidence-dir',str(folder/'fit-evidence'),
            '--fit-mode',{'original':'calibrated-rest','cut-collars':'calibrated-seams','cut-collars-v3':'calibrated-seams-v3','cut-collars-v4':'calibrated-seams-v4'}[args.surface_recipe],
            '--profile',str(candidate_profile)]
        fit_source()
    finally:sys.argv=saved_argv
    if digest(canonical)!=scene_hash or digest(profile_path)!=profile_hash:raise ValueError('Canonical scene/profile changed')
    report=dict(status='separately_named_ignored_feasibility_only_not_installed',canonical_scene_sha256=scene_hash,
        canonical_profile_sha256=profile_hash,candidate_profile_sha256=digest(candidate_profile),
        candidate_scene_sha256=digest(folder/'classic-rest-feasibility.blend'),native_engine_abi_preserved_except_rest_transforms=True,
        all_original_editable_actions_preserved=True,rig_profile_matrix_error=error,source_calibration_markers=markers,
        surface_recipe=args.surface_recipe,
        original_native_actions_sha256={n:hashlib.sha256(d).hexdigest() for n,d in old_native.items()},
        retargeted_native_actions_sha256={n:hashlib.sha256(d).hexdigest() for n,d in new_native.items()},
        retarget_contract='6 existing editable Actions keep curves/markers/durations; local angular motion transported by changed rest axes. Four actual inherited clips transport local angular deltas and scale rest-relative translations.',
        remaining_inherited_scope=dict(parameter_rows=214,valid_routes=204,unique_original_motion_resources=152,
            full_retarget_installed=False,menu_entry_items_hidden_root_review_required=True),live_gameplay_verified=False)
    (folder/'rest-proposal.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))


if __name__=='__main__':main()
