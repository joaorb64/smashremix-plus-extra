"""Strict private281 V2: actual278 plus root-level unchanged56 scene and CUBIC."""
import base64
import json
import os
from pathlib import Path
from types import MappingProxyType

from scripts.bomberman import capture_alignment_compiled_subject_v1 as PARENT
from scripts.bomberman import study_captured_cubic16_feasibility_v2 as CODEC
from scripts.bomberman import captured_tuck_source_contract_v1 as ROLES

ROOT = Path(__file__).absolute().parents[2]
SAFE = PARENT.OWN.SAFE
SCHEMA = 'bomberman-private-parent278-owned56-cubic-capture281-v2'
PROFILE = 'capture_source/profile.json'
SCENE = 'bomberman-captured-tuck-source56-v1.blend'
PACKET = 'animations/'+ROLES.FILE_STEM+'.bin'
NEW_FILES = frozenset((PROFILE, SCENE, PACKET))
CHANGED = frozenset(('main.asm', 'animation_sources.json', 'source-manifest.json'))
MERGED_SHA = '71dfbc59f1edd6a50d7099c8b7a1fcdee57a6bf9b6f3848abc917fafd7c60043'
SCENE_SHA = '8235200b64877ae0868617d41825ad40162d992b21f57a7af2dcac74437ad5c4'
CUBIC_SHA = '9f183acbd6275b93bd0f621a2865de0549eae69f5ba4ab6c1e71e47f3b43991a'
CODEC_SHA = 'c902c154af19a0d6107156b75a596f2590d28c164843aee40873ff09f6767222'
PACKET_SHA = 'a4fa0a487b58d3d1716e3a3c549e3f68e04964af60154cc6a2bac938568becab'
PARENT_BUILD_SHA = '7cc569ae2566abff24a3ffa4e3666a01994dc74020b11d800bb15560996715d7'
PARENT_ROM_SHA = '0b613847e0c7a46e530323c7ede6cfe3361556372c1f6b87a0d539f1ccc8fa60'
PARENT_SYMBOLS_SHA = '298a4ed0075698fa5a1300b3660000ae0077ebfa0d2f215d7f20a589c4a3f036'

sha, need = PARENT.OWN.sha, PARENT.OWN.need


def chain(value, missing=False):
    value = Path(value)
    return SAFE.chain(value if value.is_absolute() else Path.cwd()/value, missing=missing)


def encode(value):
    return (json.dumps(value, indent=2, allow_nan=False)+'\n').encode()


def bind_main(raw):
    """One private row/map through existing APIs; old150/177 edits stay intact."""
    need(raw.count(b'Character.add_new_action(BOMBERMAN,') == 1
        and b'capture_tuck_action_replace_map_' not in raw and b'CAPTURE_TORSO_TUCK_V1' not in raw,
        'Exact existing Kick-only reservation and no replacement map required')
    need(b'Character.table_patch_start(action_replace_map,' not in raw
        and b'BombermanCaptureAlignmentV1.action_changed_' in raw, 'Expected runtime-only parent binding required')
    close = raw.rfind(b'}'); need(close >= 0 and not raw[close+1:].strip(), 'Expected final Bomberman scope close')
    nl = b'\r\n' if b'\r\n' in raw else b'\n'
    lines = [
        '// Own victim capture lookup only; old shared150/Egg177 remains unchanged.',
        'Character.add_new_action_params(BOMBERMAN,CAPTURE_TORSO_TUCK_V1,-1,File.BOMBERMAN_ANIM_ZZ_CAPTURE_TORSO_TUCK_V1,0x000001B8,0x80000001)',
        'Character.add_new_action(BOMBERMAN,CAPTURE_TORSO_TUCK_V1,-1,ActionParams.CAPTURE_TORSO_TUCK_V1,0,0,0,0x8014A6B4,0x8014A72C)',
        'scope capture_tuck_action_replace_map_: {',
        'dh Action.CapturePulled; dh Bomberman.Action.CAPTURE_TORSO_TUCK_V1;',
        'dw 0xFFFFFFFF', '}',
        'Character.table_patch_start(action_replace_map,Character.id.BOMBERMAN,4)',
        'dw capture_tuck_action_replace_map_', 'OS.patch_end()', '']
    insertion = nl.join(x.encode() for x in lines)
    result = raw[:close]+insertion+raw[close:]
    need(result.count(b'Character.add_new_action(BOMBERMAN,') == 2, 'One additional actual private action required')
    return result


def parent_subject(capture, predecessor, lower_study, lower_packets):
    capture = chain(capture)
    need(sha((capture/'build.json').read_bytes()) == PARENT_BUILD_SHA, 'Exact actual positive278 capture required')
    return PARENT.read_subject(capture, predecessor_source=chain(predecessor), study=chain(lower_study),
        packets=chain(lower_packets), expected_rom_sha256=PARENT_ROM_SHA, expected_symbols_sha256=PARENT_SYMBOLS_SHA)


def replay_packet(fighter, rows, expected=None):
    need([r['clock'] for r in rows] == CODEC.B.CLOCKS, 'All13+held actual source56 rows required')
    if expected is not None:
        need(rows == expected, 'Fresh actual56 readbacks differ from qualified source56')
    local = [{n: CODEC.np.asarray(m, dtype=float) for n, m in r['source_local'].items()} for r in rows]
    _linear, packet, _intrinsic, _encoding = CODEC.encode_controls(fighter, local)
    need(len(packet) == 4920 and sha(packet) == PACKET_SHA, 'Actual source56 must replay the reviewed cubic exactly')
    return packet


def packet_metadata(raw):
    need(len(raw) == 4920 and sha(raw) == PACKET_SHA, 'Exact reviewed captured packet required')
    return dict(action=ROLES.ACTION, frames=4, ticks=3, loop=False, flags=ROLES.FLAGS,
        file=ROLES.FILE_STEM+'.bin', bytes=len(raw), sha256=sha(raw), source_scene=SCENE,
        source_role='captured-victim171-only', native_lookup_isolated=True)


def proposal(capture, predecessor, lower_study, lower_packets, merged_study, cubic_study):
    parent = parent_subject(capture, predecessor, lower_study, lower_packets)
    old = dict(parent.source_files); need(len(old) == 278 and not NEW_FILES & set(old), 'Actual complete278 parent required')
    # Record actual native fields, never promote a source comment to authority.
    st = parent.report['character_struct']; motion = parent.rom.word(st+0x64)
    old150 = parent.rom.block(motion+150*12, 12)
    old171 = parent.rom.block(0x80128DD8+171*20, 20)
    old177 = parent.rom.block(0x80128DD8+177*20, 20)
    need(old150.hex() == '00001598000001b880000001'
        and old171.hex() == '2580000000000000000000008014a6b48014a72c'
        and old177.hex() == '2580000000000000000000008014c778800de348'
        and bytes(parent.table[5528].extract('data')) == old['animations/COMPAT_079.bin'],
        'Actual compiled old150/File5528/171/177 differ from the isolation authority')
    merged_path = chain(merged_study)/'combined-source56.json'; cubic_path = chain(cubic_study)/'codec-feasibility.json'
    merged_raw, cubic_raw = merged_path.read_bytes(), cubic_path.read_bytes()
    need(sha(merged_raw) == MERGED_SHA and sha(cubic_raw) == CUBIC_SHA, 'Exact actual qualified56/cubic receipts required')
    merged, cubic = json.loads(merged_raw), json.loads(cubic_raw)
    need(merged['passed'] is True and merged['source_saved'] is True and merged['source_Actions'] == 56
        and merged['all55_actions_exact'] is True and merged['captured_Action_exact'] is True
        and merged['final_protection']['all_exact'] is True, 'Actual complete saved56 required')
    need(cubic['completed'] is True and cubic['final_protection']['all_exact'] is True
        and cubic['existing2_and_direct_contact_feasible']['cubic16'] is True
        and cubic['merged56_receipt_sha256'] == MERGED_SHA
        and cubic['consumer_flags']['cubic16'] == ROLES.FLAGS, 'Actual finite cubic geometry feasibility required')
    need(sha(chain(ROOT/'scripts/bomberman/study_captured_cubic16_feasibility_v2.py').read_bytes()) == CODEC_SHA,
         'Frozen actual cubic producer changed')
    scene = chain(merged['candidate']); scene_raw = scene.read_bytes()
    need(scene.is_relative_to(chain(merged_study)) and sha(scene_raw) == SCENE_SHA == merged['candidate_sha256'],
         'Actual qualified56 scene differs')
    need(merged['source278_RAW'] == {n: sha(raw) for n, raw in old.items()}, 'Actual old278 role differs')
    source_rows = merged['captured_readbacks']['saved56-reload']
    need([r['clock'] for r in source_rows] == CODEC.B.CLOCKS, 'All13+held source56 readbacks required')
    fighter = CODEC.B.V.R.native_fighter(parent.capture/'package')
    packet = replay_packet(fighter, source_rows)
    need(len(packet) == 4920 and sha(packet) == PACKET_SHA == cubic['in_memory_resources']['cubic16']['sha256'],
         'Actual source56 must reproduce the reviewed4920-byte cubic exactly')
    lower_names = list(merged['protected55_Action_records'])
    need(len(lower_names) == 55 and ROLES.ACTION not in lower_names, 'Exact recorded retained55 sampling order required')
    profile = dict(schema=SCHEMA, source_role='actual56-on-preserved-parent278', active_scene=SCENE,
        scene_sha256=SCENE_SHA, source_Actions=56, retained_parent_scene='bomberman.blend',
        retained_parent_scene55_sha256=sha(old['bomberman.blend']),
        retained55_sampling_order=lower_names, sampling_order=[*lower_names, ROLES.ACTION],
        protected55_Action_records=merged['protected55_Action_records'],
        protected53_Action_records=merged['protected53_Action_records'], captured_Action=ROLES.ACTION,
        captured_Action_record_sha256=merged['captured_Action_record_sha256'],
        complete_original_control_context=merged['complete_original_control_context'],
        assets_sha256=merged['assets_sha256'], material_ownership=merged['material_ownership'],
        source56_author_sha256=MERGED_SHA, cubic_feasibility_sha256=CUBIC_SHA,
        packet=dict(path=PACKET, file_stem=ROLES.FILE_STEM, bytes=4920, sha256=PACKET_SHA,
            flags=ROLES.FLAGS, source_metadata_flags=ROLES.FLAGS, frames=4, ticks=3,
            loop=False, joint_order=[2, *range(4, 28)], codec='native16 finite3interval RATE+CUB_BLOCK',
            codec_helper='scripts/bomberman/study_captured_cubic16_feasibility_v2.py', codec_helper_sha256=CODEC_SHA),
        original_parent278_RAW={n: sha(raw) for n, raw in old.items()},
        original_changed_parent_RAW_base64={n: base64.b64encode(old[n]).decode('ascii') for n in sorted(CHANGED)},
        old150_RAW=old150.hex(), old171_shared_status_RAW=old171.hex(), old177_shared_status_RAW=old177.hex(),
        lookup_isolation=dict(original_status=171, actual_FP_status_remains=171,
            private_action_symbol='Bomberman.Action.CAPTURE_TORSO_TUCK_V1', motion_id_derived_after_compile=True,
            old150_and177_unchanged=True, native_move_offset=440, native_callbacks=[0, 0, 0x8014A6B4, 0x8014A72C]),
        source_inverse01_policy_unchanged=True, packet_native_qualification=None,
        external_texture_availability_independence_qualified=False)
    files = dict(old); files[SCENE] = scene_raw; files[PROFILE] = encode(profile); files[PACKET] = packet
    files['main.asm'] = bind_main(old['main.asm'])
    animation = json.loads(old['animation_sources.json']); need(len(animation['owned']) == 55, 'Actual parent55 owned metadata differs')
    need(ROLES.SLOT not in animation['owned'], 'Captured source role already present')
    animation['owned'][ROLES.SLOT] = packet_metadata(packet)
    files['animation_sources.json'] = encode(animation)
    manifest = json.loads(old['source-manifest.json']); need(len(manifest['files']) == 235, 'Actual old278 managed domain differs')
    for n in ('main.asm', 'animation_sources.json', PROFILE, PACKET): manifest['files'][n] = sha(files[n])
    manifest.update(blend_sha256=SCENE_SHA, active_source_scene=SCENE,
        retained_primary55_scene_sha256=sha(old['bomberman.blend']), owned_clips=56)
    manifest['owned_captured_tuck_source'] = dict(schema=SCHEMA, profile=PROFILE, profile_sha256=sha(files[PROFILE]),
        active_scene=SCENE, scene_sha256=SCENE_SHA, parent278_build_sha256=PARENT_BUILD_SHA,
        actual_source56_Actions=56, finite_packet_sha256=PACKET_SHA,
        original150_and177_binding_preserved=True, native_qualification=None, public_producer_qualified=False)
    files['source-manifest.json'] = encode(manifest)
    need(len(files) == 281 and len(manifest['files']) == 237 and set(files) == set(old)|NEW_FILES,
         'Actual full281/managed237 role domain differs')
    need({n for n in old if files[n] != old[n]} == CHANGED
        and all(files[n] == raw for n, raw in old.items() if n.startswith('animations/')),
        'Protected old278/source55/all198 bytes changed')
    consumed = {str(merged_path): MERGED_SHA, str(cubic_path): CUBIC_SHA, str(scene): SCENE_SHA,
        str(parent.capture/'build.json'): PARENT_BUILD_SHA}
    return dict(parent=parent, parent_files=MappingProxyType(old), files=MappingProxyType(files),
        profile=profile, merged=merged, cubic=cubic, consumed=consumed)


def guard(source, capture, predecessor, lower_study, lower_packets, merged_study, cubic_study):
    checked = proposal(capture, predecessor, lower_study, lower_packets, merged_study, cubic_study)
    need(SAFE.snapshot(chain(source), 281) == dict(checked['files']), 'Actual full281 differs from exact genuine278/56/cubic derivation')
    return checked


def materialize(files, destination):
    destination = chain(destination, True)
    need(not destination.exists() and destination.is_relative_to(ROOT/'artifacts/bomberman'), 'Fresh own materialization required')
    destination.mkdir(parents=True, exist_ok=False)
    # Preserve all existing animation paths first; the appendedZZ path is still
    # subject to actualcompiled-ID equality, never an os.listdir guarantee.
    for name in [*[n for n in files if n not in NEW_FILES], *sorted(NEW_FILES)]:
        raw = files[name]; target = destination.joinpath(*SAFE.relative(name))
        chain(target.parent, True); target.parent.mkdir(parents=True, exist_ok=True); chain(target.parent)
        with target.open('xb') as f: f.write(raw); f.flush(); os.fsync(f.fileno())
    need(SAFE.snapshot(destination, 281) == dict(files), 'Full281 materialization differs')
    return destination
