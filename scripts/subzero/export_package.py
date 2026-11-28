"""Read the saved Sub-Zero scene and export a matched native baseline package."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import bpy

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_model import export_model
from scripts.blitz_humanoid.export_animation import export_action
from scripts.humanoid.neutral_special import append_bullet_dependency
from scripts.subzero.ice_move import SLOTS,projectile_bytes,move_data
from scripts.subzero.special_data import SPECIALS,BASELINE_SCENE,BASELINE_MODEL,move_data as special_moves
from scripts.subzero.native_specials import geometry as native_geometry
from scripts.subzero.source_contract import snapshot as source_snapshot,compare as compare_source
from scripts.subzero.attack_data import ATTACKS,move_data as attack_moves,bindings as attack_bindings
from scripts.subzero.combat_data import COMBAT,move_data as combat_moves,bindings as combat_bindings
from scripts.subzero.grab_data import GRABS,move_data as grab_moves


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--donor-dir',type=Path,required=True)
    ap.add_argument('--output-dir',type=Path,required=True)
    ap.add_argument('--grab-runtime',type=Path)
    ap.add_argument('--motion-audit',type=Path)
    ap.add_argument('--air-evidence',type=Path)
    ap.add_argument('--taunt-evidence',type=Path)
    ap.add_argument('--menu-evidence',type=Path)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    package=ROOT/'extra_characters/SubZero'
    profile=load_profile(package/'profile.json')
    rig=bpy.data.objects['HumanoidRig']
    if 'subzero_mk4_fit_report' not in bpy.context.scene:
        raise ValueError('Export requires the reviewed actual MK4 mesh; procedural fallback is retired')
    imported=json.loads(bpy.context.scene['subzero_mk4_fit_report'])
    if imported['missing_original_faces'] or not imported['native_rest_rig_preserved']:
        raise ValueError('Actual source-face coverage or preserved native rig contract is incomplete')
    if 'subzero_menu_authoring' in bpy.context.scene:
        if args.grab_runtime or args.motion_audit or args.air_evidence or args.taunt_evidence:
            raise ValueError('Menu export cannot replace historical runtime/air/taunt evidence')
        from scripts.subzero.export_menus import export
        report = export(package, args.donor_dir, args.output_dir, profile, rig, args.menu_evidence)
        print(json.dumps(dict(character='Sub-Zero', matched_files=len(report['files']), owned_clips=len(report['animations']), source_sha256=report['source_blend_sha256'], status='menu95_fresh_native_acceptance_pending')))
        return
    if args.menu_evidence or json.loads((package/'export-manifest.json').read_text(encoding='utf-8')).get('own_original_menus'):
        raise ValueError('Installed menu export requires its exact canonical07b saved scene')
    if 'subzero_taunt_authoring' in bpy.context.scene:
        if args.grab_runtime or args.motion_audit or args.air_evidence:
            raise ValueError('Taunt export cannot replace historical runtime/motion/air evidence')
        from scripts.subzero.export_taunt import export
        report = export(package, args.donor_dir, args.output_dir, profile, rig, args.taunt_evidence)
        print(json.dumps(dict(character='Sub-Zero', matched_files=len(report['files']), owned_clips=len(report['animations']), source_sha256=report['source_blend_sha256'], status='taunt_stage_fresh_native_acceptance_pending')))
        return
    if args.taunt_evidence or json.loads((package/'export-manifest.json').read_text(encoding='utf-8')).get('own_taunt'):
        raise ValueError('Installed taunt export requires its exact canonical saved scene')
    if 'subzero_air_authoring' in bpy.context.scene:
        if args.grab_runtime or args.motion_audit:
            raise ValueError('Air export cannot replace historical runtime or ground-motion evidence')
        from scripts.subzero.export_air import export
        report = export(package, args.donor_dir, args.output_dir, profile, rig, args.air_evidence)
        print(json.dumps(dict(character='Sub-Zero', matched_files=len(report['files']), owned_clips=len(report['animations']), source_sha256=report['source_blend_sha256'], status='air_stage_native_compiled_acceptance_pending')))
        return
    if args.air_evidence or json.loads((package/'export-manifest.json').read_text(encoding='utf-8')).get('own_air_motions'):
        raise ValueError('Installed air export requires its exact canonical saved air scene')
    special=json.loads(bpy.context.scene['subzero_special_authoring'])if 'subzero_special_authoring'in bpy.context.scene else None
    attacks=json.loads(bpy.context.scene['subzero_attacks_authoring'])if 'subzero_attacks_authoring'in bpy.context.scene else None
    combat=json.loads(bpy.context.scene['subzero_combat_authoring'])if 'subzero_combat_authoring'in bpy.context.scene else None
    grabs=json.loads(bpy.context.scene['subzero_grab_authoring'])if 'subzero_grab_authoring'in bpy.context.scene else None
    dash=json.loads(bpy.context.scene['subzero_dash_authoring'])if 'subzero_dash_authoring'in bpy.context.scene else None
    motions=json.loads(bpy.context.scene['subzero_motion_authoring'])if 'subzero_motion_authoring'in bpy.context.scene else None
    if motions:
        contract=json.loads(bpy.context.scene['subzero_motion_original_source_contract'])
        if not dash or len(contract['actions'])!=36 or hashlib.sha256(json.dumps(contract,sort_keys=True).encode()).hexdigest()!=motions['original_source_contract_sha256']:
            raise ValueError('Motion original36-Action source contract differs')
        differences=compare_source(contract,source_snapshot())
        if differences:raise ValueError('Motion changed original36Actions/body/pixels/rig: '+json.dumps(differences))
        for name,expected in motions['original_pose_markers'].items():
            if [[m.name,m.frame]for m in bpy.data.actions[name].pose_markers]!=expected:
                raise ValueError('Motion changed an original source marker: '+name)
    if dash:
        contract=json.loads(bpy.context.scene['subzero_dash_original_source_contract'])
        if not grabs or hashlib.sha256(json.dumps(contract,sort_keys=True).encode()).hexdigest()!=dash['original_source_contract_sha256']:raise ValueError('Dash original full source contract differs')
        differences=compare_source(contract,source_snapshot())
        if differences:raise ValueError('Dash changed original35Actions/body/shaders/rig: '+json.dumps(differences))
        for name,expected in dash['original_pose_markers'].items():
            if [[m.name,m.frame]for m in bpy.data.actions[name].pose_markers]!=expected:raise ValueError('Dash changed original source markers: '+name)
    if grabs:
        contract=json.loads(bpy.context.scene['subzero_grab_original_source_contract'])
        if not combat or hashlib.sha256(json.dumps(contract,sort_keys=True).encode()).hexdigest()!=grabs['original_source_contract_sha256']:raise ValueError('Grab original full source contract differs')
        differences=compare_source(contract,source_snapshot())
        if differences:raise ValueError('Grab changed original body/shaders/thirtyoneActions: '+json.dumps(differences))
        for name,expected in grabs['original_pose_markers'].items():
            if [[m.name,m.frame]for m in bpy.data.actions[name].pose_markers]!=expected:raise ValueError('Grab changed original source markers: '+name)
    if combat:
        contract=json.loads(bpy.context.scene['subzero_combat_original_source_contract'])
        if not attacks or hashlib.sha256(json.dumps(contract,sort_keys=True).encode()).hexdigest()!=combat['original_source_contract_sha256']:raise ValueError('Combat original full source contract differs')
        differences=compare_source(contract,source_snapshot())
        if differences:raise ValueError('Combat changed original body/shaders/sixteenActions: '+json.dumps(differences))
        for name,expected in combat['original_pose_markers'].items():
            if [[m.name,m.frame]for m in bpy.data.actions[name].pose_markers]!=expected:raise ValueError('Combat changed original source markers: '+name)
    if attacks:
        contract=json.loads(bpy.context.scene['subzero_attacks_original_source_contract'])
        if not special or hashlib.sha256(json.dumps(contract,sort_keys=True).encode()).hexdigest()!=attacks['original_source_contract_sha256']:raise ValueError('A original full source contract differs')
        differences=compare_source(contract,source_snapshot())
        if differences:raise ValueError('A changed original body/shaders/nineActions: '+json.dumps(differences))
        for name,expected in attacks['original_pose_markers'].items():
            if [[m.name,m.frame]for m in bpy.data.actions[name].pose_markers]!=expected:raise ValueError('A changed original source markers: '+name)
    if special:
        if special['source_sha256']!=BASELINE_SCENE or special['actual_body_material_uv_pixels_weights_rest_exact']is not True:raise ValueError('Owned source baseline differs')
        contract=json.loads(bpy.context.scene['subzero_original_source_contract'])
        if hashlib.sha256(json.dumps(contract,sort_keys=True).encode()).hexdigest()!=special['original_contract_sha256']:raise ValueError('Original full art/shader contract changed')
        differences=compare_source(contract,source_snapshot())
        if differences:raise ValueError('Original art/shaders/unused IDs differ: '+json.dumps(differences))
    main_data,model_data,model=export_model(profile,rig,(args.donor_dir/'main.bin').read_bytes(),
                                           (args.donor_dir/'character.bin').read_bytes())
    bindings=json.loads((package/'animation_sources.json').read_text())
    if special:
        bindings.update({slot:dict(action='SUBZERO_'+slot,loop=row.get('loop',False))for slot,row in SPECIALS.items()})
        bindings['_status']='Owned ice shot plus original finite Slide/rising palm/helpless/landing. Remaining inherited motion/combat is compatibility, live acceptance pending.'
    if attacks:bindings.update({slot:dict(action='SUBZERO_'+slot,loop=False)for slot in ATTACKS})
    if combat:bindings.update({slot:dict(action='SUBZERO_'+slot,loop=False)for slot in COMBAT})
    if grabs:bindings.update({slot:dict(action='SUBZERO_'+slot,loop=False)for slot in GRABS})
    animations={};actions={}
    for slot in ('IDLE',*SLOTS,*(SPECIALS if special else ()),*(ATTACKS if attacks else ()),*(COMBAT if combat else ()),*(GRABS if grabs else ())):
        binding=bindings[slot];action=bpy.data.actions[binding['action']]
        data,animation_report=export_action(profile,rig,action,loop=binding['loop'])
        animations['animations/'+slot+'.bin']=data
        actions[slot]=dict(action=action.name,report=animation_report,
            markers=[(marker.name,marker.frame) for marker in action.pose_markers])
        if special and slot in ('IDLE',*SLOTS)and hashlib.sha256(data).hexdigest()!=special['original_native_bytes'][slot]:raise ValueError('Original three reviewed clips changed')
        if special and slot in SPECIALS and hashlib.sha256(data).hexdigest()!=special['actions'][slot]['sha256']:raise ValueError('Saved owned special Action changed')
        if attacks and (slot in attacks['original_native_clips']or slot in ATTACKS):
            expected=attacks['original_native_clips'][slot]if slot in attacks['original_native_clips']else attacks['actions'][slot]['sha256']
            if hashlib.sha256(data).hexdigest()!=expected:raise ValueError('A preserved/new native clip differs: '+slot)
        if combat and slot not in GRABS:
            expected=combat['original_native_clips'][slot]if slot in combat['original_native_clips']else combat['actions'][slot]['sha256']
            if hashlib.sha256(data).hexdigest()!=expected:raise ValueError('Combat preserved/new native clip differs: '+slot)
        if grabs:
            expected=grabs['original_native_clips'][slot]if slot in grabs['original_native_clips']else grabs['actions'][slot]['sha256']
            if hashlib.sha256(data).hexdigest()!=expected:raise ValueError('Grab preserved/new native clip differs: '+slot)
    main_data,main_requests,residency=append_bullet_dependency(profile,main_data)
    character_requests=('\n'.join([f'{file_id:04X} native donor resource'
        for file_id in profile['donor']['character']['dependencies']]+['END OF REQ LIST'])+'\n').encode('ascii')
    if len(model_data)>=0x3FFFC:raise ValueError('Sub-Zero model exceeds resource limit')
    if special and hashlib.sha256(model_data).hexdigest()!=BASELINE_MODEL:raise ValueError('Actual selected body/texture native bytes changed')
    files={'main.bin':main_data,'character.bin':model_data,**animations,
        'ice_shot.bin':projectile_bytes(),'moves_data.asm':move_data(actions),
        'main_reqlist.txt':main_requests,'character_reqlist.txt':character_requests,
        'subzero.blend':Path(bpy.data.filepath).read_bytes()}
    args.output_dir.mkdir(parents=True,exist_ok=True)
    geometry=None
    attack_geometry=None
    combat_geometry=None
    grab_geometry=None;grab_runtime_identity=None
    if special:
        from scripts.subzero.ice_move import OUTPUTS
        for name in OUTPUTS:
            if name!='subzero.blend'and files[name]!=(package/name).read_bytes():raise ValueError('Frozen original core export changed: '+name)
        proof={}
        for name,data in {'main.bin':main_data,'character.bin':model_data,**animations}.items():
            path=args.output_dir/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
        try:geometry,unused=native_geometry(profile,main_data,model_data,{s:animations['animations/'+s+'.bin']for s in actions},proof)
        finally:(args.output_dir/'native-special-evidence.json').write_text(json.dumps(proof,indent=2)+'\n')
        files['special_data.asm']=special_moves(actions,geometry);files['animation_sources.json']=(json.dumps(bindings,indent=2)+'\n').encode()
        if attacks:
            from scripts.subzero.native_attacks import geometry as audit_attacks,source_parity
            proof={};native_animations={s:animations['animations/'+s+'.bin']for s in actions}
            try:
                attack_geometry=audit_attacks(profile,main_data,model_data,native_animations,proof)
                source_parity(profile,rig,native_animations,actions,proof)
            finally:(args.output_dir/'native-attacks-evidence.json').write_text(json.dumps(proof,indent=2)+'\n')
            files['attacks_data.asm']=attack_moves(actions,attack_geometry);files['SubZeroAttacks.asm']=attack_bindings()
            if combat:
                from scripts.subzero.native_combat import geometry as audit_combat
                proof={}
                try:
                    combat_geometry=audit_combat(profile,main_data,model_data,native_animations,combat,proof)
                    source_parity(profile,rig,native_animations,actions,proof,rows=COMBAT)
                finally:(args.output_dir/'native-combat-evidence.json').write_text(json.dumps(proof,indent=2)+'\n')
                files['combat_data.asm']=combat_moves(actions,combat_geometry);files['SubZeroCombat.asm']=combat_bindings()
                if grabs:
                    from scripts.subzero.native_grabs import geometry as audit_grabs
                    from scripts.subzero.grabs_stage import select_runtime
                    proof={}
                    try:
                        grab_geometry=audit_grabs(profile,main_data,model_data,native_animations,grabs,proof)
                        source_parity(profile,rig,native_animations,actions,proof,rows=GRABS)
                    finally:(args.output_dir/'native-grab-evidence.json').write_text(json.dumps(proof,indent=2)+'\n')
                    files['grabs_data.asm']=grab_moves(actions,grab_geometry);files['SubZeroGrabs.asm'],grab_runtime_identity=select_runtime(package,args.grab_runtime)
    for name,data in files.items():
        path=args.output_dir/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
    report=dict(character='Sub-Zero',status='ice_shot_offline_export_runtime_unverified',
        model_source_kind=bpy.context.scene['source_status'],signature_ice_shot='implemented_offline_runtime_unverified',
        source_blend_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
        model=model,animation=actions['IDLE']['report'],animations=actions,projectile_residency=residency,
        freeze_dependency='existing extra_imports/Freeze.asm real on_damage/enter/update/thaw hooks',
        imported_mesh=imported,
        own_specials=bool(special),special_authoring=special,special_geometry=geometry,
        own_attacks=bool(attacks),attack_authoring=attacks,attack_geometry=attack_geometry,
        own_combat=bool(combat),combat_authoring=combat,combat_geometry=combat_geometry,
        own_grabs=bool(grabs),grab_authoring=grabs,grab_geometry=grab_geometry,grab_runtime_identity=grab_runtime_identity,
        profile_sha256=hashlib.sha256((package/'profile.json').read_bytes()).hexdigest(),
        files={name:dict(bytes=len(data),
        sha256=hashlib.sha256(data).hexdigest()) for name,data in files.items()})
    if special:
        compact=dict(report,model={k:v for k,v in model.items()if k!='packed_triangles'})
        payload=(json.dumps(compact,indent=2)+'\n').encode();(args.output_dir/'export-manifest.json').write_bytes(payload)
        report['files']['export-manifest.json']=dict(bytes=len(payload),sha256=hashlib.sha256(payload).hexdigest())
    (args.output_dir/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    if attacks:
        from scripts.subzero.attacks_stage import finalize
        finalize(args.output_dir,package)
        if combat:
            from scripts.subzero.combat_stage import finalize as finalize_combat
            finalize_combat(args.output_dir,package)
            if grabs:
                from scripts.subzero.grabs_stage import finalize as finalize_grabs
                finalize_grabs(args.output_dir,package)
                if dash:
                    from scripts.subzero.dash_data import native_clip,DASH
                    from scripts.subzero.native_dash import geometry as dash_geometry
                    from scripts.subzero.native_attacks import source_parity
                    from scripts.subzero.dash_stage import finalize as finalize_dash
                    action=bpy.data.actions['SUBZERO_DASH_ATTACK'];body,detail=export_action(profile,rig,action)
                    native=native_clip(body,bytes.fromhex(dash['original_root_script_hex']),dash['native_reference'])
                    if hashlib.sha256(body).hexdigest()!=dash['actions']['DASH_ATTACK']['body_sha256']or hashlib.sha256(native).hexdigest()!=dash['actions']['DASH_ATTACK']['sha256']:raise ValueError('Saved dash source/native payload differs')
                    clip=dict(action=action.name,report=detail,markers=[[m.name,m.frame]for m in action.pose_markers]);proof={}
                    try:
                        g=dash_geometry(profile,main_data,model_data,animations['animations/ICE_SHOT_GROUND.bin'],body,native,dash,proof)
                        source_parity(profile,rig,{'DASH_ATTACK':body},{'DASH_ATTACK':clip},proof,rows={'DASH_ATTACK':DASH})
                    finally:(args.output_dir/'native-dash-evidence.json').write_text(json.dumps(proof,indent=2)+'\n')
                    finalize_dash(args.output_dir,package,dash,body,native,clip,g)
                    if motions:
                        from scripts.subzero.motion_stage import finalize as finalize_motions
                        from scripts.subzero.motion_data import SLOTS as MOTIONS
                        current=json.loads((package/'export-manifest.json').read_text(encoding='utf-8'))
                        if args.motion_audit:
                            proof=json.loads(args.motion_audit.read_text(encoding='utf-8'))
                            audit_raw_sha256=hashlib.sha256(args.motion_audit.read_bytes()).hexdigest()
                        elif current.get('own_motions'):
                            proof=current['motion_geometry'];audit_raw_sha256=current['motion_audit_raw_sha256']
                        else:raise ValueError('First motion export requires the exact reviewed full saved-source audit')
                        motions['candidate_sha256']=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()
                        new_clips={}
                        for slot in MOTIONS:
                            row=motions['motion_tuning'][slot];action=bpy.data.actions[row['action_name']]
                            data,detail=export_action(profile,rig,action,loop=row['loop'])
                            if hashlib.sha256(data).hexdigest()!=motions['actions'][slot]['sha256']:
                                raise ValueError('Saved source/new motion bytes changed: '+slot)
                            (args.output_dir/'animations'/(slot+'.bin')).write_bytes(data)
                            new_clips[slot]=dict(action=action.name,report=detail,markers=[[m.name,m.frame]for m in action.pose_markers])
                        finalize_motions(args.output_dir,package,motions,new_clips,proof,audit_raw_sha256)
    print(json.dumps(dict(character='Sub-Zero',model_bytes=len(model_data),
                         triangles=model['triangles'],idle_bytes=len(animations['animations/IDLE.bin']))))


if __name__=='__main__':main()
