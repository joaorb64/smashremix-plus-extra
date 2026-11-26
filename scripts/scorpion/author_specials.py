"""Fresh editable teleport-punch/flame-breath study; original Smash acting.

MK4 PS1 manual p25 names the moves, not these timings or imported animation.
Preserves the selected MK4 geometry/pixels, rig, all old Actions and spear source.
"""
import argparse
import json
import math
import os
from pathlib import Path
import struct
import sys

import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
sys.path.append(str(ROOT/'.venv/Lib/site-packages'))
from scripts.scorpion.source_contract import sha,scene_fingerprint,action_fingerprint,curves
from scripts.scorpion.pose import Posing,copy_pose,apply_pose,blend
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.rig import runtime_world_matrices

PACKAGE=ROOT/'extra_characters/Scorpion'
CONTRACTS={
    'USP_GROUND':(44,False,{'VANISH':12,'REAPPEAR':24,'PUNCH_ON':28,'PUNCH_OFF':32}),
    'USP_AIR':(44,False,{'VANISH':12,'REAPPEAR':24,'PUNCH_ON':28,'PUNCH_OFF':32}),
    'DSP_GROUND':(48,False,{'FLAME_BEGIN':12,'FLAME_LAST':24,'FLAME_END':36}),
    'DSP_AIR':(48,False,{'FLAME_BEGIN':12,'FLAME_LAST':24,'FLAME_END':36}),
    'FALL_SPECIAL':(40,True,{}),'LANDING_SPECIAL':(20,False,{})}


def flame_source(profile,size):
    """Explicit original low-poly fire prop, never a substitute fighter body."""
    scene=bpy.data.scenes.new('ScorpionFlameSource');conversion=Matrix(profile['authoring_to_runtime']).to_4x4();inverse=conversion.inverted()
    roles={}
    for role,color,length,radius in (('outer',(1,.18,.015,1),110,42),('core',(1,.82,.06,1),78,24)):
        vertices=[(-25,radius*math.cos(i*math.tau/8),radius*math.sin(i*math.tau/8)) for i in range(8)]+[(length,0,0),(-40,0,0)]
        # Same cloud is packed for the actual WP, with actor default size baked
        # exactly once. WP's ordinary optional Size multiplier stays separate.
        native=[tuple(round(c*size) for c in v) for v in vertices]
        faces=[(i,(i+1)%8,8) for i in range(8)]+[((i+1)%8,i,9) for i in range(8)]
        mesh=bpy.data.meshes.new('ScorpionFlame_'+role);mesh.from_pydata([tuple(inverse@Vector(v)) for v in native],[],faces);mesh.update()
        obj=bpy.data.objects.new('ScorpionFlame_'+role,mesh);scene.collection.objects.link(obj);obj['scorpion_flame_role']=role
        mat=bpy.data.materials.new('Scorpion_flame_'+role);mat.diffuse_color=color;mesh.materials.append(mat)
        roles[role]=dict(vertices=native,faces=faces,color=[round(v*255) for v in color])
    scene['source_note']='Original editable low-poly flame puff; actual matched WP geometry, no film/game FX extraction.'
    return roles


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,required=True)
    p.add_argument('--reference-dir',type=Path,help='Prove data-block retention-only rerun against an earlier candidate')
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=a.output_dir.resolve();target=folder/'scorpion-specials.blend'
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use the existing shared heavy lease')
    if target.exists():raise FileExistsError('Preserve the candidate; choose a fresh version')
    source=PACKAGE/'scorpion.blend';source_hash=sha(source);package_hashes={str(v.relative_to(PACKAGE)).replace('\\','/'):sha(v) for v in PACKAGE.rglob('*') if v.is_file()}
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];profile=load_profile(PACKAGE/'profile.json')
    before=scene_fingerprint();old={v.name:action_fingerprint(v) for v in bpy.data.actions}
    unused_materials=[m.name for m in bpy.data.materials if m.users==0 and not m.use_fake_user]
    bindings=json.loads((PACKAGE/'animation_sources.json').read_text())['bindings'];old_native={}
    for slot,record in bindings.items():
        native,report=export_action(profile,rig,bpy.data.actions[record['action']],loop=record['loop'])
        if native!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Baseline source/native spear mismatch: '+slot)
        old_native[slot]=dict(bytes=len(native),sha256=sha(PACKAGE/'animations'/f'{slot}.bin'))
    rig.animation_data.action=bpy.data.actions[bindings['NSP_GROUND']['action']]
    if rig.animation_data.action.slots:rig.animation_data.action_slot=rig.animation_data.action.slots[0]
    scene.frame_set(0);idle=copy_pose(rig);rig.animation_data.action=None;posing=Posing(rig,idle)
    feet={s:dict(head=list(rig.pose.bones['foot.'+s].head),rotation=list(posing.foot_rot[s])) for s in 'LR'}
    fall=posing.pose(air=.08,left=(.25,-.12,1.28),right=(-.28,-.10,1.24),lean=.03)
    fall_breath=posing.pose(air=.085,left=(.25,-.125,1.285),right=(-.28,-.105,1.245),lean=.035)
    keys={'FALL_SPECIAL':{0:fall,20:fall_breath,40:fall},'LANDING_SPECIAL':{0:posing.pose(crouch=.10,lean=.10),8:posing.pose(crouch=.035,lean=.04),20:idle}}
    for suffix,air in (('GROUND',0.),('AIR',.07)):
        crouch=.055 if not air else 0.
        charge=posing.pose(crouch=crouch,lean=-.04,air=air,left=(.22,-.18,1.33),right=(-.23,.02,1.31),yaw=-.08)
        transit=posing.pose(air=.16,crouch=0,lean=.12,left=(.17,-.18,1.30),right=(-.19,-.16,1.34),yaw=-.05)
        wind=posing.pose(air=.08,lean=-.035,left=(.25,-.10,1.27),right=(-.26,.05,1.34),yaw=.08)
        punch=posing.pose(air=.06,lean=.09,left=(.25,-.13,1.29),right=(-.18,-.53,1.43),yaw=-.09)
        follow=posing.pose(air=.07,lean=.07,left=(.25,-.12,1.28),right=(-.15,-.55,1.40),yaw=-.11)
        keys['USP_'+suffix]={0:idle,7:charge,12:transit,23:transit,24:wind,28:punch,32:follow,38:fall,44:fall}
        inhale=posing.pose(crouch=crouch,lean=-.065,head=-.03,left=(.28,-.10,1.18),right=(-.29,-.10,1.16))
        blow=posing.pose(crouch=crouch,lean=.10,head=.04,left=(.30,-.15,1.16),right=(-.31,-.16,1.14))
        blow2=posing.pose(crouch=crouch,lean=.105,head=.045,left=(.30,-.16,1.16),right=(-.31,-.17,1.14))
        keys['DSP_'+suffix]={0:idle,8:inhale,12:blow,18:blow2,24:blow,30:blow2,36:blow,42:posing.pose(lean=.035),48:idle}
    # Baking exact plants at each tick avoids interpolated-FK sole drift.
    visibility={o.name:o.hide_viewport for o in scene.objects if o.type=='MESH'}
    for n in visibility:bpy.data.objects[n].hide_viewport=True
    reports={}
    folder.mkdir(parents=True,exist_ok=True);(folder/'animations').mkdir(exist_ok=True)
    for slot,(duration,loop,markers) in CONTRACTS.items():
        action=bpy.data.actions.new('SCORPION_'+slot);action.use_fake_user=True
        times=sorted(keys[slot]);previous={}
        for frame in range(duration+1):
            low=max(t for t in times if t<=frame);high=min(t for t in times if t>=frame)
            t=0. if high==low else (frame-low)/(high-low);t=t*t*(3-2*t)
            rig.animation_data.action=None;scene.frame_set(frame);apply_pose(rig,blend(keys[slot][low],keys[slot][high],t))
            ground=slot.startswith('DSP_') or slot=='LANDING_SPECIAL' or slot=='USP_GROUND' and frame<12
            join=frame==0 and slot!='LANDING_SPECIAL' or frame==duration and (slot.startswith('DSP_') or slot=='LANDING_SPECIAL')
            if ground and not join:posing.plant_feet()
            rig.animation_data.action=action
            for joint in profile['joints']:
                if joint['index'] in profile['authoring']['immutable_joints']:continue
                b=rig.pose.bones[joint['name']]
                angles=b.matrix_basis.to_euler('XYZ',previous[b.name]) if b.name in previous else b.matrix_basis.to_euler('XYZ')
                b.rotation_euler=angles;previous[b.name]=angles.copy();b.keyframe_insert('rotation_euler',frame=frame,group=b.name)
                if joint['index'] in profile['authoring']['translation_joints']:b.keyframe_insert('location',frame=frame,group=b.name)
            rig.animation_data.action=None
        for curve in curves(action):
            for key in curve.keyframe_points:key.interpolation='LINEAR'
        for name,frame in markers.items():action.pose_markers.new(name).frame=frame
        data,report=export_action(profile,rig,action,loop=loop);report['markers']=markers
        (folder/'animations'/f'{slot}.bin').write_bytes(data);reports[slot]=report
    for n,state in visibility.items():bpy.data.objects[n].hide_viewport=state
    rig.animation_data.action=None;apply_pose(rig,idle)
    if scene_fingerprint()!=before or any(action_fingerprint(bpy.data.actions[n])!=v for n,v in old.items()):raise ValueError('An original source mesh/material/image/rig/Action changed')
    default_size=struct.unpack_from('>f',(PACKAGE/'main.bin').read_bytes(),profile['engine']['attribute_offset'])[0]
    conversion=Matrix(profile['authoring_to_runtime']).to_4x4();bind=runtime_world_matrices(profile);head=next(j for j in profile['joints'] if j['name']=='head')
    points=[]
    for obj in scene.objects:
        if obj.type!='MESH':continue
        groups={g.index:g.name for g in obj.vertex_groups}
        for v in obj.data.vertices:
            if any(groups[g.group]=='head' and g.weight==1 for g in v.groups):points.append(obj.matrix_world@v.co)
    if not points:raise ValueError('Actual selected source head must supply mouth calibration')
    low=Vector(tuple(min(v[i] for v in points) for i in range(3)));high=Vector(tuple(max(v[i] for v in points) for i in range(3)))
    mouth=Vector(((low.x+high.x)/2,low.y-.006,low.z+(high.z-low.z)*.35));local=bind[head['index']].inverted()@conversion@mouth
    geometry=flame_source(profile,default_size)
    # Blender otherwise purges four original unused palette data blocks at
    # save. Retain them explicitly instead of weakening asset preservation.
    for name in unused_materials:bpy.data.materials[name].use_fake_user=True
    scene['scorpion_special_study']='Original Smash teleport-punch recovery / finite flame breath; named moves from MK4 PS1 manual p25, no imported animations.'
    scene.frame_start=0;scene.frame_end=48;scene.frame_set(0);scene.render.fps=60
    bpy.ops.wm.save_as_mainfile(filepath=str(target))
    new_actions={slot:action_fingerprint(bpy.data.actions['SCORPION_'+slot]) for slot in reports};reference_proof=None
    if a.reference_dir:
        reference=a.reference_dir.resolve();prior=json.loads((reference/'authoring.json').read_text());previous_source=Path(prior['candidate'])
        if sha(previous_source)!=prior['candidate_sha256']:raise ValueError('Reference candidate changed')
        bpy.ops.wm.open_mainfile(filepath=str(previous_source),load_ui=False)
        for slot in reports:
            if action_fingerprint(bpy.data.actions['SCORPION_'+slot])!=new_actions[slot]:raise ValueError('Retention rerun changed source acting: '+slot)
            if (reference/'animations'/f'{slot}.bin').read_bytes()!=(folder/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Retention rerun changed packed clip: '+slot)
        reference_proof=dict(candidate_sha256=prior['candidate_sha256'],all_six_source_action_curves_and_native_bytes_exact=True,
            only_change='Retain original unused material data blocks via fake-user metadata; shader values/body/rig/motion unchanged')
    if sha(source)!=source_hash or any(sha(PACKAGE/n)!=v for n,v in package_hashes.items()):raise ValueError('Canonical source/package changed during study')
    result=dict(candidate=str(target),candidate_sha256=sha(target),baseline_scene_sha256=source_hash,profile_sha256=sha(PACKAGE/'profile.json'),
        canonical_package_sha256=package_hashes,preserved_assets=before,preserved_actions=old,old_native_clips_exact=old_native,animation_reports=reports,
        feet_reference=feet,default_actor_size=default_size,mouth=dict(engine_joint=head['engine_id'],local_native=list(local),source_bounds=[list(low),list(high)],method='Actual head front bound, lower35percent; visual calibration candidate'),
        flame_geometry=geometry,source_scene_unchanged=True,uninstalled=True,original_smash_acting=True,
        retained_original_unused_materials=unused_materials,new_action_fingerprints=new_actions,reference_equivalence=reference_proof,
        manual=dict(url='https://oldgamesdownload.com/wp-content/uploads/manuals/mortal-kombat-4_ps1_manual_en_o4j.pdf',pdf_sha256='9ed46002284144b772aaef94af8a2f40fb75438f1ca8048b0c15ec3c9d7e5929',printed_page=25,pdf_page=14,names=['Teleport Punch','Flame Breath']))
    (folder/'authoring.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(candidate=str(target),sha256=sha(target),old_actions=len(old),clips=list(reports),mouth_local=list(local),source_unchanged=True)))


if __name__=='__main__':main()
