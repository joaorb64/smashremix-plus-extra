"""Paired current/source63 exact-plane V6 views with explicit native16 CUBIC sampling.

The candidate always uses the typed Sub-only cubic reader; the old current RUN
is a separately identified linear comparison. Neither is native GPU footage.
"""
import argparse
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.subzero import entry_low_ready_public_contract_v1 as P
from scripts.subzero import rotation_cubic_v1 as C
from scripts.blitz_humanoid.animation import encode_track,serialize_tracks
ACTION='SUBZERO_RUN_EXACT_PLANE_CUBIC_V6'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text(encoding='utf-8'))


def linear_reference(study,author):
    proof=read(study/'saved-source-codec-readback.json');rows=proof['writer_endpoint_rows']
    if [(r['tick'],r['joint'])for r in rows]!=[(t,j)for t in range(21)for j in range(26)]:raise ValueError('Actual546 saved-source writer identities required')
    by={j:[]for j in range(26)}
    for r in rows:
        if r['exact']is not True or r['actual']!=r['expected']:raise ValueError('Saved-source endpoint-code proof differs')
        by[r['joint']].append(r['expected'])
    reference=serialize_tracks({j:encode_track(v,loop=True)for j,v in by.items()},26)
    if hashlib.sha256(reference).hexdigest()!=author['integer_writer_linear_reference_sha256']:
        raise ValueError('Saved-source code ledger does not reconstruct exact integer reference')
    return reference


def verify(package,study):
    view=P.guard(package);author=read(study/'authoring.json');prefix=read(study/'geometry-prefix.json')
    if (author['schema']!='subzero-run-exact-plane-CUBIC-source63-author-v1'or author['passed']is not True
            or author['candidate_Action']!=ACTION or author['candidate_action_count']!=63
            or author['current102_RAW']!=view['RAW']or author['old62_Actions_art_context_preserved']is not True
            or author['all81_saved_source_matrices_exact']is not True or author['all546_writer_endpoint_codes_exact']is not True
            or author['source_IK_rows']!=160 or author['analytic_interval_fits']!=80 or author['source_quarters']!=81
            or author['integer_hurt_rows']!=231 or author['ordinary_native_DObjs']!=25 or author['source_programs']!=26
            or author['native_flags']!=1):raise ValueError('Actual saved63 exact-plane V6/typedCUBIC author subject required')
    if (author['helpers_RAW'].get('scripts/subzero/author_run_exact_plane_source63_v1.py')!='ea8aa20a338e45b44fa06b291308a9ec91d205f57910fde89663835f092925f4'
            or author['helpers_RAW'].get('scripts/subzero/exact_elbow_plane_v1.py')!='696cc1588fcfcef4f337a8bd9fbcc6f7df3fbb8cd168446da57df36cf2fb9caf'
            or author['plane_assessment_sha256']!='238ca5de2c1c6183a7a545b2d4f6533e58b33f8a6771a411324f83acee6a55dd'
            or author['prior_visual_hold_review_sha256']!='453b15a961340ee9873de4bc717baea45a5545e920c0c30884973cd630e5f079'):
        raise ValueError('Exact new author/branch and prior HOLD subjects required')
    if prefix['schema']!='subzero-source63-exact-plane-CUBIC-geometry-v1':
        raise ValueError('New exact-plane81 geometry subject required')
    if sha(Path(author['candidate']))!=author['candidate_sha256']or sha(study/'geometry-prefix.json')!=author['geometry_prefix_sha256']:
        raise ValueError('Actual saved source or fresh81 geometry proof changed')
    for name,h in author['helpers_RAW'].items():
        if sha(ROOT/name)!=h:raise ValueError('Consumed author/codec/source helper changed: '+name)
    if prefix['passed']is not True or len(prefix['rows'])!=81 or len(prefix['hurt_rows'])!=231:
        raise ValueError('Actual complete81/231 proof required; no partial union')
    if [r['tick']for r in prefix['rows']]!=[t/4 for t in range(81)]or any(type(v)is not bool or not v for r in prefix['rows']for v in r['predicates'].values()):
        raise ValueError('Fresh81 ordered typed predicate rows required')
    if sha(study/'fit-report.json')!=author['fit_report_sha256']or sha(study/'saved-source-codec-readback.json')!=author['saved_source_readback_sha256']:
        raise ValueError('Actual saved-source fit/codec readback proof changed')
    proof=read(study/'saved-source-codec-readback.json')
    if (proof['schema']!='subzero-source63-exact-plane-saved-CUBIC-readback-v1'or proof['passed']is not True or proof['exact546_writer_codes']is not True or proof['exact_packet_after_saved_source_replay']is not True
            or proof['exact161_host_scalar_rows']is not True or len(proof['actual_source_quarter_rows'])!=81 or len(proof['analytic_fits'])!=80):
        raise ValueError('Actual complete saved-source codec replay required')
    for slot,h in author['old61_native_packets_exact'].items():
        if view['RAW']['animations/'+slot+'.bin']!=h:raise ValueError('Current original packet changed')
    if len(author['old61_native_packets_exact'])!=61:raise ValueError('Complete original61 packet role ledger required')
    packet=study/'animations/RUN_EXACT_PLANE_CUBIC_V6.bin';native=author['candidate_native']
    if (sha(packet)!=native['sha256']or native['bytes']!=4876 or packet.stat().st_size!=4876 or native['duration_ticks']!=20
            or native['loop']is not True or native['codec']!='subzero-four-arm-rotation-CUBIC-native16-v1'
            or native['other22_script_RAW_exact']is not True):raise ValueError('Exact saved-source4876B CUBIC packet required')
    C.validate(packet.read_bytes(),linear_reference(study,author))
    return author


def packed(author, study, view, output, package, frames, variant):
    import model_files as MF
    from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose
    from scripts.subzero.native_specials import triangles, multiply, transform, local
    from scripts.subzero.render_motions_packed import render
    profile, manifest = read(package / 'profile.json'), read(package / 'export-manifest.json')
    f = MF.load(package / 'main.bin', package / 'character.bin',
        main_int_head=profile['donor']['main']['table_head'],
        main_ext_head=profile['donor']['main']['resource_head'],
        char_int_head=profile['donor']['character']['table_head'])
    detail = f.details['hi']
    geo, unused = MF.decode_model(f, detail['joints'], detail['mobjs'], [(j.index, j.dl) for j in detail['joints']])
    expected, actual = Counter(), Counter()
    for j in detail['joints']:
        if j.dl is not None and f.char[j.dl] != 0xDF:
            expected.update((j.index, tuple((tuple(p), tuple(c)) for p, c in tri))
                for tri in triangles(f.char, j.dl, profile['donor']['character']['table_head']))
    for tri in geo.tris:
        actual[(tri.joint, tuple((tuple(c[1]), tuple(c[4])) for c in tri.corners))] += 1
    if expected != actual or len(geo.tris) != 741:
        raise ValueError('Existing native decoder/walker must agree on all741 source triangles')
    materials, textures = {}, {}
    for key, desc in geo.materials.items():
        if not desc['tex_on']:
            materials[key] = None
            continue
        width, height = MF.texture_dimensions(desc['size'], desc['wrap'])
        fmt, siz = desc['tile']
        offset = desc['img']
        if (fmt, siz) != (0, 2) or offset is None or not 1 <= width * height <= 2048:
            raise ValueError('Unexpected original native RGBA16 surface')
        materials[key] = MF.decode_texture(f.char, offset, fmt, siz, width, height, desc['pal'])
        textures[offset] = dict(offset=offset, width=width, height=height,
            sha256=hashlib.sha256(f.char[offset:offset + width * height * 2]).hexdigest())
    expected_tiles = {t['offset']: t for t in manifest['model']['textures']}
    if len(textures) != 32 or set(textures) != set(expected_tiles):
        raise ValueError('All32 selected original diffuse tiles required')
    for offset, row in textures.items():
        if any(row[k] != expected_tiles[offset][k] for k in ('width', 'height', 'sha256')):
            raise ValueError('Original selected native texture changed')
    size = struct.unpack_from('>f', (package / 'main.bin').read_bytes(), profile['engine']['attribute_offset'])[0]
    from scripts.subzero import rotation_cubic_v1 as C
    binaries={'current':(package/'animations/RUN.bin').read_bytes(),
              'candidate':(study/'animations/RUN_EXACT_PLANE_CUBIC_V6.bin').read_bytes()}
    current=decode_tracks(binaries['current'],26)
    candidate=C.sample(binaries['candidate'],linear_reference(study,author),step=.25,cycles=1)
    both={'current':np.asarray([[unpack_pose(current[j].sample(t))for j in range(26)]for t in range(21)]),
          'candidate':candidate[::4]}
    tracks=both[variant]
    def rows_at(tick, active):
        matrices = []
        for j in profile['joints']:
            m = local(active[tick,j['index']])
            matrices.append(m if j['parent'] is None else multiply(matrices[j['parent']], m))
        rows = []
        for tri in geo.tris:
            points = [tuple(size * v for v in transform(matrices[src], p)) for src, p, n, st, rgba in tri.corners]
            # Orthographic camera basis only: +X/+Y/+Z front; -Z/+Y/+X side.
            # The side heading now matches the source camera at authoring +X.
            if view == 'side':
                points = [(-p[2], p[1], p[0]) for p in points]
            rows.append((points, [c[4] for c in tri.corners],
                [(c[3][0] - tri.tile_ul[0], c[3][1] - tri.tile_ul[1]) for c in tri.corners], materials[tri.material]))
        return rows
    clouds = [np.asarray([p for points, *unused in rows_at(t,active) for p in points])
              for active in both.values()for t in range(21)]
    low, high = np.min(np.concatenate(clouds), axis=0), np.max(np.concatenate(clouds), axis=0)
    records = []
    for tick in frames:
        path = output / f'frame-{tick:03}.png'
        label = f'Sub-Zero RUN native16CUBIC exact-plane study / {variant} / packed / {view} / {tick}'
        margin = render(rows_at(tick,tracks), path, (0, 1, 2), low, high, label)
        records.append(dict(frame=tick, source_frame=tick, image=str(path), sha256=sha(path), margin_pixels=margin))
    repeat = output / 'repeat-first.png'
    render(rows_at(0,tracks), repeat, (0, 1, 2), low, high,
        f'Sub-Zero RUN native16CUBIC exact-plane study / {variant} / packed / {view} / 0', early_z=False)
    if sha(repeat) != records[0]['sha256']:
        raise ValueError('Existing early-depth optimization changed first image')
    return records, dict(actual_packed_triangles=741, original_RGBA16_tiles=list(textures.values()),
        raster_helper='scripts/subzero/render_motions_packed.py',
        raster_helper_sha256=sha(ROOT / 'scripts/subzero/render_motions_packed.py'),
        camera_basis=('X,Y,Z' if view == 'front' else '-Z,Y,X'),
        source_packet_sha256=hashlib.sha256(binaries[variant]).hexdigest(),
        actual_native_RSP_RDP_execution=False)


def source(author, study, view, output, package, frames, variant):
    import bpy
    from mathutils import Matrix, Vector
    from bpy_extras.object_utils import world_to_camera_view
    from scripts.subzero.source_contract import snapshot, compare
    from scripts.render_action_preview import use_native_unlit_surfaces
    def select(name, tick):
        rig.animation_data.action = None
        for bone in rig.pose.bones:
            bone.matrix_basis = Matrix.Identity(4)
        action = bpy.data.actions[name]
        rig.animation_data.action = action
        rig.animation_data.action_slot = action.slots[0]
        scene.frame_set(tick)
        bpy.context.view_layer.update()
    bpy.ops.wm.open_mainfile(filepath=str(package/P.Q.SCENE),load_ui=False)
    scene, rig = bpy.context.scene, bpy.data.objects['HumanoidRig']
    bindings = read(package / 'animation_sources.json')
    select(bindings['IDLE']['action'], 0)
    original = snapshot()
    bpy.ops.wm.open_mainfile(filepath=author['candidate'], load_ui=False)
    scene, rig = bpy.context.scene, bpy.data.objects['HumanoidRig']
    select(bindings['IDLE']['action'], 0)
    candidate_snapshot = snapshot()
    if len(original['actions'])!=62 or compare(original,candidate_snapshot) or set(candidate_snapshot['actions'])!=set(original['actions'])|{ACTION}:
        raise ValueError('Private source changed an original62 Action/asset')
    meshes = [o for o in scene.objects if o.type == 'MESH' and not o.hide_render]
    def cloud():
        result, graph = [], bpy.context.evaluated_depsgraph_get()
        for obj in meshes:
            evaluated = obj.evaluated_get(graph)
            mesh = evaluated.to_mesh()
            result.extend(evaluated.matrix_world @ v.co for v in mesh.vertices)
            evaluated.to_mesh_clear()
        if not result:
            raise ValueError('Actual selected source mesh is empty')
        return result
    complete = []
    action_names={'current':bindings['RUN']['action'],'candidate':ACTION}
    for name in action_names.values():
        for tick in range(21):
            select(name,tick);complete.extend(cloud())
    use_native_unlit_surfaces(meshes)
    for obj in list(scene.objects):
        if obj.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(obj, do_unlink=True)
    scene.render.engine = 'CYCLES'
    scene.cycles.device, scene.cycles.samples, scene.cycles.max_bounces = 'CPU', 4, 1
    scene.cycles.use_denoising = False
    scene.render.threads_mode, scene.render.threads = 'FIXED', 2
    scene.render.resolution_x = scene.render.resolution_y = 480
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.film_transparent = False
    scene.view_settings.view_transform = 'Standard'
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (.025, .035, .055, 1)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = .5
    direction = Vector((0, -6, .15) if view == 'front' else (6, 0, .15)).normalized()
    rotation = (-direction).to_track_quat('-Z', 'Y')
    right, up = rotation @ Vector((1, 0, 0)), rotation @ Vector((0, 1, 0))
    xs, ys = [p.dot(right) for p in complete], [p.dot(up) for p in complete]
    low = Vector(tuple(min(p[i] for p in complete) for i in range(3)))
    high = Vector(tuple(max(p[i] for p in complete) for i in range(3)))
    center = (low + high) / 2
    center += right * ((min(xs) + max(xs)) / 2 - center.dot(right)) + up * ((min(ys) + max(ys)) / 2 - center.dot(up))
    bpy.ops.object.camera_add(location=center + direction * max(6, (high - low).length * 2))
    camera = bpy.context.object
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = max(max(xs) - min(xs), max(ys) - min(ys)) * 1.20
    camera.rotation_euler = rotation.to_euler()
    scene.camera = camera
    records = []
    for tick in frames:
        select(action_names[variant],tick)
        projected = [world_to_camera_view(scene, camera, p) for p in cloud()]
        margin = min(min(p.x, p.y, 1 - p.x, 1 - p.y) * 480 for p in projected)
        if margin < 20 or any(p.z <= 0 for p in projected):
            raise ValueError('Actual source cloud violates fixed20px framing')
        path = output / f'frame-{tick:03}.png'
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)
        after = [world_to_camera_view(scene, camera, p) for p in cloud()]
        if len(after) != len(projected) or max((a - b).length for a, b in zip(after, projected)) > 1e-5:
            raise ValueError('Render changed the actual evaluated pose')
        records.append(dict(frame=tick, source_frame=tick, image=str(path), sha256=sha(path), margin_pixels=margin))
    return records, dict(actual_source_Action=action_names[variant], original62_source_guard=True,
        camera_basis=('authoring-front' if view == 'front' else 'authoring-positive-X-side'),
        renderer='Blender CPU Cycles4 samples; existing use_native_unlit_surfaces',
        renderer_helper_sha256=sha(ROOT / 'scripts/render_action_preview.py'), source_scene_saved=False)
def main():
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Root existing sole heavy lease required')
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--package',type=Path,required=True);ap.add_argument('--study-dir',type=Path,required=True)
    ap.add_argument('--subject',choices=('source','packed'),required=True);ap.add_argument('--view',choices=('front','side'),required=True)
    ap.add_argument('--mode',choices=('contact','complete'),required=True);ap.add_argument('--output-dir',type=Path,required=True)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:]if'--'in sys.argv else sys.argv[1:])
    package,study,output=args.package.resolve(),args.study_dir.resolve(),args.output_dir.resolve()
    if output.exists()or not output.is_relative_to((ROOT/'artifacts/subzero').resolve())or output.is_relative_to(study)or output.is_relative_to(package):
        raise ValueError('Fresh disjoint ignored preview directory required')
    author=verify(package,study);frames=[0,2,5,10,15,18,20]if args.mode=='contact'else list(range(21))
    output.mkdir(parents=True);variants={}
    for variant in('current','candidate'):
        target=output/variant;target.mkdir()
        rows,details=(source if args.subject=='source'else packed)(author,study,args.view,target,package,frames,variant)
        if [r['frame']for r in rows]!=frames:raise ValueError('Incomplete paired frames')
        variants[variant]=dict(records=rows,details=details)
    verify(package,study)
    result=dict(schema='subzero-run-exact-plane-source63-paired-preview-v1',subject=args.subject,view=args.view,
        mode=args.mode,frames=frames,paired_image_count=2*len(frames),variants=variants,
        authoring_sha256=sha(study/'authoring.json'),prefix_sha256=sha(study/'geometry-prefix.json'),
        helper_sha256=sha(Path(__file__)),source63_sha256=author['candidate_sha256'],
        current102_unchanged=True,shared_framing='union current+candidate entire21 poses per subject/view',
        native_world_movement_omitted=True,native_RSP_RDP_VI_gameplay_visual_or_install_accepted=False)
    (output/'preview-manifest.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps(dict(subject=args.subject,view=args.view,mode=args.mode,images=2*len(frames))))


if __name__=='__main__':main()
