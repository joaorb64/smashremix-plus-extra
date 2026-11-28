"""Save/render the explicitly reduced runtime texture on the untouched source27 skin.

The original512 source scene, image, UVs, mesh and rig stay preserved. This is
neutral source review only; native fitting/full-motion/GPU review stays pending.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import traceback

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.giants.render_supplied_source import render_views


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def geometry(actor, rig):
    return dict(vertices=[tuple(v.co) for v in actor.data.vertices],
        faces=[tuple(p.vertices) for p in actor.data.polygons],
        normals=[tuple(n.vector) for n in actor.data.corner_normals],
        UV=[tuple(u.uv) for u in actor.data.uv_layers['OriginalDiffuseUV'].data],
        weights=[[(actor.vertex_groups[g.group].name, g.weight) for g in v.groups] for v in actor.data.vertices],
        object_matrix=[list(r) for r in actor.matrix_world],
        bones={b.name: dict(parent=b.parent.name if b.parent else None,
            matrix=[list(r) for r in b.matrix_local]) for b in rig.data.bones})


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing heavy lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-rig-dir', type=Path, required=True)
    parser.add_argument('--candidate-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    source, candidate_dir, output = (p.resolve() for p in
        (args.source_rig_dir, args.candidate_dir, args.output_dir))
    if output.exists():
        raise FileExistsError('Preserve every runtime texture candidate preview')
    source_proof = json.loads((source / 'source-rig.json').read_text())
    candidate_path = candidate_dir / 'runtime-texture-candidate.json'
    candidate = json.loads(candidate_path.read_text())
    if not source_proof['pass_all'] or not candidate['pass_materials'] or \
            candidate['runtime_candidate_adopted'] or candidate['runtime_candidate_resolution'] != [256, 256] or \
            not candidate['original512_source_reference_unchanged']:
        raise ValueError('Actual source27 proof and explicitly pending derived256 candidate required')
    source_scene = Path(source_proof['candidate'])
    if sha(source_scene) != source_proof['candidate_sha256'] or \
            source_proof['candidate_sha256'] != '1e3995915b75b33c5c36f10d5702c80d234e616c39aa83dbf65f98790623d8cb' or \
            sha(candidate['candidate_image']) != candidate['candidate_image_sha256']:
        raise ValueError('Actual original27 scene or measured256 image changed')
    for name, expected in source_proof['original_files'].items():
        if sha(name) != expected:
            raise ValueError('An original supplied source file changed')
    bpy.ops.wm.open_mainfile(filepath=str(source_scene), load_ui=False)
    actor, rig = bpy.data.objects['DragoniteOriginalWiiU'], bpy.data.objects['DragoniteSourceRig27']
    before = geometry(actor, rig)
    if len(before['vertices']) != 785 or len(before['faces']) != 1554 or len(before['bones']) != 27:
        raise ValueError('Complete selected785/1554/27 source required')
    material = actor.data.materials[0]
    material.use_fake_user = True
    original_image = next(n.image for n in material.node_tree.nodes if n.type == 'TEX_IMAGE')
    original_image.use_fake_user = True
    packed512 = hashlib.sha256(original_image.packed_file.data).hexdigest()
    derived = material.copy()
    derived.name = 'DragoniteRuntime256_CANDIDATE_NOT_ADOPTED'
    texture = next(n for n in derived.node_tree.nodes if n.type == 'TEX_IMAGE')
    texture.image = bpy.data.images.load(candidate['candidate_image'], check_existing=False)
    texture.image.pack()
    texture.interpolation, texture.extension = 'Closest', 'REPEAT'
    actor.data.materials[0] = derived
    actor['runtime_texture_candidate'] = 'Source-derived256 BOX/native5551; NOT ADOPTED; original512 reference preserved'
    if geometry(actor, rig) != before or hashlib.sha256(original_image.packed_file.data).hexdigest() != packed512:
        raise ValueError('Runtime image candidate changed source geometry/UV/skin/rig or packed512 image')
    for obj in list(bpy.context.scene.objects):
        if obj.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(obj, do_unlink=True)
    output.mkdir(parents=True)
    scene_path = output / 'dragonite-runtime256-CANDIDATE.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(scene_path), relative_remap=False)
    views = render_views(output, [actor])
    if geometry(actor, rig) != before or sha(source_scene) != source_proof['candidate_sha256']:
        raise ValueError('Read-only preview changed source reference')
    result = dict(pass_neutral_preview=True, runtime_candidate_adopted=False,
        candidate=str(scene_path), candidate_sha256=sha(scene_path), original_source27_sha256=source_proof['candidate_sha256'],
        measured_runtime_texture_candidate_sha256=sha(candidate_path), original512_packed_image_sha256=packed512,
        original27_bones785_vertices1554_faces_UV_normals_and_weights_exact=True,
        source_reachable5551_error=candidate['reachable_original5551_reconstruction_error'],
        full_original5551_error=candidate['full_original5551_reconstruction_error'],
        views=views, source_visual_review_pending=True,
        native_fit_full_motion_complete_file_cap_GPU_and_gameplay_pending=True)
    (output / 'runtime-texture-preview.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(dict(pass_neutral_preview=True, views=4, runtime_candidate_adopted=False)))


if __name__ == '__main__':
    try:
        main()
    except BaseException:
        error = ROOT / 'artifacts/dragonite/runtime-texture256-preview-error-v1.txt'
        error.parent.mkdir(parents=True, exist_ok=True)
        with error.open('x', encoding='utf-8') as stream:
            stream.write(traceback.format_exc())
        raise
