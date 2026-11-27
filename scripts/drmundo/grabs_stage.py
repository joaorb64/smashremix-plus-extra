"""Strict229-file overlay on the qualified223-file classic combat package."""
import json

from scripts.drmundo.signature_data import artifact_digest
from scripts.drmundo.grab_data import GRABS
from scripts.drmundo.grabs_moves import move_data

CHANGED_BASELINE = {'drmundo.blend', 'source-manifest.json', 'classic-integration.json',
                    'main.asm', 'animation_sources.json'}


def reference(package, author):
    current = json.loads((package/'source-manifest.json').read_text())
    result = current['grab_binding_reference'] if current.get('own_grabs') else {
        name: (package/name).read_bytes().decode('utf-8')
        for name in ('main.asm', 'animation_sources.json')}
    if set(result) != {'main.asm', 'animation_sources.json'}:
        raise ValueError('Complete original223 binding reference required')
    for name, text in result.items():
        if artifact_digest(name, text.encode()) != author['baseline223_files'][name]:
            raise ValueError('Original223 binding reference differs: '+name)
    return result


def expected_main(ref):
    text = ref['main.asm'].replace('\r\n', '\n'); needle = 'include "./DrMundoCombat.asm"'
    if text.count(needle) != 1 or 'include "./DrMundoGrabs.asm"' in text:
        raise ValueError('Accepted combat main identity differs')
    return text.replace(needle, needle+'\ninclude "./DrMundoGrabs.asm"')


def expected_bindings(ref):
    result = json.loads(ref['animation_sources.json'])
    result['bindings'].update({slot: dict(action='DRMUNDO_'+slot, loop=False) for slot in GRABS})
    result['gameplay']['custom_action_overrides']['Grab/Pull/ForwardThrow/BackThrow'] = (
        'Original physical free-left-palm search/hold/shove/back toss; right cleaver preserved; '
        'native29 upright victim basis with measured unscaled left10 local point; '
        'native A8 sentinel retains terminal Pull; no pre-release damage/source-game motion claim')
    result['gameplay']['mode'] = (
        'Thirty-one prior owned clips/159 calibrated bank preserved; four original free-left-hand '
        'grab/throw clips extend classic source; live acceptance pending.')
    return result


def overlay(stage, manifest, record, package):
    from scripts.drmundo.recovery_stage import digest
    ref = reference(package, manifest['grab_authoring']); manifest['grab_binding_reference'] = ref
    (stage/'main.asm').write_text(expected_main(ref))
    (stage/'animation_sources.json').write_text(json.dumps(expected_bindings(ref), indent=2)+'\n')
    record.setdefault('grab_overlay', dict(
        original_carried_hashes={name: manifest['grab_authoring']['baseline223_files'][name]
                                 for name in ('main.asm', 'animation_sources.json')},
        preserved_159_bank=True, preserved_shield_and_eleven_hurtboxes=True,
        preserved_thirty_one_owned_clips=True, actual_grab_hand_engine=10,
        retained_genuine29_upright_basis=True, native_A8_sentinel_retains_terminal_pull=True,
        deliberate_motion_overrides=list(GRABS)))
    for name in ('main.asm', 'animation_sources.json'):
        record['carried_files'][name] = digest(stage/name)
    manifest.update(schema='drmundo-classic-grabs-source-v1',
                    original223_preserved_except_declared_source_and_bindings=True,
                    declared_original223_changes=sorted(CHANGED_BASELINE))


def guard(stage, manifest):
    author = manifest['grab_authoring']; baseline = author['baseline223_files']
    geometry = manifest['grab_geometry']; ref = manifest['grab_binding_reference']
    if len(baseline) != 223 or len(author['original_native_clips']) != 31 or len(author['original_pose_markers']) != 32:
        raise ValueError('Exact223/31clip/32Action grab preservation baseline required')
    for name, expected in baseline.items():
        if name not in CHANGED_BASELINE and artifact_digest(name, (stage/name).read_bytes()) != expected:
            raise ValueError('Grabs changed protected223 baseline: '+name)
    for name, text in ref.items():
        if artifact_digest(name, text.encode()) != baseline[name]:
            raise ValueError('Grab original binding reference differs: '+name)
    # The later dash overlay pins this exact accepted229 binding set as its
    # hashed input and separately verifies the complete final bindings.
    actual=manifest['dash_binding_reference']if manifest.get('own_dash')else{name:(stage/name).read_text()for name in ('main.asm','animation_sources.json')}
    if actual['main.asm'].replace('\r\n','\n') != expected_main(ref) or json.loads(actual['animation_sources.json']) != expected_bindings(ref):
        raise ValueError('Grab source bindings differ from the explicit overlay')
    if (geometry['actual_native_faces'], geometry['held_uv_weapon_faces'], geometry['original_thrown_weapon_faces']) != (5295, 104, 86):
        raise ValueError('Grab actual classic body/cleaver identity differs')
    if (geometry['maximum_contact_outside_native'] > 0 or geometry['maximum_body_hurtbox_outside_native'] > 0 or
        geometry['maximum_sole_height_delta_native'] > 2 or geometry['minimum_body_floor_delta_native'] < -2 or
        geometry['maximum_direct_source_native_vertex_delta_native'] > 2):
        raise ValueError('Grab actual contact/hurt/floor/source-native proof failed')
    if (geometry['actual_grabbing_engine_joint'], tuple(geometry['native_grip_local'])) != (10, (70, -16, -11)):
        raise ValueError('Grab actual free-left-palm point differs')
    for slot in GRABS:
        if artifact_digest(slot+'.bin', (stage/'animations'/(slot+'.bin')).read_bytes()) != author['actions'][slot]['sha256']:
            raise ValueError('Grab saved native clip differs: '+slot)
    if artifact_digest('grabs_data.asm', (stage/'grabs_data.asm').read_bytes()) != artifact_digest('grabs_data.asm', move_data(manifest['animations'], geometry)):
        raise ValueError('Grab generated source-derived events differ')
    runtime = manifest['grab_runtime_identity']
    if runtime.get('path') != 'DrMundoGrabs.asm' or artifact_digest('DrMundoGrabs.asm', (stage/'DrMundoGrabs.asm').read_bytes()) != runtime['artifact_sha256']:
        raise ValueError('Grab new character-owned runtime identity differs')
