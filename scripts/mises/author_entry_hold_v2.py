"""Two unbound scholarly arrival/settle takes; source25 -> fresh source27."""
import argparse
import json
import math
import os
from pathlib import Path
import sys
import traceback
import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
from scripts.mises.entry_hold_data_v2 import *
from scripts.mises.taunt_scene_v1 import actions, assets, curves
from scripts.mises.entry_hold_scene_v2 import EntryScene as SourceScene
from scripts.mises.author_menu_study_v1 import apply, pose_copy, smooth
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing sole lease only')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output-dir', type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    out = a.output_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)
    result = dict(schema='mises-source-only-entry-hold-author-v2', pass_all=False,
                  unbound_source_only=True, installed=False, clips={})
    def save():
        (out / 'authoring.json').write_text(json.dumps(result, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    try:
        raw, current, record = baseline()
        bpy.ops.wm.open_mainfile(filepath=str(TEMPLATE / 'mises.blend'), load_ui=False)
        rig, scene = bpy.data.objects['HumanoidRig'], bpy.context.scene
        before_assets, old = assets(), actions()
        need(len(old) == 25 and set(old) == set(record['preserved24_actions']) | {'MISES_DTILT_CROUCH'}
             and all(spec['action'] not in old for spec in STUDY.values()), 'Exact source25; never overwrite an Action')
        need(before_assets['core'] == record['preserved_assets'] and
             all(old[n]['curve_fingerprint'] == h for n, h in record['preserved24_actions'].items()), 'Actual reference25/assets changed')
        need(scene.render.fps == 60 and scene.render.fps_base == 1., 'Actual60/1 clock required')
        state = (rig.animation_data.action, rig.animation_data.action_slot, scene.frame_current,
                 scene.frame_subframe, pose_copy(rig))
        subject = SourceScene()
        protected = subject.reexport17()
        subject.select('MISES_IDLE'); scene.frame_set(0); bpy.context.view_layer.update()
        idle = pose_copy(rig)
        idle_tracks = decode_tracks((TEMPLATE / 'animations/IDLE.bin').read_bytes(), 26)
        idle_values = np.array([unpack_pose(idle_tracks[j].sample(0)) for j in range(26)])
        right = (rig.pose.bones['upper_arm.R'].head - rig.pose.bones['upper_arm.L'].head).normalized()
        up = (subject.a.inverted().to_3x3() @ Vector((0, 1, 0))).normalized()
        guide = dict(source_right=list(right), source_up=list(up),
                     choice='Planted scholarly arrival acknowledgement/bookward glance and separate quiet settle; no world carrier, car/effect/voice or historical performance')
        binaries = {}; native_edges = {}
        for slot, spec in STUDY.items():
            poses = []
            duration = spec['duration']
            for tick in range(duration + 1):
                apply(rig, idle)
                knots = [(0,0.),(12,0.),(36,.8),(60,1.),(84,0.),(90,0.)] if slot=='ENTRY_START_STUDY' else [(0,0.),(6,0.),(12,1.),(24,0.),(30,0.)]
                w=0.
                for (t0,w0),(t1,w1) in zip(knots,knots[1:]):
                    if tick<=t1:
                        w=w0+(w1-w0)*smooth((tick-t0)/(t1-t0));break
                angles=(.012*w,.025*w,-.040*w,-.045*w,-.060*w) if slot=='ENTRY_START_STUDY' else (.005*w,.014*w,-.010*w,-.015*w,-.030*w)
                for name, axis, angle in zip(('neck', 'head', 'head', 'upper_arm.R', 'forearm.R'),
                                             (right, right, up, right, up), angles):
                    bone = rig.pose.bones[name]
                    q = Quaternion(axis, angle) @ bone.matrix.to_quaternion()
                    bone.matrix = Matrix.LocRotScale(bone.head, q, (1, 1, 1))
                    bone.location = idle[name].to_translation(); bpy.context.view_layer.update()
                if not spec['loop'] and (tick == 0 or tick >= duration - 6):
                    apply(rig, idle)
                pose = pose_copy(rig)
                need(max(abs(pose[n][r][c] - idle[n][r][c]) for n in idle if n not in ALLOWED
                         for r in range(4) for c in range(4)) <= 2e-5, 'Hands/book/lower/root basis changed')
                poses.append(pose)
            if spec['loop']:
                need(max(abs(poses[0][n][r][c] - poses[-1][n][r][c]) for n in idle for r in range(4) for c in range(4)) <= 2e-5,
                     'Exact source loop first/final seam required')
            action = bpy.data.actions.new(spec['action']); action.use_fake_user = True
            action['source_only_original_design'] = guide['choice']; action['gameplay_slot_assigned'] = False
            rig.animation_data.action = action; previous = {}
            for tick, pose in enumerate(poses):
                scene.frame_set(tick)
                for joint in subject.profile['joints']:
                    bone = rig.pose.bones[joint['name']]; loc, q, scale = pose[bone.name].decompose()
                    e = q.to_euler('XYZ', previous[bone.name]) if bone.name in previous else q.to_euler('XYZ')
                    previous[bone.name] = e.copy(); bone.rotation_euler = e; bone.scale = scale
                    if joint['index'] in subject.profile['authoring']['translation_joints']:
                        bone.location = loc; bone.keyframe_insert('location', frame=tick, group=bone.name)
                    bone.keyframe_insert('rotation_euler', frame=tick, group=bone.name)
                    bone.keyframe_insert('scale', frame=tick, group=bone.name)
            for curve in curves(action):
                for key in curve.keyframe_points:
                    key.interpolation = 'LINEAR'
            action.pose_markers.new('STUDY_START').frame = 0
            action.pose_markers.new('STUDY_LOOP' if spec['loop'] else 'STUDY_FINITE_HELD').frame = duration
            if not spec['loop']:
                action.pose_markers.new('STUDY_LAST6_HOLD').frame = duration - 6
            action.update_tag()
            for tick, pose in enumerate(poses):
                subject.select(action.name); scene.frame_set(tick); bpy.context.view_layer.update()
                need(max(abs(rig.pose.bones[n].matrix_basis[r][c] - m[r][c]) for n, m in pose.items()
                         for r in range(4) for c in range(4)) <= 2e-5, 'Keyed/evaluated basis differs')
            binary, report, values, _ = subject.cubic_packet(action.name)
            need(len(binary)<=262140 and report['duration_ticks'] == duration and report['loop'] == spec['loop'], 'Explicit resource clocks required')
            need(np.array_equal(values[0], values[-1]) if spec['loop'] else np.array_equal(values[0], idle_values),
                 'Loop seam or finite first Idle0 channels must be exact')
            if not spec['loop']:
                need(all(np.array_equal(v, values[-1]) for v in values[-25:]), 'All25 held-terminal quarter channels exact')
            need(np.array_equal(values[-1],idle_values),
                 'Both finite resources end at exact all26 native-format Idle0')
            native_edges[slot]=(values[0].copy(),values[-1].copy())
            binaries[slot] = binary
            result['clips'][slot] = dict(spec=spec, report=report, packet_sha256=__import__('hashlib').sha256(binary).hexdigest(),
                new_action=actions()[action.name], terminal_policy='exact first-pose loop' if spec['loop'] else 'finite held final; not automatic Idle')
        apply(rig, state[4]); rig.animation_data.action = state[0]; rig.animation_data.action_slot = state[1]
        scene.frame_set(state[2], subframe=state[3]); bpy.context.view_layer.update()
        need(assets() == before_assets and all(actions()[n] == v for n, v in old.items()), 'Original25/assets changed')
        (out / 'animations').mkdir()
        for slot, packet in binaries.items():
            (out / 'animations' / (slot + '.bin')).write_bytes(packet)
        candidate = out / 'mises-entry-study.blend'
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(candidate), relative_remap=False)
        bpy.ops.wm.open_mainfile(filepath=str(candidate), load_ui=False)
        need(len(bpy.data.actions) == 27 and bpy.context.scene.render.fps == 60 and bpy.context.scene.render.fps_base == 1. and assets() == before_assets and all(actions()[n] == v for n, v in old.items()),
             'Saved source27 must preserve source25/assets')
        again = SourceScene(); need(again.reexport17() == protected, 'Saved all17 old packets must reproduce exactly')
        for slot, spec in STUDY.items():
            packet, _, _, _ = again.cubic_packet(spec['action'])
            need(packet == binaries[slot] and actions()[spec['action']] == result['clips'][slot]['new_action'],
                 'Saved new Action/packet changed')
        need(again.entry_hold_exports == subject.entry_hold_exports, 'Saved entry hold policy/negative reconstruction changed')
        again.select(STUDY['ENTRY_START_STUDY']['action']);bpy.context.scene.frame_set(90);bpy.context.view_layer.update()
        start_end=pose_copy(again.rig)
        again.select(STUDY['ENTRY_END_STUDY']['action']);bpy.context.scene.frame_set(0);bpy.context.view_layer.update()
        seam=max(abs(again.rig.pose.bones[n].matrix_basis[r][c]-m[r][c])for n,m in start_end.items()for r in range(4)for c in range(4))
        channels=np.array_equal(native_edges['ENTRY_START_STUDY'][1],native_edges['ENTRY_END_STUDY'][0])
        need(seam<=2e-5 and channels,'Explicit Start90/End0 full-actor source/native-format handoff')
        result['entry_handoff']=dict(source_basis_error=seam,all26_native_format_channels_exact=channels,
            real_TransN_entry_carrier_or_Wait_constructor_not_claimed=True)
        need(baseline()[0] == raw, 'Current27/prospective41 changed')
        result.update(pass_all=True, candidate=str(candidate), candidate_sha256=sha(candidate),
            original_Actions=25, total_Actions=27, preserved25_actions=old, preserved_assets=before_assets,
            protected41_RAW=raw, canonical27_RAW=current, original17_native_SHA256=protected,
            idle_basis={n: [list(r) for r in m] for n, m in idle.items()}, guide=guide,
            baseline_source25_sha256=SOURCE_SHA, saved_readback_passed=True, helper_sha256=sha(__file__),
            entry_hold_export_policies=subject.entry_hold_exports,saved_readback_hold_export_policies=again.entry_hold_exports,
            source_or_packed_visual_or_native_acceptance=False)
        save(); print(json.dumps(dict(pass_all=True, Actions=27, unbound_resources=2)), flush=True)
    except BaseException:
        result['exception'] = traceback.format_exc(); save(); raise


if __name__ == '__main__':
    main()
