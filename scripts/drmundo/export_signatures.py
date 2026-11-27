"""Read the preserved actual-source scene and export the complete signature set."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_model import export_model
from scripts.blitz_humanoid.export_animation import export_action
from scripts.humanoid.neutral_special import append_bullet_dependency
from scripts.drmundo.signature_data import SLOTS,move_data,projectile_bytes,artifact_digest,align_projectile_source
from scripts.drmundo.recovery_data import RECOVERY,BASELINE_MODEL,BASELINE_PROFILE,move_data as recovery_moves
from scripts.drmundo.attack_data import ATTACKS,move_data as attack_moves,bindings as attack_bindings
from scripts.drmundo.combat_data import COMBAT,move_data as combat_moves,bindings as combat_bindings
from scripts.drmundo.grab_data import GRABS
from scripts.drmundo.grabs_moves import move_data as grab_moves
from scripts.drmundo.dash_data import native_clip as dash_clip
from scripts.drmundo.dash_moves import move_data as dash_moves
from scripts.drmundo.motion_data import SLOTS as GROUND_MOTIONS
from scripts.drmundo.motion_moves import move_data as motion_moves
from scripts.drmundo.air_data import SLOTS as AIR_MOTIONS
from scripts.drmundo.air_layout import native_clip as air_clip
from scripts.drmundo.air_moves import move_data as air_moves


def main():
    p=argparse.ArgumentParser();p.add_argument('--donor',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--profile',type=Path,default=ROOT/'extra_characters/DrMundo/profile.json')
    p.add_argument('--runtime-reference',type=Path)
    p.add_argument('--grab-runtime',type=Path,help='Explicit new grab runtime for an uninstalled reviewed source; canonical runtime otherwise')
    p.add_argument('--motion-audit',type=Path,help='Explicit reviewed seven-motion proof for first staging; embedded integration proof on repeat')
    p.add_argument('--air-evidence',type=Path,help='Complete reviewed air evidence for first staging; embedded canonical proof on repeat')
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);package=ROOT/'extra_characters/DrMundo'
    source=Path(bpy.data.filepath);before=hashlib.sha256(source.read_bytes()).hexdigest()
    if args.profile.resolve()!=(package/'profile.json').resolve() and not args.output.resolve().is_relative_to((ROOT/'artifacts/drmundo').resolve()):
        raise ValueError('Noncanonical-profile feasibility exports must remain ignored')
    profile=load_profile(args.profile);rig=bpy.data.objects['HumanoidRig']
    imported=json.loads(bpy.context.scene['mundo_import_report'])
    classic=imported.get('source_variant')=='classic-11.11'
    recovery=json.loads(bpy.context.scene['mundo_recovery_authoring'])if 'mundo_recovery_authoring'in bpy.context.scene else None
    attacks=json.loads(bpy.context.scene['mundo_attacks_authoring'])if 'mundo_attacks_authoring'in bpy.context.scene else None
    combat=json.loads(bpy.context.scene['mundo_combat_authoring'])if 'mundo_combat_authoring'in bpy.context.scene else None
    grabs=json.loads(bpy.context.scene['mundo_grabs_authoring'])if 'mundo_grabs_authoring'in bpy.context.scene else None
    dash=json.loads(bpy.context.scene['drmundo_dash_authoring'])if 'drmundo_dash_authoring'in bpy.context.scene else None
    motions=json.loads(bpy.context.scene['drmundo_motion_authoring'])if 'drmundo_motion_authoring'in bpy.context.scene else None
    air=json.loads(bpy.context.scene['drmundo_air_authoring'])if 'drmundo_air_authoring'in bpy.context.scene else None
    air_evidence=None
    if air:
        from scripts.drmundo.source_contract import snapshot,compare
        from scripts.drmundo.air_stage import select_proof
        original=json.loads(bpy.context.scene['drmundo_air_original_source_contract']);current=snapshot()
        if not motions or len(original['actions'])!=44 or len(current['actions'])!=54 or compare(original,current):raise ValueError('Air source requires exact original44 Actions/art/rig and ten new Actions')
        if air['original44_pose_markers']!={n:[[m.name,m.frame]for m in bpy.data.actions[n].pose_markers]for n in air['original44_pose_markers']}:raise ValueError('Original44 source markers differ')
        markers={air['motion_tuning'][s]['action_name']:[[m.name,m.frame]for m in bpy.data.actions[air['motion_tuning'][s]['action_name']].pose_markers]for s in AIR_MOTIONS}
        air_evidence=select_proof(package,source,air,current,markers,args.air_evidence)
        air=air_evidence['authoring'] # Exact reviewed report; historical scene save-path fields remain historical.
    elif args.air_evidence:raise ValueError('Air evidence requires matching saved air source')
    motion_evidence=None
    if motions:
        from scripts.drmundo.source_contract import snapshot,compare
        from scripts.drmundo.motion_stage import select_proof
        original=json.loads(bpy.context.scene['drmundo_motion_original_source_contract']);current=snapshot()
        if not dash or len(original['actions'])!=37 or hashlib.sha256(json.dumps(original,sort_keys=True).encode()).hexdigest()!=motions['original_source_contract_sha256']:
            raise ValueError('Ground movement requires exact original37-Action classic dash source')
        differences=compare(original,current)
        if differences:raise ValueError('Ground movement changed original art/rig/37 Actions: '+json.dumps(differences))
        for name,expected in motions['original_pose_markers'].items():
            if [[m.name,m.frame]for m in bpy.data.actions[name].pose_markers]!=expected:raise ValueError('Movement changed original source markers: '+name)
        markers={row['action_name']:[[m.name,m.frame]for m in bpy.data.actions[row['action_name']].pose_markers]for row in motions['motion_tuning'].values()}
        motion_evidence=select_proof(package,source,motions,current,markers,args.motion_audit)
    elif args.motion_audit:raise ValueError('Motion audit requires matching saved seven-motion source')
    if dash:
        from scripts.drmundo.source_contract import snapshot,compare
        original=json.loads(bpy.context.scene['drmundo_dash_original_source_contract'])
        if not grabs or hashlib.sha256(json.dumps(original,sort_keys=True).encode()).hexdigest()!=dash['original_source_contract_sha256']:raise ValueError('Dash original36Action/source contract differs')
        differences=compare(original,snapshot())
        if differences:raise ValueError('Dash changed original classic art/rig/36Actions: '+json.dumps(differences))
        for name,expected in dash['original_pose_markers'].items():
            if [[m.name,m.frame]for m in bpy.data.actions[name].pose_markers]!=expected:raise ValueError('Dash changed original36Action markers: '+name)
    if grabs:
        from scripts.drmundo.source_contract import snapshot,compare
        original=json.loads(bpy.context.scene['mundo_grabs_original_source_contract'])
        if not combat or hashlib.sha256(json.dumps(original,sort_keys=True).encode()).hexdigest()!=grabs['original_source_contract_sha256']:raise ValueError('Grab original32Action/source contract differs')
        differences=compare(original,snapshot())
        if differences:raise ValueError('Grabs changed original classic art/rig/32Actions: '+json.dumps(differences))
        for name,expected in grabs['original_pose_markers'].items():
            if [[m.name,m.frame]for m in bpy.data.actions[name].pose_markers]!=expected:raise ValueError('Grabs changed original32Action markers: '+name)
    elif args.grab_runtime:raise ValueError('Grab runtime requires matched reviewed grab source Actions')
    if combat:
        from scripts.drmundo.source_contract import snapshot,compare
        original=json.loads(bpy.context.scene['mundo_combat_original_source_contract'])
        if not attacks or hashlib.sha256(json.dumps(original,sort_keys=True).encode()).hexdigest()!=combat['original_source_contract_sha256']:raise ValueError('Combat original seventeen-Action source contract differs')
        differences=compare(original,snapshot())
        if differences:raise ValueError('Combat changed original body/shaders/seventeen Actions: '+json.dumps(differences))
        for name,expected in combat['original_pose_markers'].items():
            if [[m.name,m.frame]for m in bpy.data.actions[name].pose_markers]!=expected:raise ValueError('Combat changed original markers: '+name)
    if attacks:
        from scripts.drmundo.source_contract import snapshot,compare
        original=json.loads(bpy.context.scene['mundo_attacks_original_source_contract'])
        if not recovery or hashlib.sha256(json.dumps(original,sort_keys=True).encode()).hexdigest()!=attacks['original_source_contract_sha256']:raise ValueError('A original ten-Action source contract differs')
        differences=compare(original,snapshot())
        if differences:raise ValueError('A source changed original body/shaders/ten Actions: '+json.dumps(differences))
        for name,expected in attacks['original_pose_markers'].items():
            if [[m.name,m.frame]for m in bpy.data.actions[name].pose_markers]!=expected:raise ValueError('A changed original Action markers: '+name)
    if recovery:
        from scripts.drmundo.source_contract import snapshot,compare
        original=json.loads(bpy.context.scene['mundo_recovery_original_source_contract'])
        if hashlib.sha256(json.dumps(original,sort_keys=True).encode()).hexdigest()!=recovery['original_source_contract_sha256']:raise ValueError('Original classic full source contract changed')
        differences=compare(original,snapshot())
        if differences:raise ValueError('Original classic source/shaders/Actions differ: '+json.dumps(differences))
        if not classic or hashlib.sha256(args.profile.read_bytes()).hexdigest()!=BASELINE_PROFILE:raise ValueError('Recovery requires exact classic calibrated profile')
    main,model,report=export_model(profile,rig,(args.donor/'main.bin').read_bytes(),(args.donor/'character.bin').read_bytes())
    main,requests,residency=append_bullet_dependency(profile,main)
    actor_size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0] if classic else 1.0
    if not math.isfinite(actor_size) or not .25<=actor_size<=4:raise ValueError('Invalid actual fighter-size factor')
    animations={};clips={};dash_body=None;air_bodies={}
    for slot in ('IDLE',*SLOTS,*(RECOVERY if recovery else ()),*(ATTACKS if attacks else ()),*(COMBAT if combat else ()),*(GRABS if grabs else ()),*(['DASH_ATTACK']if dash else []),*(GROUND_MOTIONS if motions else ()),*(AIR_MOTIONS if air else ())):
        action=bpy.data.actions['DRMUNDO_'+slot]
        payload,detail=export_action(profile,rig,action,loop=slot=='IDLE'or bool(RECOVERY.get(slot,{}).get('loop',False))or bool(motions and slot in GROUND_MOTIONS and motions['motion_tuning'][slot]['loop'])or bool(air and slot in AIR_MOTIONS and air['motion_tuning'][slot]['loop']))
        if air and slot in AIR_MOTIONS:
            air_bodies[slot]=payload.hex()
            if hashlib.sha256(payload).hexdigest()!=air['actions'][slot]['body_sha256']:raise ValueError('Reviewed source air body differs: '+slot)
            payload=air_clip(slot,payload,air_evidence['reference'])
            if hashlib.sha256(payload).hexdigest()!=air['actions'][slot]['sha256']:raise ValueError('Reviewed source air native/root span differs: '+slot)
        if slot=='DASH_ATTACK':
            dash_body=payload
            if hashlib.sha256(payload).hexdigest()!=dash['actions'][slot]['body_sha256']:raise ValueError('Dash source/body identity differs')
            payload=dash_clip(payload,bytes.fromhex(dash['original_root_script_hex']),dash['native_reference'])
            if hashlib.sha256(payload).hexdigest()!=dash['actions'][slot]['sha256']:raise ValueError('Dash mixed native root/body identity differs')
        elif dash and slot not in GROUND_MOTIONS and slot not in AIR_MOTIONS and hashlib.sha256(payload).hexdigest()!=dash['original_native_clips'][slot]:raise ValueError('Dash changed old35native clip: '+slot)
        if motions and slot not in AIR_MOTIONS:
            expected=motions['actions'][slot]['sha256']if slot in GROUND_MOTIONS else motions['original_native_clips'][slot]
            if hashlib.sha256(payload).hexdigest()!=expected:raise ValueError('Movement changed previous36 or reviewed new seven clip: '+slot)
        animations['animations/'+slot+'.bin']=payload
        clips[slot]=dict(action=action.name,report=detail,markers=[(m.name,m.frame) for m in action.pose_markers])
        if grabs and slot!='DASH_ATTACK'and slot not in GROUND_MOTIONS and slot not in AIR_MOTIONS:
            expected=grabs['original_native_clips'][slot]if slot in grabs['original_native_clips']else grabs['actions'][slot]['sha256']
            if hashlib.sha256(payload).hexdigest()!=expected:raise ValueError('Grab preserved/new native clip differs: '+slot)
        if combat and slot not in GRABS and slot!='DASH_ATTACK'and slot not in GROUND_MOTIONS and slot not in AIR_MOTIONS:
            expected=combat['original_native_clips'][slot]if slot in combat['original_native_clips']else combat['actions'][slot]['sha256']
            if hashlib.sha256(payload).hexdigest()!=expected:raise ValueError('Combat preserved/new native clip differs: '+slot)
        if attacks and slot not in COMBAT and slot not in GRABS and slot!='DASH_ATTACK'and slot not in GROUND_MOTIONS and slot not in AIR_MOTIONS:
            expected=attacks['original_native_clips'][slot]if slot in attacks['original_native_clips']else attacks['actions'][slot]['sha256']
            if hashlib.sha256(payload).hexdigest()!=expected:raise ValueError('A preserved/new native clip differs: '+slot)
        if recovery and slot not in ATTACKS and slot not in COMBAT and slot not in GRABS and slot!='DASH_ATTACK'and slot not in GROUND_MOTIONS and slot not in AIR_MOTIONS:
            expected=recovery['original_native_clips'][slot]if slot in recovery['original_native_clips']else recovery['actions'][slot]['sha256']
            if hashlib.sha256(payload).hexdigest()!=expected:raise ValueError('Preserved/new recovery native clip differs: '+slot)
    projectile=bpy.data.objects['DrMundoBonesawSource'];mesh=projectile.data
    colors=mesh.color_attributes['SourceDiffuse']
    triangles=[]
    for poly in mesh.polygons:
        triangles.append([(tuple(round(v*333.333333333*actor_size) for v in mesh.vertices[i].co),
                           tuple(round(v*255) for v in colors.data[i].color_srgb)) for i in poly.vertices])
    triangles,projectile_alignment=align_projectile_source(triangles)
    if classic:
        rotation=Matrix(projectile_alignment['model_to_projectile_rotation'])
        unscaled_center=rotation.inverted()@Vector(projectile_alignment['source_grip_center_native'])/actor_size
        from scripts.blitz_humanoid.rig import runtime_world_matrices
        hand=next(j['index'] for j in profile['joints'] if j['name']=='hand.R')
        local_center=runtime_world_matrices(profile)[hand].to_3x3().inverted()@unscaled_center
        words=[struct.unpack('>I',struct.pack('>f',v))[0] for v in local_center]
        visual=('// Generated actual classic held/throw synchronization; native hand-local units.\n'
            'scope DrMundoCleaverVisual {\n'+''.join(f'    constant LOCAL_{axis}_BITS(0x{word:08X})\n' for axis,word in zip('XYZ',words))+
            f'    constant DEFAULT_FIGHTER_SIZE_BITS(0x{struct.unpack(">I",struct.pack(">f",actor_size))[0]:08X})\n'+'}\n').encode('ascii')
        projectile_alignment.update(default_fighter_size=actor_size,weapon_dobj_scale=[1,1,1],
            source_model_geometry_scaled_by_default_fighter_size=True,
            unscaled_hand_center_model_native=list(unscaled_center),native_hand_local_muzzle=list(local_center))
    character_requests=('\n'.join(f'{v:04X} native donor resource' for v in profile['donor']['character']['dependencies'])+'\nEND OF REQ LIST\n').encode('ascii')
    files={'main.bin':main,'character.bin':model,**animations,'bonesaw.bin':projectile_bytes(dict(triangles=triangles)),
           'moves_data.asm':move_data(clips),'main_reqlist.txt':requests,'character_reqlist.txt':character_requests,
           'drmundo.blend':source.read_bytes()}
    if classic:files['cleaver_visual.asm']=visual
    if motions:files['motions_data.asm']=motion_moves(clips,motions)
    if air:files['air_motions_data.asm']=air_moves(clips,air,air_evidence['reference'])
    recovery_geometry=None
    runtime_reference=None
    attack_geometry=None
    combat_geometry=None
    grab_geometry=None
    grab_runtime_identity=None
    dash_geometry=None
    if recovery:
        from scripts.drmundo.runtime_ledger import select,RUNTIME
        files[RUNTIME],runtime_reference=select(package,args.runtime_reference)
        if hashlib.sha256(model).hexdigest()!=BASELINE_MODEL:raise ValueError('Recovery changed actual classic body/texture bytes')
        obj=bpy.data.objects['DrMundo_Riot_import'];attribute=obj.data.attributes['ClassicSourceWeapon']
        from scripts.blitz_humanoid.rig import runtime_world_matrices
        to_hand=runtime_world_matrices(profile)[12].inverted()@Matrix(profile['authoring_to_runtime']).to_4x4()
        weapon_triangles=[[tuple(round(v)for v in to_hand@obj.data.vertices[i].co)for i in poly.vertices]for poly in obj.data.polygons if attribute.data[poly.index].value]
        args.output.mkdir(parents=True,exist_ok=True);proof={}
        # Native main is re-patched by the strict classic bundler below. Its
        # frozen canonical version supplies those exact eleven measured boxes.
        native_main=(package/'main.bin').read_bytes()
        for name,payload in {'main.bin':main,'character.bin':model,**animations,'native-reference-main.bin':native_main}.items():
            path=args.output/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(payload)
        proof.update(native_attribute_reference_main_sha256=hashlib.sha256(native_main).hexdigest(),source_weapon_triangles=weapon_triangles)
        from scripts.drmundo.native_recovery import geometry
        try:recovery_geometry=geometry(profile,native_main,model,{s:animations['animations/'+s+'.bin']for s in clips},weapon_triangles,proof,len(triangles))
        finally:(args.output/'native-recovery-evidence.json').write_text(json.dumps(proof,indent=2)+'\n')
        recovery_geometry['native_attribute_main_sha256']=hashlib.sha256(native_main).hexdigest()
        files['recovery_data.asm']=recovery_moves(clips,recovery_geometry)
        if attacks:
            from scripts.drmundo.native_attacks import geometry as audit_attacks
            attack_proof={}
            try:attack_geometry=audit_attacks(profile,native_main,{s:animations['animations/'+s+'.bin']for s in clips},proof,attack_proof)
            finally:(args.output/'native-attacks-evidence.json').write_text(json.dumps(attack_proof,indent=2)+'\n')
            files['attacks_data.asm']=attack_moves(clips,attack_geometry)
            files['DrMundoAttacks.asm']=attack_bindings()
        if combat:
            from scripts.drmundo.native_combat import geometry as audit_combat,source_parity
            combat_proof={}
            try:
                combat_geometry=audit_combat(profile,native_main,{s:animations['animations/'+s+'.bin']for s in clips},proof,combat_proof)
                source_parity(profile,rig,{s:animations['animations/'+s+'.bin']for s in clips},clips,proof,combat_proof)
            finally:(args.output/'native-combat-evidence.json').write_text(json.dumps(combat_proof,indent=2)+'\n')
            files['combat_data.asm']=combat_moves(clips,combat_geometry)
            files['DrMundoCombat.asm']=combat_bindings()
        if grabs:
            from scripts.drmundo.native_grabs import geometry as audit_grabs,source_parity as grab_parity
            grab_proof={}
            try:
                grab_geometry=audit_grabs(profile,native_main,{s:animations['animations/'+s+'.bin']for s in clips},proof,grab_proof)
                grab_parity(profile,rig,{s:animations['animations/'+s+'.bin']for s in clips},clips,proof,grab_proof)
            finally:(args.output/'native-grabs-evidence.json').write_text(json.dumps(grab_proof,indent=2)+'\n')
            files['grabs_data.asm']=grab_moves(clips,grab_geometry)
            runtime=args.grab_runtime.resolve()if args.grab_runtime else package/'DrMundoGrabs.asm'
            if not runtime.is_file():raise FileNotFoundError('Use explicit --grab-runtime for the first uninstalled matched stage: '+str(runtime))
            files['DrMundoGrabs.asm']=runtime.read_bytes()
            grab_runtime_identity=dict(path='DrMundoGrabs.asm',artifact_sha256=artifact_digest('DrMundoGrabs.asm',files['DrMundoGrabs.asm']),
                role='New character-owned left-palm native grab/throw module; compiled qualification is captured separately')
        if dash:
            from scripts.drmundo.native_dash import geometry as audit_dash,source_parity as dash_parity
            dash_proof={}
            try:
                dash_geometry=audit_dash(profile,native_main,animations['animations/IDLE.bin'],dash_body,animations['animations/DASH_ATTACK.bin'],dash,proof,dash_proof)
                dash_parity(profile,rig,dash_body,clips['DASH_ATTACK'],proof,dash_proof)
            finally:(args.output/'native-dash-evidence.json').write_text(json.dumps(dash_proof,indent=2)+'\n')
            files['dash_data.asm']=dash_moves(clips['DASH_ATTACK'],dash_geometry,dash['native_reference'])
    if len(model)>256000:raise ValueError('Mundo actual-source model exceeds working budget')
    lock=ROOT/'scripts/drmundo'/('classic-source-lock.json' if classic else 'source-lock.json')
    manifest=dict(schema='drmundo-source-export-v2',source='Riot League of Legends patch'+('11.11 classic pre-rework' if classic else '15.8')+' SKN geometry and diffuse textures',
        source_variant='classic-11.11' if classic else 'modern-15.8',
        source_lock_sha256=hashlib.sha256(lock.read_bytes()).hexdigest(),
        blend_sha256=before,profile_sha256=hashlib.sha256(args.profile.read_bytes()).hexdigest(),
        main_sha256=hashlib.sha256(main).hexdigest(),character_sha256=hashlib.sha256(model).hexdigest(),
        triangles=report['triangles'],model_bytes=len(model),import_report=imported,
        custom_cleaver_implemented=True,custom_regeneration_implemented=True,live_gameplay_verified=False,
        projectile_source=dict(actual_fitted_weapon_faces=len(triangles),diffuse_mode='sampled source vertex colors',
                               **projectile_alignment),
        animations=clips,projectile_residency=residency,
        own_recovery=bool(recovery),recovery_authoring=recovery,recovery_geometry=recovery_geometry,
        own_attacks=bool(attacks),attack_authoring=attacks,attack_geometry=attack_geometry,
        own_combat=bool(combat),combat_authoring=combat,combat_geometry=combat_geometry,
        own_grabs=bool(grabs),grab_authoring=grabs,grab_geometry=grab_geometry,grab_runtime_identity=grab_runtime_identity,
        own_dash=bool(dash),dash_authoring=dash,dash_geometry=dash_geometry,dash_body_animation_hex=dash_body.hex()if dash else None,
        generated_text_hash_mode='lf_normalized',
        generated_files={name:artifact_digest(name,data) for name,data in files.items()})
    if runtime_reference:manifest['recovery_runtime_reference']=runtime_reference
    if motions:manifest.update(own_major_motions=True,motion_authoring=motions,motion_reviewed_evidence=motion_evidence)
    if air:manifest.update(own_air_motions=True,air_authoring=air,air_reviewed_evidence=air_evidence,air_body_animation_hex=air_bodies)
    files['source-manifest.json']=(json.dumps(manifest,indent=2)+'\n').encode()
    args.output.mkdir(parents=True,exist_ok=True)
    for name,data in files.items():
        target=args.output/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
    detail=dict(**manifest,files={name:dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest()) for name,data in files.items()})
    (args.output/'report.json').write_text(json.dumps(detail,indent=2)+'\n')
    if hashlib.sha256(source.read_bytes()).hexdigest()!=before:raise ValueError('Signature export changed authored source')
    print(json.dumps(dict(model_bytes=len(model),triangles=report['triangles'],bonesaw_source_faces=len(triangles))))


if __name__=='__main__':main()
