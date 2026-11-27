"""Read-only first Blender gate for the selected acquired Zangief scene.

Measure all actual Actions, persistent assets, saved Idle and anatomical guides
before authoring. Uses Blender's stock NumPy/exporter; no Pillow, venv injection,
source save, package writes, dependency acquisition or source substitution.
"""
import argparse,hashlib,json,math,os,sys,traceback
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action

PACKAGE=ROOT/'extra_characters/Zangief'
SOURCE='764fe856e1a5d1fd595a97570c2bc615b049162cbcfcbb1dca54bd72e1d88b5c'
INVENTORY='a414aee92a646c988d0ccea8b63bce8ec85d9ec6f8be3bcc9d40e1410578086c'

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def encode(v):return(json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False)+'\n').encode('utf-8')
def digest(v):return hashlib.sha256(encode(v)).hexdigest()
def plain(v):
    if isinstance(v,(str,int,float,bool))or v is None:return v
    if hasattr(v,'items'):return {k:plain(x)for k,x in v.items()}
    return [plain(x)for x in v]
def curves(action):return list(action.fcurves)if action.is_action_legacy else[c for layer in action.layers for strip in layer.strips for bag in strip.channelbags for c in bag.fcurves]
def action_record(action):
    return dict(name=action.name,frame_range=list(action.frame_range),fake_user=action.use_fake_user,
        markers=[(m.name,m.frame)for m in action.pose_markers],properties={k:plain(action[k])for k in action.keys()},
        curves=[[c.data_path,c.array_index,c.extrapolation,[[list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation,k.handle_left_type,k.handle_right_type]for k in c.keyframe_points]]for c in curves(action)])
def assets(rig):
    meshes=[]
    for obj in sorted((o for o in bpy.data.objects if o.type=='MESH'),key=lambda o:o.name):
        m=obj.data
        meshes.append(dict(name=obj.name,data=m.name,object_matrix=[list(r)for r in obj.matrix_world],vertices=[list(v.co)for v in m.vertices],faces=[(list(p.vertices),p.material_index)for p in m.polygons],uvs={u.name:[list(v.uv)for v in u.data]for u in m.uv_layers},weights=[[(obj.vertex_groups[g.group].name,g.weight)for g in v.groups]for v in m.vertices],materials=[x.name if x else None for x in m.materials],modifiers=[(x.name,x.type,getattr(x,'object',None).name if getattr(x,'object',None)else None)for x in obj.modifiers]))
    images=[]
    for image in sorted(bpy.data.images,key=lambda i:i.name):
        pixels=np.empty(len(image.pixels),dtype=np.float32);image.pixels.foreach_get(pixels)
        images.append(dict(name=image.name,size=list(image.size),filepath=image.filepath,colorspace=image.colorspace_settings.name,packed_sha256=hashlib.sha256(bytes(image.packed_file.data)).hexdigest()if image.packed_file else None,float32_pixels_sha256=hashlib.sha256(pixels.astype('<f4',copy=False).tobytes()).hexdigest()))
    return dict(meshes=meshes,bones=[dict(name=b.name,parent=b.parent.name if b.parent else None,matrix=[list(r)for r in b.matrix_local],head=list(b.head_local),tail=list(b.tail_local))for b in rig.data.bones],images=images,materials=[dict(name=m.name,use_nodes=m.use_nodes,diffuse=list(m.diffuse_color),nodes=[(n.name,n.bl_idname,getattr(n,'image',None).name if getattr(n,'image',None)else None)for n in m.node_tree.nodes]if m.use_nodes else[])for m in sorted(bpy.data.materials,key=lambda m:m.name)])
def sample(rig,action,tick):
    rig.animation_data.action=None
    for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
    rig.animation_data.action=action
    if not action.is_action_legacy:rig.animation_data.action_slot=action.slots[0]
    bpy.context.scene.frame_set(math.floor(tick),subframe=tick%1);bpy.context.view_layer.update()
    result={b.name:b.matrix_basis.copy()for b in rig.pose.bones};rig.animation_data.action=None
    return result

def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--inventory',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output_dir.resolve()
    if out.exists():raise FileExistsError('Fresh read-only source measurement directory required')
    out.mkdir(parents=True);result=dict(pass_all=False,source_saved=False,canonical_changed=False)
    def save():(out/'source-inspection.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        if sha(a.inventory)!=INVENTORY:raise ValueError('Exact completed own33-file scout required')
        inventory=json.loads(a.inventory.read_text(encoding='utf-8'));baseline=inventory['physical_files']
        if len(baseline)!=33 or sha(PACKAGE/'zangief.blend')!=SOURCE or any(sha(PACKAGE/n)!=v['sha256']for n,v in baseline.items()):raise ValueError('Selected current33 physical inputs changed')
        bpy.ops.wm.open_mainfile(filepath=str(PACKAGE/'zangief.blend'),load_ui=False)
        profile=load_profile(PACKAGE/'profile.json');rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene
        original={x.name:digest(action_record(x))for x in bpy.data.actions};before=assets(rig);asset_sha=digest(before)
        binding=json.loads((PACKAGE/'animation_sources.json').read_text(encoding='utf-8'));binding={k:v for k,v in binding.items()if not k.startswith('_')}
        if len(binding)!=9:raise ValueError('Original nine native binding contract changed')
        clips={}
        for slot,row in binding.items():
            action=bpy.data.actions[row['action']];data,report=export_action(profile,rig,action,loop=row['loop'])
            if data!=(PACKAGE/'animations'/(slot+'.bin')).read_bytes():raise ValueError('Actual old source/native Action differs: '+slot)
            clips[slot]=dict(action=action.name,report=report,markers=[(m.name,m.frame)for m in action.pose_markers],sha256=hashlib.sha256(data).hexdigest())
        idle=bpy.data.actions[binding['IDLE']['action']];poses={}
        for tick in(0,clips['IDLE']['report']['duration_ticks']/2,clips['IDLE']['report']['duration_ticks']):
            values=sample(rig,idle,tick);rig.animation_data.action=idle
            if not idle.is_action_legacy:rig.animation_data.action_slot=idle.slots[0]
            scene.frame_set(math.floor(tick),subframe=tick%1);bpy.context.view_layer.update()
            poses[str(tick)]=dict(basis={n:[list(r)for r in m]for n,m in values.items()},heads={b.name:list(b.head)for b in rig.pose.bones},arm_guides={})
            for side in('L','R'):
                shoulder=rig.pose.bones['upper_arm.'+side].head.copy();elbow=rig.pose.bones['forearm.'+side].head.copy();hand=rig.pose.bones['hand.'+side].head.copy();axis=(hand-shoulder).normalized();pole=(elbow-shoulder)-axis*(elbow-shoulder).dot(axis)
                poses[str(tick)]['arm_guides'][side]=dict(upper_length_m=(elbow-shoulder).length,lower_length_m=(hand-elbow).length,Idle_pole_magnitude_m=pole.length,Idle_pole_vector=list(pole),upper_basis=[list(r)for r in rig.pose.bones['upper_arm.'+side].matrix.to_3x3()],forearm_basis=[list(r)for r in rig.pose.bones['forearm.'+side].matrix.to_3x3()],hand_basis=[list(r)for r in rig.pose.bones['hand.'+side].matrix.to_3x3()],fallback_used=False)
        if digest(assets(rig))!=asset_sha or {x.name:digest(action_record(x))for x in bpy.data.actions}!=original:raise ValueError('Read-only exporter/sample mutated a persistent source asset or Action')
        if any(sha(PACKAGE/n)!=v['sha256']for n,v in baseline.items()):raise ValueError('Read-only source inspector changed a physical package input')
        result.update(pass_all=True,helper_sha256=sha(__file__),inventory_sha256=sha(a.inventory),source_sha256=SOURCE,profile_sha256=sha(PACKAGE/'profile.json'),source_lock_sha256=sha(ROOT/'scripts/zangief/source-lock.json'),canonical33_RAW={n:r['sha256']for n,r in baseline.items()},actual_source_Action_count=len(original),all_actual_Actions=original,scene_persistent_properties={k:plain(scene[k])for k in scene.keys()},rig_persistent_properties={k:plain(rig[k])for k in rig.keys()},all_source_assets_sha256=asset_sha,asset_inventory=dict(meshes=[dict(name=x['name'],vertices=len(x['vertices']),faces=len(x['faces']))for x in before['meshes']],images=before['images'],bone_count=len(before['bones'])),all9_source_reexports=clips,source_Idle_samples=poses,source_game_and_ripper_unverified=True,live_gameplay_verified=False,boundaries=['Measures existing saved source; does not create any new Action or claim authored tilts','Native source reexports prove existing byte identities only; no new MIPS/contact/visual/heap/boot proof','Arm guide measurements are reported, not an unreported fallback or copied other-character anatomy'])
        save();print(json.dumps(dict(pass_all=True,actual_source_Actions=len(original),old_native_clips=len(clips),all33_RAW_unchanged=True,source_saved=False)))
    except BaseException:result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise

if __name__=='__main__':main()
