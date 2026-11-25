"""One-time editable reverse-grip throwing knife authoring from user reference.

The 179-unit held knife has a ribbed dark/brown handle, olive-gold crossguard
and faceted double-edged silver blade pointing down/forward in reverse grip.
Its40-degree forward cant keeps the blade visible past the idle/walking thigh.
Its hand-local release position is the grip center, with no muzzle-flash mesh.
Routine builds read boris.blend and never run this authoring record.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.boris.create_arsenal import Geometry, flat_material
from scripts.boris.source_snapshot import snapshot, compare
from scripts.boris.weapons import load_weapons
from scripts.humanoid.export_model import export_model
from scripts.humanoid.profile import load_profile
from scripts.humanoid.rig import runtime_world_matrices


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--native-dir', type=Path, required=True)
    parser.add_argument('--evidence-dir', type=Path, required=True)
    parser.add_argument('--replace-source', action='store_true')
    parser.add_argument('--cant-degrees', type=float, default=40,
                        help='Downward blade forward cant, exposing it past the idle thigh silhouette')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.output.exists() and not args.replace_source:
        raise FileExistsError('Existing source requires explicit --replace-source')
    if bpy.data.objects.get('BorisThrowingKnife'):
        raise ValueError('Knife already authored; edit the saved mesh instead of recreating')
    weapons = load_weapons()
    assert weapons[-1]['key'] == 'throwing_knife' and weapons[-1]['id'] == 9
    assert weapons[-1]['flash_mesh'] is None and weapons[-1]['flash_duration'] == 0
    before = snapshot()
    source_hash = hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()
    rig = bpy.data.objects['HumanoidRig']
    profile, scene = load_profile(), bpy.context.scene
    prior_action, prior_slot = rig.animation_data.action, rig.animation_data.action_slot
    prior_frame, prior_subframe = scene.frame_current, scene.frame_subframe
    prior_basis = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
    action = bpy.data.actions['BORIS_NSP_GROUND']
    rig.animation_data.action = action
    rig.animation_data.action_slot = action.slots[0]
    scene.frame_set(action.pose_markers['SHOT_1'].frame)
    bpy.context.view_layer.update()
    hand = rig.pose.bones['hand.R'].matrix.copy()
    to_rest = rig.data.bones['hand.R'].matrix_local @ hand.inverted()
    conversion = Matrix(profile['authoring_to_runtime']).to_4x4()
    native_hand = runtime_world_matrices(profile)[12]
    units = (conversion @ Vector((1, 0, 0))).length
    # hand.R's origin is the wrist. The accepted rigid fist extends from
    # +2.6 to -48.8 native vertical units at SHOT_1; its grip center is -23.
    grip_up = -23

    def fitted(point):
        forward, side, up = point
        angle = math.radians(args.cant_degrees)
        forward, up = forward*math.cos(angle)-up*math.sin(angle), forward*math.sin(angle)+up*math.cos(angle)
        return to_rest @ (hand.translation + Vector((side, -forward, up+grip_up)) / units)

    geometry = Geometry()
    # In this vertical reverse grip, the knuckles cover the central handle;
    # its pommel/ribs remain visible above and guard/blade below the fist.
    geometry.tube([(-30, 8), (34, 7.5), (42, 5.5)], 0, 0, 1, sides=8, axis='up')
    for up in (-25, -15, -5, 5, 15, 25, 34):
        geometry.tube([(up, 8.8), (up+3, 8.8)], 0, 1, 0, sides=8, axis='up')
    geometry.prism([(-24,-31), (-23,-38), (-10,-35), (10,-35),
                    (23,-38), (24,-31), (10,-28), (-10,-28)], 6, 2, 3)
    # Two raised longitudinal ridges produce silver highlight and shadow
    # facets on both broad faces; bevel edges taper into one sharp point.
    base = len(geometry.vertices)
    geometry.vertices.extend([(-12,0,-38),(12,0,-38),(10,0,-99),(0,0,-137),(-10,0,-99),
                              (0,-3,-38),(0,-3,-99),(0,3,-38),(0,3,-99)])
    for indices, material in [((0,5,6,4),4),((5,1,2,6),5),((4,6,3),4),((6,2,3),5),
                              ((0,4,8,7),5),((7,8,2,1),4),((4,3,8),5),((8,3,2),4),
                              ((0,7,1,5),5)]:
        geometry.face([base+i for i in indices], material)
    palette = [('HandleDark',(32,24,18)), ('HandleRibs',(121,72,25)),
               ('GuardOliveGold',(145,127,47)), ('GuardEdge',(210,186,68)),
               ('BladeSilver',(159,174,181)), ('BladeHighlight',(236,242,244))]
    knife = geometry.object('BorisThrowingKnife', fitted, rig,
        [flat_material('Knife_'+name, rgb) for name,rgb in palette], 'weapon', 'throwing_knife')
    knife['boris_muzzle_local'] = list(native_hand.inverted() @ conversion @ fitted((0,0,0)))
    knife['boris_held_cant_degrees'] = args.cant_degrees
    knife['authoring_note'] = ('User-reference throwing knife: reverse grip, blade down, dark brown ribbed handle, '
        'olive-gold guard, faceted silver double-edged blade. Grip-center release; no flash. '
        '179 native units held length; projectile has independent smaller90-unit geometry.')
    native_main = (args.native_dir/'main.bin').read_bytes()
    native_model = (args.native_dir/'character.bin').read_bytes()
    main_bytes, model_bytes, model = export_model(profile, rig, native_main, native_model, weapons)
    assert len(model_bytes) <= 256000
    assert not any(obj.get('boris_role') == 'weapon_flash' and obj.get('boris_weapon_id') == 'throwing_knife'
                   for obj in scene.objects)
    rig.animation_data.action, rig.animation_data.action_slot = prior_action, prior_slot
    scene.frame_set(prior_frame, subframe=prior_subframe)
    for name,matrix in prior_basis.items():
        rig.pose.bones[name].matrix_basis = matrix
    bpy.context.view_layer.update()
    compare(before, snapshot())
    args.evidence_dir.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    report = dict(source_before_sha256=source_hash,
        source_after_sha256=hashlib.sha256(args.output.read_bytes()).hexdigest(),
        preserved_original_blocks={kind:len(blocks) for kind,blocks in before.items()},
        mesh='BorisThrowingKnife', triangles=len(knife.data.polygons), vertices=len(knife.data.vertices),
        held_length_native=179, held_grip_center=[0,0,grip_up],
        blade_tip_pose=[137*math.sin(math.radians(args.cant_degrees)),0,grip_up-137*math.cos(math.radians(args.cant_degrees))],
        downward_forward_cant_degrees=args.cant_degrees,
        hand_local_release=list(knife['boris_muzzle_local']), flash_mesh=None,
        model_bytes=len(model_bytes), held_to_projectile_length_ratio=179/90,
        source_reference='user-reference.png',
        materials=[dict(name=name, rgb=rgb) for name,rgb in palette])
    (args.evidence_dir/'authoring.json').write_text(json.dumps(report, indent=2)+'\n')
    (args.evidence_dir/'source-before.json').write_text(json.dumps(before, indent=2)+'\n')
    (args.evidence_dir/'character.bin').write_bytes(model_bytes)
    (args.evidence_dir/'main.bin').write_bytes(main_bytes)
    (args.evidence_dir/'model-report.json').write_text(json.dumps(model, indent=2)+'\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
