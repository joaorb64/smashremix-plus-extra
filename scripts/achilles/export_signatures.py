"""Export saved acquired actor and owned weapon Actions as one exact native set."""
import argparse
from collections import Counter
from contextlib import contextmanager
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.blitz_humanoid.export_model import export_model,collect_triangles
from scripts.blitz_humanoid.export_animation import export_action
from scripts.achilles.signature_data import SLOTS,TIMINGS,BASELINE_MODEL_SHA256,BASELINE_SCENE_SHA256,move_data,artifact_digest
from scripts.achilles.native_audit import display_triangles,sphere,shaft_spheres,worlds,transform
from scripts.achilles.attack_data import ATTACKS,move_data as attack_move_data
from scripts.achilles.combat_data import COMBAT,AERIALS,move_data as combat_move_data
from scripts.achilles.recovery_data import RECOVERY,GRABS,move_data as recovery_move_data


def sha(data):return hashlib.sha256(data).hexdigest()
def cloud(triangles):return [p for tri in triangles for p,c in tri]
def packed_counter(triangles):return Counter(tuple((tuple(p),tuple(c)) for p,c in tri) for tri in triangles)


@contextmanager
def only_meshes(names):
    keep=set(names);removed=[]
    for obj in list(bpy.context.scene.objects):
        if obj.type=='MESH' and obj.name not in keep:
            for collection in list(obj.users_collection):collection.objects.unlink(obj);removed.append((collection,obj))
    try:yield
    finally:
        for collection,obj in removed:collection.objects.link(obj)


def prop_triangles(profile,rig,name):
    with only_meshes([name]):records=collect_triangles(profile,rig)
    return [[(tuple(round(v) for v in p),tuple(t['color'])) for p in t['vertices']] for t in records]


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--donor',type=Path,required=True);ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);args.output.mkdir(parents=True,exist_ok=True)
    package=ROOT/'extra_characters/Achilles';profile=load_profile(package/'profile.json');rig=bpy.data.objects['HumanoidRig']
    source=Path(bpy.data.filepath);source_sha=sha(source.read_bytes());author=json.loads(bpy.context.scene['achilles_signature_authoring'])
    if author['source_sha256']!=BASELINE_SCENE_SHA256 or author['body_props_texture_rest_rig_exact'] is not True:
        raise ValueError('Owned source does not preserve the selected gamekorp baseline')
    main,model,model_report=export_model(profile,rig,(args.donor/'main.bin').read_bytes(),(args.donor/'character.bin').read_bytes())
    if sha(model)!=BASELINE_MODEL_SHA256:raise ValueError('Actual acquired body/texture/prop native model changed')
    actor_size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0]
    if not math.isfinite(actor_size) or not .25<=actor_size<=4:raise ValueError('Invalid native FTAttributes.size')
    attack_author=json.loads(bpy.context.scene['achilles_attack_authoring']) if 'achilles_attack_authoring' in bpy.context.scene else None
    if attack_author and attack_author['original_body_props_textures_rest_exact'] is not True:raise ValueError('Owned spear-A source preservation failed')
    combat_author=json.loads(bpy.context.scene['achilles_combat_authoring']) if 'achilles_combat_authoring' in bpy.context.scene else None
    if combat_author and (not attack_author or combat_author['original_body_props_textures_rest_exact'] is not True):raise ValueError('Owned spear combat source preservation failed')
    recovery_author=json.loads(bpy.context.scene['achilles_recovery_authoring']) if 'achilles_recovery_authoring' in bpy.context.scene else None
    if recovery_author and (not combat_author or recovery_author['original_body_props_textures_rest_exact'] is not True):raise ValueError('Owned recovery/throw source preservation failed')
    slots=(*SLOTS,*ATTACKS,*COMBAT,*RECOVERY) if recovery_author else (*SLOTS,*ATTACKS,*COMBAT) if combat_author else (*SLOTS,*ATTACKS) if attack_author else SLOTS
    animations={};clips={}
    for slot in slots:
        action=bpy.data.actions['ACHILLES_'+slot];data,report=export_action(profile,rig,action,loop='HOLD' in slot or slot in RECOVERY and RECOVERY[slot].get('loop',False))
        animations[slot]=data;clips[slot]=dict(action=action.name,report=report,markers=[(m.name,m.frame) for m in action.pose_markers])
        path=args.output/'encoded-actions'/(slot+'.bin');path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
        if attack_author and slot in SLOTS and sha(data)!=attack_author['original_signature_bytes'][slot]:raise ValueError('Reviewed KIT native Action bytes changed: '+slot)
        if combat_author and slot in (*SLOTS,*ATTACKS) and sha(data)!=combat_author['original_reviewed_bytes'][slot]:raise ValueError('Reviewed17clip native Action bytes changed: '+slot)
        if recovery_author and slot in (*SLOTS,*ATTACKS,*COMBAT) and sha(data)!=recovery_author['original_reviewed_bytes'][slot]:raise ValueError('Reviewed32clip native Action bytes changed: '+slot)
    names=dict(shaft='Achilles_original_right_spear_shaft',head='Achilles_original_leaf_spearhead',shield='Achilles_original_left_round_shield')
    actual={key:prop_triangles(profile,rig,name) for key,name in names.items()}
    for key,joint in (('shaft',12),('head',12),('shield',6)):
        native=display_triangles(model,model_report['display_offsets'][joint],profile['donor']['character']['table_head'])
        if packed_counter(actual[key])-packed_counter(native):raise ValueError('Actual native prop triangles differ from preserved source: '+key)
    tip=sphere(cloud(actual['head']));shaft_boxes,shaft_proof=shaft_spheres(cloud(actual['shaft']))
    unscaled=[tip,*shaft_boxes]
    # Normal attack positions inherit attr.size through the world matrix;
    # radius does not. Remix Size multiplies radius once for optional sizes.
    hitboxes=[dict(center=b['center'],radius=math.ceil(b['radius']*actor_size)) for b in unscaled]
    shield=sphere(cloud(actual['shield'])) # native special-collision applies parts.vec_scale
    origin=Vector(shaft_proof['axis_origin']);axis=Vector(shaft_proof['axis'])
    t=max(shaft_proof['axial_min'],min(shaft_proof['axial_max'],-origin.dot(axis)))
    grip=origin+axis*t
    geometry=dict(spear=dict(hitboxes=hitboxes,unscaled_local_spheres=unscaled,continuous_shaft=shaft_proof,
        actual_hand_local_grip_native=list(grip),hand_joint_to_shaft_grip_native=grip.length,
        hand_engine_id=16,native_radius_default_size_baked_once=actor_size,
        optional_size='Native Size.fix_size_ scales the script radius once; actor and offsets use full native world transforms'),
        shield=dict(**shield,engine_joint=10,native_size='Unscaled hand-local; actual native gmCollisionTestSphere uses parts.vec_scale',
            front_plane='Actual source-facing normal audited on every active brace/recoil frame',reflect_kind='NONE, ordinary reflectability',overload_damage=80))
    if recovery_author:
        geometry['grab']=dict(center=shield['center'],radius=math.ceil(shield['radius']*actor_size),engine_joint=10,
            native_radius_default_size_baked_once=actor_size,meaning='Actual whole shield-hand surface; native common capture search, no ordinary damage')
    weapon_rows=[];direction_rows=[];rest=runtime_world_matrices(profile);hand=12;left=6;boot_rows=[]
    # Actual packed vertices, actual decoded active poses, native facing and
    # both optional native size factors. Geometry and native hit radius scale
    # independently, matching the actual parser/Size implementation.
    attacks={s:((6,10),) for s in ('SPEAR_RELEASE_GROUND','SPEAR_RELEASE_AIR')}
    if attack_author:attacks.update({s:((r['on'],r['off']),) for s,r in ATTACKS.items()})
    if combat_author:attacks.update({s:r['windows'] for s,r in COMBAT.items() if r['windows']})
    if recovery_author:attacks.update({s:((r['on'],r['off']),) for s,r in RECOVERY.items() if s.startswith('USP_')})
    for slot,windows in attacks.items():
        for tick in [tick for on,off in windows for tick in range(on,off)]:
            matrices=worlds(profile,animations[slot],tick)
            if slot in COMBAT or slot.startswith('USP_'):
                h=Matrix(matrices[hand]);head_points=[h@Vector(p) for p in cloud(actual['head'])]
                direction=sum(head_points,Vector())/len(head_points)-h@Vector(grip);length=direction.length
                axis=None;sign=1
                if slot in ('USMASH','UAIR'):axis=1
                elif slot=='DAIR':axis=1;sign=-1
                elif slot.startswith('USP_'):axis=1
                elif slot.startswith('FSMASH') or slot=='FAIR':axis=2
                elif slot=='BAIR':axis=2;sign=-1
                elif slot=='DSMASH':axis=2;sign=1 if tick<18 else -1
                ratio=direction[axis]*sign/length if axis is not None else None
                direction_rows.append(dict(slot=slot,tick=tick,actual_grip_to_head_native=list(direction),intended_axis=axis,intended_sign=sign,axis_alignment=ratio))
                if ratio is not None and ratio<.7:raise ValueError('Actual spear direction opposes owned combat identity: '+str(direction_rows[-1]))
            for facing in (-1,1):
                for size in (.7,1.,1.3):
                    prefix=Matrix.Rotation(facing*math.pi/2,4,'Y')@Matrix.Scale(actor_size*size,4)
                    h=prefix@Matrix(matrices[hand]);spheres=[(h@Vector(b['center']),math.trunc(2*b['radius']*size)/2) for b in hitboxes]
                    maximum=max(min((h@Vector(p)-center).length-radius for center,radius in spheres) for key in ('shaft','head') for p in cloud(actual[key]))
                    weapon_rows.append(dict(slot=slot,tick=tick,facing=facing,optional_size=size,maximum_actual_vertex_outside_native=maximum))
                    if maximum>0:raise ValueError('Actual packed spear escapes native active hit volumes')
    shield_rows=[]
    for slot in ('SHIELD_GROUND','SHIELD_AIR','SHIELD_REACT_GROUND','SHIELD_REACT_AIR'):
        for tick in (range(8) if 'REACT' in slot else range(6,26)):
            matrices=worlds(profile,animations[slot],tick)
            for facing in (-1,1):
                for size in (.7,1.,1.3):
                    prefix=Matrix.Rotation(facing*math.pi/2,4,'Y')@Matrix.Scale(actor_size*size,4)
                    h=prefix@Matrix(matrices[left]);center=h@Vector(shield['center']);radius=shield['radius']*actor_size*size
                    maximum=max((h@Vector(p)-center).length-radius for p in cloud(actual['shield']))
                    shield_rows.append(dict(slot=slot,tick=tick,facing=facing,optional_size=size,maximum_actual_vertex_outside_native=maximum))
                    if maximum>0:raise ValueError('Actual packed shield escapes native reflector sphere')
    grab_rows=[]
    if recovery_author:
        for tick in range(RECOVERY['GRAB']['on'],RECOVERY['GRAB']['off']):
            matrices=worlds(profile,animations['GRAB'],tick)
            for facing in (-1,1):
                for size in (.7,1.,1.3):
                    h=Matrix.Rotation(facing*math.pi/2,4,'Y')@Matrix.Scale(actor_size*size,4)@Matrix(matrices[left]);box=geometry['grab']
                    center=h@Vector(box['center']);radius=math.trunc(2*box['radius']*size)/2
                    maximum=max((h@Vector(p)-center).length-radius for p in cloud(actual['shield']))
                    grab_rows.append(dict(tick=tick,facing=facing,optional_size=size,maximum_actual_vertex_outside_native=maximum))
                    if maximum>0:raise ValueError('Actual packed shield-hand escapes native common catch sphere')
    feet={side:[(tri['joint'],p) for tri in model_report['packed_triangles'] if profile['joints'][tri['joint']]['name']=='foot.'+side for p in tri['vertices']] for side in ('L','R')}
    for slot in slots:
        if slot in RECOVERY:
            if slot not in GRABS and slot not in ('USP_GROUND','LANDING_SPECIAL'):continue
            duration=RECOVERY[slot]['duration'];ticks=range(6) if slot=='USP_GROUND' else range(duration+1)
        else:
            if not slot.endswith('GROUND') and slot not in ATTACKS and (slot not in COMBAT or slot in AERIALS):continue
            duration=TIMINGS[slot][0] if slot in TIMINGS else ATTACKS[slot]['duration'] if slot in ATTACKS else COMBAT[slot]['duration'];ticks=range(duration+1)
        for tick in ticks:
            matrices=worlds(profile,animations[slot],tick)
            for side,points in feet.items():
                delta=max((Vector(transform(matrices[j],p))-rest[j]@Vector(p)).length*actor_size for j,p in points)
                boot_rows.append(dict(slot=slot,tick=tick,side=side,maximum_actual_boot_vertex_delta_native=delta))
                if delta>2:raise ValueError('Actual decoded ground boot leaves preserved native baseline contact')
    geometry.update(default_actor_size=actor_size,native_attribute_offset=profile['engine']['attribute_offset'],
        spear_maximum_outside_native=max(r['maximum_actual_vertex_outside_native'] for r in weapon_rows),
        shield_maximum_outside_native=max(r['maximum_actual_vertex_outside_native'] for r in shield_rows),
        maximum_boot_delta_native=max(r['maximum_actual_boot_vertex_delta_native'] for r in boot_rows))
    if combat_author:
        nair=[r['actual_grip_to_head_native'] for r in direction_rows if r['slot']=='NAIR']
        if not (max(v[2] for v in nair)>200 and min(v[2] for v in nair)<-200):raise ValueError('Actual neutral-air sweep does not cover front and rear')
        geometry['combat_intended_directions_verified']=True
    if recovery_author:geometry.update(grab_maximum_outside_native=max(r['maximum_actual_vertex_outside_native'] for r in grab_rows),recovery_intended_directions_verified=True)
    evidence=dict(source_sha256=source_sha,geometry=geometry,spear_poses=weapon_rows,spear_pose_intent=direction_rows,shield_poses=shield_rows,grab_poses=grab_rows,actual_boots=boot_rows,actual_native_props=actual)
    (args.output/'native-pose-evidence.json').write_text(json.dumps(evidence,indent=2)+'\n')
    requests={}
    for name in ('main','character'):
        dependencies=['${CHARACTER}' if file_id==0x14c else f'{file_id:04X} native donor resource' for file_id in profile['donor'][name]['dependencies']]
        requests[name+'_reqlist.txt']=('\n'.join([*dependencies,'END OF REQ LIST'])+'\n').encode('ascii')
    bindings=json.loads((package/'animation_sources.json').read_text())
    bindings['gameplay'].update(mode=('Owned charge/reflector, anger and spear jab/tilt/smash/aerial/landing groups; remaining native Captain motions are compatibility placeholders' if combat_author else
        'Owned charge/reflector, damage-linked anger and spear jab/tilt group; other native Captain motions remain compatibility placeholders'
        if attack_author else 'Owned charge/reflector group and damage-linked anger; other native Captain motions remain compatibility placeholders'),
        custom_action_overrides={slot:dict(action=clip['action'],loop=clip['report']['loop'],markers=clip['markers'],duration_ticks=clip['report']['duration_ticks']) for slot,clip in clips.items()})
    bindings['signature_identity_targets'].update(damage_linked_strength_and_visibly_redder_anger='implemented offline; outgoing direct-hit/throw damage and per-actor color1 overlay',
        down_b_shield_projectile_reflection='implemented offline; actual native special collision, finite brace/recoil',neutral_b_charging_spear_strike='implemented offline; finite wind/hold/release')
    if attack_author:bindings['signature_identity_targets']['a_attacks']='implemented offline; finite two-jab chain, three forward angles/up/down tilts and stronger actual spear tip; smashes/aerials remain native placeholders'
    if combat_author:bindings['signature_identity_targets']['a_attacks']='implemented offline; own spear jabs, angled tilts/smashes, five aerials and finite planted landing Actions with stronger physical tip; dash/getup/ledge attacks remain native placeholders'
    if recovery_author:
        bindings['gameplay']['mode']='Owned charge/reflector, anger, spear normals/combat, physical rising spear and native common catch/forward/back throws; remaining inherited motions are compatibility placeholders'
        bindings['gameplay']['grab_wait']='Native GrabWait has no animation descriptor; holds exact terminal GRAB_PULL, matching the saved GRAB_WAIT study loop'
        bindings['gameplay']['recovery_and_throw_preview']='Actor-only FK; native victim attachment and world trajectory checked separately, no source game motion supplied'
    files={'main.bin':main,'character.bin':model,'achilles.blend':source.read_bytes(),'moves_data.asm':move_data(clips,geometry),
        'animation_sources.json':(json.dumps(bindings,indent=2)+'\n').encode(),**requests,
        **{'animations/'+slot+'.bin':data for slot,data in animations.items()}}
    if attack_author:files['attacks_data.asm']=attack_move_data(clips,geometry)
    if combat_author:files['combat_data.asm']=combat_move_data(clips,geometry)
    if recovery_author:files['recovery_data.asm']=recovery_move_data(clips,geometry)
    manifest=dict(schema='achilles-recovery-throws-source-export-v5' if recovery_author else 'achilles-combat-source-export-v4' if combat_author else 'achilles-signature-attacks-source-export-v3' if attack_author else 'achilles-signature-source-export-v2',source='Preserved actual gamekorp CC0 body/diffuse; original spear/shield and new owned FK Actions',
        source_lock_sha256=sha((ROOT/'scripts/achilles/source-lock.json').read_bytes()),blend_sha256=source_sha,profile_sha256=sha((package/'profile.json').read_bytes()),
        main_sha256=sha(main),character_sha256=sha(model),triangles=model_report['triangles'],model_bytes=len(model),
        original_baseline_scene_sha256=BASELINE_SCENE_SHA256,original_baseline_model_exact=True,geometry=geometry,animations=clips,
        inherited_native_idle_unchanged=True,original_diagnostic_action_unchanged=True,custom_signature_mechanics_implemented=True,live_gameplay_verified=False,
        import_report=json.loads(bpy.context.scene['achilles_import_report']),source_game_motion_supplied=False,
        own_spear_normals=bool(attack_author),original_signature_animation_bytes=attack_author['original_signature_bytes'] if attack_author else None,
        spear_normal_contract=ATTACKS if attack_author else None,
        own_spear_combat=bool(combat_author),original_reviewed_animation_bytes=combat_author['original_reviewed_bytes'] if combat_author else None,
        spear_combat_contract=COMBAT if combat_author else None,
        own_recovery_throws=bool(recovery_author),original_combat_animation_bytes=recovery_author['original_reviewed_bytes'] if recovery_author else None,
        recovery_throw_contract=RECOVERY if recovery_author else None,
        generated_text_hash_mode='lf_normalized',generated_files={name:artifact_digest(name,data) for name,data in files.items()})
    files['source-manifest.json']=(json.dumps(manifest,indent=2)+'\n').encode()
    for name,data in files.items():
        path=args.output/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
    (args.output/'report.json').write_text(json.dumps(dict(**manifest,files={name:dict(bytes=len(data),sha256=sha(data)) for name,data in files.items()}),indent=2)+'\n')
    if sha(source.read_bytes())!=source_sha:raise ValueError('Read-only export changed saved source')
    print(json.dumps(dict(model_bytes=len(model),triangles=model_report['triangles'],original_model_exact=True,
        spear_outside=geometry['spear_maximum_outside_native'],shield_outside=geometry['shield_maximum_outside_native'],boot_delta=geometry['maximum_boot_delta_native'])))


if __name__=='__main__':main()
