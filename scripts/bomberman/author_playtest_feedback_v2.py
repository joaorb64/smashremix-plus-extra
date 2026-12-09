"""Private playtest revision: preserve the Hero asset and all original Actions.

Append named punch, lob and jump Actions; emit only their matched native packets.
Run in Blender through the existing shared resource lease. Never installs.
"""
from pathlib import Path
import argparse, hashlib, json, math, os, sys

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
sys.path.append(str(ROOT/'.venv/Lib/site-packages'))
import bpy
import numpy as np
from mathutils import Matrix, Vector
from blend_gamespace import _GameSpace, sample_action
from scripts.bomberman.compatibility import linear_animation
from scripts.bomberman.runtime.audit_pose_contacts import worlds
import model_files as MF
import figatree as FT

PUNCHES={'JAB1':(5,55.),'JAB2':(7,59.),'JAB3':(9,67.),'FTILT':(8,63.),'FSMASH':(14,75.)}
SLOTS=(*PUNCHES,'JUMP_SQUAT','JUMP','JUMP_AERIAL','FALL','LAND','NSP_GROUND','NSP_AIR')
GROUND={*PUNCHES,'JUMP_SQUAT','LAND','NSP_GROUND'}
A=Matrix(((1,0,0),(0,0,-1),(0,1,0)))

def sha(raw):return hashlib.sha256(raw).hexdigest()
def plain(v):
    if hasattr(v,'to_dict'):return {k:plain(x)for k,x in v.to_dict().items()}
    if hasattr(v,'to_list'):return [plain(x)for x in v.to_list()]
    if isinstance(v,(tuple,list)):return [plain(x)for x in v]
    if isinstance(v,dict):return {k:plain(x)for k,x in v.items()}
    return v
def digest(v):return sha(json.dumps(plain(v),sort_keys=True,separators=(',',':'),allow_nan=False).encode())
def record(a):
    curves=list(a.fcurves)if a.is_action_legacy else[c for l in a.layers for s in l.strips for b in s.channelbags for c in b.fcurves]
    return dict(name=a.name,properties={k:a[k]for k in a.keys()},fake=a.use_fake_user,
        frame_range=list(a.frame_range),markers=[(m.name,m.frame)for m in a.pose_markers],
        curves=[[c.data_path,c.array_index,c.extrapolation,[[list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation,k.handle_left_type,k.handle_right_type]for k in c.keyframe_points]]for c in curves])
def assets(arm):
    return dict(bones=[(b.name,b.parent.name if b.parent else None,[list(r)for r in b.matrix_local])for b in arm.data.bones],
        meshes=[dict(name=o.name,vertices=[list(v.co)for v in o.data.vertices],
            faces=[(list(p.vertices),p.material_index)for p in o.data.polygons],
            weights=[[(o.vertex_groups[g.group].name,g.weight)for g in v.groups]for v in o.data.vertices],
            uv={l.name:[list(x.uv)for x in l.data]for l in o.data.uv_layers},
            materials=[m.name if m else None for m in o.data.materials])for o in bpy.data.objects if o.type=='MESH'],
        # Packed pixels are authoritative and portable across source directories;
        # Blender rebases FILE path metadata when saving/copying the scene.
        images=[(i.name,i.source,sha(bytes(i.packed_file.data))if i.packed_file else None)for i in bpy.data.images])
def restore_control(gs,control):
    gs.use(bpy.data.actions[control['action']])
    if control['slot_identifier']is not None:
        gs.arm.animation_data.action_slot=next(s for s in gs.ad.action.slots if s.identifier==control['slot_identifier'])
    bpy.context.scene.frame_set(control['frame'],subframe=control['subframe'])
    assert set(control['bones'])==set(gs.arm.pose.bones.keys())
    for name,row in control['bones'].items():
        b=gs.arm.pose.bones[name];assert b.rotation_mode==row['mode']=='QUATERNION'
        b.location,b.rotation_quaternion,b.scale=row['location'],row['quaternion'],row['scale']
    bpy.context.view_layer.update()
def ease(t):
    t=max(0.,min(1.,t));return t*t*(3-2*t)
def env(t,peak,end):
    return ease(t/peak) if t<=peak else ease((end-t)/(end-peak))
def game_world(gs,j):
    b=f'joint_{j:02d}'
    return gs.Ai@gs.arm.pose.bones[b].matrix@gs.corr[b].inverted()@gs.A
def rotate_world(gs,j,rotation):
    bone=gs.arm.pose.bones[f'joint_{j:02d}'];M=bone.matrix.copy()
    D=(A@rotation@A.inverted()).to_4x4();N=D@M;N.translation=M.translation
    bone.matrix=N;bpy.context.view_layer.update()
def arm_target(gs,upper,elbow,hand,target):
    a,b,c=(game_world(gs,j).translation for j in (upper,elbow,hand))
    target=Vector(target);length1=(b-a).length;length2=(c-b).length
    direction=target-a;distance=min(direction.length,(length1+length2)*.985)
    distance=max(distance,abs(length1-length2)+.001);u=direction.normalized()
    target=a+u*distance
    along=(length1*length1-length2*length2+distance*distance)/(2*distance)
    down=Vector((0,-1,0));bend=down-u*down.dot(u)
    if bend.length<1e-5:bend=Vector((1,0,0))-u*u.x
    bend.normalize();new_b=a+u*along+bend*math.sqrt(max(0,length1*length1-along*along))
    rotate_world(gs,upper,(b-a).rotation_difference(new_b-a).to_matrix())
    b,c=(game_world(gs,j).translation for j in (elbow,hand))
    rotate_world(gs,elbow,(c-b).rotation_difference(target-b).to_matrix())
    assert (game_world(gs,hand).translation-target).length<.05
def deltas(slot,t,end):
    r={};z=0.
    if slot in PUNCHES:
        peak,reach=PUNCHES[slot];k=env(max(0,t-1),peak-1,end-3)
        r[2]=(.10*k,0,0);z=reach*k
    elif slot in ('NSP_GROUND','NSP_AIR'):
        # Clear wind-up behind the helmet, then an upward overhand release.
        wind=env(t,5,10);release=env(max(0,t-5),3,end-7)
        r[2]=(-.06*wind+.08*release,0,0)
    else:
        if slot=='JUMP_SQUAT':k=ease(t/end);arm=.15*k
        elif slot=='LAND':k=.30*(1-t/end)+.65*math.sin(math.pi*t/end);arm=.18*k
        elif slot=='FALL':k=.30;arm=.14
        else:
            # Two-foot launch, large boots drawn up, open arms and a soft fall.
            lift=env(t,5 if slot=='JUMP_AERIAL' else 9,end)
            k=.30+.50*lift
            if slot=='JUMP':k+=.30*(1-ease(t/4))
            arm=.20+.30*lift
        airborne=slot in ('JUMP','JUMP_AERIAL','FALL')
        hip_angle,knee_angle,ankle_angle=(1.30,2.25,.95)if airborne else(.70,1.45,.75)
        for hip,knee,ankle in ((15,16,18),(20,21,23)):
            r[hip]=(-hip_angle*k,0,0);r[knee]=(knee_angle*k,0,0);r[ankle]=(-ankle_angle*k,0,0)
        spread=(1.65 if airborne else .25)*k
        r[4]=(-arm,0,spread);r[10]=(-arm,0,-spread)
    return r,z

def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
    p.add_argument('--input-contract',type=Path,required=True)
    p.add_argument('--reference',type=Path,default=ROOT/'artifacts/bomberman/authoring-reference')
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    assert os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1'
    source=ROOT/'extra_characters/Bomberman'
    contract=json.loads(a.input_contract.read_text());before=contract['files_SHA256']
    assert contract['owned_guard_passed'] and contract['required_core_files']==280
    def source_hashes():return {str(p.relative_to(source)).replace('\\','/'):sha(p.read_bytes())for p in source.rglob('*')if p.is_file()}
    assert source_hashes()==before
    assert not a.output.exists();a.output.mkdir(parents=True)
    bpy.ops.wm.open_mainfile(filepath=str(source/contract['scene']),load_ui=False)
    gs=_GameSpace.make(a.reference);assert gs is not None
    context=json.loads((source/contract['profile']).read_bytes())['complete_original_control_context']
    restore_control(gs,context)
    old_actions={x.name:digest(record(x))for x in bpy.data.actions}
    assert len(old_actions)==56
    asset_record=assets(gs.arm);asset=digest(asset_record)
    (a.output/'assets-before.json').write_text(json.dumps(asset_record,indent=2))
    # The guarded source has no external character dependencies. Avoid image
    # exporters and their unrelated Python/Pillow ABI inside Blender.
    f=MF.load(source/'main.bin',source/'character.bin',0x420,0,8,{})
    joints=f.details['hi']['joints']
    geo,_=MF.decode_model(f,joints,f.details['hi']['mobjs'],[(j.index,j.dl)for j in joints if j.dl is not None])
    feet={j:np.array([(*c[1],1)for tri in geo.tris if tri.joint==j for c in tri.corners if c[0]==j])for j in (18,23)}
    assert all(len(v)for v in feet.values())
    restore=gs.keep();report=dict(schema='bomberman-playtest-feedback-source-v2',passed=False,
        source_scene_sha256=before[contract['scene']],reference_gltf_sha256=sha((a.reference/'model.gltf').read_bytes()),
        original_Actions=old_actions,asset_sha256=asset,clips={},installed=False)
    try:
        for slot in SLOTS:
            original=bpy.data.actions['BOMBERMAN_'+slot]
            end=int(original['bomberman_ticks']);gs.use(original)
            saved=[]
            for t in range(end+1):
                bpy.context.scene.frame_set(t)
                saved.append({b.name:(b.location.copy(),b.rotation_quaternion.copy(),b.scale.copy())for b in gs.arm.pose.bones})
            act=original.copy();act.name='BOMBERMAN_FEEDBACK_'+slot;act.use_fake_user=True
            act['bomberman_native_slot']='FEEDBACK_'+slot;gs.use(act)
            for t in range(end+1):
                bpy.context.scene.frame_set(t)
                for b in gs.arm.pose.bones:
                    b.rotation_mode='QUATERNION';b.location,b.rotation_quaternion,b.scale=saved[t][b.name]
                rotations,z=deltas(slot,t,end)
                for j,(x,y,zrot) in sorted(rotations.items()):
                    D=Matrix.Rotation(zrot,3,'Z')@Matrix.Rotation(y,3,'Y')@Matrix.Rotation(x,3,'X')
                    rotate_world(gs,j,D)
                if slot in PUNCHES:
                    peak,_=PUNCHES[slot];k=env(max(0,t-1),peak-1,end-3)
                    upper=4 if slot=='JAB2' else 10;elbow=upper+1;hand=upper+2
                    shoulder=game_world(gs,upper).translation;tip=game_world(gs,hand).translation
                    length=(game_world(gs,elbow).translation-shoulder).length+(tip-game_world(gs,elbow).translation).length
                    desired=shoulder+Vector((0,35,length*.90))
                    if k>1e-6:arm_target(gs,upper,elbow,hand,tip.lerp(desired,k))
                elif slot in ('NSP_GROUND','NSP_AIR'):
                    wind=env(t,5,10);release=env(max(0,t-5),3,end-7)
                    shoulder=game_world(gs,10).translation;tip=game_world(gs,12).translation
                    desired=tip+(shoulder+Vector((-40,45,-45))-tip)*wind
                    desired+=(shoulder+Vector((-10,30,80))-desired)*release
                    if wind+release>1e-6:arm_target(gs,10,11,12,desired)
                root=gs.arm.pose.bones['joint_00'];B=root.bone.matrix_local.to_3x3().normalized()
                root.location+=B.inverted()@A@Vector((0,0,z))
                for b in gs.arm.pose.bones:
                    for channel in ('location','rotation_quaternion','scale'):b.keyframe_insert(channel,frame=t,group=b.name)
                if slot in GROUND:
                    local=gs.sample(t);world={}
                    for j in joints:
                        L=local[f'joint_{j.index:02d}'];world[j.index]=L if j.parent is None else world[j.parent]@L
                    low=min(float(np.min((world[j]@v.T)[1]))for j,v in feet.items())
                    root.location+=B.inverted()@A@Vector((0,-low,0));root.keyframe_insert('location',frame=t,group=root.name)
            frames,values,keys=sample_action(gs,act)
            raw=linear_animation(f,1,values,bool(original['bomberman_loop']))
            path=a.output/'animations'/f'{slot}.bin';path.parent.mkdir(exist_ok=True);path.write_bytes(raw)
            packed=FT.load(f,raw,flags=1)
            assert packed['note']is None and packed['frames']==frames
            W=worlds(f,packed)
            low=np.minimum(*[np.min(np.einsum('tij,vj->tvi',W[:,j],v)[:,:,1],axis=1)for j,v in feet.items()])
            assert slot not in GROUND or max(abs(low))<=2.,(slot,low.tolist())
            report['clips'][slot]=dict(action=act.name,frames=frames,loop=bool(original['bomberman_loop']),
                sha256=sha(raw),bytes=len(raw),source_values=values,lowest_boot_y=low.tolist(),
                ground_contact_checked=slot in GROUND,hand12_peak_forward=float(np.max(W[:,12,2,3])),
                hand6_peak_forward=float(np.max(W[:,6,2,3])))
        restore();restore_control(gs,context)
        assert {n:digest(record(bpy.data.actions[n]))for n in old_actions}==old_actions
        assert digest(assets(gs.arm))==asset
        scene=a.output/'bomberman-playtest-feedback-v2.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(scene),check_existing=False)
        bpy.ops.wm.open_mainfile(filepath=str(scene),load_ui=False)
        assert len(bpy.data.actions)==56+len(SLOTS)
        assert {n:digest(record(bpy.data.actions[n]))for n in old_actions}==old_actions
        reopened=assets(_GameSpace.make(a.reference).arm)
        (a.output/'assets-reopened.json').write_text(json.dumps(reopened,indent=2))
        assert digest(reopened)==asset
        assert source_hashes()==before
        report.update(passed=True,scene_sha256=sha(scene.read_bytes()),all56_original_Actions_exact=True,
            native25_rig_and_asset_exact=True,canonical_all_inputs_exact=True,actual_Actions=56+len(SLOTS))
    finally:
        (a.output/'source.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')

if __name__=='__main__':main()
