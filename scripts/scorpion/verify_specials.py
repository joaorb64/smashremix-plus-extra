"""Strict portable matched-set identity; fresh stages also retain raw hashes."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.scorpion.source_contract import PACKAGE,sha,content_sha
from scripts.scorpion.specials_data import ALL_SLOTS
from scripts.scorpion.attack_data import ATTACKS
from scripts.scorpion.combat_data import COMBAT
from scripts.scorpion.grab_data import GRABS
from scripts.scorpion.spear_lifecycle_update import RUNTIME_UPDATES,validate_ledger

PROTECTED_SIGNATURE_FILES=('main.bin','character.bin','profile.json','config.yaml','ScorpionSpear.asm','ScorpionSpecial.asm','ScorpionFlame.asm',
    'moves_data.asm','projectile_data.asm','specials_data.asm','flame_data.asm','audio_sources.json','sounds/get_over_here.wav')
PROTECTED_NORMAL_FILES=(*PROTECTED_SIGNATURE_FILES,'ScorpionAttacks.asm','attacks_data.asm')
PROTECTED_POWER_FILES=(*PROTECTED_NORMAL_FILES,'ScorpionCombat.asm','combat_data.asm')


def logical_bytes(path):
    path=Path(path);data=path.read_bytes()
    return data.replace(b'\r\n',b'\n') if path.suffix.lower() in {'.asm','.json','.txt','.yaml','.yml','.md'} else data


def slots_for_manifest(manifest):
    if manifest.get('own_grounded_entry'):
        from scripts.scorpion.entrance_data import ENTRY
        return(*slots_for_manifest(dict(manifest,own_grounded_entry=False)),*ENTRY)
    if manifest.get('own_menu_presentation'):
        from scripts.scorpion.menu_data import MENU
        return(*slots_for_manifest(dict(manifest,own_menu_presentation=False)),*MENU)
    if manifest.get('own_taunt'):return(*slots_for_manifest(dict(manifest,own_taunt=False)),'TAUNT')
    if manifest.get('own_air_motions'):
        from scripts.scorpion.motion_data import MOTIONS
        from scripts.scorpion.air_data import AIR_MOTIONS
        return (*ALL_SLOTS,*ATTACKS,*COMBAT,*GRABS,'DASH_ATTACK',*MOTIONS,*AIR_MOTIONS)
    if manifest.get('own_major_motions'):
        from scripts.scorpion.motion_data import MOTIONS
        return (*ALL_SLOTS,*ATTACKS,*COMBAT,*GRABS,'DASH_ATTACK',*MOTIONS)
    if manifest.get('own_native_dash'):return (*ALL_SLOTS,*ATTACKS,*COMBAT,*GRABS,'DASH_ATTACK')
    if manifest.get('own_native_grabs'):return (*ALL_SLOTS,*ATTACKS,*COMBAT,*GRABS)
    if manifest.get('own_mk_power_and_air'):return (*ALL_SLOTS,*ATTACKS,*COMBAT)
    return (*ALL_SLOTS,*ATTACKS) if manifest.get('own_mk_normals') else ALL_SLOTS


def verify(package,*,stage=False,allow_runtime_updates=()):
    package=Path(package);manifest=json.loads((package/'source-manifest.json').read_text())
    from scripts.scorpion.spear_damage_contract import corrected_manifest,verify_current
    if corrected_manifest(manifest):
        if allow_runtime_updates:raise ValueError('Spear correction does not rebase protected old runtimes; runtime refresh is forbidden')
        return verify_current(package,stage=stage)
    source=json.loads((package/'special-source.json').read_text())
    from scripts.scorpion.dash_contract import prior_blend,verify_dash,ADDITIONS
    historical_blend=prior_blend(package,manifest);dash=manifest.get('own_native_dash',False)
    updates=set(allow_runtime_updates)
    if dash and updates:raise ValueError('Dash stage does not rebase protected old runtimes')
    if updates-set(RUNTIME_UPDATES) or stage and updates:raise ValueError('Only explicit canonical runtime refresh is allowed before export; stages remain strict')
    continuity=manifest.get('own_special_air_continuity',False)
    taunt=manifest.get('own_taunt',False)
    menus=manifest.get('own_menu_presentation',False)
    portrait=manifest.get('own_source_portrait',False)
    icons=manifest.get('own_stock_hud_icons',False)
    entry=manifest.get('own_grounded_entry',False)
    if entry:
        from scripts.scorpion.entrance_contract import baseline_subject as entry_subject
        entry_subject(package,manifest)
    if icons:
        from scripts.scorpion.icon_contract import baseline_subject as icon_subject
        icon_subject(package,manifest)
    if portrait:
        from scripts.scorpion.portrait_contract import baseline_subject as portrait_subject
        portrait_subject(package,manifest)
    if taunt:
        from scripts.scorpion.taunt_contract import baseline_subject as taunt_subject
        taunt_subject(package,manifest)
    if continuity:
        from scripts.scorpion.special_air_contract import baseline_subject,historical_raw_reader
        baseline_subject(package,manifest);old_raw=historical_raw_reader(package)
    else:old_raw=lambda name:sha(package/name)
    validate_ledger(source,manifest)
    combat=manifest.get('own_mk_normals',False);power=manifest.get('own_mk_power_and_air',False);grabs=manifest.get('own_native_grabs',False);motions=manifest.get('own_major_motions',False);air=manifest.get('own_air_motions',False);slots=slots_for_manifest(manifest)
    schema='scorpion-mk4-matched-entry-v16'if entry else 'scorpion-mk4-matched-stock-hud-v15'if icons else 'scorpion-mk4-matched-portrait-v14'if portrait else 'scorpion-mk4-matched-menus-v13'if menus else 'scorpion-mk4-matched-taunt-v12'if taunt else 'scorpion-mk4-matched-special-air-continuity-v11'if continuity else 'scorpion-mk4-matched-air-motions-v10'if air else 'scorpion-mk4-matched-ground-motions-v9'if motions else 'scorpion-mk4-matched-dash-v8'if dash else 'scorpion-mk4-matched-grabs-v7'if grabs else 'scorpion-mk4-matched-power-air-v6' if power else 'scorpion-mk4-matched-combat-v5' if combat else 'scorpion-mk4-matched-specials-v4'
    if entry and not icons:raise ValueError('Entry requires the exact qualified177 stock/HUD subject')
    if icons and not portrait:raise ValueError('Stock/HUD requires the qualified174 portrait subject')
    if portrait and not menus:raise ValueError('Portrait requires the qualified171 menu subject')
    if menus and not taunt:raise ValueError('Menu presentation requires the qualified taunt subject')
    if taunt and not continuity:raise ValueError('Taunt requires qualified continuity baseline')
    if continuity and not air:raise ValueError('Special-air continuity requires qualified air motions')
    if air and not motions:raise ValueError('Air motions require qualified major ground motions')
    if motions and not dash:raise ValueError('Major motions require the qualified native dash baseline')
    if power and not combat:raise ValueError('Power/air group requires the accepted finite normals')
    if grabs and not power:raise ValueError('Grab group requires accepted power/air moves')
    if manifest['schema']!=schema or set(manifest['animations'])!=set(slots):raise ValueError('Incomplete Scorpion matched set')
    if not manifest['original_body_spears_callout_exact'] or manifest['triangles']!=741:raise ValueError('Selected source contract changed')
    expected={'main.bin','character.bin','scorpion.blend','main.asm','moves_data.asm','projectile_data.asm','specials_data.asm','flame_data.asm','ScorpionSpecial.asm','ScorpionFlame.asm',
        'animation_sources.json','signature-contract.json','special-source.json',*(f'animations/{n}.bin' for n in slots)}
    if combat:expected.update(('ScorpionAttacks.asm','attacks_data.asm','attack-source.json'))
    if power:expected.update(('ScorpionCombat.asm','combat_data.asm','combat-source.json'))
    if grabs:expected.update(('ScorpionGrabs.asm','grabs_data.asm','grab-source.json'))
    if dash:expected.update(ADDITIONS)
    if motions:
        from scripts.scorpion.motion_contract import ADDITIONS as MOTION_ADDITIONS
        expected.update(MOTION_ADDITIONS)
    if air:
        from scripts.scorpion.air_contract import ADDITIONS as AIR_ADDITIONS
        expected.update(AIR_ADDITIONS)
    if continuity:expected.add('continuity-source.json')
    if taunt:expected.update(('ScorpionTaunt.asm','taunt-source.json'))
    if menus:expected.update(('menus_data.asm','menu-source.json'))
    if portrait:expected.update(('portrait.png','portrait_flash.png','portrait-source.json'))
    if icons:expected.update(('stock_icon_0.png','hud.png','stock-hud-source.json'))
    if entry:
        from scripts.scorpion.entrance_contract import ADDITIONS as ENTRY_ADDITIONS
        expected.update(ENTRY_ADDITIONS)
    if set(manifest['matched_outputs'])!=expected:raise ValueError('Partial/unexpected matched output inventory')
    for name,row in manifest['matched_outputs'].items():
        path=package/name
        if name in updates:
            if not path.is_file() or not path.read_text().strip():raise ValueError('Missing explicit runtime-update source')
            continue
        if not path.is_file() or content_sha(path)!=row['sha256'] or len(logical_bytes(path))!=row['bytes']:raise ValueError('Matched file identity differs: '+name)
        if stage and sha(path)!=row['raw_stage_sha256']:raise ValueError('Fresh stage raw bytes differ: '+name)
    required=({'profile.json','config.yaml','ScorpionSpear.asm','falcon_runtime.asm','main_reqlist.txt','character_reqlist.txt','audio_sources.json','sounds/get_over_here.wav',
        *manifest['source_assets'],*source['preserved_package_content_sha256']})-expected
    if set(manifest['reference_files'])!=required:raise ValueError('Missing copied profile/config/audio/source reference')
    for name,row in manifest['reference_files'].items():
        if name in updates:
            if not (package/name).is_file() or not (package/name).read_text().strip():raise ValueError('Missing explicit reference-runtime update')
            continue
        path=package/name;data=path.read_bytes() if row['raw_source_asset'] else logical_bytes(path)
        if hashlib.sha256(data).hexdigest()!=row['sha256'] or len(data)!=row['bytes']:raise ValueError('Copied reference identity differs: '+name)
        if stage and sha(path)!=row['raw_stage_sha256']:raise ValueError('Fresh reference raw bytes differ: '+name)
    for name,value in manifest['runtime_sources'].items():
        if name in updates:continue
        if content_sha(package/name)!=value:raise ValueError('Runtime source differs: '+name)
    for name,value in source['preserved_package_content_sha256'].items():
        if name in updates:continue
        historical_binary=name in ('animations/NSP_AIR.bin','animations/DSP_AIR.bin')
        if (old_raw(name)if historical_binary else content_sha(package/name))!=value:raise ValueError('Original source/spear/callout changed: '+name)
    for name,value in manifest['source_assets'].items():
        if sha(package/name)!=value:raise ValueError('Exact selected upstream asset bytes changed: '+name)
    for name,field in (('main.bin','main_sha256'),('character.bin','character_sha256')):
        if sha(package/name)!=manifest[field]:raise ValueError('Native body/main changed')
    if sha(package/'scorpion.blend')!=manifest['blend_sha256'] or historical_blend!=source['candidate_sha256']:raise ValueError('Editable/native source mismatch')
    if sha(package/'sounds/get_over_here.wav')!=manifest['voice_sha256']:raise ValueError('Original authentic callout changed')
    if combat:
        if set(manifest['protected_special_animation_bytes'])!=set(ALL_SLOTS):raise ValueError('Original eight-special preservation inventory differs')
        for name,value in manifest['protected_special_animation_bytes'].items():
            if old_raw(f'animations/{name}.bin')!=value:raise ValueError('A-group changed an accepted special clip')
        if set(manifest['protected_signature_files'])!=set(PROTECTED_SIGNATURE_FILES):raise ValueError('Incomplete body/special-runtime preservation inventory')
        for name,value in manifest['protected_signature_files'].items():
            if name in updates:continue
            if content_sha(package/name)!=value:raise ValueError('A-group changed protected body/special runtime/data: '+name)
        attack=json.loads((package/'attack-source.json').read_text())
        if attack['candidate_sha256']!=historical_blend or not attack['source_native_audit']['pass_all'] or not attack['packed_attack_audit']['pass_all']:raise ValueError('Incomplete A source/packed proof')
    if power:
        if set(manifest['protected_prior_animation_bytes'])!=set((*ALL_SLOTS,*ATTACKS)):raise ValueError('Original fifteen-clip inventory differs')
        for name,value in manifest['protected_prior_animation_bytes'].items():
            if old_raw(f'animations/{name}.bin')!=value:raise ValueError('Power/air changed an accepted clip: '+name)
        if set(manifest['protected_normal_files'])!=set(PROTECTED_NORMAL_FILES):raise ValueError('Incomplete protected A/special inventory')
        for name,value in manifest['protected_normal_files'].items():
            if content_sha(package/name)!=value:raise ValueError('Power/air changed existing body/runtime/data: '+name)
        study=json.loads((package/'combat-source.json').read_text());proof=study['source_native_audit']
        if study['candidate_sha256']!=historical_blend or not proof['pass_all'] or not study['packed_combat_audit']['pass_all']:raise ValueError('Incomplete power/air source/native proof')
        if not grabs and proof['candidate_sha256']!=historical_blend:raise ValueError('Power/air direct proof source differs')
        receipt=study['reviewed_previews']['packed-combat-side']
        if receipt['candidate_sha256']!=proof['candidate_sha256'] or len(receipt['outputs'])!=len(COMBAT):raise ValueError('Incomplete power/air preview proof')
        latest=json.loads((package/'grab-source.json').read_text())if grabs else study
        carried=attack['carried_review'];names={'SCORPION_'+n for n in ATTACKS}
        if carried['current_candidate_sha256']!=historical_blend or set(carried['preserved_action_fingerprints'])!=names or any(latest['preserved_actions'][n]!=h for n,h in carried['preserved_action_fingerprints'].items()):raise ValueError('Original A acting continuity differs')
        if carried['accepted_candidate_sha256']!=attack['source_native_audit']['candidate_sha256'] or latest['source_native_audit']['old_source_actions_readback']!=(29 if grabs else 16):raise ValueError('Original A review continuity missing')
        if grabs:
            carried=study['carried_review'];names={'SCORPION_'+n for n in COMBAT}
            if carried['accepted_candidate_sha256']!=proof['candidate_sha256']or carried['current_candidate_sha256']!=historical_blend or set(carried['preserved_action_fingerprints'])!=names or any(latest['preserved_actions'][n]!=h for n,h in carried['preserved_action_fingerprints'].items()):raise ValueError('Original power/air acting continuity differs')
    if grabs:
        for key,names in (('protected_full_animation_bytes',(*ALL_SLOTS,*ATTACKS,*COMBAT)),('protected_power_files',PROTECTED_POWER_FILES)):
            if set(manifest[key])!=set(names):raise ValueError('Incomplete28-clip/body/runtime preservation: '+key)
            for name,value in manifest[key].items():
                path=package/'animations'/f'{name}.bin'if key.endswith('animation_bytes')else package/name
                if (old_raw(f'animations/{name}.bin')if key.endswith('animation_bytes')else content_sha(path))!=value:raise ValueError('Grab group changed accepted source/runtime: '+name)
        study=json.loads((package/'grab-source.json').read_text());proof=study['source_native_audit'];receipt=study['reviewed_previews']['packed-grab-side']
        if study['candidate_sha256']!=historical_blend or proof['candidate_sha256']!=historical_blend or not proof['pass_all']or not study['packed_grab_audit']['pass_all']:raise ValueError('Incomplete grab source/native proof')
        if receipt['candidate_sha256']!=historical_blend or len(receipt['outputs'])!=len(GRABS)or study['native_action_flags']!=0x10000001:raise ValueError('Incomplete native hidden29 grab source/review contract')
    if dash:verify_dash(package,manifest,stage=stage)
    if motions:
        from scripts.scorpion.motion_contract import verify_motions
        verify_motions(package,manifest)
    if air:
        from scripts.scorpion.air_contract import verify_air
        verify_air(package,manifest)
    return manifest


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--package',type=Path,default=PACKAGE);p.add_argument('--stage',action='store_true');a=p.parse_args();r=verify(a.package.resolve(),stage=a.stage)
    print(json.dumps(dict(character='Scorpion',matched_outputs=len(r['matched_outputs'])+1,references=len(r['reference_files']),clips=len(r['animations']),original_body_spears_callout_exact=True)))
