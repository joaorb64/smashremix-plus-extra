"""Author eleven movement refinements while preserving all owned69 source history."""
from pathlib import Path
import argparse
import ast
import hashlib
import json
import math
import os
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman import owned_run69_v1 as O

SLOTS = ('IDLE', 'DASH', 'RUN', 'BRAKE', 'TURN', 'RUN_TURN',
         'JUMP_SQUAT', 'JUMP', 'JUMP_AERIAL', 'FALL', 'LAND')
UPPER_ONLY = set(SLOTS)


def ease(t):
    t = max(0., min(1., t))
    return t*t*(3-2*t)


def env(t, peak, end):
    return ease(t/peak) if t <= peak else ease((end-t)/(end-peak))


def deltas(slot, t, end):
    r = {}
    phase = math.tau*t/32
    breath = math.sin(math.tau*t/end)
    ready = {4: (-.08, 0, .06), 5: (.10, 0, 0),
             10: (-.08, 0, -.06), 11: (.10, 0, 0)}
    if slot in ('IDLE', 'DASH', 'RUN', 'BRAKE', 'TURN', 'RUN_TURN', 'JUMP_SQUAT', 'LAND'):
        r.update(ready)
    if slot == 'IDLE':
        r.update({2: (.025*breath, .018*breath, 0),
                  8: (-.015*breath, -.010*breath, 0),
                  4: (-.08+.030*breath, 0, .06+.015*breath),
                  10: (-.08-.030*breath, 0, -.06-.015*breath),
                  5: (.10+.020*breath, 0, 0), 11: (.10+.020*breath, 0, 0)})
    elif slot == 'RUN':
        q = math.sin(phase)
        r.update({2: (.08+.018*math.cos(phase*2), .045*q, 0),
                  8: (-.035, -.022*q, 0),
                  4: (-.08-.20*q, 0, .06), 10: (-.08+.20*q, 0, -.06),
                  5: (.12+.035*max(0, q), 0, 0),
                  11: (.12+.035*max(0, -q), 0, 0)})
    elif slot == 'DASH':
        q = math.sin(phase)
        lean = .14*ease(t/4)
        r.update({2: (lean, .025*q, 0), 8: (-.055, -.012*q, 0),
                  4: (-.08-.20*q, 0, .06), 10: (-.08+.20*q, 0, -.06)})
    elif slot == 'BRAKE':
        k = env(t, 3, end)
        r.update({2: (-.14*k, 0, 0), 8: (.06*k, 0, 0),
                  4: (-.08-.24*k, 0, .06+.10*k), 10: (-.08-.24*k, 0, -.06-.10*k),
                  5: (.10+.12*k, 0, 0), 11: (.10+.12*k, 0, 0)})
    elif slot in ('TURN', 'RUN_TURN'):
        k = math.sin(math.pi*t/end)
        amount = .18 if slot == 'TURN' else .23
        r.update({2: (.04*k, amount*k, 0), 8: (-.02*k, amount*.55*k, 0),
                  4: (-.08-.10*k, 0, .06+.10*k), 10: (-.08-.10*k, 0, -.06-.10*k)})
    elif slot == 'JUMP_SQUAT':
        k = math.sin(math.pi*t/end)
        r.update({2: (.13*k, 0, 0), 8: (-.05*k, 0, 0),
                  4: (-.08+.18*k, 0, .06+.06*k), 10: (-.08+.18*k, 0, -.06-.06*k)})
    elif slot in ('JUMP', 'JUMP_AERIAL'):
        lift = env(t, 7 if slot == 'JUMP' else 5, end)
        anticipation = 1-ease(t/4)
        r.update({2: (.08*anticipation+.055*lift, 0, 0),
                  8: (-.035*anticipation-.025*lift, 0, 0),
                  4: (-.10*anticipation+.10*lift, 0, .05*lift),
                  10: (-.10*anticipation+.10*lift, 0, -.05*lift),
                  5: (.08*lift, 0, 0), 11: (.08*lift, 0, 0)})
    elif slot == 'FALL':
        r.update({2: (.035+.020*breath, 0, 0), 8: (-.02-.010*breath, 0, 0),
                  4: (.055*breath, 0, .035*breath),
                  10: (-.055*breath, 0, -.035*breath)})
    elif slot == 'LAND':
        k = math.sin(math.pi*t/end)
        r.update({2: (.14*k, 0, 0), 8: (-.06*k, 0, 0),
                  4: (-.08+.12*k, 0, .06+.08*k), 10: (-.08+.12*k, 0, -.06-.08*k),
                  5: (.10+.08*k, 0, 0), 11: (.10+.08*k, 0, 0)})
    return r


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--source-package', type=Path, required=True)
    parser.add_argument('--reference', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or args.output.exists():
        raise ValueError('Existing lease and fresh output required')
    import bpy
    import numpy as np
    from mathutils import Matrix, Vector
    from blend_gamespace import _GameSpace, sample_action
    from scripts.bomberman.compatibility import linear_animation
    import model_files as MF
    import figatree as FT
    if 'Blender Foundation' not in np.__file__ or np.__version__ != '2.3.4':
        raise ValueError('Locked Blender numerical ABI required')
    source = args.source_package.resolve()
    profile = json.loads((source/O.PROFILE).read_bytes())
    if O.sha((source/O.SCENE).read_bytes()) != O.SCENE_SHA:
        raise ValueError('Exact owned69 scene required')
    helper = ROOT/'scripts/bomberman/author_playtest_feedback_v2.py'
    names = ('plain', 'digest', 'record', 'assets', 'restore_control', 'rotate_world')
    nodes = [n for n in ast.parse(helper.read_bytes()).body
             if isinstance(n, ast.FunctionDef) and n.name in names]
    ns = dict(bpy=bpy, Matrix=Matrix, Vector=Vector,
              A=Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0))), sha=O.sha, json=json)
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(helper), 'exec'), ns)
    bpy.ops.wm.open_mainfile(filepath=str(source/O.SCENE), load_ui=False)
    gs = _GameSpace.make(args.reference)
    if gs is None or len(bpy.data.actions) != 69:
        raise ValueError('Exact owned69 rig/actions required')
    control = json.loads((source/profile['parent_control_profile']).read_bytes())['complete_original_control_context']
    ns['restore_control'](gs, control)
    old = {n: ns['digest'](ns['record'](bpy.data.actions[n]))
           for n in profile['complete69_Action_record_SHA256']}
    if old != profile['complete69_Action_record_SHA256']:
        raise ValueError('Owned69 action history differs')
    asset = ns['digest'](ns['assets'](gs.arm))
    if asset != profile['asset_sha256']:
        raise ValueError('Owned69 model/rig assets differ')
    metadata = json.loads((source/'animation_sources.json').read_bytes())['owned']
    fighter = MF.load(source/'main.bin', source/'character.bin', 0x420, 0, 8, {})
    join_targets = {}
    for name, slot, t in (('squat_end', 'JUMP_SQUAT', 4), ('FALL_start', 'FALL', 0)):
        original = bpy.data.actions[metadata[slot]['action']]
        gs.use(original)
        bpy.context.scene.frame_set(t)
        for joint, (x, y, z) in sorted(deltas(slot, t, int(original['bomberman_ticks'])).items()):
            rotation = Matrix.Rotation(z, 3, 'Z') @ Matrix.Rotation(y, 3, 'Y') @ Matrix.Rotation(x, 3, 'X')
            ns['rotate_world'](gs, joint, rotation)
        join_targets[name] = {b.name: (b.location.copy(), b.rotation_quaternion.copy(), b.scale.copy())
            for b in gs.arm.pose.bones}
    ns['restore_control'](gs, control)
    args.output.mkdir(parents=True)
    (args.output/'animations').mkdir()
    report = dict(schema='bomberman-finishing80-source-v1', passed=False,
        original_Actions=old, asset_sha256=asset, clips={}, installed=False)
    try:
        for slot in SLOTS:
            original = bpy.data.actions[metadata[slot]['action']]
            end = int(original['bomberman_ticks'])
            gs.use(original)
            saved = []
            for t in range(end+1):
                bpy.context.scene.frame_set(t)
                saved.append({b.name: (b.location.copy(), b.rotation_quaternion.copy(), b.scale.copy())
                              for b in gs.arm.pose.bones})
            action = original.copy()
            action.name = 'BOMBERMAN_FINISH_'+slot
            action.use_fake_user = True
            action['bomberman_native_slot'] = 'FINISH_'+slot
            gs.use(action)
            for t in range(end+1):
                bpy.context.scene.frame_set(t)
                for bone in gs.arm.pose.bones:
                    bone.rotation_mode = 'QUATERNION'
                    bone.location, bone.rotation_quaternion, bone.scale = saved[t][bone.name]
                rotations = deltas(slot, t, end)
                for joint, (x, y, z) in sorted(rotations.items()):
                    rotation = (Matrix.Rotation(z, 3, 'Z') @ Matrix.Rotation(y, 3, 'Y') @
                                Matrix.Rotation(x, 3, 'X'))
                    ns['rotate_world'](gs, joint, rotation)
                target, weight = None, 0.
                if slot == 'JUMP' and t <= 4:
                    target, weight = join_targets['squat_end'], 1-ease(t/4)
                elif slot in ('JUMP', 'JUMP_AERIAL') and t >= end-4:
                    target, weight = join_targets['FALL_start'], ease((t-(end-4))/4)
                elif slot == 'LAND' and t <= 4:
                    target, weight = join_targets['FALL_start'], 1-ease(t/4)
                if target is not None and weight:
                    for bone in gs.arm.pose.bones:
                        location, quaternion, scale = target[bone.name]
                        bone.location = bone.location.lerp(location, weight)
                        bone.rotation_quaternion = bone.rotation_quaternion.slerp(quaternion, weight)
                        bone.scale = bone.scale.lerp(scale, weight)
                for bone in gs.arm.pose.bones:
                    for channel in ('location', 'rotation_quaternion', 'scale'):
                        bone.keyframe_insert(channel, frame=t, group=bone.name)
            frames, values, _ = sample_action(gs, action)
            raw = linear_animation(fighter, 1, values, bool(original['bomberman_loop']))
            packed = FT.load(fighter, raw, flags=1)
            if packed['note'] is not None or packed['frames'] != frames:
                raise ValueError('Packed finishing clip differs: '+slot)
            path = args.output/'animations'/f'{slot}.bin'
            path.write_bytes(raw)
            if bool(original['bomberman_loop']):
                for channels in values.values():
                    for sequence in channels.values():
                        if abs(sequence[0]-sequence[-1]) > 1e-5:
                            raise ValueError('Source loop does not close: '+slot)
            report['clips'][slot] = dict(action=action.name, frames=frames, ticks=end,
                loop=bool(original['bomberman_loop']), flags=1, bytes=len(raw),
                sha256=O.sha(raw), source_SHA256=O.sha((source/'animations'/f'{slot}.bin').read_bytes()))
        ns['restore_control'](gs, control)
        if {n: ns['digest'](ns['record'](bpy.data.actions[n])) for n in old} != old:
            raise ValueError('An owned69 action changed')
        if ns['digest'](ns['assets'](gs.arm)) != asset:
            raise ValueError('Model/rig assets changed')
        complete80 = {a.name: ns['digest'](ns['record'](a)) for a in bpy.data.actions}
        scene = args.output/'bomberman-finishing80.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(scene), check_existing=False)
        bpy.ops.wm.open_mainfile(filepath=str(scene), load_ui=False)
        if len(bpy.data.actions) != 80:
            raise ValueError('Complete 80-action saved scene required')
        if {a.name: ns['digest'](ns['record'](a)) for a in bpy.data.actions} != complete80:
            raise ValueError('Saved/reopened action records differ')
        reopened = _GameSpace.make(args.reference)
        if ns['digest'](ns['assets'](reopened.arm)) != asset:
            raise ValueError('Saved/reopened assets differ')
        report.update(passed=True, actual_Actions=80, scene_sha256=O.sha(scene.read_bytes()),
            complete80_Action_record_SHA256=complete80,
            all69_original_Actions_exact=True, native25_rig_and_asset_exact=True,
            source_package_unchanged=True)
    finally:
        (args.output/'source.json').write_text(json.dumps(report, indent=2, allow_nan=False)+'\n')
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
