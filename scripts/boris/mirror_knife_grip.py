"""Mirror the held blade grip so the handle leans up and away from Boris.

One-time authored mesh edit. Builds use the saved .blend. All Actions and the
release point stay unchanged; reflected faces retain outward winding.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.boris.source_snapshot import snapshot, compare
from scripts.humanoid.profile import load_profile
from scripts.humanoid.rig import runtime_world_matrices


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--evidence-dir', type=Path, required=True)
    parser.add_argument('--replace-source', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    if args.output.exists() and not args.replace_source:
        raise FileExistsError('Existing source requires --replace-source')
    source = Path(bpy.data.filepath)
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    knife = bpy.data.objects['BorisThrowingKnife']
    assert knife['boris_grip_part'] == 'blade'
    assert knife['boris_held_cant_degrees'] == 40, 'Mirror only the prior inward tilt'
    before = snapshot()
    before['meshes'].pop(knife.name)
    assert len(before['actions']) == 9
    rig = bpy.data.objects['HumanoidRig']
    scene = bpy.context.scene
    saved_action, saved_slot = rig.animation_data.action, rig.animation_data.action_slot
    saved_frame, saved_subframe = scene.frame_current, scene.frame_subframe
    saved_basis = {bone.name: bone.matrix_basis.copy() for bone in rig.pose.bones}
    release_local = list(knife['boris_muzzle_local'])
    profile = load_profile()
    to_native = runtime_world_matrices(profile)[12].inverted() @ Matrix(profile['authoring_to_runtime']).to_4x4()
    try:
        rig.animation_data.action = None
        for bone in rig.pose.bones:
            bone.matrix_basis = Matrix.Identity(4)
        action = bpy.data.actions['BORIS_KNIFE_GROUND']
        rig.animation_data.action = action
        rig.animation_data.action_slot = action.slots[0]
        scene.frame_set(0)
        bpy.context.view_layer.update()
        deform = rig.pose.bones['hand.R'].matrix @ rig.data.bones['hand.R'].matrix_local.inverted()
        grip = deform @ to_native.inverted() @ Vector(release_local)
        original = [deform @ vertex.co for vertex in knife.data.vertices]
        for vertex, point in zip(knife.data.vertices, original):
            # Authoring forward is -Y; Z is vertical. Reflect the profile's
            # horizontal coordinate about the grip without moving the grip.
            mirrored = Vector((point.x, 2 * grip.y - point.y, point.z))
            vertex.co = deform.inverted() @ mirrored
        knife.data.update()
        errors = []
        for vertex, point in zip(knife.data.vertices, original):
            actual = deform @ vertex.co
            expected = Vector((point.x, 2 * grip.y - point.y, point.z))
            errors.append((actual - expected).length)
        assert max(errors) < 1e-6
        # Reflection has negative determinant. Reverse triangles as well so
        # native backface culling sees the same exterior surfaces.
        mesh = bmesh.new()
        mesh.from_mesh(knife.data)
        bmesh.ops.reverse_faces(mesh, faces=list(mesh.faces))
        mesh.normal_update()
        mesh.to_mesh(knife.data)
        mesh.free()
        knife.data.update()
        knife['boris_held_cant_degrees'] = -40
        knife['authoring_note'] = ('GoldenEye blade grip: silver blade in fist, brown handle up and away '
            'from Boris. Held mesh reflected through the grip vertical axis; winding reversed. '
            '179-unit size, release point and all nine Actions unchanged.')
        assert list(knife['boris_muzzle_local']) == release_local
    finally:
        rig.animation_data.action, rig.animation_data.action_slot = saved_action, saved_slot
        scene.frame_set(saved_frame, subframe=saved_subframe)
        for name, basis in saved_basis.items():
            rig.pose.bones[name].matrix_basis = basis
        bpy.context.view_layer.update()
    compare(before, snapshot())
    args.evidence_dir.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    report = dict(source_before_sha256=source_hash,
                  source_after_sha256=hashlib.sha256(args.output.read_bytes()).hexdigest(),
                  reflected_ready_pose_axis='authoring Y about the grip; authoring Z unchanged',
                  reflection_max_error_authoring=max(errors), reversed_face_winding=True,
                  release_local_unchanged=release_local,
                  preserved_original_blocks={k: len(v) for k, v in before.items()})
    (args.evidence_dir / 'source-before.json').write_text(json.dumps(before, indent=2) + '\n')
    (args.evidence_dir / 'authoring.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
