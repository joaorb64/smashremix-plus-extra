"""Explicit223file combat overlay preserving the complete accepted206set."""
import json
from scripts.drmundo.signature_data import artifact_digest
from scripts.drmundo.combat_data import COMBAT,move_data,bindings

CHANGED_BASELINE={'drmundo.blend','source-manifest.json','classic-integration.json','main.asm','animation_sources.json'}


def reference(package,author):
    current=json.loads((package/'source-manifest.json').read_text())
    result=current['combat_binding_reference']if current.get('own_combat')else{n:(package/n).read_bytes().decode('utf-8')for n in ('main.asm','animation_sources.json')}
    if set(result)!={'main.asm','animation_sources.json'}:raise ValueError('Complete combat original binding reference required')
    for name,text in result.items():
        if artifact_digest(name,text.encode())!=author['baseline206_files'][name]:raise ValueError('Original206 binding identity changed: '+name)
    return result


def expected_main(ref):
    text=ref['main.asm'].replace('\r\n','\n');needle='include "./DrMundoAttacks.asm"'
    if text.count(needle)!=1:raise ValueError('Accepted A include identity differs')
    return text.replace(needle,needle+'\ninclude "./DrMundoCombat.asm"')


def expected_bindings(ref):
    result=json.loads(ref['animation_sources.json']);result['bindings'].update({s:dict(action='DRMUNDO_'+s,loop=False)for s in COMBAT})
    result['gameplay']['custom_action_overrides']['smashes/aerials/landings']='Original physical cleaver smashes, rear fist and belly/cleaver aerials, finite own landings; native optional charge/autocancel; no heal/armor/source-game motion claim'
    result['gameplay']['mode']='Sixteen prior owned clips/159 calibrated bank preserved; fifteen original combat clips extend classic source; live acceptance pending.'
    return result


def overlay(stage,manifest,record,package):
    from scripts.drmundo.recovery_stage import digest
    ref=reference(package,manifest['combat_authoring']);manifest['combat_binding_reference']=ref
    (stage/'main.asm').write_text(expected_main(ref));(stage/'animation_sources.json').write_text(json.dumps(expected_bindings(ref),indent=2)+'\n')
    record.setdefault('combat_overlay',dict(original_carried_hashes={n:manifest['combat_authoring']['baseline206_files'][n]for n in ('main.asm','animation_sources.json')},preserved_159_bank=True,preserved_shield_and_eleven_hurtboxes=True,preserved_sixteen_owned_clips=True,deliberate_motion_overrides=list(COMBAT)))
    for name in ('main.asm','animation_sources.json'):record['carried_files'][name]=digest(stage/name)
    manifest.update(schema='drmundo-classic-combat-source-v1',original206_preserved_except_declared_source_and_bindings=True,declared_original206_changes=sorted(CHANGED_BASELINE))


def guard(stage,manifest):
    author=manifest['combat_authoring'];baseline=author['baseline206_files'];geometry=manifest['combat_geometry'];ref=manifest['combat_binding_reference']
    if len(baseline)!=206 or len(author['original_native_clips'])!=16 or len(author['original_pose_markers'])!=17:raise ValueError('Expected exact206/16clip/17Action preservation baseline')
    for name,expected in baseline.items():
        if name not in CHANGED_BASELINE and artifact_digest(name,(stage/name).read_bytes())!=expected:raise ValueError('Combat changed protected206 baseline: '+name)
    for name,text in ref.items():
        if artifact_digest(name,text.encode())!=baseline[name]:raise ValueError('Combat original binding reference changed: '+name)
    # A subsequent explicit grab overlay preserves these accepted223 bindings
    # as its hashed input; its own guard checks the final stage byte-for-byte.
    actual=manifest['grab_binding_reference']if manifest.get('own_grabs')else{n:(stage/n).read_text()for n in ('main.asm','animation_sources.json')}
    if actual['main.asm'].replace('\r\n','\n')!=expected_main(ref)or json.loads(actual['animation_sources.json'])!=expected_bindings(ref):raise ValueError('Combat source bindings differ')
    if geometry['actual_native_faces']!=5295 or geometry['held_uv_weapon_faces']!=104 or geometry['original_thrown_weapon_faces']!=86:raise ValueError('Combat actual body/weapon identity differs')
    if geometry['maximum_contact_outside_native']>0 or geometry['maximum_body_hurtbox_outside_native']>0 or geometry['maximum_sole_height_delta_native']>2 or geometry['minimum_body_floor_delta_native']< -2 or geometry['maximum_direct_source_native_vertex_delta_native']>2:raise ValueError('Combat actual contact/hurt/floor/parity proof failed')
    for slot in COMBAT:
        if artifact_digest(slot+'.bin',(stage/'animations'/(slot+'.bin')).read_bytes())!=author['actions'][slot]['sha256']:raise ValueError('Combat saved clip differs: '+slot)
    for name,data in [('combat_data.asm',move_data(manifest['animations'],geometry)),('DrMundoCombat.asm',bindings())]:
        if artifact_digest(name,(stage/name).read_bytes())!=artifact_digest(name,data):raise ValueError('Combat generated events/bindings differ: '+name)
