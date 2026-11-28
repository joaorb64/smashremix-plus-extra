"""Explicit recovery overlay after the strict unchanged classic bank refresh."""
import hashlib
import json
from pathlib import Path
from scripts.drmundo.signature_data import artifact_digest
from scripts.drmundo.recovery_data import RECOVERY,BASELINE_MODEL,BASELINE_PROFILE
from scripts.drmundo.runtime_ledger import RUNTIME,validate_identity

CHANGED_BASELINE={'drmundo.blend','source-manifest.json','classic-integration.json','main.asm','animation_sources.json'}


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def finalize(stage):
    manifest=json.loads((stage/'source-manifest.json').read_text());author=manifest['recovery_authoring']
    record=json.loads((stage/'classic-integration.json').read_text())
    if digest(stage/'profile.json')!=BASELINE_PROFILE or digest(stage/'character.bin')!=BASELINE_MODEL:raise ValueError('Recovery changed classic native calibration/body')
    if digest(stage/'main.bin')!=manifest['recovery_geometry']['native_attribute_main_sha256']:raise ValueError('Recovery proof used different shield/hurtbox main')
    # Every transported asset/shield/source/old owned clip remains exact. Only
    # declared source/binding/provenance text changes are allowed in the191 set.
    for name,expected in author['baseline191_files'].items():
        if name not in CHANGED_BASELINE and artifact_digest(name,(stage/name).read_bytes())!=expected:raise ValueError('Recovery changed protected classic baseline: '+name)
    text=(stage/'main.asm').read_text();include='include "./DrMundoRecovery.asm"'
    if include not in text:text=text.replace('include "./DrMundoSpecials.asm"','include "./DrMundoSpecials.asm"\n'+include)
    if text.count(include)!=1:raise ValueError('Recovery main include missing or duplicated')
    (stage/'main.asm').write_text(text)
    bindings=json.loads((stage/'animation_sources.json').read_text())
    bindings['bindings'].update({s:dict(action='DRMUNDO_'+s,loop=r.get('loop',False))for s,r in RECOVERY.items()})
    bindings['gameplay']['custom_action_overrides']['Up B ground/air']='Original physical cleaver-leading leap;40ticks,launch7,hit8..17, native helpless/22tick landing; not a League ability/motion claim'
    bindings['gameplay']['mode']='Five original owned clips/159 calibrated bank preserved; four original recovery clips extend classic source. Live acceptance pending.'
    (stage/'animation_sources.json').write_text(json.dumps(bindings,indent=2)+'\n')
    overlay=record.setdefault('recovery_overlay',dict(original_carried_hashes={n:record['carried_files'][n]for n in ('main.asm','animation_sources.json')},
        preserved_159_bank=True,preserved_shield_and_eleven_hurtboxes=True,deliberate_motion_overrides=['USP_GROUND','USP_AIR','FALL_SPECIAL','LANDING_SPECIAL']))
    for name in ('main.asm','animation_sources.json'):record['carried_files'][name]=digest(stage/name)
    if manifest.get('own_attacks'):
        from scripts.drmundo.attacks_stage import overlay
        overlay(stage,manifest,record)
    if manifest.get('own_combat'):
        from scripts.drmundo.combat_stage import overlay
        overlay(stage,manifest,record,Path(__file__).resolve().parents[2]/'extra_characters/DrMundo')
    if manifest.get('own_grabs'):
        from scripts.drmundo.grabs_stage import overlay
        overlay(stage,manifest,record,Path(__file__).resolve().parents[2]/'extra_characters/DrMundo')
    if manifest.get('own_dash'):
        from scripts.drmundo.dash_stage import overlay
        overlay(stage,manifest,record,Path(__file__).resolve().parents[2]/'extra_characters/DrMundo')
    if manifest.get('own_major_motions'):
        from scripts.drmundo.motion_stage import overlay
        overlay(stage,manifest,record,Path(__file__).resolve().parents[2]/'extra_characters/DrMundo')
    if manifest.get('own_air_motions'):
        from scripts.drmundo.air_stage import overlay
        overlay(stage,manifest,record)
    (stage/'classic-integration.json').write_text(json.dumps(record,indent=2)+'\n')
    names=set(manifest['generated_files'])
    manifest.update(schema='drmundo-classic-recovery-source-v1',own_recovery=True,original191_preserved_except_declared_source_and_bindings=True,
        declared_original191_changes=sorted(CHANGED_BASELINE),classic_integration_sha256=digest(stage/'classic-integration.json'))
    manifest['generated_files']={n:artifact_digest(n,(stage/n).read_bytes())for n in sorted(names)}
    if manifest.get('own_attacks'):manifest['schema']='drmundo-classic-recovery-attacks-source-v1'
    if manifest.get('own_combat'):manifest['schema']='drmundo-classic-combat-source-v1'
    if manifest.get('own_grabs'):manifest['schema']='drmundo-classic-grabs-source-v1'
    if manifest.get('own_dash'):manifest['schema']='drmundo-classic-dash-source-v1'
    if manifest.get('own_major_motions'):manifest['schema']='drmundo-classic-major-motions-source-v1'
    if manifest.get('own_air_motions'):manifest['schema']='drmundo-classic-air-motions-source-v1'
    (stage/'source-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    expected=(*sorted(names),'source-manifest.json')
    (stage/'report.json').write_text(json.dumps(dict(**manifest,files={n:dict(bytes=(stage/n).stat().st_size,sha256=digest(stage/n))for n in expected}),indent=2)+'\n')
    validate(stage)
    return expected


def validate(stage):
    if json.loads((stage/'source-manifest.json').read_text(encoding='utf-8')).get('own_menu_acting'):
        from scripts.drmundo.menu_contract import validate_stage
        return validate_stage(stage)
    report=json.loads((stage/'report.json').read_text());manifest=json.loads((stage/'source-manifest.json').read_text())
    if not manifest.get('own_recovery'):raise ValueError('Reviewed recovery stage required')
    if set(report['files'])!=set(manifest['generated_files'])|{'source-manifest.json'}:raise ValueError('Incomplete recovery matched set')
    if len(report['files'])!=(255 if manifest.get('own_source_hud')else 253 if manifest.get('own_taunt')else 250 if manifest.get('own_air_motions')else 239 if manifest.get('own_major_motions')else 231 if manifest.get('own_dash')else 229 if manifest.get('own_grabs')else 223 if manifest.get('own_combat')else 206 if manifest.get('own_attacks')else 197) or RUNTIME not in report['files']:raise ValueError('Expected complete197/206/223/229/231/239/250/253/255 matched ledger')
    if manifest.get('own_taunt'):
        from scripts.drmundo.export_taunt import validate_stage
        validate_stage(stage)
    if manifest.get('own_air_motions'):
        from scripts.drmundo.air_stage import outer_guard
        outer_guard(stage,manifest) # Validate actual current bytes before all historical subjects.
    validate_identity(stage/RUNTIME,manifest.get('recovery_runtime_reference',{}))
    for name,entry in report['files'].items():
        if (stage/name).stat().st_size!=entry['bytes']or digest(stage/name)!=entry['sha256']:raise ValueError('Tampered recovery stage: '+name)
        if name in manifest['generated_files']and artifact_digest(name,(stage/name).read_bytes())!=manifest['generated_files'][name]:raise ValueError('Recovery manifest differs: '+name)
    if digest(stage/'drmundo.blend')!=manifest['blend_sha256']or digest(stage/'profile.json')!=BASELINE_PROFILE or digest(stage/'character.bin')!=BASELINE_MODEL:raise ValueError('Mixed recovery source/body/profile')
    for name,expected in manifest['recovery_authoring']['baseline191_files'].items():
        if name not in CHANGED_BASELINE and artifact_digest(name,(stage/name).read_bytes())!=expected:raise ValueError('Protected classic bank/clip/main differs: '+name)
    geometry=manifest['recovery_geometry']
    if geometry['maximum_contact_outside_native']>0 or geometry['maximum_body_hurtbox_outside_native']>0 or geometry['maximum_sole_height_delta_native']>2 or geometry['minimum_body_floor_delta_native']< -2 or geometry['peak_cleaver_above_head_native']<50:raise ValueError('Strict actual packed recovery proof failed')
    if manifest.get('own_attacks'):
        from scripts.drmundo.attacks_stage import guard
        guard(stage,manifest)
    if manifest.get('own_combat'):
        from scripts.drmundo.combat_stage import guard
        guard(stage,manifest)
    if manifest.get('own_grabs'):
        from scripts.drmundo.grabs_stage import guard
        guard(stage,manifest)
    if manifest.get('own_dash'):
        from scripts.drmundo.dash_stage import guard
        guard(stage,manifest)
    if manifest.get('own_major_motions'):
        from scripts.drmundo.motion_stage import guard
        guard(stage,manifest)
    return report
