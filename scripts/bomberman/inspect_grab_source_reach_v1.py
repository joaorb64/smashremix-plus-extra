"""Read saved53 grab/hold poses in Blender; never save, render or export."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import traceback

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).absolute().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
from scripts.bomberman import author_grabs_v8 as AUTHOR
from scripts.bomberman import hurt_audio_contract_v2 as V2
from scripts.bomberman.prepare import REFERENCE
from blend_gamespace import _GameSpace

PRIVATE_SHA = '1e3b5ba4ef2c11846a50ed029603e6423fa554efabca232748a54d96503c8a1a'
HELPERS = ('scripts/bomberman/inspect_grab_source_reach_v1.py',
           'scripts/bomberman/author_grabs_v8.py', 'scripts/bomberman/author.py',
           'scripts/bomberman/prepare.py', 'scripts/bomberman/hurt_audio_contract_v1.py',
           'scripts/bomberman/hurt_audio_contract_v2.py', 'scripts/ssb64_model/blend_gamespace.py')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def path_checked(path, missing=False):
    path = Path(path)
    return V2.chain(path if path.is_absolute() else Path.cwd() / path, missing=missing)


def matrix(value):
    result = [[float(v) for v in row] for row in value]
    require(all(math.isfinite(v) for row in result for v in row), 'Nonfinite saved pose matrix')
    return result


def bounds(points):
    require(points, 'Empty evaluated mesh')
    return dict(min=[min(p[i] for p in points) for i in range(3)],
                max=[max(p[i] for p in points) for i in range(3)],
                centroid=[sum(p[i] for p in points) / len(points) for i in range(3)])


def loaded_images():
    # Do not reload, unpack, transport or open any image path.
    return [dict(name=image.name, source=image.source, filepath=image.filepath,
                 size=list(image.size) if image.has_data else None,
                 has_data=bool(image.has_data),
                 packed_sha256=sha(bytes(image.packed_file.data)) if image.packed_file else None)
            for image in sorted(bpy.data.images, key=lambda image: image.name)]


def asset_records(rig):
    # AUTHOR.assets reads every image.size. Preserve its geometry/rig intent here
    # without probing an unloaded orphan FILE image (or decoding its pixels).
    objects = []
    for obj in sorted(bpy.data.objects, key=lambda obj: obj.name):
        row = dict(name=obj.name, type=obj.type, matrix=matrix(obj.matrix_world),
                   hide=[obj.hide_render, obj.hide_viewport, obj.hide_get()],
                   properties=AUTHOR.plain({k: obj[k] for k in obj.keys()}))
        if obj.type == 'MESH':
            mesh = obj.data
            custom = mesh.attributes.get('custom_normal')
            row['mesh'] = dict(vertices=[list(v.co) for v in mesh.vertices],
                faces=[dict(vertices=list(f.vertices), material=f.material_index) for f in mesh.polygons],
                uv={layer.name: [list(v.uv) for v in layer.data] for layer in mesh.uv_layers},
                weights=[[(obj.vertex_groups[g.group].name, g.weight) for g in v.groups]
                         for v in mesh.vertices],
                materials=[m.name if m else None for m in mesh.materials],
                custom_normal=(dict(type=custom.data_type, domain=custom.domain,
                                    vectors=[list(v.vector) for v in custom.data])
                               if custom and custom.data_type == 'FLOAT_VECTOR' else None),
                modifiers=[(m.name, m.type, getattr(m, 'object', None).name
                            if getattr(m, 'object', None) else None) for m in obj.modifiers])
        objects.append(row)
    return dict(objects=objects,
        bones=[dict(name=b.name, parent=b.parent.name if b.parent else None,
                    matrix=matrix(b.matrix_local), head=list(b.head_local), tail=list(b.tail_local))
               for b in rig.data.bones],
        constraints=[(b.name, c.name, c.type, c.mute) for b in rig.pose.bones for c in b.constraints],
        images=[dict(name=i.name, source=i.source, path=i.filepath,
                     packed=sha(bytes(i.packed_file.data)) if i.packed_file else None,
                     colorspace=i.colorspace_settings.name)
                for i in sorted(bpy.data.images, key=lambda i: i.name)],
        materials=[dict(name=m.name, color=list(m.diffuse_color),
                        nodes=[(n.name, n.bl_idname, getattr(n, 'image', None).name
                                if getattr(n, 'image', None) else None) for n in m.node_tree.nodes]
                        if m.use_nodes else []) for m in sorted(bpy.data.materials, key=lambda m: m.name)])


def current_game_pose(gs):
    """Same G-space correction as _GameSpace.sample; no scale rewrite guessed."""
    pb = gs.arm.pose.bones
    for name in gs.bones:
        scale = pb[name].scale
        require(max(scale) - min(scale) < 1e-6,
                'Nonuniform scale needs exact exporter handling: ' + name)
    global_matrices = {name: gs.Ai @ pb[name].matrix @ gs.corr[name].inverted() @ gs.A
                       for name in gs.bones}
    local_matrices = {}
    for name in gs.bones:
        parent = gs.arm.data.bones[name].parent
        if parent is not None and parent.name in global_matrices:
            pname = parent.name
        elif name in gs.added_parent:
            pname = gs.added_parent[name]
        else:
            pi = gs.parent.get(gs.by_name[name])
            pname = gs.nodes[pi].get('name') if pi is not None else None
        local_matrices[name] = (global_matrices[pname].inverted() @ global_matrices[name]
                                if pname in global_matrices else global_matrices[name])
    return local_matrices, global_matrices


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-package', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    require(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing root sole heavy lease required')
    source = path_checked(args.source_package)
    out = path_checked(args.output, missing=True)
    require(out.is_relative_to(ROOT / 'artifacts/bomberman') and not out.exists(),
            'Fresh own artifact output required')
    require(not (out == source or out.is_relative_to(source) or source.is_relative_to(out)),
            'Output overlaps the actual source package')
    before = V2.snapshot(source, 276)
    profile_raw = before['grab_envelope_source/profile.json']
    require(sha(profile_raw) == PRIVATE_SHA, 'Exact private provenance required')
    build_path = path_checked(source.parent / 'build.json')
    build_raw = build_path.read_bytes()
    build = json.loads(build_raw)
    require(build['passed'] is True and build['source_inputs_sha256'] ==
            {name: sha(raw) for name, raw in before.items()}, 'Full private276 build input ledger differs')
    profile = json.loads(before['profile.json'])
    owned = json.loads(before['animation_sources.json'])['owned']
    require(len(owned) == 53 and len(profile['joints']) == 25, 'Actual53/25 source contract required')
    helpers = {name: sha(path_checked(ROOT / name).read_bytes()) for name in HELPERS}
    reference_path = path_checked(Path(REFERENCE) / 'model.gltf')
    reference_before = reference_path.read_bytes()
    out.mkdir(parents=True, exist_ok=False)
    report = dict(schema='bomberman-readonly-saved53-grab-reach-inspection-v1', passed=False,
                  source_package=str(source), source_scene_sha256=sha(before['bomberman.blend']),
                  source_inputs_sha256={name: sha(raw) for name, raw in before.items()},
                  build_receipt_sha256=sha(build_raw), helpers=helpers,
                  reference=dict(path=str(reference_path), sha256=sha(reference_before)),
                  source_saved=False, render_or_export_executed=False,
                  source_acting_candidate_selected=False, native_or_GPU_qualified=False, poses=[])
    rig = gs = old_action = old_slot = None
    original_frame = original_subframe = None
    action_before = asset_before = None
    try:
        bpy.ops.wm.open_mainfile(filepath=str(source / 'bomberman.blend'), load_ui=False)
        rig = bpy.data.objects.get('fighter')
        require(rig is not None and rig.type == 'ARMATURE', 'Actual fighter Armature required')
        require(len(bpy.data.actions) == 53, 'Saved scene must retain all53 Actions')
        require(not any(not c.mute for bone in rig.pose.bones for c in bone.constraints),
                'Unmuted constraints require a separately declared export-state treatment')
        gs = _GameSpace.make(REFERENCE)
        require(gs is not None and gs.arm == rig, 'Actual existing _GameSpace reference required')
        names = {j['index']: 'joint_' + str(j['index']).zfill(2) for j in profile['joints']}
        require(set(names.values()) <= set(gs.bones), 'Actual profile joint names absent')
        old_action = rig.animation_data.action
        old_slot = getattr(rig.animation_data, 'action_slot', None)
        original_frame = bpy.context.scene.frame_current
        original_subframe = bpy.context.scene.frame_subframe
        action_before = {a.name: AUTHOR.digest(AUTHOR.record(a)) for a in bpy.data.actions}
        assets = asset_records(rig)
        asset_before = AUTHOR.digest(assets)
        report.update(action_records={a.name: AUTHOR.plain(AUTHOR.record(a)) for a in bpy.data.actions},
                      asset_records=assets, assets_before_sha256=asset_before, loaded_images=loaded_images(),
                      armature_world=matrix(rig.matrix_world), conversion_A=matrix(gs.A),
                      correction_matrices={name: matrix(value) for name, value in gs.corr.items()},
                      source_profile=profile, bones=[dict(name=b.name, parent=b.parent.name if b.parent else None,
                          properties=AUTHOR.plain({k: b[k] for k in b.keys()}),
                          matrix_local=matrix(b.matrix_local), head=list(b.head_local), tail=list(b.tail_local))
                          for b in rig.data.bones])
        c0 = bpy.data.collections.get('Costume 0')
        require(c0 is not None, 'Actual Costume0 collection required')
        meshes = [obj for obj in c0.objects if obj.type == 'MESH']
        gloves = [obj for obj in meshes if obj.get('bomberman_sprite')
                  and any(group.name == 'joint_12' for group in obj.vertex_groups)]
        require(len(gloves) == 1, 'Exactly one original Costume0 joint12 glove quad required')
        glove = gloves[0]
        report['glove_object'] = glove.name
        report['mesh_owners'] = [dict(name=obj.name, groups=[g.name for g in obj.vertex_groups],
                                     properties=AUTHOR.plain({k: obj[k] for k in obj.keys()})) for obj in meshes]
        samples = [('IDLE', [0]), ('GRAB_NATIVE_V1', sorted(set(range(29)) | {7.75, 8.25})),
                   ('GRAB_PULL_NATIVE_V1', list(range(13)))]
        for slot, times in samples:
            action = bpy.data.actions.get(owned[slot]['action'])
            require(action is not None, 'Actual bound source Action absent: ' + slot)
            gs.use(action)
            for tick in times:
                integer = math.floor(tick)
                bpy.context.scene.frame_set(integer, subframe=float(tick - integer))
                bpy.context.view_layer.update()
                local, global_matrices = current_game_pose(gs)
                if tick == integer:
                    actual = gs.sample(integer)
                    error = max(abs(float(actual[name][r, c]) - local[name][r][c])
                                for name in local for r in range(4) for c in range(4))
                    require(error <= 1e-7, 'Current-pose conversion differs from actual _GameSpace.sample')
                else:
                    error = None
                body = {}
                for joint in profile['joints']:
                    index, parent = joint['index'], joint['parent']
                    body[index] = local[names[index]] if parent is None else body[parent] @ local[names[index]]
                depsgraph = bpy.context.evaluated_depsgraph_get()
                mesh_rows = []
                for obj in meshes:
                    evaluated = obj.evaluated_get(depsgraph)
                    mesh = evaluated.to_mesh()
                    try:
                        points = [list(gs.Ai @ evaluated.matrix_world @ v.co) for v in mesh.vertices]
                        entry = dict(name=obj.name, vertices=len(points), game_model_bounds=bounds(points))
                        if obj == glove:
                            inverse = body[12].inverted()
                            hand_local = [list(inverse @ Vector(p)) for p in points]
                            entry.update(game_model_vertices=points, hand12_local_vertices=hand_local,
                                         hand12_local_bounds=bounds(hand_local), camera_facing_source_quad=True)
                        mesh_rows.append(entry)
                    finally:
                        evaluated.to_mesh_clear()
                report['poses'].append(dict(slot=slot, action=action.name, source_tick=tick,
                    integer_GameSpace_sample_max_error=error,
                    bones={name: dict(matrix_basis=matrix(rig.pose.bones[name].matrix_basis),
                        location=list(rig.pose.bones[name].location),
                        rotation_mode=rig.pose.bones[name].rotation_mode,
                        rotation_quaternion=list(rig.pose.bones[name].rotation_quaternion),
                        rotation_euler=list(rig.pose.bones[name].rotation_euler),
                        scale=list(rig.pose.bones[name].scale),
                        pose_armature_matrix=matrix(rig.pose.bones[name].matrix),
                        head_world=list(rig.matrix_world @ rig.pose.bones[name].head),
                        tail_world=list(rig.matrix_world @ rig.pose.bones[name].tail),
                        game_local=matrix(local[name]), game_pose_global=matrix(global_matrices[name]))
                        for name in gs.bones},
                    body_world_without_common_prefix={str(i): matrix(value) for i, value in body.items()},
                    hand16_local_point_3_2_1_model=list(body[12] @ Vector((3, 2, 1))),
                    meshes=mesh_rows))
        report.update(passed=True, unique_sampled_pose_count=len(report['poses']),
                      all53_Action_records_preserved=False, all_assets_preserved=False,
                      fractional_conversion='actual G-space correction; nonuniform scale fails closed',
                      native_common_prefix_not_assumed=True,
                      billboard_camera_and_native_hurtbox_or_contact_not_simulated=True)
    except BaseException:
        report['exception'] = traceback.format_exc()
        raise
    finally:
        primary = sys.exc_info()[1]
        errors, checks = [], {}
        if rig is not None and original_frame is not None:
            try:
                rig.animation_data.action = old_action
                if old_slot is not None and hasattr(rig.animation_data, 'action_slot'):
                    rig.animation_data.action_slot = old_slot
                bpy.context.scene.frame_set(original_frame, subframe=original_subframe)
                bpy.context.view_layer.update()
                checks['all53_Action_records_preserved'] = action_before == {
                    a.name: AUTHOR.digest(AUTHOR.record(a)) for a in bpy.data.actions}
                checks['all_assets_preserved'] = asset_before == AUTHOR.digest(asset_records(rig))
                report['loaded_images_after_evaluation'] = loaded_images()
            except Exception as error:
                errors.append('scene restoration: ' + repr(error))
        try:
            checks['complete_source276_RAW_exact'] = V2.snapshot(source, 276) == before
            checks['build_receipt_RAW_exact'] = build_path.read_bytes() == build_raw
            checks['reference_RAW_exact'] = reference_path.read_bytes() == reference_before
            checks['declared_helpers_RAW_exact'] = helpers == {
                name: sha(path_checked(ROOT / name).read_bytes()) for name in HELPERS}
        except Exception as error:
            errors.append('input protection: ' + repr(error))
        report['protection'] = dict(checks=checks, errors=errors)
        report['all53_Action_records_preserved'] = checks.get('all53_Action_records_preserved', False)
        report['all_assets_preserved'] = checks.get('all_assets_preserved', False)
        if primary is not None or errors or not all(checks.values()):
            report['passed'] = False
        try:
            path_checked(out)
            with (out / 'source-reach-inspection.json').open('x', encoding='utf-8') as stream:
                json.dump(report, stream, indent=2, allow_nan=False)
                stream.write('\n')
        except Exception:
            if primary is None:
                raise
            print('Inspection receipt unavailable', file=sys.stderr)
        if primary is None and not report['passed']:
            raise ValueError('Read-only source/Action/asset protection failed')
    print(json.dumps(dict(passed=True, unique_sampled_pose_count=len(report['poses']),
                         source_scene_sha256=report['source_scene_sha256'])), flush=True)


if __name__ == '__main__':
    main()
