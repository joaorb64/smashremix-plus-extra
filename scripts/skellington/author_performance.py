"""Author the airborne/acting pass into a fresh candidate, preserving other work.

One-time authoring only. Routine exports read the saved scene. The candidate
must be reviewed before replacing the canonical source.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.skellington_humanoid.bindings import load_bindings
from scripts.skellington_humanoid.export_animation import export_action
from scripts.skellington_humanoid.animation import decode_tracks
from scripts.skellington_humanoid.profile import load_profile
from scripts.skellington.import_animation_return import action_fingerprint, asset_fingerprints
from scripts.skellington.create_scare_head import fingerprint_materials
from scripts.skellington.polish_airborne import polish_airborne
from scripts.skellington.polish_personality import polish_personality

EDITED = {
    'JUMP_SQUAT', 'JUMP', 'JUMP_BACK', 'JUMP_AERIAL', 'JUMP_AERIAL_BACK',
    'FALL', 'LANDING', 'FALL_SPECIAL', 'LANDING_SPECIAL',
    *(f'LANDING_AIR_{side}' for side in 'NFBUD'),
    'ENTRY', 'CSS', 'VICTORY', 'CLAP',
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    source, output = Path(bpy.data.filepath).resolve(), args.output.resolve()
    if output == source or output.exists():
        raise FileExistsError('Write a fresh candidate; preserve the existing source')
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    bindings = load_bindings(ROOT/'extra_characters/Skellington/animation_sources.json')
    rig, profile = bpy.data.objects['HumanoidRig'], load_profile()
    before = {a.name:action_fingerprint(a) for a in bpy.data.actions}
    contracts = {a.name:(tuple(a.frame_range), sorted((m.name,m.frame) for m in a.pose_markers))
                 for a in bpy.data.actions}
    assets, materials = asset_fingerprints(), fingerprint_materials()
    visibility = {o:(o.hide_get(),o.hide_viewport) for o in bpy.context.scene.objects if o.type == 'MESH'}
    try:
        # Avoid mesh evaluation on every analytic FK update while posing.
        for obj in visibility:
            obj.hide_set(True)
            obj.hide_viewport = True
        reports = dict(airborne=polish_airborne(rig=rig,profile=profile),
                       personality=polish_personality(rig=rig,profile=profile))
    finally:
        for obj,(hidden,viewport) in visibility.items():
            obj.hide_set(hidden)
            obj.hide_viewport = viewport
    after = {a.name:action_fingerprint(a) for a in bpy.data.actions}
    expected = {bindings[slot]['action'] for slot in EDITED}
    assert set(before) == set(after), 'Unexpected Action added/removed'
    changed = {name for name in before if before[name] != after[name]}
    assert changed == expected, (sorted(changed-expected),sorted(expected-changed))
    assert assets == asset_fingerprints(), 'Rig/mesh/texture ownership changed'
    assert materials == fingerprint_materials(), 'Material/shader changed'
    exports,loop_failures = {},{}
    for slot in sorted(EDITED):
        binding = bindings[slot]
        action = bpy.data.actions[binding['action']]
        assert contracts[action.name] == (tuple(action.frame_range),
            sorted((m.name,m.frame) for m in action.pose_markers)), action.name
        timing = {key:binding[key] for key in ('start','end','duration_ticks') if key in binding}
        try:
            _, exports[slot] = export_action(profile,rig,action,loop=binding['loop'],**timing)
        except ValueError as error:
            if binding['loop']:
                debug,info = export_action(profile,rig,action,loop=False,**timing)
                tracks = decode_tracks(debug,len(profile['joints']))
                mismatches = {joint['name']:dict(first=tracks[joint['index']].sample(0),
                    last=tracks[joint['index']].sample(info['duration_ticks']))
                    for joint in profile['joints']
                    if tracks[joint['index']].sample(0) != tracks[joint['index']].sample(info['duration_ticks'])}
                saved_action,saved_frame = rig.animation_data.action,bpy.context.scene.frame_current
                rig.animation_data.action = action
                rig.animation_data.action_slot = action.slots[0]
                endpoints = []
                for frame in action.frame_range:
                    bpy.context.scene.frame_set(round(frame))
                    endpoints.append({name:list(rig.pose.bones[name].rotation_euler) for name in mismatches})
                rig.animation_data.action = saved_action
                if saved_action:
                    rig.animation_data.action_slot = saved_action.slots[0]
                bpy.context.scene.frame_set(saved_frame)
                print('LOOP_DIAGNOSTIC '+json.dumps(dict(slot=slot,mismatches=mismatches,
                    source_eulers=endpoints)),flush=True)
                loop_failures[slot] = str(error)
            else:
                raise
    if loop_failures:
        raise ValueError('Loop export checks failed: '+json.dumps(loop_failures))
    rig.animation_data.action = None
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    rig.animation_data.action = bpy.data.actions[bindings['IDLE']['action']]
    rig.animation_data.action_slot = rig.animation_data.action.slots[0]
    bpy.context.scene.frame_start,bpy.context.scene.frame_end = 0,160
    bpy.context.scene.frame_set(0)
    bpy.context.preferences.filepaths.save_version = 0
    output.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(output))
    assert hashlib.sha256(source.read_bytes()).hexdigest() == source_hash
    report = dict(source_sha256=source_hash,output=str(output),
        output_sha256=hashlib.sha256(output.read_bytes()).hexdigest(),
        edited_actions=sorted(changed),preserved_actions=sorted(set(before)-changed),
        assets_unchanged=True,materials_unchanged=True,timing_and_markers_unchanged=True,
        before_action_hashes=before,after_action_hashes=after,
        exports=exports,choreography=reports)
    args.report.parent.mkdir(parents=True,exist_ok=True)
    args.report.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(candidate=str(output),edited=len(changed),preserved=len(before)-len(changed),
        assets_unchanged=True,timing_and_markers_unchanged=True)))


if __name__ == '__main__':
    main()
