"""Source-only four original hurley/spear A Actions and one original prop.

Preserves all actual23 saved Actions/12 actor BINs/current35 inputs and every
existing actor/prop/rig/material/corner-color asset. No canonical installation.
"""
import argparse,hashlib,json,math,os,sys,traceback
from pathlib import Path
from contextlib import contextmanager
import bpy
from mathutils import Matrix,Vector,Quaternion
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.cu_chulainn import inspect_weapon_source as inspect
from scripts.cu_chulainn.hurley_data import STUDY,HURLEY_MESH,INSPECTION_SHA256,SOURCE_SHA256,validate_native_reference
from scripts.cu_chulainn.hurley_pose import guide_from_idle,pose
from scripts.cu_chulainn.hurley_prop import create,append_native
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action,_curves
from scripts.blitz_humanoid.export_model import collect_triangles
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def plain(v):
    if isinstance(v,(Vector,Quaternion)):return list(v)
    if isinstance(v,Matrix):return[list(r)for r in v]
    if isinstance(v,dict):return{k:plain(x)for k,x in v.items()}
    if isinstance(v,(list,tuple)):return[plain(x)for x in v]
    return v
RETENTION_HOLDER='CuChulainnSourceMaterialRetention'
RETENTION_MESH=RETENTION_HOLDER+'Geometry'
MATERIAL_DIAGNOSIS='972e762230b29fdf6388df398cd07f5219027ca766f8f66eca4f71d809fcfa36'

def original_material_flags():return{m.name:dict(use_fake_user=m.use_fake_user,use_nodes=m.use_nodes)for m in bpy.data.materials}

def create_retention_holder(material_names):
    if RETENTION_HOLDER in bpy.data.objects or RETENTION_MESH in bpy.data.meshes:raise ValueError('Never replace an existing source object/mesh')
    mesh=bpy.data.meshes.new(RETENTION_MESH);obj=bpy.data.objects.new(RETENTION_HOLDER,mesh);bpy.context.scene.collection.objects.link(obj)
    for name in material_names:mesh.materials.append(bpy.data.materials[name])
    obj.hide_render=True;obj.hide_viewport=True;obj['source_purpose']='Zero-geometry references retain every original material across SaveAs; no rendered/exported geometry'
    return dict(object=RETENTION_HOLDER,mesh=RETENTION_MESH,vertices=0,edges=0,faces=0,original_material_names=material_names,hidden=True,old_material_flags_modified=False)

def validate_retention_holder(record,material_records,flags):
    obj=bpy.data.objects.get(RETENTION_HOLDER)
    if obj is None or obj.type!='MESH'or obj.data.name!=RETENTION_MESH or len(obj.data.vertices)or len(obj.data.edges)or len(obj.data.polygons)or list(obj.modifiers)or obj.parent or obj.animation_data or not obj.hide_render or not obj.hide_viewport or[m.name for m in obj.data.materials]!=record['original_material_names']:raise ValueError('Only the exact declared hidden zero-geometry material holder is allowed')
    actual={r['name']:r for r in inspect.assets()['materials']}
    if inspect.digest(actual)!=inspect.digest(material_records) or original_material_flags()!=flags:raise ValueError('All original material names/contents/flags must remain exact; no fake-user or node rebase')

def old_assets_only(snapshot):
    # Exactly the new prop and verified empty retention holder are declared.
    # All original material records stay in the comparison; no generic ignore.
    return{kind:[r for r in rows if not(kind in('objects','meshes')and r['name']in(HURLEY_MESH,RETENTION_HOLDER))]for kind,rows in snapshot.items()}
@contextmanager
def only_new_prop():
    detached=[]
    try:
        for obj in list(bpy.context.scene.objects):
            if obj.type=='MESH'and obj.name!=HURLEY_MESH:
                for c in list(obj.users_collection):c.objects.unlink(obj);detached.append((c,obj))
        yield
    finally:
        for c,obj in detached:c.objects.link(obj)
def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--inspection',type=Path,required=True);p.add_argument('--inventory',type=Path,required=True);p.add_argument('--source-review',type=Path,required=True);p.add_argument('--review-sha256',required=True);p.add_argument('--material-diagnosis',type=Path,required=True);p.add_argument('--failed-study',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output_dir.resolve()
    if out.exists():raise FileExistsError('Preserve every source-authoring attempt')
    out.mkdir(parents=True);result=dict(pass_all=False,installed=False,new_native_gameplay_or_reflection_acceptance=False,source_game_motion_imported=False)
    def save():(out/'authoring.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        measured=read(a.inspection);inventory=read(a.inventory);review=read(a.source_review);validate_native_reference(inventory);package=inspect.PACKAGE;source=package/'cu_chulainn.blend';baseline=measured['all35_RAW']
        if sha(a.inspection)!=INSPECTION_SHA256 or sha(a.inventory)!=measured['inventory_sha256']or sha(a.source_review)!=a.review_sha256 or len(a.review_sha256)!=64 or not measured['source_inventory_passed']or measured['actual_source_Action_count']!=23 or measured['source_sha256']!=SOURCE_SHA256 or sha(source)!=SOURCE_SHA256 or any(sha(package/n)!=h for n,h in baseline.items()):raise ValueError('Exact measured actual23/12/current35/source-reviewed actor required')
        # The coordinator supplies one exact observed review, not a substitute
        # model or an inferred acceptance from the older compiled build.
        if SOURCE_SHA256 not in json.dumps(review):raise ValueError('Source review must identify this exact current actor')
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene;profile=load_profile(package/'profile.json');old=measured['all_actual_Actions'];assets=measured['all_source_assets_sha256']
        if {x.name:inspect.digest(inspect.action_record(x))for x in bpy.data.actions}!=old or inspect.digest(inspect.assets())!=assets:raise ValueError('Actual saved source assets/all23 Actions changed')
        diagnosis=read(a.material_diagnosis)
        if sha(a.material_diagnosis)!=MATERIAL_DIAGNOSIS or not diagnosis['measurement_completed']or len(diagnosis['missing_original_material_names'])!=44 or diagnosis['changed_retained_material_names']or not diagnosis['missing_materials_originally_zero_users']or diagnosis['added_material_names']:raise ValueError('Exact completed by-name material-loss diagnosis is required')
        material_records={r['name']:r for r in inspect.assets()['materials']};material_flags=original_material_flags();material_names=sorted(material_records)
        if inspect.digest(material_records)!=inspect.digest(diagnosis['original_material_records'])or len(material_names)!=diagnosis['actual_original_material_count']:raise ValueError('Original source material records differ from the measured82 originals')
        retention=create_retention_holder(material_names);validate_retention_holder(retention,material_records,material_flags)
        original_action=rig.animation_data.action;original_slot=rig.animation_data.action_slot;original_frame=(scene.frame_current,scene.frame_subframe);original_basis={b.name:b.matrix_basis.copy()for b in rig.pose.bones};scene_props={k:inspect.plain(scene[k])for k in scene.keys()};idle={n:Matrix(m)for n,m in measured['source_Idle_samples']['0']['basis'].items()};guide=guide_from_idle(rig,idle)
        if any(row['action']in bpy.data.actions for row in STUDY.values())or HURLEY_MESH in bpy.data.objects or any(rig.pose.bones[j['name']].rotation_mode!='XYZ'for j in profile['joints']):raise ValueError('Do not overwrite source Actions/prop or change original rig rotation modes')
        original_native={}
        def verify_old_native():
            for slot,row in measured['actor12_native_reexports'].items():
                data,report=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['report']['loop'])
                if data!=(package/'animations'/(slot+'.bin')).read_bytes()or hashlib.sha256(data).hexdigest()!=row['sha256']:raise ValueError('A protected old actor source reexport changed: '+slot)
                original_native[slot]=row['sha256']
        verify_old_native();prop,prop_record=create(rig,guide['hand_world']);reports={};rows=[];maximum_keyed=0.;epsilon_rows=[]
        for slot in STUDY:
            pose(rig,idle,guide,slot,1e-4);error=max(abs(rig.pose.bones[n].matrix_basis[r][c]-m[r][c])for n,m in idle.items()for r in range(4)for c in range(4))
            if error>1e-3:raise ValueError('Rest-relative right-arm construction has an epsilon roll discontinuity: '+str((slot,error)))
            epsilon_rows.append(dict(slot=slot,tick=.0001,maximum_Idle_basis_component_error=error,left_arm_IK_or_fallback_used=False))
        for slot,tuning in STUDY.items():
            action=bpy.data.actions.new(tuning['action']);action.use_fake_user=True;action['original_design']=tuning['design'];poses=[]
            for tick in range(tuning['duration']+1):
                scene.frame_set(tick);detail=pose(rig,idle,guide,slot,tick);poses.append({b.name:b.matrix_basis.copy()for b in rig.pose.bones});rows.append(dict(slot=slot,tick=tick,**detail))
            rig.animation_data.action=action;previous={}
            for tick,bases in enumerate(poses):
                scene.frame_set(tick)
                for j in profile['joints']:
                    b=rig.pose.bones[j['name']];location,q,scale=bases[b.name].decompose();e=q.to_euler('XYZ')if b.name not in previous else q.to_euler('XYZ',previous[b.name]);previous[b.name]=e.copy();b.rotation_euler=e;b.scale=scale
                    if j['index']in profile['authoring']['translation_joints']:b.location=location;b.keyframe_insert('location',frame=tick,group=b.name)
                    b.keyframe_insert('rotation_euler',frame=tick,group=b.name);b.keyframe_insert('scale',frame=tick,group=b.name)
            for curve in _curves(action):
                for key in curve.keyframe_points:key.interpolation='LINEAR'
            for name,tick in tuning['markers'].items():action.pose_markers.new(name).frame=tick
            action.update_tag()
            for tick,expected in enumerate(poses):
                rig.animation_data.action=None
                for b in rig.pose.bones:b.matrix_basis=idle[b.name]
                rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];scene.frame_set(tick);bpy.context.view_layer.update();error=max(abs(rig.pose.bones[n].matrix_basis[r][c]-m[r][c])for n,m in expected.items()for r in range(4)for c in range(4));maximum_keyed=max(maximum_keyed,error)
                if error>2e-5:raise ValueError('Actual keyed source differs from measured construction: '+str((slot,tick,error)))
            data,report=export_action(profile,rig,action,loop=False);target=out/'animations'/(slot+'.bin');target.parent.mkdir(exist_ok=True);target.write_bytes(data)
            if report['duration_ticks']!=tuning['duration']or report['loop']or report['source_fps']!=60:raise ValueError('Actual own30/40 source clocks must remain exact')
            if data!=(a.failed_study/'animations'/(slot+'.bin')).read_bytes():raise ValueError('Material retention must not change any first-attempt new animation bytes: '+slot)
            reports[slot]=dict(action=action.name,report=report,markers=[[m.name,m.frame]for m in action.pose_markers],sha256=sha(target),proposed_native_flags=tuning['flags'])
        with only_new_prop():triangles=collect_triangles(profile,rig)
        if any(t['joint']!=12 or 'texture'in t for t in triangles):raise ValueError('Original hurley must be opaque flat source right-hand geometry only')
        flat=[[(tuple(round(v)for v in p),tuple(t['color']))for p in t['vertices']]for t in triangles];manifest=read(package/'source-manifest.json');candidate_model,model_report=append_native(profile,(package/'character.bin').read_bytes(),flat,manifest['props']['variants']['hand_empty']['display']);(out/'character-with-hurley.bin').write_bytes(candidate_model)
        if candidate_model!=(a.failed_study/'character-with-hurley.bin').read_bytes():raise ValueError('Material-only retention must preserve the first-attempt source prop/model bytes exactly')
        validate_retention_holder(retention,material_records,material_flags)
        rig.animation_data.action=None
        for b in rig.pose.bones:b.matrix_basis=original_basis[b.name]
        rig.animation_data.action=original_action
        if original_action is not None:rig.animation_data.action_slot=original_slot
        scene.frame_set(original_frame[0],subframe=original_frame[1]);bpy.context.view_layer.update()
        if inspect.digest(old_assets_only(inspect.assets()))!=assets or any(inspect.digest(inspect.action_record(bpy.data.actions[n]))!=h for n,h in old.items())or {k:inspect.plain(scene[k])for k in scene.keys()}!=scene_props:raise ValueError('Original actor/props/rig/colors/materials/scene/all23 Actions changed')
        scene['cu_original_hurley_source_study']=json.dumps(dict(original_source_sha256=SOURCE_SHA256,source_inspection_sha256=INSPECTION_SHA256,right_arm_source_guide=plain(guide),left_degenerate_pole_not_solved=True,design='Original finite hurley heights and spear-up A study; not extracted game motions',new_prop=prop_record,new_native_model=model_report),sort_keys=True);destination=out/'cu-chulainn-hurley.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(destination),relative_remap=False);saved=sha(destination);bpy.ops.wm.open_mainfile(filepath=str(destination),load_ui=False);rig=bpy.data.objects['HumanoidRig']
        if len(bpy.data.actions)!=len(old)+4 or inspect.digest(old_assets_only(inspect.assets()))!=assets or any(inspect.digest(inspect.action_record(bpy.data.actions[n]))!=h for n,h in old.items()):raise ValueError('Saved source changed original23/assets or new four-Action count')
        validate_retention_holder(retention,material_records,material_flags)
        verify_old_native()
        for slot,row in reports.items():
            data,report=export_action(profile,rig,bpy.data.actions[row['action']],loop=False)
            if data!=(out/'animations'/(slot+'.bin')).read_bytes():raise ValueError('Saved new Action reexport differs')
        with only_new_prop():again=collect_triangles(profile,rig)
        packed=[[(tuple(round(v)for v in p),tuple(t['color']))for p in t['vertices']]for t in again];repeated_model,repeated_report=append_native(profile,(package/'character.bin').read_bytes(),packed,manifest['props']['variants']['hand_empty']['display'])
        if repeated_model!=candidate_model or repeated_report!=model_report or sha(destination)!=saved or any(sha(package/n)!=h for n,h in baseline.items()):raise ValueError('Saved source/native prop export or protected35 changed')
        result.update(pass_all=True,schema='cu-original-hurley-source-author-v3',material_name_diagnosis_sha256=MATERIAL_DIAGNOSIS,material_retention_holder=retention,all_original_material_flags_and_records_exact=True,all_first_attempt4_new_native_and_prop_model_bytes_exact=True,candidate=str(destination),candidate_sha256=saved,original_source_sha256=SOURCE_SHA256,source_inspection_sha256=INSPECTION_SHA256,source_review_sha256=sha(a.source_review),actual_old_Action_count=len(old),actual_total_source_Action_count=len(bpy.data.actions),old23_actions=old,new4_actions={row['action']:inspect.digest(inspect.action_record(bpy.data.actions[row['action']]))for row in reports.values()},old_source_assets_sha256=assets,baseline35_RAW=baseline,old12_native_SHA256=original_native,new_animation_reports=reports,actual_prop=prop_record,native_prop_model=model_report,source_construction_rows=rows,epsilon_rest_relative_roll_controls=epsilon_rows,maximum_actual_keyed_basis_error=maximum_keyed,guide=plain(guide),left_arm_IK_or_fallback_used=False,helper_sha256=sha(__file__),save_reload_source_and_reexports_passed=True,geometry_source_native_2_and_visual_review_pending=True,boundaries=['Original prop/four source Actions only; no new reflector/contact/native runtime installation or acceptance','All23 source Actions/12 actor BINs/selected body/colors/rig/props/all82 original materials/35 inputs preserved; new hidden zero-geometry material holder is explicitly recorded','Only exact old native internal-chain next words may change in derived appended model; all old pointer destinations/nonpointer bytes remain exact','Source neutral endpoints use original Idle; visible weapon phase must be reviewed source+packed before matched binding; no failed inherited crouch seed used']);save();print(json.dumps(dict(pass_all=True,actual_old_Actions=len(old),actual_total_Actions=len(bpy.data.actions),new_clips=4,model_bytes=len(candidate_model))))
    except BaseException:result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise
if __name__=='__main__':main()
