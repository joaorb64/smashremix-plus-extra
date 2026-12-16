"""Bake the BM64 takes onto Bomberman's existing rig, or replay a saved scene."""
import argparse
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import bpy
import numpy as np
from mathutils import Matrix
from blend_gamespace import _GameSpace, sample_action
import keyreduce
import figatree
import model_files as MF
from scripts.bomberman import bm64_motion_v1 as motion
from scripts.bomberman import bm64_aerials, bm64_package, bm64_recovery, bm64_smashes, jet_visibility, stage_clear
from scripts.bomberman import owned_finishing80_v1 as parent
from scripts.bomberman.author_playtest_feedback_v2 import assets, digest, record, restore_control
from scripts.bomberman.compatibility import linear_animation


def load(package, scene, reference, profile):
    if parent.O.sha((reference / 'model.gltf').read_bytes()) != profile['reference_gltf_SHA256']:
        raise ValueError('The game-space rig reference differs from the finishing scene')
    bpy.ops.wm.open_mainfile(filepath=str(scene), load_ui=False)
    space = _GameSpace.make(reference)
    control = json.loads((package / profile['parent_control_profile']).read_bytes())['complete_original_control_context']
    restore_control(space, control)
    if digest(assets(space.arm)) != profile['asset_sha256']:
        raise ValueError('Source mesh, materials, textures or rig changed')
    for name, expected in profile['complete80_Action_record_SHA256'].items():
        if digest(record(bpy.data.actions[name])) != expected:
            raise ValueError('Historical action changed: ' + name)
    return space, control


def local_basis(space, name):
    bone = space.arm.data.bones[name]
    rest = bone.matrix_local
    inverse_parent_correction = Matrix.Identity(4)
    if bone.parent is not None and bone.parent.name in space.corr:
        rest = bone.parent.matrix_local.inverted() @ rest
        inverse_parent_correction = space.corr[bone.parent.name].inverted()
    return (rest.inverted() @ inverse_parent_correction @ space.A, space.Ai @ space.corr[name])


def attach_turn_run_carrier(space, fighter, package):
    flags = 0x40000001
    donor = figatree.load(fighter, (package / 'animations/COMPAT_022.bin').read_bytes(), flags=flags)
    track = donor['values']['TransN']['tz']
    if donor['note'] or len(track) != 23 or np.argmax(track) != 14:
        raise ValueError('Expected the original 22-tick turn-run displacement with its pivot on tick 14')
    action = bpy.data.actions['BOMBERMAN_64_RUN_TURN']
    positions = np.interp(np.interp(np.arange(19), (0, 12, 18), (0, 14, 22)), np.arange(len(track)), track)
    key_carrier(space, action, positions)


def key_carrier(space, action, positions):
    space.use(action)
    action['bomberman_motion_flags'] = 0x40000001
    left, right = local_basis(space, 'TransN')
    carrier = space.arm.pose.bones['TransN']
    for tick, distance in enumerate(positions):
        carrier.location = (left @ Matrix.Translation((0., 0., distance)) @ right).to_translation()
        carrier.keyframe_insert('location', frame=tick, group='TransN')
    for curve in keyreduce.action_fcurves(action):
        if curve.data_path == carrier.path_from_id('location'):
            for key in curve.keyframe_points:
                key.interpolation = 'LINEAR'


def bake(space, rig, slot):
    action = bpy.data.actions.new('BOMBERMAN_64_' + slot)
    action.use_fake_user = True
    action['bomberman_native_slot'] = slot
    times = {**motion.CLIP_TICKS, **bm64_smashes.TICKS, **bm64_recovery.TICKS, **bm64_aerials.TICKS,
             'TAUNT': stage_clear.TICKS}
    action['bomberman_ticks'] = times[slot]
    action['bomberman_loop'] = slot in motion.LOOPS or slot == 'CROUCH'
    space.use(action)
    # Invert the same rest-axis correction used by _GameSpace.sample. Work in
    # local axes so a squashed parent does not shear the child's rotation.
    bases = {name: local_basis(space, name) for name in space.bones}
    previous = {}
    authored = {**bm64_smashes.MATRICES, **bm64_recovery.MATRICES, 'TAUNT': stage_clear.matrices}
    if slot in bm64_aerials.TICKS:
        matrices = bm64_aerials.matrices(rig, slot)
    elif slot in authored:
        matrices = authored[slot](rig)
    else:
        matrices = (rig.solve(pose, 'pelvis' if slot in motion.AIR else 'world')[0] for pose in motion.frames(slot))
    for tick, locals_ in enumerate(matrices):
        for name, (left, right) in bases.items():
            local = locals_[int(name[6:])] if name.startswith('joint_') else np.eye(4)
            scale = np.linalg.norm(local[:3, :3], axis=0)
            rigid = local.copy()
            rigid[:3, :3] /= scale
            location, rotation, _ = (left @ Matrix(rigid) @ right).decompose()
            if name in previous:
                rotation.make_compatible(previous[name])
            previous[name] = rotation.copy()
            bone = space.arm.pose.bones[name]
            bone.rotation_mode = 'QUATERNION'
            bone.location = location
            bone.rotation_quaternion = rotation
            channels = [1., 1., 1.]
            for index, value in zip(space.snap[name], scale[[0, 2, 1]]):
                channels[index] = value
            bone.scale = channels
            for channel in ('location', 'rotation_quaternion', 'scale'):
                bone.keyframe_insert(channel, frame=tick, group=name)
    for curve in keyreduce.action_fcurves(action):
        for key in curve.keyframe_points:
            key.interpolation = 'LINEAR'
    travel = {'FSMASH': bm64_smashes.STEP, 'DASH_ATTACK': bm64_recovery.SLIDE}
    if slot in travel:
        key_carrier(space, action, [motion.interp(travel[slot], t) for t in range(times[slot] + 1)])
    return action


def main():
    parser = argparse.ArgumentParser()
    for arg in ('package', 'reference', 'output'):
        parser.add_argument('--' + arg, type=Path, required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--author', nargs='+', choices=motion.CLIPS)
    mode.add_argument('--stage-clear', action='store_true', help='Extend the saved R9 movement scene')
    mode.add_argument('--run-turn-carrier', action='store_true', help='Repair the R10 run reversal')
    mode.add_argument('--smashes', action='store_true', help='Author the three R12 smash attacks over R11')
    mode.add_argument('--recovery', action='store_true', help='Author the running attack and both jetpack takes over R12')
    mode.add_argument('--aerials', action='store_true', help='Author five aerials and the three crouch states over R14')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise ValueError('Run through heavy_resource.py')
    package = args.package.resolve()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    profile = json.loads((package / parent.PROFILE).read_bytes())
    fighter = MF.load(package / 'main.bin', package / 'character.bin', 0x420, 0, 8, {})
    new_slots = args.author or []
    if args.stage_clear:
        new_slots = ['TAUNT']
    elif args.run_turn_carrier:
        new_slots = ['RUN_TURN']
    elif args.smashes:
        new_slots = list(bm64_smashes.TICKS)
    elif args.recovery:
        new_slots = list(bm64_recovery.TICKS)
    elif args.aerials:
        new_slots = list(bm64_aerials.TICKS)
    jet_character = None
    if new_slots:
        if not args.author:
            prior = bm64_package.guard(package)
            previous = prior['movement']
            expected_parent = bm64_package.R9_MANIFEST
            if args.run_turn_carrier:
                expected_parent = bm64_package.R10_MANIFEST
            elif args.smashes:
                expected_parent = bm64_package.R11_MANIFEST
            elif args.recovery:
                expected_parent = bm64_package.R12_MANIFEST
            elif args.aerials:
                expected_parent = bm64_package.R14_MANIFEST
                profile = dict(profile, asset_sha256=previous['asset_sha256'])
                jet_character = (package / 'character.bin').read_bytes()
            if prior['files'][bm64_package.MANIFEST] != expected_parent:
                raise ValueError('Unexpected parent package for the requested take')
            slots = list(dict.fromkeys([*previous['movement_slots'], *new_slots]))
            original_scene = previous['scene']
        else:
            parent.guard(package)
            slots = new_slots
            original_scene = parent.SCENE
        space, control = load(package, package / original_scene, args.reference, profile)
        if args.recovery:
            historical = assets(space.arm)
            changed = set(jet_visibility.apply_scene())
            updated = assets(space.arm)
            profile = dict(profile, asset_sha256=digest(updated))
            # Only the six fitted prop meshes can acquire new vertex positions.
            for scene_assets in (historical, updated):
                for mesh in scene_assets['meshes']:
                    if mesh['name'] in changed:
                        del mesh['vertices']
            if historical != updated:
                raise ValueError('Jet fitting changed the fighter, rig, textures, weights or topology')
            jet_character = jet_visibility.stage((package / 'character.bin').read_bytes())[0]
            jet_visibility.verify_scene(jet_character)
        if args.run_turn_carrier:
            attach_turn_run_carrier(space, fighter, package)
        else:
            rig = motion.Rig(fighter)
            for slot in new_slots:
                bake(space, rig, slot)
        restore_control(space, control)
        scene = out / 'bomberman-bm64.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(scene), check_existing=False)
    else:
        movement = json.loads((package / 'movement_source/profile.json').read_bytes())
        scene = package / movement['scene']
        slots = movement['movement_slots']
        if 'recovery_revision' in bm64_package.guard(package)['manifest']:
            profile = dict(profile, asset_sha256=movement['asset_sha256'])
            jet_character = (package / 'character.bin').read_bytes()
    space, control = load(package, scene, args.reference, profile)
    if jet_character is not None:
        jet_visibility.verify_scene(jet_character)
    if len(bpy.data.actions) != 80 + len(slots):
        raise ValueError('Incomplete saved action library')
    # Historical combat and special actions replay on the same rig too.
    (out / 'animations').mkdir()
    rows = {}
    for slot in dict.fromkeys([*slots, *parent.REPLAY]):
        changed = slot in slots
        old = profile['clips'].get(slot)
        name = 'BOMBERMAN_64_' + slot if changed else old['action']
        action = bpy.data.actions[name]
        count, values, _ = sample_action(space, action)
        flags = action.get('bomberman_motion_flags', 1) if changed else old['flags']
        loop = bool(action['bomberman_loop']) if changed else old['loop']
        raw = linear_animation(fighter, flags, values, loop)
        if slot not in new_slots and raw != (package / 'animations' / (slot + '.bin')).read_bytes():
            raise ValueError('Saved scene replay differs: ' + slot)
        (out / 'animations' / (slot + '.bin')).write_bytes(raw)
        rows[slot] = dict(action=name, frames=count, ticks=count-1, loop=loop, flags=flags,
                          bytes=len(raw), sha256=parent.O.sha(raw))
    restore_control(space, control)
    report = dict(scene='movement_source/bomberman-bm64.blend', scene_sha256=parent.O.sha(scene.read_bytes()),
                  movement_slots=slots, actions=len(bpy.data.actions), asset_sha256=digest(assets(space.arm)),
                  clips=rows)
    (out / 'profile.json').write_bytes(parent.O.encoded(report))
    print('Reopened', report['actions'], 'actions and exported', len(rows), 'clips', flush=True)


if __name__ == '__main__':
    main()
