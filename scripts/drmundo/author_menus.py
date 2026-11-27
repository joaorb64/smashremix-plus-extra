"""Unexecuted four-Action classic menu study; no installation or source rewrite.

Requires the actual qualified-capture lifecycle observation before authoring.
All55 old Actions,54 old native exports and255 canonical RAW inputs are kept.
Menu0 will reuse the owned96-tick Idle, rather than transport donor posing.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action, _curves
from scripts.drmundo.source_contract import snapshot, compare, retain_original_ids
from scripts.drmundo.author_taunt import fingerprints
from scripts.drmundo.taunt_pose import channels, restore
from scripts.drmundo.menu_data import MENU, MARKERS, CHANGED
from scripts.drmundo.menu_pose import pose
from scripts.drmundo.hud_contract import guard
from scripts.drmundo.image_identity import relocation
from scripts.drmundo.dash_data import native_clip as dash_clip
from scripts.drmundo.air_layout import native_clip as air_clip
from scripts.drmundo.air_data import SLOTS as AIR

PACKAGE = ROOT / 'extra_characters/DrMundo'
SOURCE = 'c06f28c016d802104fb8acde292295cb91fa25416131a7d14b2061a1453ea595'
OBSERVER = 'cfec4894dce2db80d4242758f375a2304d45465c4805dbb987993560bdbeeccf'
QUALIFIED253 = '3aa762f99f33e5dfd692a483cfcb276316b3ba5d4cef5c69274e25ea8c765b53'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole outer lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native-menu', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    output = args.output_dir.resolve()
    if output.exists():
        raise FileExistsError('Preserve every menu source attempt')
    manifest = read(PACKAGE / 'source-manifest.json')
    guard(PACKAGE, manifest)
    baseline = {name: sha(PACKAGE / name) for name in set(manifest['generated_files']) | {'source-manifest.json'}}
    measured = read(args.native_menu)
    if (len(baseline) != 255 or sha(PACKAGE / 'drmundo.blend') != SOURCE
            or len(manifest['animations']) != 54 or not measured['pass_all']
            or measured.get('error') or measured['source_saved'] or measured['canonical_changed']
            or measured['helper_sha256'] != OBSERVER or measured['qualification_sha256'] != QUALIFIED253
            or measured['source_sha256'] != SOURCE or measured['captured_managed_files'] != 253
            or measured['actual_menu_count'] != 15 or not measured['full3_4_alias']
            or len(measured['initializer_rows']) != 12 or len(measured['optional_callback_positive_control']) != 1):
        raise ValueError('Exact qualified classic255 and executed own253 menu lifecycle required')
    rows = {row['slot']: row for row in measured['rows']}
    for index, end, loop in ((0, 275, True), (1, 120, False), (2, 120, False), (3, 120, False), (4, 120, False), (5, 36, True)):
        row = rows[index]
        if (row['resource_frames'], row['resource_loop'], row['full_clock_sequence_executed']) != (end + 1, loop, index != 4):
            raise ValueError('Actual old menu duration/loop/alias differs')
        if index != 4 and row['native_first_zero_update'] != end:
            raise ValueError('Actual native terminal clock differs')
        if any(item['proc_update'] != 0 or item['status'] != 0x10000 + index for item in row['actual25_player_observation_rows']):
            raise ValueError('Actual native NULL/held-demo contract differs')

    bpy.ops.wm.open_mainfile(filepath=str(PACKAGE / 'drmundo.blend'), load_ui=False)
    scene = bpy.context.scene
    rig = bpy.data.objects['HumanoidRig']
    profile = load_profile(PACKAGE / 'profile.json')
    before = snapshot()
    old_markers = {action.name: [[marker.name, marker.frame] for marker in action.pose_markers] for action in bpy.data.actions}
    retained = retain_original_ids()
    bindings = read(PACKAGE / 'animation_sources.json')['bindings']
    if len(before['actions']) != 55 or len(bindings) != 54 or any(spec['action'] in bpy.data.actions for spec in MENU.values()):
        raise ValueError('Exact55 old Actions/54 old bindings required')
    integration = read(PACKAGE / 'classic-integration.json')
    air_reference = integration['air_motion_overlay']['reviewed_evidence']['reference']

    def old_export(slot):
        row = bindings[slot]
        data, unused = export_action(profile, rig, bpy.data.actions[row['action']], loop=row['loop'])
        if slot == 'DASH_ATTACK':
            detail = manifest['dash_authoring']
            return dash_clip(data, bytes.fromhex(detail['original_root_script_hex']), detail['native_reference'])
        return air_clip(slot, data, air_reference) if slot in AIR else data

    old_native = {}
    for slot in bindings:
        data = old_export(slot)
        if data != (PACKAGE / 'animations' / (slot + '.bin')).read_bytes():
            raise ValueError('Actual old54 source/native reexport differs: ' + slot)
        old_native[slot] = hashlib.sha256(data).hexdigest()
    rig.animation_data.action = None
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    action = bpy.data.actions[bindings['IDLE']['action']]
    rig.animation_data.action = action
    rig.animation_data.action_slot = action.slots[0]
    scene.frame_set(0)
    bpy.context.view_layer.update()
    idle = channels(rig)
    rig.animation_data.action = None
    fixed_world = {name: rig.pose.bones[name].matrix.copy() for name in ('pelvis', 'thigh.L', 'shin.L', 'foot.L', 'thigh.R', 'shin.R', 'foot.R')}
    output.mkdir(parents=True)
    (output / 'animations').mkdir()
    new = {}
    guides = []
    joins = []
    for slot, spec in MENU.items():
        states = []
        previous = {}
        for tick in range(spec['duration_ticks'] + 1):
            guides.append(dict(slot=slot, **pose(rig, idle, slot, tick, previous)))
            state = channels(rig)
            previous = {bone.name: bone.rotation_euler.copy() for bone in rig.pose.bones}
            states.append(state)
            if any(max(abs(rig.pose.bones[name].matrix[r][c] - matrix[r][c]) for r in range(4) for c in range(4)) > 2e-6 for name, matrix in fixed_world.items()):
                raise ValueError('Menu acting moved the actual planted lower body')
        first = spec.get('neutral_from', spec.get('held_from', 0))
        reference = states[0] if spec['loop'] else idle if 'neutral_from' in spec else states[first]
        ticks = (0, spec['duration_ticks']) if spec['loop'] else range(first, spec['duration_ticks'] + 1)
        for tick in ticks:
            if states[tick] != reference:
                raise ValueError('Exact source neutral/held/loop channels differ: ' + str((slot, tick)))
            joins.append(dict(slot=slot, tick=tick, exact_source_channels=True))
        action = bpy.data.actions.new(spec['action'])
        action.use_fake_user = True
        rig.animation_data.action = action
        for tick, state in enumerate(states):
            scene.frame_set(tick)
            for joint in profile['joints']:
                bone = rig.pose.bones[joint['name']]
                row = state[bone.name]
                bone.location, bone.rotation_euler, bone.scale = row['location'], row['rotation'], row['scale']
                if joint['index'] in profile['authoring']['immutable_joints']:
                    continue
                bone.keyframe_insert('rotation_euler', frame=tick, group=bone.name)
                if joint['index'] in profile['authoring']['translation_joints']:
                    bone.keyframe_insert('location', frame=tick, group=bone.name)
        for curve in _curves(action):
            for key in curve.keyframe_points:
                key.interpolation = 'LINEAR'
        for name, tick in MARKERS[slot].items():
            action.pose_markers.new(name).frame = tick
        data, detail = export_action(profile, rig, action, loop=spec['loop'])
        if (detail['duration_ticks'], detail['loop']) != (spec['duration_ticks'], spec['loop']):
            raise ValueError('Actual finite/loop native duration differs')
        (output / 'animations' / (slot + '.bin')).write_bytes(data)
        new[slot] = dict(action=spec['action'], report=detail, markers=MARKERS[slot])

    if compare(before, snapshot()):
        raise ValueError('Original55 Actions/art/rig/shaders/pixels changed before save')
    restore(rig, idle)
    scene.frame_start, scene.frame_end, scene.render.fps = 0, 120, 60
    scene['drmundo_menu_original_source_contract'] = json.dumps(before)
    scene['drmundo_menu_study'] = json.dumps(dict(menu=MENU, markers=MARKERS, unchanged_channels_except=list(CHANGED), no_source_game_motion_or_authentic_voice_claim=True))
    bpy.context.preferences.filepaths.save_version = 0
    target = output / 'drmundo-menus.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(target))
    bpy.ops.wm.open_mainfile(filepath=str(target), load_ui=False)
    rig = bpy.data.objects['HumanoidRig']
    after = snapshot()
    if compare(before, after) or len(after['actions']) != 59:
        raise ValueError('Saved original55 source records or new59 count differ')
    if old_markers != {name: [[marker.name, marker.frame] for marker in bpy.data.actions[name].pose_markers] for name in old_markers}:
        raise ValueError('Saved old55 markers differ')
    for slot, expected in old_native.items():
        if hashlib.sha256(old_export(slot)).hexdigest() != expected:
            raise ValueError('Saved original54 native reexport differs: ' + slot)
    for slot, spec in MENU.items():
        data, unused = export_action(profile, rig, bpy.data.actions[spec['action']], loop=spec['loop'])
        if data != (output / 'animations' / (slot + '.bin')).read_bytes():
            raise ValueError('Saved new source/native export differs: ' + slot)
    if any(sha(PACKAGE / name) != expected for name, expected in baseline.items()):
        raise ValueError('Source study changed a canonical255 RAW input')
    saved_fingerprints = fingerprints(after)
    saved55 = {kind: {name: value for name, value in rows.items() if name in before[kind]} for kind, rows in saved_fingerprints.items()}
    relocations = [relocation(name, original, after['images'][name]) for name, original in before['images'].items() if original != after['images'][name]]
    report = dict(pass_all=True, candidate=str(target), candidate_sha256=sha(target), baseline_source_sha256=SOURCE,
        baseline255_RAW=baseline, preserved55_fingerprints=fingerprints(before), saved55_fingerprints=saved55,
        image_relocation_records=relocations, old55_markers=old_markers,
        old54_native_reexports=old_native, retained_zero_user_IDs=retained, menu_tuning=MENU, markers=MARKERS,
        new_animation_reports=new, pose_guides=guides, exact_source_joins=joins, native_menu_sha256=sha(args.native_menu),
        native_menu_helper_sha256=OBSERVER, saved_reload_passed=True, source_actions=59, prospective_native_clips=58,
        reuse_owned96_tick_Idle_for_menu0=True, preserve_alias3_and4=True, protected_menu_slots=list(range(6, 15)),
        geometry_visual_native_compiled_install_pending=True, authentic_voice_claimed=False, live_gameplay_verified=False)
    (output / 'authoring.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(pass_all=True, source_sha256=sha(target), old55_54_255_exact=True, new_actions=4)))


if __name__ == '__main__':
    main()

