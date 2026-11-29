"""Unbound two-Action original classic arrival study; no installation or source rewrite.

Requires an actual current265 binding inventory/root review before authoring.
All59 old Actions,58 old native exports and265 canonical RAW inputs are kept.
Both unbound takes join the actual ownedIdle0; no gameplay entrance is replaced.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import bpy
from mathutils import Matrix

ROOT = next(p for p in Path(__file__).resolve().parents if (p/'Pipfile').is_file())
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action, _curves
from scripts.drmundo.source_contract import snapshot, compare, retain_original_ids
from scripts.drmundo.author_taunt import fingerprints
from scripts.drmundo.taunt_pose import channels, restore
from scripts.drmundo.entrance_study_data_v1 import MENU, MARKERS, CHANGED
from scripts.drmundo.entrance_study_pose_v1 import pose
from scripts.drmundo.entrance_study_v1 import baseline265, require_entry_inventory
from scripts.drmundo.image_identity import relocation
from scripts.drmundo.dash_data import native_clip as dash_clip
from scripts.drmundo.air_layout import native_clip as air_clip
from scripts.drmundo.air_data import SLOTS as AIR

PACKAGE = ROOT / 'extra_characters/DrMundo'
SOURCE = 'cff058215f0431c0fed95fdcda064ca08d0d57e942867692bf7983c4678cabcf'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole outer lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native-entry', type=Path, required=True)
    parser.add_argument('--entry-root-review',type=Path,required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    output = args.output_dir.resolve()
    if output.exists():
        raise FileExistsError('Preserve every entrance source attempt')
    manifest = read(PACKAGE / 'source-manifest.json')
    baseline = baseline265()
    measured = require_entry_inventory(args.native_entry,args.entry_root_review)

    bpy.ops.wm.open_mainfile(filepath=str(PACKAGE / 'drmundo.blend'), load_ui=False)
    scene = bpy.context.scene
    rig = bpy.data.objects['HumanoidRig']
    profile = load_profile(PACKAGE / 'profile.json')
    before = snapshot()
    old_markers = {action.name: [[marker.name, marker.frame] for marker in action.pose_markers] for action in bpy.data.actions}
    if scene.render.fps!=60 or scene.render.fps_base!=1:raise ValueError('Current owned source must remain saved60/1')
    retained = retain_original_ids()
    bindings = read(PACKAGE / 'animation_sources.json')['bindings']
    if len(before['actions']) != 59 or len(bindings) != 58 or any(spec['action'] in bpy.data.actions for spec in MENU.values()):
        raise ValueError('Exact59 old Actions/58 old bindings required')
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
            raise ValueError('Actual old58 source/native reexport differs: ' + slot)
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
        if states[0]!=idle:raise ValueError('Unbound entrance start must equal actual ownedIdle0')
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
        raise ValueError('Original59 Actions/art/rig/shaders/pixels changed before save')
    restore(rig, idle)
    scene.frame_start, scene.frame_end, scene.render.fps, scene.render.fps_base = 0, 90, 60, 1
    scene['drmundo_entrance_original_source_contract'] = json.dumps(before)
    scene['drmundo_entrance_study'] = json.dumps(dict(menu=MENU, markers=MARKERS, unchanged_channels_except=list(CHANGED), no_source_game_motion_or_authentic_voice_claim=True))
    bpy.context.preferences.filepaths.save_version = 0
    target = output / 'drmundo-entrance-study.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(target))
    bpy.ops.wm.open_mainfile(filepath=str(target), load_ui=False)
    rig = bpy.data.objects['HumanoidRig']
    if bpy.context.scene.render.fps!=60 or bpy.context.scene.render.fps_base!=1:raise ValueError('Saved study must read back60/1')
    after = snapshot()
    if compare(before, after) or len(after['actions']) != 61:
        raise ValueError('Saved original59 source records or new61 count differ')
    if old_markers != {name: [[marker.name, marker.frame] for marker in bpy.data.actions[name].pose_markers] for name in old_markers}:
        raise ValueError('Saved old59 markers differ')
    for slot, expected in old_native.items():
        if hashlib.sha256(old_export(slot)).hexdigest() != expected:
            raise ValueError('Saved original58 native reexport differs: ' + slot)
    for slot, spec in MENU.items():
        data, unused = export_action(profile, rig, bpy.data.actions[spec['action']], loop=spec['loop'])
        if data != (output / 'animations' / (slot + '.bin')).read_bytes():
            raise ValueError('Saved new source/native export differs: ' + slot)
    if any(sha(PACKAGE / name) != expected for name, expected in baseline.items()):
        raise ValueError('Source study changed a canonical265 RAW input')
    saved_fingerprints = fingerprints(after)
    saved59 = {kind: {name: value for name, value in rows.items() if name in before[kind]} for kind, rows in saved_fingerprints.items()}
    relocations = [relocation(name, original, after['images'][name]) for name, original in before['images'].items() if original != after['images'][name]]
    report = dict(pass_all=True, author_helper_sha256=sha(__file__), candidate=str(target), candidate_sha256=sha(target), baseline_source_sha256=SOURCE,
        baseline265_RAW=baseline, preserved59_fingerprints=fingerprints(before), saved59_fingerprints=saved59,
        image_relocation_records=relocations, old59_markers=old_markers,
        old58_native_reexports=old_native, retained_zero_user_IDs=retained, entrance_tuning=MENU, markers=MARKERS,
        new_animation_reports=new, pose_guides=guides, exact_source_joins=joins, native_entry_sha256=sha(args.native_entry), entry_root_review_sha256=sha(args.entry_root_review),
        native_entry_helper_sha256=measured['helper_sha256'], saved_reload_passed=True, source_actions=61, prospective_native_clips=60,
        unbound_source_study_only=True, gameplay_E0_E3_and_menu9_A_unchanged=True, world_carry_baked=False,
        geometry_visual_native_compiled_install_pending=True, authentic_voice_claimed=False, live_gameplay_verified=False)
    (output / 'authoring.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(pass_all=True, source_sha256=sha(target), old59_58_265_exact=True, new_actions=2)))


if __name__ == '__main__':
    try:main()
    except BaseException as primary:
        import traceback
        try:
            values=sys.argv[sys.argv.index('--')+1:];failure=Path(values[values.index('--output-dir')+1]).resolve()
            failure.mkdir(parents=True,exist_ok=True);(failure/'exception.txt').write_text(traceback.format_exc(),encoding='utf-8')
        except BaseException:primary.add_note('Direct source exception logger failed: '+traceback.format_exc())
        raise

