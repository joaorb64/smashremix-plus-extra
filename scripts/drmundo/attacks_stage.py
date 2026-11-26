"""Seven finite A clips overlay the reviewed complete197 classic source ledger."""
import json
from scripts.drmundo.signature_data import artifact_digest
from scripts.drmundo.attack_data import ATTACKS,bindings,move_data

CHANGED_BASELINE={'drmundo.blend','source-manifest.json','classic-integration.json','main.asm','animation_sources.json'}


def guard(stage,manifest):
    author=manifest['attack_authoring']
    if len(author['baseline197_files'])!=197 or len(author['original_native_clips'])!=9:raise ValueError('Expected exact197 A preservation baseline/nine clips')
    for name,expected in author['baseline197_files'].items():
        if name not in CHANGED_BASELINE and artifact_digest(name,(stage/name).read_bytes())!=expected:raise ValueError('A changed protected197 baseline: '+name)
    geometry=manifest['attack_geometry']
    if geometry['actual_native_faces']!=5295 or geometry['held_uv_weapon_faces']!=104 or geometry['original_thrown_weapon_faces']!=86:raise ValueError('A geometry identity differs')
    if geometry['maximum_contact_outside_native']>0 or geometry['maximum_body_hurtbox_outside_native']>0 or geometry['maximum_sole_height_delta_native']>2 or geometry['minimum_body_floor_delta_native']< -2:raise ValueError('A actual contact/hurt/floor proof failed')
    for slot,row in ATTACKS.items():
        if artifact_digest('animations/'+slot+'.bin',(stage/'animations'/(slot+'.bin')).read_bytes())!=author['actions'][slot]['sha256']:raise ValueError('A owned clip differs: '+slot)
    for name,expected in [('DrMundoAttacks.asm',bindings()),('attacks_data.asm',move_data(manifest['animations'],geometry))]:
        if artifact_digest(name,(stage/name).read_bytes())!=artifact_digest(name,expected):raise ValueError('A generated bindings/contact data differs: '+name)
    if (stage/'main.asm').read_text().count('include "./DrMundoAttacks.asm"')!=1:raise ValueError('A main include missing/duplicated')


def overlay(stage,manifest,record):
    from scripts.drmundo.recovery_stage import digest
    text=(stage/'main.asm').read_text();include='include "./DrMundoAttacks.asm"'
    if include not in text:text=text.replace('include "./DrMundoRecovery.asm"','include "./DrMundoRecovery.asm"\n'+include)
    (stage/'main.asm').write_text(text)
    sources=json.loads((stage/'animation_sources.json').read_text())
    sources['bindings'].update({s:dict(action='DRMUNDO_'+s,loop=False)for s in ATTACKS})
    sources['gameplay']['custom_action_overrides']['A jabs/tilts']='Original finite left punch/cleaver jab chain, three forward heights/up/down cleaver tilts; common native callbacks; no recovered League motion/timing claim'
    sources['gameplay']['mode']='Nine prior owned clips/159 calibrated bank preserved; seven original A clips extend classic source; live acceptance pending.'
    (stage/'animation_sources.json').write_text(json.dumps(sources,indent=2)+'\n')
    record.setdefault('attacks_overlay',dict(original_carried_hashes={n:record['carried_files'][n]for n in ('main.asm','animation_sources.json')},preserved_159_bank=True,preserved_shield_and_eleven_hurtboxes=True,
        preserved_nine_owned_clips=True,deliberate_motion_overrides=list(ATTACKS)))
    for name in ('main.asm','animation_sources.json'):record['carried_files'][name]=digest(stage/name)
    manifest.update(schema='drmundo-classic-recovery-attacks-source-v1',original197_preserved_except_declared_source_and_bindings=True,declared_original197_changes=sorted(CHANGED_BASELINE))
