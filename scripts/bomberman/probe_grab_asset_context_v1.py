"""Measure the saved Hero's complete assets at identical real Idle contexts.

Read-only source diagnosis. No Action, packet, scene or package is saved.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import bpy
from scripts.bomberman import author_grabs_v6 as A
from scripts.bomberman.probe_grab_preservation_v1 import differences


def object_state(obj):
    graph = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(graph)
    parent = obj.parent
    bone = parent.pose.bones.get(obj.parent_bone) if parent and parent.type == 'ARMATURE' else None
    ad = obj.animation_data
    return A.plain(dict(
        name=obj.name, type=obj.type, parent=parent.name if parent else None,
        parent_type=obj.parent_type, parent_bone=obj.parent_bone,
        collections=[c.name for c in obj.users_collection],
        properties={k: obj[k] for k in obj.keys()},
        location=list(obj.location), rotation_mode=obj.rotation_mode,
        rotation_euler=list(obj.rotation_euler), rotation_quaternion=list(obj.rotation_quaternion),
        rotation_axis_angle=list(obj.rotation_axis_angle), scale=list(obj.scale),
        delta_location=list(obj.delta_location), delta_rotation_euler=list(obj.delta_rotation_euler),
        delta_rotation_quaternion=list(obj.delta_rotation_quaternion), delta_scale=list(obj.delta_scale),
        matrix_basis=[list(r) for r in obj.matrix_basis],
        matrix_local=[list(r) for r in obj.matrix_local],
        matrix_parent_inverse=[list(r) for r in obj.matrix_parent_inverse],
        matrix_world=[list(r) for r in obj.matrix_world],
        evaluated_matrix_world=[list(r) for r in ev.matrix_world],
        parent_matrix_world=[list(r) for r in parent.matrix_world] if parent else None,
        parent_bone_matrix=[list(r) for r in bone.matrix] if bone else None,
        constraints=[dict(name=c.name, type=c.type, mute=c.mute,
                          target=getattr(getattr(c, 'target', None), 'name', None),
                          subtarget=getattr(c, 'subtarget', None)) for c in obj.constraints],
        Action=ad.action.name if ad and ad.action else None,
        driver_paths=[dict(path=d.data_path, index=d.array_index, expression=d.driver.expression,
                           variables=[dict(name=v.name, type=v.type,
                                           targets=[dict(id=getattr(t.id, 'name', None),
                                                         data_path=t.data_path, bone_target=t.bone_target)
                                                    for t in v.targets]) for v in d.driver.variables])
                      for d in ad.drivers] if ad else []))


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Existing sole heavy lease required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--readiness', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    ready = json.loads(args.readiness.read_bytes())
    for name, wanted in {**ready['helper_sha256'], **ready['baseline_RAW']}.items():
        if A.sha(ROOT / name) != wanted:
            raise ValueError('Frozen context input changed: ' + name)
    out = args.output.resolve()
    if out.exists() or not out.is_relative_to(ROOT / 'artifacts/bomberman'):
        raise ValueError('Fresh own diagnostic output required')
    out.mkdir(parents=True)
    result = dict(schema='bomberman-grab-complete-asset-context-witness-v1',
                  measurement_completed=False, source_saved=False, author_repair_accepted=False,
                  observer_sha256=ready['actual_observer_sha256'], snapshots=[])

    def save():
        (out / 'asset-context.json').write_text(json.dumps(A.plain(result), indent=2) + '\n',
                                              encoding='utf-8', newline='\n')

    try:
        bpy.ops.wm.open_mainfile(filepath=str(A.PACKAGE / 'bomberman.blend'), load_ui=False)
        rig = bpy.data.objects['fighter']
        old = {a.name: A.digest(A.record(a)) for a in bpy.data.actions}
        modes = {b.name: b.rotation_mode for b in rig.pose.bones}
        if len(old) != 48:
            raise ValueError('Exact retained48 required')
        initial = A.plain(A.assets(rig))
        target_name = initial['objects'][3]['name']
        obj = bpy.data.objects[target_name]
        result['actual_guard_object_index'] = 3
        result['actual_guard_object_name'] = target_name
        result['initial_complete_assets_sha256'] = A.digest(initial)
        gs = A._GameSpace.make(A.REFERENCE)
        if gs is None or gs.arm != rig:
            raise ValueError('Actual canonical game-space armature required')

        def snapshot(label):
            actual = A.plain(A.assets(rig))
            row = dict(label=label, frame=bpy.context.scene.frame_current,
                       subframe=bpy.context.scene.frame_subframe,
                       active_Action=rig.animation_data.action.name if rig.animation_data.action else None,
                       complete_assets_sha256=A.digest(actual),
                       complete_asset_differences_from_saved= differences(initial, actual),
                       target=object_state(obj))
            result['snapshots'].append(row)
            save()

        snapshot('saved_initial_before_explicit_update')
        bpy.context.view_layer.update()
        snapshot('saved_context_after_real_view_layer_update')
        gs.use(bpy.data.actions['BOMBERMAN_IDLE'])
        gs.sample(0)
        bpy.context.view_layer.update()
        snapshot('real_Idle0_first')
        idle_basis = {b.name: b.matrix_basis.copy() for b in rig.pose.bones}
        gs.use(bpy.data.actions['BOMBERMAN_THROW_B'])
        gs.sample(40)
        bpy.context.view_layer.update()
        snapshot('retained_ThrowB40')
        # Reproduce only the actual author's matrix-basis assignment at its
        # declared neutral endpoint; these are retained Idle values, not a fit.
        rig.animation_data.action = None
        for b in rig.pose.bones:
            b.matrix_basis = idle_basis[b.name]
        bpy.context.view_layer.update()
        snapshot('author_equivalent_retained_Idle_basis_assignment_at_frame40')
        gs.use(bpy.data.actions['BOMBERMAN_IDLE'])
        gs.sample(0)
        bpy.context.view_layer.update()
        snapshot('real_Idle0_after_Throw_and_basis_assignment')
        gs.sample(120)
        bpy.context.view_layer.update()
        snapshot('retained_Idle120')
        gs.sample(0)
        bpy.context.view_layer.update()
        snapshot('real_Idle0_final')
        actual_old = {a.name: A.digest(A.record(a)) for a in bpy.data.actions}
        result['all48_Action_digests_exact'] = actual_old == old
        result['all_rotation_modes_exact'] = {b.name: b.rotation_mode for b in rig.pose.bones} == modes
        idle_rows = [r for r in result['snapshots'] if r['label'].startswith('real_Idle0')]
        result['all_fixed_Idle_complete_assets_exact_saved'] = all(
            r['complete_assets_sha256'] == A.digest(initial) for r in idle_rows)
        result['all_fixed_Idle_complete_assets_mutually_exact'] = len(
            {r['complete_assets_sha256'] for r in idle_rows}) == 1
        result['baseline_package_RAW_exact'] = all(
            A.sha(ROOT / n) == h for n, h in ready['baseline_RAW'].items())
        if not (result['all48_Action_digests_exact'] and result['all_rotation_modes_exact']
                and result['baseline_package_RAW_exact']):
            raise ValueError('Read-only witness changed original data')
        result['measurement_completed'] = True
        save()
        print(json.dumps({k: v for k, v in result.items() if k != 'snapshots'}))
    except BaseException:
        result['exception'] = traceback.format_exc()
        save()
        raise


if __name__ == '__main__':
    main()
