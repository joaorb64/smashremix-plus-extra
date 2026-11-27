"""Stage the complete selected-body/spear/new-special set; never install here."""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import bpy
from mathutils import Matrix

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT));sys.path.append(str(ROOT/'.venv/Lib/site-packages'))
from scripts.scorpion.source_contract import PACKAGE,sha,content_sha,assert_preserved,action_fingerprint
from scripts.blitz_humanoid.profile import read_donor,load_profile
from scripts.blitz_humanoid.export_model import export_model
from scripts.blitz_humanoid.export_animation import export_action
from scripts.scorpion.spear_data import build_events,build_projectile
from scripts.scorpion.flame_data import build as build_flame
from scripts.scorpion.specials_data import build as build_specials,main_source,SLOTS,ALL_SLOTS
from scripts.scorpion.audit_specials import audit
from scripts.scorpion.verify_specials import logical_bytes,verify,PROTECTED_SIGNATURE_FILES,PROTECTED_NORMAL_FILES,PROTECTED_POWER_FILES
from scripts.scorpion.source_path import select_source
from scripts.scorpion.spear_lifecycle_update import RUNTIME_UPDATES,update_reference
from scripts.scorpion.attack_data import ATTACKS,move_data as attack_moves,integration_source as attack_integration
from scripts.scorpion.audit_attacks import audit as audit_attacks
from scripts.scorpion.combat_data import COMBAT
from scripts.scorpion.combat_moves import move_data as combat_moves,integration_source as combat_integration
from scripts.scorpion.audit_combat import audit as audit_combat
from scripts.scorpion.grab_data import GRABS
from scripts.scorpion.grab_moves import move_data as grab_moves,integration_source as grab_integration
from scripts.scorpion.audit_grabs import audit as audit_grabs


def saved_flames(profile):
    conversion=Matrix(profile['authoring_to_runtime']).to_4x4();geometry={}
    for obj in bpy.data.scenes['ScorpionFlameSource'].objects:
        role=obj['scorpion_flame_role'];points=[conversion@obj.matrix_world@v.co for v in obj.data.vertices]
        if role not in ('outer','core') or role in geometry or max(abs(c-round(c)) for v in points for c in v)>.001:raise ValueError('Saved flame not at actual native coordinates')
        geometry[role]=dict(vertices=[tuple(round(c) for c in v) for v in points],faces=[tuple(p.vertices) for p in obj.data.polygons],color=[round(v*255) for v in obj.data.materials[0].diffuse_color])
    return geometry


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--study-dir',type=Path,required=True)
    p.add_argument('--blend',type=Path);p.add_argument('--runtime-dir',type=Path);p.add_argument('--rom',type=Path,default=ROOT/'smashremix/roms/original.z64')
    p.add_argument('--grab-runtime',type=Path,help='Explicit first-stage reviewed draft; subsequent routine export uses canonical ScorpionGrabs.asm')
    p.add_argument('--runtime-update',action='append',choices=RUNTIME_UPDATES,default=[],help='Explicit bounded canonical-runtime correction; all other source/native/reference guards stay strict')
    p.add_argument('--runtime-update-evidence',type=Path,help='Captured assertion-only old-ROM spear lifecycle summary, required for its reference update')
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=a.output_dir.resolve();study=a.study_dir.resolve()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared lease')
    if (folder/'report.json').exists():raise ValueError('Preserve complete previous stage')
    metadata=study/next(n for n in ('authoring.json','grab-source.json','combat-source.json','attack-source.json','special-source.json')if (study/n).exists())
    source_report=json.loads(metadata.read_text());grab_study='grab_tuning'in source_report;grab_report=copy.deepcopy(source_report)if grab_study else None
    combat_study=grab_study or 'combat_tuning' in source_report;combat_report=copy.deepcopy(json.loads((PACKAGE/'combat-source.json').read_text())if grab_study else source_report)if combat_study else None
    attack_study=combat_study or 'attack_tuning' in source_report
    attack_report=copy.deepcopy(json.loads((PACKAGE/'attack-source.json').read_text())if combat_study else source_report)if attack_study else None
    if grab_study:
        base=json.loads((PACKAGE/'special-source.json').read_text());base.update(source_report);source_report=base
        proof_path=study/'source-native-grab-audit.json'
        grab_audit=json.loads(proof_path.read_text())if proof_path.exists()else source_report.get('source_native_audit')
        if not grab_audit or not grab_audit['pass_all']or grab_audit['candidate_sha256']!=source_report['candidate_sha256']or grab_audit['old_source_actions_readback']!=29:raise ValueError('Requires current direct grab proof and all29 old Actions')
        receipt_path=study/'packed-grab-side-verified-gifs.json'
        grab_previews={'packed-grab-side':json.loads(receipt_path.read_text())if receipt_path.exists()else source_report.get('reviewed_previews',{}).get('packed-grab-side')}
        if not grab_previews['packed-grab-side']or grab_previews['packed-grab-side']['candidate_sha256']!=source_report['candidate_sha256']or len(grab_previews['packed-grab-side']['outputs'])!=4:raise ValueError('Requires all four matched grab previews')
        combat_audit=combat_report['source_native_audit'];combat_previews=combat_report['reviewed_previews']
        source_audit=attack_report['source_native_audit'];reviewed=attack_report['reviewed_previews']
        if not combat_audit['pass_all']or not combat_report['packed_combat_audit']['pass_all']or not source_audit['pass_all']or not attack_report['packed_attack_audit']['pass_all']:raise ValueError('Accepted28-clip source/native proof missing')
    elif combat_study:
        base=json.loads((PACKAGE/'special-source.json').read_text());base.update(source_report);source_report=base
        proof_path=study/'source-native-combat-audit.json'
        combat_audit=json.loads(proof_path.read_text())if proof_path.exists()else source_report.get('source_native_audit')
        if not combat_audit or not combat_audit['pass_all']or combat_audit['candidate_sha256']!=source_report['candidate_sha256']or combat_audit['old_source_actions_readback']!=16:raise ValueError('Requires current saved-source/native combat and old16-Action proof')
        receipt_path=study/'packed-combat-side-verified-gifs.json'
        combat_previews={'packed-combat-side':json.loads(receipt_path.read_text())if receipt_path.exists()else source_report.get('reviewed_previews',{}).get('packed-combat-side')}
        if not combat_previews['packed-combat-side']or combat_previews['packed-combat-side']['candidate_sha256']!=source_report['candidate_sha256']or len(combat_previews['packed-combat-side']['outputs'])!=13:raise ValueError('Requires all thirteen matched combat previews')
        # The accepted A review is historical evidence. Current direct proof
        # independently reopens and verifies all sixteen original Actions;
        # below, all fifteen old BINs and all A data are also byte-identical.
        source_audit=attack_report['source_native_audit'];reviewed=attack_report['reviewed_previews']
        if not source_audit['pass_all']or not attack_report['packed_attack_audit']['pass_all']:raise ValueError('Accepted A proof missing')
    elif attack_study:
        # Reuse the accepted special source/provenance, replacing only the
        # explicitly reviewed scene/action-preservation fields from this study.
        base=json.loads((PACKAGE/'special-source.json').read_text());base.update(source_report);source_report=base
        if (study/'source-native-attack-audit.json').exists():source_audit=json.loads((study/'source-native-attack-audit.json').read_text())
        else:source_audit=source_report.get('source_native_audit')
        if not source_audit or not source_audit['pass_all'] or source_audit['candidate_sha256']!=source_report['candidate_sha256']:raise ValueError('Requires accepted direct saved-source/native A proof')
        reviewed={}
        for name in ('packed-attacks-side','packed-jabs-three-quarter'):
            path=study/(name+'-verified-gifs.json')
            reviewed[name]=json.loads(path.read_text()) if path.exists() else source_report.get('reviewed_previews',{}).get(name)
            if not reviewed[name] or reviewed[name]['candidate_sha256']!=source_report['candidate_sha256']:raise ValueError('Requires complete matched A motion previews')
    source=select_source(study,metadata,source_report['candidate'],explicit=a.blend)
    if sha(source)!=source_report['candidate_sha256']:raise ValueError('Source is not the reviewed matched study')
    runtime=(a.runtime_dir or PACKAGE).resolve()
    runtime_paths={n:runtime/n for n in ('ScorpionSpecial.asm','ScorpionFlame.asm')}
    runtime_paths['ScorpionSpear.asm']=PACKAGE/'ScorpionSpear.asm'
    if grab_study:runtime_paths['ScorpionGrabs.asm']=(a.grab_runtime.resolve()if a.grab_runtime else PACKAGE/'ScorpionGrabs.asm')
    runtime_hashes={n:sha(path) for n,path in runtime_paths.items()}
    prior=json.loads((PACKAGE/'source-manifest.json').read_text());profile=load_profile(PACKAGE/'profile.json')
    if (PACKAGE/'special-source.json').exists():verify(PACKAGE,allow_runtime_updates=a.runtime_update)
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];assert_preserved(source_report['preserved_assets'])
    if any(action_fingerprint(bpy.data.actions[n])!=h for n,h in source_report['preserved_actions'].items()):raise ValueError('Reviewed source changed original Actions')
    resources,donor_main,donor_model=read_donor(a.rom)
    main_data,model_data,model_report=export_model(profile,rig,donor_main,donor_model)
    if main_data!=(PACKAGE/'main.bin').read_bytes() or model_data!=(PACKAGE/'character.bin').read_bytes() or model_report['triangles']!=741:raise ValueError('New special export changed the selected MK4 native body/main')
    folder.mkdir(parents=True,exist_ok=True);(folder/'animations').mkdir(exist_ok=True)
    (folder/'main.bin').write_bytes(main_data);(folder/'character.bin').write_bytes(model_data);shutil.copyfile(source,folder/'scorpion.blend')
    bindings=copy.deepcopy(json.loads((PACKAGE/'animation_sources.json').read_text()));reports={}
    for slot in SLOTS:bindings['bindings'][slot]=dict(action='SCORPION_'+slot,loop=slot=='FALL_SPECIAL')
    if attack_study:
        for slot in ATTACKS:bindings['bindings'][slot]=dict(action='SCORPION_'+slot,loop=False)
    if combat_study:
        for slot in COMBAT:bindings['bindings'][slot]=dict(action='SCORPION_'+slot,loop=False)
    if grab_study:
        for slot in GRABS:bindings['bindings'][slot]=dict(action='SCORPION_'+slot,loop=False)
    all_slots=(*ALL_SLOTS,*ATTACKS,*COMBAT,*GRABS)if grab_study else (*ALL_SLOTS,*ATTACKS,*COMBAT)if combat_study else (*ALL_SLOTS,*ATTACKS)if attack_study else ALL_SLOTS
    if set(bindings['bindings'])!=set(all_slots):raise ValueError('Unexpected Scorpion clip binding set')
    for slot in all_slots:
        binding=bindings['bindings'][slot];action=bpy.data.actions[binding['action']];data,report=export_action(profile,rig,action,loop=binding['loop']);report['markers']={m.name:m.frame for m in action.pose_markers};reports[slot]=report
        if slot.startswith('NSP_') and data!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Original spear native animation changed')
        if attack_study and slot in ALL_SLOTS and data!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('A group changed an accepted special animation')
        if combat_study and slot in (*ALL_SLOTS,*ATTACKS)and data!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Power/air group changed an accepted native clip')
        if grab_study and slot in (*ALL_SLOTS,*ATTACKS,*COMBAT)and data!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Grab group changed an accepted native clip')
        if (slot in GRABS if grab_study else slot in COMBAT if combat_study else slot in ATTACKS if attack_study else slot in SLOTS) and data!=(study/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Reviewed native clip changed')
        (folder/'animations'/f'{slot}.bin').write_bytes(data)
    moves=build_events(profile,{n:reports[n] for n in ('NSP_GROUND','NSP_AIR')})
    if moves!=(PACKAGE/'moves_data.asm').read_bytes():raise ValueError('Original spear moves changed')
    conversion=Matrix(profile['authoring_to_runtime']).to_4x4();spear={}
    for obj in bpy.data.scenes['ScorpionProjectileSource'].objects:
        spear[obj['scorpion_projectile_role']]=dict(vertices=[tuple(round(v) for v in conversion@point.co) for point in obj.data.vertices],faces=[tuple(p.vertices) for p in obj.data.polygons],color=[round(v*255) for v in obj.data.materials[0].diffuse_color])
    projectile=build_projectile(spear)
    if projectile!=(PACKAGE/'projectile_data.asm').read_bytes():raise ValueError('Original actual spear/rope geometry changed')
    geometry=saved_flames(profile);flame_data,flame=build_flame(geometry)
    # This audit decodes the real model/animations, independently of target IK.
    audit_source=dict(source_report,animation_reports={n:reports[n] for n in ((*SLOTS,*ATTACKS,*COMBAT,*GRABS)if grab_study else (*SLOTS,*ATTACKS,*COMBAT)if combat_study else (*SLOTS,*ATTACKS) if attack_study else SLOTS)},flame_geometry=geometry,
        canonical_package_sha256={n:sha(PACKAGE/n) for n in source_report['canonical_package_sha256']})
    (folder/'authoring.json').write_text(json.dumps(audit_source,indent=2)+'\n');packed=audit(folder)
    specials,contract=build_specials(reports,packed['physical_punch'],source_report['mouth'],flame);contract['flame']['geometry']=geometry
    if attack_study:
        packed_attacks=audit_attacks(folder)
        (folder/'attacks_data.asm').write_bytes(attack_moves(reports,packed_attacks));(folder/'ScorpionAttacks.asm').write_bytes(attack_integration())
        if combat_study and any(logical_bytes(folder/n)!=logical_bytes(PACKAGE/n)for n in ('attacks_data.asm','ScorpionAttacks.asm')):raise ValueError('Power/air changed accepted A runtime/data')
        attack_report.update(candidate='scorpion.blend',animation_reports={n:reports[n] for n in ATTACKS},source_native_audit=source_audit,
            packed_attack_audit=packed_attacks,reviewed_previews=reviewed,candidate_sha256=source_report['candidate_sha256'])
        if combat_study:
            attack_report['carried_review']=dict(accepted_candidate_sha256=source_audit['candidate_sha256'],current_candidate_sha256=source_report['candidate_sha256'],
                preserved_action_fingerprints={n:source_report['preserved_actions'][n]for n in ('SCORPION_'+s for s in ATTACKS)},all_fifteen_prior_native_bytes_exact=True,
                current_source_readback_audit=('grab-source.json'if grab_study else 'combat-source.json')+':source_native_audit')
        (folder/'attack-source.json').write_text(json.dumps(attack_report,indent=2)+'\n')
        contract['attacks']=dict(original_smash_acting=True,finite_two_jab_chain=True,third_and_rapid_jab_disabled=True,
            attack_tuning=ATTACKS,physical_bounds=packed_attacks['physical_bounds'],manual=attack_report['manual'],live_gameplay_verified=False)
    if combat_study:
        packed_combat=audit_combat(folder)
        (folder/'combat_data.asm').write_bytes(combat_moves(reports,packed_combat));(folder/'ScorpionCombat.asm').write_bytes(combat_integration())
        if grab_study and any(logical_bytes(folder/n)!=logical_bytes(PACKAGE/n)for n in PROTECTED_POWER_FILES if (folder/n).exists()):raise ValueError('Grab group changed accepted A/power runtime/data')
        combat_report.update(candidate='scorpion.blend',animation_reports={n:reports[n]for n in COMBAT},source_native_audit=combat_audit,
            packed_combat_audit=packed_combat,reviewed_previews=combat_previews,candidate_sha256=source_report['candidate_sha256'])
        if grab_study:
            combat_report['carried_review']=dict(accepted_candidate_sha256=combat_audit['candidate_sha256'],current_candidate_sha256=source_report['candidate_sha256'],
                preserved_action_fingerprints={n:source_report['preserved_actions'][n]for n in ('SCORPION_'+s for s in COMBAT)},all_twenty_eight_prior_native_bytes_exact=True,
                current_source_readback_audit='grab-source.json:source_native_audit')
        (folder/'combat-source.json').write_text(json.dumps(combat_report,indent=2)+'\n')
        contract['power_and_air']=dict(original_smash_acting=True,combat_tuning=COMBAT,physical_bounds=packed_combat['physical_bounds'],manual=combat_report['manual'],
            charge='Existing optional native charge: readyF10/U8/D8, maximum60 hold ticks; native damage factor once',
            landing='Existing native aerial flag1: early/late autocancel, finite owned five landing motions; no new physics/status callbacks',live_gameplay_verified=False)
        contract['pending']=['grabs_throws','taunt_presentation','manual_gameplay_balance']
    if grab_study:
        packed_grabs=audit_grabs(folder)
        (folder/'grabs_data.asm').write_bytes(grab_moves(reports,packed_grabs));(folder/'ScorpionGrabs.asm').write_bytes(grab_integration(runtime_paths['ScorpionGrabs.asm']))
        grab_report.update(candidate='scorpion.blend',animation_reports={n:reports[n]for n in GRABS},source_native_audit=grab_audit,packed_grab_audit=packed_grabs,reviewed_previews=grab_previews,
            native_runtime_sha256=content_sha(folder/'ScorpionGrabs.asm'))
        (folder/'grab-source.json').write_text(json.dumps(grab_report,indent=2)+'\n')
        contract['grabs']=dict(original_smash_acting=True,grab_tuning=GRABS,physical_bound=packed_grabs['physical_bounds']['hand.R'],manual=grab_report['manual'],native_flags=0x10000001,
            attachment='Synchronous native victim physics follows actual right-hand16; original hidden29 restored for release/status/services; live reciprocal ownership and original FP tokens required',
            wait='Native A8 sentinel3FE holds terminal Pull; no extra wait animation binding',live_gameplay_verified=False)
        contract['pending']=['taunt_presentation','manual_gameplay_balance']
    (folder/'moves_data.asm').write_bytes(moves);(folder/'projectile_data.asm').write_bytes(projectile);(folder/'specials_data.asm').write_bytes(specials);(folder/'flame_data.asm').write_bytes(flame_data)
    for name in ('ScorpionSpecial.asm','ScorpionFlame.asm'):shutil.copyfile(runtime/name,folder/name)
    main=main_source((PACKAGE/'main.asm').read_text().replace('\r\n','\n'))
    if attack_study and b'include "./ScorpionAttacks.asm"' not in main:
        anchor=b'include "./ScorpionFlame.asm"'
        if main.count(anchor)!=1:raise ValueError('A integration anchor changed')
        main=main.replace(anchor,anchor+b'\ninclude "./ScorpionAttacks.asm"')
    if combat_study and b'include "./ScorpionCombat.asm"'not in main:
        anchor=b'include "./ScorpionAttacks.asm"'
        if main.count(anchor)!=1:raise ValueError('Power/air integration anchor changed')
        main=main.replace(anchor,anchor+b'\ninclude "./ScorpionCombat.asm"')
    if grab_study and b'include "./ScorpionGrabs.asm"'not in main:
        anchor=b'include "./ScorpionCombat.asm"'
        if main.count(anchor)!=1:raise ValueError('Grab integration anchor changed')
        main=main.replace(anchor,anchor+b'\ninclude "./ScorpionGrabs.asm"')
    (folder/'main.asm').write_bytes(main)
    bindings['gameplay']['custom_action_overrides'].update({'Up B ground/air':'Finite directional stage-colliding teleport punch recovery; owned helpless/landing',
        'Down B ground/air':'Finite original flame-breath acting with actual saved/rendered native flame puffs'})
    bindings['gameplay']['note']='Native26 rig and selected MK4 body exact; remaining A/throws/movement inherited pending later passes.'
    if attack_study:
        bindings['gameplay']['custom_action_overrides']['Jabs / forward / up / down tilts']='Original finite two-punch chain, three roundhouse angles, uppercut and low footsweep'
        bindings['gameplay']['note']='Native26 rig, actual MK4 body and eight specials exact; other A groups, throws, motion/presentation remain later passes.'
    if combat_study:
        bindings['gameplay']['custom_action_overrides']['Smashes / aerials / landings']='Original power roundhouse, rising punch, sequential front/rear sweeps; five flying strikes and finite native landings'
        bindings['gameplay']['note']='Selected native26 body/profile, fifteen prior moves, spear/callout and tested runtime exact; throws, movement and presentation remain later passes.'
    if grab_study:
        bindings['gameplay']['custom_action_overrides']['Grab / pull / forward and back throws']='Original finite right-hand reach/pull, knee-front and rear toss with native reciprocal capture/release'
        bindings['gameplay']['grab_wait']='Native sentinel3FE holds terminal Pull; four actual animation bindings, no wait BIN'
        bindings['gameplay']['note']='Selected body/profile and28 prior clips/runtime/callout exact; movement/presentation and manual gameplay balance remain later passes.'
    (folder/'animation_sources.json').write_text(json.dumps(bindings,indent=2)+'\n');(folder/'signature-contract.json').write_text(json.dumps(contract,indent=2)+'\n')
    preservation=dict(source_report);preservation['animation_reports']={n:reports[n] for n in SLOTS};preservation['candidate']='scorpion.blend'
    if combat_study:preservation.update(source_native_audit=combat_audit,reviewed_previews=combat_previews)
    if grab_study:preservation.update(source_native_audit=grab_audit,reviewed_previews=grab_previews)
    changed_metadata={'main.asm','source-manifest.json','animation_sources.json','scorpion.blend'}
    preservation['preserved_package_content_sha256']=source_report.get('preserved_package_content_sha256') or {n:content_sha(PACKAGE/n) for n in source_report['canonical_package_sha256'] if n not in changed_metadata}
    preservation=update_reference(preservation,PACKAGE,a.runtime_update,a.runtime_update_evidence)
    (folder/'special-source.json').write_text(json.dumps(preservation,indent=2)+'\n')
    outputs=('main.bin','character.bin','scorpion.blend','main.asm','moves_data.asm','projectile_data.asm','specials_data.asm','flame_data.asm','ScorpionSpecial.asm','ScorpionFlame.asm',
        'animation_sources.json','signature-contract.json','special-source.json',*(f'animations/{n}.bin' for n in all_slots))
    if attack_study:outputs+=('ScorpionAttacks.asm','attacks_data.asm','attack-source.json')
    if combat_study:outputs+=('ScorpionCombat.asm','combat_data.asm','combat-source.json')
    if grab_study:outputs+=('ScorpionGrabs.asm','grabs_data.asm','grab-source.json')
    references=tuple(sorted(({'profile.json','config.yaml','ScorpionSpear.asm','falcon_runtime.asm','main_reqlist.txt','character_reqlist.txt','audio_sources.json','sounds/get_over_here.wav',
        *prior['source_assets'],*preservation['preserved_package_content_sha256']})-set(outputs)))
    for name in references:
        destination=folder/name;destination.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(PACKAGE/name,destination)
    manifest=dict(prior,schema='scorpion-mk4-matched-grabs-v7'if grab_study else 'scorpion-mk4-matched-power-air-v6'if combat_study else 'scorpion-mk4-matched-combat-v5' if attack_study else 'scorpion-mk4-matched-specials-v4',blend_sha256=sha(source),bindings_sha256=sha(folder/'animation_sources.json'),
        animations={n:dict(sha256=sha(folder/'animations'/f'{n}.bin'),duration_ticks=r['duration_ticks'],markers=r['markers']) for n,r in reports.items()},
        custom_teleport_punch_implemented=True,custom_flame_breath_implemented=True,live_gameplay_verified=False,
        matched_outputs={n:dict(sha256=content_sha(folder/n),raw_stage_sha256=sha(folder/n),bytes=len(logical_bytes(folder/n))) for n in outputs},
        reference_files={n:dict(sha256=sha(folder/n) if n in prior['source_assets'] else content_sha(folder/n),raw_stage_sha256=sha(folder/n),
            bytes=(folder/n).stat().st_size if n in prior['source_assets'] else len(logical_bytes(folder/n)),raw_source_asset=n in prior['source_assets']) for n in references},
        runtime_sources={n:content_sha(folder/n) for n in ('main.asm','ScorpionSpecial.asm','ScorpionFlame.asm','ScorpionSpear.asm','falcon_runtime.asm','config.yaml','audio_sources.json')},
        runtime_update_ledger=preservation.get('runtime_update_ledger',[]),
        original_body_spears_callout_exact=True,original_source_baseline_sha256=source_report['baseline_scene_sha256'],signature_contract=contract,
        packed_motion_audit=dict(ground_pass=packed['ground_pass'],native_joins_pass=packed['native_joins_pass'],ground_contacts={n:r['maximum_native_difference'] for n,r in packed['ground_contacts'].items()}))
    if attack_study:
        protected=copy.deepcopy(prior.get('protected_signature_files') or {n:content_sha(PACKAGE/n) for n in PROTECTED_SIGNATURE_FILES})
        for name in a.runtime_update:
            if name in protected:protected[name]=content_sha(PACKAGE/name)
        manifest.update(own_mk_normals=True,protected_special_animation_bytes=prior.get('protected_special_animation_bytes') or {n:prior['animations'][n]['sha256'] for n in ALL_SLOTS},
            protected_signature_files=protected)
    if combat_study:
        manifest.update(own_mk_power_and_air=True,
            protected_prior_animation_bytes=prior.get('protected_prior_animation_bytes')or {n:prior['animations'][n]['sha256']for n in (*ALL_SLOTS,*ATTACKS)},
            protected_normal_files=prior.get('protected_normal_files')or {n:content_sha(PACKAGE/n)for n in PROTECTED_NORMAL_FILES})
    if grab_study:
        manifest.update(own_native_grabs=True,protected_full_animation_bytes=prior.get('protected_full_animation_bytes')or {n:prior['animations'][n]['sha256']for n in (*ALL_SLOTS,*ATTACKS,*COMBAT)},
            protected_power_files=prior.get('protected_power_files')or {n:content_sha(PACKAGE/n)for n in PROTECTED_POWER_FILES})
        manifest['runtime_sources']['ScorpionGrabs.asm']=content_sha(folder/'ScorpionGrabs.asm')
    (folder/'source-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');outputs+=('source-manifest.json',)
    if sha(source)!=source_report['candidate_sha256'] or any(sha(runtime_paths[n])!=h for n,h in runtime_hashes.items()):raise ValueError('Source/runtime input changed during stage')
    result=dict(files={n:dict(sha256=sha(folder/n),content_sha256=content_sha(folder/n),bytes=(folder/n).stat().st_size) for n in outputs},
        reference_files={n:dict(sha256=sha(folder/n),content_sha256=content_sha(folder/n),bytes=(folder/n).stat().st_size) for n in references},
        original_body_spears_callout_exact=True,source_sha256=sha(source),new_native_clips=list(GRABS)if grab_study else list(COMBAT)if combat_study else list(ATTACKS) if attack_study else list(SLOTS),total_native_clips=len(all_slots),native_body_bytes=len(model_data),native_triangles=741,flame=flame,
        runtime_inputs={str(runtime_paths[n]):h for n,h in runtime_hashes.items()},live_gameplay_verified=False)
    verify(folder,stage=True)
    (folder/'report.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(stage=str(folder),files=len(outputs),model_bytes=len(model_data),source_sha256=sha(source),clips=len(reports),flame_radius=flame['radius'])))


if __name__=='__main__':main()
