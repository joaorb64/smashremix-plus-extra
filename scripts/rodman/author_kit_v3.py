"""Append five original kit Actions to a fresh copy of Rodman's saved source.

Blender stock dependencies only. Every old Action/asset and all54 canonical
physical inputs are checked before save and after reload. This does not install
or claim source/native geometry, visuals or new runtime acceptance.
"""
import argparse,hashlib,json,math,os,sys,traceback
from pathlib import Path
import bpy
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.rodman.kit_data import KIT,OLD_SOURCE,OLD_MANIFEST
from scripts.rodman.kit_pose_v3 import apply,guide_from_idle,pose
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action

PACKAGE=ROOT/'extra_characters/Rodman'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def canonical(value):return (json.dumps(value,sort_keys=True,separators=(',',':'))+'\n').encode('utf-8')
def digest(value):return hashlib.sha256(canonical(value)).hexdigest()
def curves(action):return list(action.fcurves) if action.is_action_legacy else [c for layer in action.layers for strip in layer.strips for bag in strip.channelbags for c in bag.fcurves]


def action_record(action):
    return dict(name=action.name,frame_range=list(action.frame_range),fake_user=action.use_fake_user,
        markers=[(m.name,m.frame) for m in action.pose_markers],properties={k:action[k] for k in action.keys()},
        curves=[[c.data_path,c.array_index,c.extrapolation,[[list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation,k.handle_left_type,k.handle_right_type] for k in c.keyframe_points]] for c in curves(action)])


def assets(rig):
    meshes=[]
    for o in sorted((o for o in bpy.data.objects if o.type=='MESH'),key=lambda o:o.name):
        m=o.data
        meshes.append(dict(name=o.name,data=m.name,object_matrix=[list(r) for r in o.matrix_world],vertices=[list(v.co) for v in m.vertices],faces=[(list(p.vertices),p.material_index) for p in m.polygons],uvs={u.name:[list(v.uv) for v in u.data] for u in m.uv_layers},
            weights=[[(o.vertex_groups[g.group].name,g.weight) for g in v.groups] for v in m.vertices],materials=[x.name if x else None for x in m.materials],modifiers=[(x.name,x.type,getattr(x,'object',None).name if getattr(x,'object',None) else None) for x in o.modifiers]))
    return dict(meshes=meshes,bones=[dict(name=b.name,parent=b.parent.name if b.parent else None,matrix=[list(r) for r in b.matrix_local],head=list(b.head_local),tail=list(b.tail_local)) for b in rig.data.bones],
        images=[dict(name=i.name,size=list(i.size),packed_sha256=hashlib.sha256(bytes(i.packed_file.data)).hexdigest() if i.packed_file else None,filepath=i.filepath,colorspace=i.colorspace_settings.name) for i in sorted(bpy.data.images,key=lambda i:i.name)],
        materials=[dict(name=m.name,use_nodes=m.use_nodes,diffuse=list(m.diffuse_color),nodes=[(n.name,n.bl_idname,getattr(n,'image',None).name if getattr(n,'image',None) else None) for n in m.node_tree.nodes] if m.use_nodes else []) for m in sorted(bpy.data.materials,key=lambda m:m.name)])


def sample(rig,action,tick):
    rig.animation_data.action=None
    for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
    rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
    bpy.context.scene.frame_set(math.floor(tick),subframe=tick%1);bpy.context.view_layer.update()
    value={b.name:b.matrix_basis.copy() for b in rig.pose.bones};rig.animation_data.action=None;return value


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--reference',type=Path,required=True);p.add_argument('--prior-study',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output_dir.resolve()
    if out.exists():raise FileExistsError('Fresh ignored candidate required; preserve every attempt')
    out.mkdir(parents=True);result=dict(pass_all=False,installed=False,source_game_motion_imported=False)
    def save():(out/'authoring.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        reference=json.loads(a.reference.read_text(encoding='utf-8'));baseline=reference['all_old_physical_inputs_RAW']
        if not reference['pass_all'] or len(baseline)!=54 or sha(PACKAGE/'rodman.blend')!=OLD_SOURCE or sha(PACKAGE/'source-manifest.json')!=OLD_MANIFEST or any(sha(PACKAGE/n)!=h for n,h in baseline.items()):raise ValueError('Own measured corrected54-input baseline required')
        prior=json.loads((a.prior_study/'authoring.json').read_text(encoding='utf-8'));prior_source=Path(prior['candidate'])
        if not prior['pass_all'] or prior['candidate_sha256']!='8bd500e244aab6f528e47d13c5830f3875fc371f3956a87423ca12942c38d573' or sha(prior_source)!=prior['candidate_sha256'] or sha(a.prior_study/'authoring.json')!='397f0a111bfca64448f3117d1ef5d69b5eb999f484e6802fd54eaa393c48124b':raise ValueError('Exact geometry-rejected V2 reference required')
        if any(sha(a.prior_study/'animations'/(slot+'.bin'))!=prior['new_animation_reports'][slot]['report']['sha256'] for slot in KIT):raise ValueError('Actual V2 native reference bytes changed')
        bpy.ops.wm.open_mainfile(filepath=str(prior_source),load_ui=False)
        left_paths={f'pose.bones["{n}.L"].rotation_euler' for n in ('upper_arm','forearm')}
        def nonleft_record(action):
            record=action_record(action);record['curves']=[c for c in record['curves'] if c[0] not in left_paths];return digest(record)
        protected_new={slot:nonleft_record(bpy.data.actions[row['action']]) for slot,row in KIT.items()};prior_tracks={slot:decode_tracks((a.prior_study/'animations'/(slot+'.bin')).read_bytes(),26) for slot in KIT}
        source=PACKAGE/'rodman.blend';bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];profile=load_profile(PACKAGE/'profile.json')
        before_assets=digest(assets(rig));old_actions={x.name:digest(action_record(x)) for x in bpy.data.actions};bindings=json.loads((PACKAGE/'animation_sources.json').read_text(encoding='utf-8'))['bindings']
        if any(row['action'] in old_actions for row in KIT.values()):raise ValueError('Do not replace any existing source Action')
        old_native={}
        for slot,row in bindings.items():
            data,_=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
            if data!=(PACKAGE/'animations'/(slot+'.bin')).read_bytes():raise ValueError('Old source/native clip changed: '+slot)
            old_native[slot]=hashlib.sha256(data).hexdigest()
        idle=sample(rig,bpy.data.actions[bindings['IDLE']['action']],0);guide=guide_from_idle(rig,idle,profile);rows=[];new_reports={};keyed_error=0.;new_names={}
        for slot,tuning in KIT.items():
            action=bpy.data.actions.new(tuning['action']);action.use_fake_user=True;action['original_design']='Original Smash basketball box-out/check/shove; no extracted Hangtime3D motion'
            rig.animation_data.action=None;poses=[]
            for tick in range(tuning['duration']+1):
                bpy.context.scene.frame_set(tick);row=pose(rig,idle,guide,slot,tick);poses.append({b.name:b.matrix_basis.copy() for b in rig.pose.bones});rows.append(dict(slot=slot,tick=tick,**row))
            rig.animation_data.action=action;previous={}
            for tick,values in enumerate(poses):
                bpy.context.scene.frame_set(tick)
                for b in rig.pose.bones:b.matrix_basis=values[b.name]
                for joint in profile['joints']:
                    if joint['index'] in profile['authoring']['immutable_joints']:continue
                    b=rig.pose.bones[joint['name']];b.rotation_mode='XYZ';b.rotation_euler=b.matrix_basis.to_euler('XYZ',previous[b.name]) if b.name in previous else b.matrix_basis.to_euler('XYZ');previous[b.name]=b.rotation_euler.copy();b.keyframe_insert('rotation_euler',frame=tick,group=b.name)
                    if joint['index'] in profile['authoring']['translation_joints']:b.keyframe_insert('location',frame=tick,group=b.name)
            for marker,tick in tuning['markers'].items():action.pose_markers.new(marker).frame=tick
            for c in curves(action):
                for k in c.keyframe_points:k.interpolation='LINEAR'
            action.update_tag()
            for tick,expected in enumerate(poses):
                actual=sample(rig,action,tick);error=max(abs(actual[n][r][c]-m[r][c]) for n,m in expected.items() for r in range(4) for c in range(4));keyed_error=max(keyed_error,error)
                if error>2e-5:raise ValueError('Actual keyed source differs from solved original pose: '+str((slot,tick,error)))
            for tick in (0,tuning['duration']):
                endpoint=sample(rig,action,tick)
                if max(abs(endpoint[n][r][c]-m[r][c]) for n,m in idle.items() for r in range(4) for c in range(4))>2e-5:raise ValueError('New source endpoint differs from actual owned Idle0')
            data,detail=export_action(profile,rig,action,loop=False);(out/'animations').mkdir(exist_ok=True);(out/'animations'/(slot+'.bin')).write_bytes(data);new_reports[slot]=dict(report=detail,markers=[(m.name,m.frame) for m in action.pose_markers]);new_names[slot]=action.name
        if digest(assets(rig))!=before_assets or any(digest(action_record(bpy.data.actions[n]))!=h for n,h in old_actions.items()):raise ValueError('An old source asset or Action changed')
        apply(rig,idle);bpy.context.scene.frame_set(0);bpy.context.scene['rodman_kit_study']='Original quiet44-tick box-out brace and finite left/right/two-hand jab chain; no armor, new projectile or motion extraction'
        destination=out/'rodman-kit.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(destination),relative_remap=False);candidate_sha=sha(destination)
        bpy.ops.wm.open_mainfile(filepath=str(destination),load_ui=False);rig=bpy.data.objects['HumanoidRig']
        if digest(assets(rig))!=before_assets or any(digest(action_record(bpy.data.actions[n]))!=h for n,h in old_actions.items()):raise ValueError('Saved reload changed an original asset/Action')
        for slot,row in bindings.items():
            data,_=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
            if hashlib.sha256(data).hexdigest()!=old_native[slot]:raise ValueError('Reloaded original native BIN differs: '+slot)
        for slot,name in new_names.items():
            data,_=export_action(profile,rig,bpy.data.actions[name],loop=False)
            if data!=(out/'animations'/(slot+'.bin')).read_bytes():raise ValueError('Reloaded new native BIN differs: '+slot)
        nonleft_channel_rows=0
        for slot,row in KIT.items():
            if nonleft_record(bpy.data.actions[row['action']])!=protected_new[slot]:raise ValueError('A non-left curve/key/marker in a new Action changed: '+slot)
            current=decode_tracks((out/'animations'/(slot+'.bin')).read_bytes(),26)
            for step in range(row['duration']*4+1):
                tick=step/4
                for joint in range(26):
                    if joint in (4,5):continue
                    actual=unpack_pose(current[joint].sample(tick));expected=unpack_pose(prior_tracks[slot][joint].sample(tick));nonleft_channel_rows+=1
                    if actual!=expected:raise ValueError('A non-left decoded channel changed: '+str((slot,tick,joint,expected,actual)))
        if any(sha(PACKAGE/n)!=h for n,h in baseline.items()) or sha(destination)!=candidate_sha:raise ValueError('Author touched canonical inputs or saved source after readback')
        result.update(pass_all=True,source_sha256=OLD_SOURCE,candidate=str(destination),candidate_sha256=candidate_sha,reference_sha256=sha(a.reference),canonical54_RAW=baseline,all_old_source_assets_sha256=before_assets,preserved_actions=old_actions,old_source_Action_count=len(old_actions),new_source_Action_count=len(bpy.data.actions),preserved7_native=old_native,new_action_names=new_names,new_actions={n:digest(action_record(bpy.data.actions[n])) for n in new_names.values()},new_animation_reports=new_reports,new_source_rows=rows,maximum_keyed_matrix_error=keyed_error,save_reload_and_all12_reexports_passed=True,
            actual_arm_guide={side:dict(actual_Idle_pole_magnitude_m=g['actual_Idle_pole_magnitude_m'],authored_fallback_pole_used=g['authored_fallback_pole_used'],selected_normalized_pole_authoring=list(g['pole']),reference=('Actual Idle source-X/native-negative-Y left hinge; explicit whole-chain upper aim/roll reported per key' if side=='L' else 'Actual Idle right arm minimum-swing transport'),native_hinge_axis=g.get('native_hinge_axis'),source_hinge_axis=g.get('source_hinge_axis'),prior_fallback_pole_not_used=g.get('prior_fallback_pole_used',False)) for side,g in guide['arms'].items()},
            helper_sha256=sha(__file__),prior_V2_source_sha256=prior['candidate_sha256'],all_nonleft_new_source_curves_and_decoded_channels_exact=True,protected_nonleft_quarter_channel_rows=nonleft_channel_rows,live_gameplay_verified=False,boundaries=['Source poses/native sample exports only; quarter mesh/floor/sole/hurt/contact/join audit pending','All old54 physical files/selected art/native rig/all source Actions/seven native clips preserved','No original pass/dunk runtime or post-SetAir jump fix altered; no canonical install','Five original authored clips, no source-game skeletal motion/audio or new runtime acceptance'])
        save();print(json.dumps({k:v for k,v in result.items() if k in ('pass_all','candidate','candidate_sha256','old_source_Action_count','new_source_Action_count','new_action_names','maximum_keyed_matrix_error','save_reload_and_all12_reexports_passed')}))
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
