"""Read the accepted saved ninja/IDLE, export every old clip and render two views.

This is a read-only pre-authoring gate. No source assets, Actions, native files,
material pixels, gameplay attributes or source scene are saved or replaced.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import traceback

import bpy
from mathutils import Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action
from scripts.subzero.source_contract import snapshot, compare
from scripts.subzero.dash_data import native_clip
from scripts.render_action_preview import use_native_unlit_surfaces

PACKAGE = ROOT / 'extra_characters/SubZero'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Use the coordinator existing shared lease')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    output = args.output_dir.resolve()
    if output.exists():
        raise FileExistsError('Preserve earlier saved-source evidence')
    output.mkdir(parents=True)
    result = dict(pass_all=False, previews=[])
    def save():
        (output / 'inventory.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    try:
        source = Path(bpy.data.filepath).resolve()
        reference = json.loads((args.reference_dir / 'reference.json').read_text(encoding='utf-8'))
        manifest = json.loads((PACKAGE / 'export-manifest.json').read_text(encoding='utf-8'))
        if not reference['pass_all'] or sha(source) != reference['source_sha256']:
            raise ValueError('Use the current accepted canonical saved scene')
        if len(reference['canonical64_files']) != 64 or any(sha(PACKAGE / n) != h for n, h in reference['canonical64_files'].items()):
            raise ValueError('All64 canonical files must remain exact')
        profile = load_profile(PACKAGE / 'profile.json')
        rig, scene = bpy.data.objects['HumanoidRig'], bpy.context.scene
        before = snapshot()
        bindings = {s: r for s, r in json.loads((PACKAGE / 'animation_sources.json').read_text(encoding='utf-8')).items()
                    if isinstance(r, dict) and 'action' in r}
        if len(bindings) != 36 or len(manifest['animations']) != 36:
            raise ValueError('Expected all36 accepted native bindings')
        original_native = {}
        for slot, row in bindings.items():
            data, report = export_action(profile, rig, bpy.data.actions[row['action']], loop=row['loop'])
            if slot == 'DASH_ATTACK':
                dash = manifest['dash_authoring']
                data = native_clip(data, bytes.fromhex(dash['original_root_script_hex']), dash['native_reference'])
            if data != (PACKAGE / 'animations' / (slot + '.bin')).read_bytes():
                raise ValueError('Actual saved old Action/native mismatch: ' + slot)
            original_native[slot] = dict(sha256=hashlib.sha256(data).hexdigest(), report=report,
                action=row['action'], markers=[(m.name, m.frame) for m in bpy.data.actions[row['action']].pose_markers])
        if compare(before, snapshot()):
            raise ValueError('Reading/exporting altered an old persistent source datablock')
        rig.animation_data.action = bpy.data.actions[bindings['IDLE']['action']]
        rig.animation_data.action_slot = rig.animation_data.action.slots[0]
        scene.frame_set(0)
        bpy.context.view_layer.update()
        matrices = {b.name: [list(r) for r in b.matrix] for b in rig.pose.bones}
        heads = {b.name: list(b.head) for b in rig.pose.bones}
        meshes = [o for o in scene.objects if o.type == 'MESH' and not o.hide_render]
        graph = bpy.context.evaluated_depsgraph_get()
        points = []
        for obj in meshes:
            evaluated = obj.evaluated_get(graph)
            mesh = evaluated.to_mesh()
            points.extend(evaluated.matrix_world @ v.co for v in mesh.vertices)
            evaluated.to_mesh_clear()
        if not points:
            raise ValueError('Actual saved actor vertex cloud is empty')
        result.update(source=str(source), source_sha256=sha(source), model_sha256=sha(PACKAGE / 'character.bin'),
            profile_sha256=sha(PACKAGE / 'profile.json'), canonical64_files=reference['canonical64_files'],
            original_source_contract=before, actual_source_action_count=len(before['actions']),
            original36_native_clips=original_native, idle0_bone_world_matrices=matrices,
            idle0_joint_heads_m=heads, evaluated_source_vertices=len(points), source_saved=False,
            actual_source_leg_lengths_m={s: [(Vector(heads[a + '.' + s]) - Vector(heads[b + '.' + s])).length
                                          for a, b in (('thigh', 'shin'), ('shin', 'foot'))] for s in 'LR'})
        save()
        # Temporary preview materials/cameras are never saved to the source.
        use_native_unlit_surfaces(meshes)
        for obj in list(scene.objects):
            if obj.type in ('CAMERA', 'LIGHT'):
                bpy.data.objects.remove(obj, do_unlink=True)
        scene.render.engine = 'CYCLES'
        scene.cycles.device = 'CPU'
        scene.cycles.samples = 4
        scene.cycles.use_denoising = False
        scene.cycles.max_bounces = 1
        scene.render.threads_mode = 'FIXED'
        scene.render.threads = 2
        scene.render.resolution_x = scene.render.resolution_y = 480
        scene.render.resolution_percentage = 100
        scene.render.image_settings.file_format = 'PNG'
        scene.view_settings.view_transform = 'Standard'
        scene.render.film_transparent = False
        scene.world.use_nodes = True
        scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (.025, .035, .055, 1)
        low, high = (Vector(tuple(fn(p[i] for p in points) for i in range(3))) for fn in (min, max))
        center = (low + high) / 2
        for view, direction in (('front', Vector((0, -6, .15))), ('side', Vector((6, 0, .15)))):
            direction.normalize()
            rotation = (-direction).to_track_quat('-Z', 'Y')
            right, up = rotation @ Vector((1, 0, 0)), rotation @ Vector((0, 1, 0))
            xs, ys = [p.dot(right) for p in points], [p.dot(up) for p in points]
            framed = center + right * ((min(xs) + max(xs)) / 2 - center.dot(right)) + up * ((min(ys) + max(ys)) / 2 - center.dot(up))
            bpy.ops.object.camera_add(location=framed + direction * 6)
            camera = bpy.context.object
            camera.data.type = 'ORTHO'
            camera.data.ortho_scale = max(max(xs) - min(xs), max(ys) - min(ys)) * 1.20
            camera.rotation_euler = rotation.to_euler()
            scene.camera = camera
            bpy.context.view_layer.update()
            projected = [world_to_camera_view(scene, camera, p) for p in points]
            margin = min(min(p.x, p.y, 1 - p.x, 1 - p.y) for p in projected) * 480
            if margin < 20 or any(p.z <= 0 for p in projected):
                raise ValueError('Whole saved source must fit the pre-authoring view')
            path = output / ('idle0-' + view + '.png')
            scene.render.filepath = str(path)
            bpy.ops.render.render(write_still=True)
            result['previews'].append(dict(view=view, image=str(path), sha256=sha(path), minimum_vertex_margin_pixels=margin))
            save()
        if sha(source) != reference['source_sha256'] or any(sha(PACKAGE / n) != h for n, h in reference['canonical64_files'].items()):
            raise ValueError('Read-only inventory modified canonical source/native inputs')
        result.update(pass_all=True, no_source_or_native_saved=True, previews_are_actor_only=True)
        save()
    except Exception:
        save()
        (output / 'exception.txt').write_text(traceback.format_exc(), encoding='utf-8')
        raise


if __name__ == '__main__':
    main()
