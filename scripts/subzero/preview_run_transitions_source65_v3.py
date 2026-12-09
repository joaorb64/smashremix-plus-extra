"""Paired current/source65 V3 views with source-CUB and explicit canonical BRAKE tail.

The candidate uses the typed Sub-only CUB/STEP/LIN readers. Current DASH/BRAKE
are separately identified linear comparisons. Neither is native GPU footage.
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
from scripts.subzero.source65_v3_preview_codec import read_samples
from scripts.blitz_humanoid.animation import encode_track,serialize_tracks
RUN_ACTION='SUBZERO_RUN_EXACT_PLANE_CUBIC_V6'
ACTIONS={'DASH':'SUBZERO_DASH_CANONICAL_TAIL_CUBIC_V3','RUN_BRAKE':'SUBZERO_BRAKE_CANONICAL_TAIL_CUBIC_V3'}
DURATIONS={'DASH':29,'RUN_BRAKE':30}
CONTACTS={'DASH':[0,4,8,12,16,17,24,29],'RUN_BRAKE':[0,1,4,8,12,16,20,30]}


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text(encoding='utf-8'))


def linear_reference(study,author,slot):
    duration=20 if slot=='RUN'else DURATIONS[slot];proof=read(study/f'{slot}-codec-readback.json');rows=proof['writer_endpoint_rows']
    if [(r['tick'],r['joint'])for r in rows]!=[(t,j)for t in range(duration+1)for j in range(26)]:raise ValueError('Actual complete saved-source writer domain required')
    by={j:[]for j in range(26)}
    for row in rows:
        if row['exact']is not True or row['actual']!=row['expected']:raise ValueError('Sourcewriter codes differ')
        by[row['joint']].append(row['expected'])
    reference=serialize_tracks({j:encode_track(v,loop=slot=='RUN')for j,v in by.items()},26)
    if hashlib.sha256(reference).hexdigest()!=proof['linear_reference_sha256']:raise ValueError('Actual saved-source linear reference differs')
    return reference


def verify(package,study):
    view=P.guard(package);author=read(study/'authoring.json')
    if (author['schema']!='subzero-run-transitions-source65-author-v3'or author['passed']is not True
            or author['source_actions']!=65 or author['protected63_Actions_art_context_preserved']is not True
            or author['current102_RAW']!=view['RAW']or len(author['old61_native_packets_exact'])!=61
            or author['accepted_RUN_packet_reproduced']!='d07e112169bc081a77c0eb7533481801420d10b2551748121a3ce90d4a908fc0'
            or author['root_RUN_visual_review_sha256']!='9ff43c28fe91353ed9d30754fd0f84f97b08d2d995eb918a74607d772aa56fcb'
            or author['bridge_math_review_sha256']!='cb26478f8c738eee3a66abb2159fa457eeef223a99ffbfe13b5d394dfcccce0e'
            or author['preserved_V1_negative_refusal_sha256']!='df1621d939c8eafc79a464874a9d550128f8ece29ab587e422f0f3f55ccd4c07'
            or author['saved_source_all319_matrices_exact']is not True or author['all_three_saved_typed_packets_exact']is not True
            or author['source_quarters']!=319 or author['integer_hurt_rows']!=902 or author['source_IK_rows']!=390
            or author['writer_endpoint_rows']!=2132 or author['interval_rows']!=434 or author['analytic_interval_fits']!=428
            or author['exact_constant_DASH_hold_intervals']!=6
            or author['emitted_CUB_intervals']!=374 or author['non_emitted_source_fit_intervals']!=60
            or author['all319_fresh_desired_arrays_equal_archive']is not True
            or author['array_archive_sha256']!='c6ea137e031b2707cb78f396f2b8e0ba0fac8cd0bcfe17d3ca34fe6283e6fe4a'
            or author['tail_host_review_sha256']!='a90486e8b0ba70d2a11c9c101914ed53868723285f25193c50251bf29ac2d6cb'
            or author['all_source_writer_integer_packet_codes_exact']is not False
            or author['fresh_transition_visual_native_compiled_actor_File_8Mi_GPU_public_manual_accepted']is not False):raise ValueError('Actual complete saved source65/three-motion proof required')
    if author['helpers_RAW'].get('scripts/subzero/author_run_transitions_source65_v3.py')!='30fc3fb39634097b199715312dd334a0045b6c3e3fd1399dfdd2d68671ae9e78':raise ValueError('Exact source65 producer required')
    for name,h in author['helpers_RAW'].items():
        if sha(ROOT/name)!=h:raise ValueError('Consumed source65 helper changed: '+name)
    if sha(Path(author['candidate']))!=author['candidate_sha256']:raise ValueError('Actual source65 scene changed')
    for name,key in [('geometry-prefix.json','geometry_prefix_sha256'),('saved-source-geometry.json','saved_source_geometry_sha256')]:
        if sha(study/name)!=author[key]:raise ValueError('Actual fresh source65 proof changed')
        report=read(study/name)
        if report['schema']!='subzero-source65-three-motion-geometry-v3'or report['passed']is not True or len(report['rows'])!=319 or len(report['hurt_rows'])!=902:raise ValueError('No partial source65 union')
        if [(r['slot'],r['tick'])for r in report['rows']]!=[(s,t/4)for s,d in [('RUN',20),('DASH',29),('RUN_BRAKE',30)]for t in range(4*d+1)]:raise ValueError('Exact319 row order required')
        if any(type(v)is not bool or not v for r in report['rows']for v in r['predicates'].values()):raise ValueError('All original fresh predicates required')
    for slot,h in author['old61_native_packets_exact'].items():
        if view['RAW']['animations/'+slot+'.bin']!=h:raise ValueError('Original current packet changed')
    if sha(study/'physical-seams.json')!=author['physical_seams_sha256']:raise ValueError('Actual physical joins changed')
    seams=read(study/'physical-seams.json')
    expected=[('DASH_to_RUN',None,t/4)for t in range(64,69)]+[('RUN_to_BRAKE',None,0)]
    expected+=[('protected_own_endpoint_or_tail','DASH',t)for t in(0,29)]
    expected+=[('protected_own_endpoint_or_tail','RUN_BRAKE',t/4)for t in range(80,121)]
    if (seams['schema']!='subzero-source65-physical-seams-v3'or seams['passed']is not True
            or [(r['role'],r.get('slot'),r['tick'])for r in seams['rows']]!=expected):raise ValueError('Exact49 source/physical seam roles required')
    if set(author['animations'])!={'RUN','DASH','RUN_BRAKE'}:raise ValueError('Exact three scoped resources required')
    for slot in('RUN','DASH','RUN_BRAKE'):
        row=author['animations'][slot];packet=study/'animations'/f'{slot}_CUBIC.bin';proof=study/f'{slot}-codec-readback.json'
        if (row['action']!=(RUN_ACTION if slot=='RUN'else ACTIONS[slot])or row['flags']!=1 or row['loop']is not(slot=='RUN')or row['duration_ticks']!=(20 if slot=='RUN'else DURATIONS[slot])
                or sha(packet)!=row['sha256']or packet.stat().st_size!=row['bytes']or sha(proof)!=row['readback_sha256']):raise ValueError('Actual source65 finite resource differs')
        parsed=read(proof)
        if parsed['ordinary_native_DObjs']!=25 or parsed['source_programs']!=26 or parsed['flags']!=1:raise ValueError('Declared ordinary25/source26 domain required')
        expected={'RUN':('d07e112169bc081a77c0eb7533481801420d10b2551748121a3ce90d4a908fc0',4876),'DASH':('5b05093cbc414f5abee824180ae229b283787d68ace483fe850f5ef09ad5a688',7448),'RUN_BRAKE':('b52a23b013cf52f8c87365961f44c73c073eea4672459ad0c70c05546e0b5325',6788)}[slot]
        if (row['sha256'],row['bytes'])!=expected:raise ValueError('Actual reviewed typed transport packet differs')
        if parsed['all_source_desired_quarters_exact_to_archived_construction']is not True or parsed['source_writer_endpoint_controls_remain_exact']is not True:raise ValueError('Actual source array/writer controls missing')
        read_samples(slot,packet.read_bytes(),linear_reference(study,author,slot),parsed,(package/'animations'/f'{slot}.bin').read_bytes())
    return author


def packed(author, study, view, output, package, frames, variant, slot):
    duration=DURATIONS[slot]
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
    binaries={'current':(package/'animations'/f'{slot}.bin').read_bytes(),
              'candidate':(study/'animations'/f'{slot}_CUBIC.bin').read_bytes()}
    current=decode_tracks(binaries['current'],26)
    candidate=read_samples(slot,binaries['candidate'],linear_reference(study,author,slot),read(study/f'{slot}-codec-readback.json'),binaries['current'])
    both={'current':np.asarray([[unpack_pose(current[j].sample(t))for j in range(26)]for t in range(duration+1)]),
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
              for active in both.values()for t in range(duration+1)]
    low, high = np.min(np.concatenate(clouds), axis=0), np.max(np.concatenate(clouds), axis=0)
    records = []
    for tick in frames:
        path = output / f'frame-{tick:03}.png'
        label = f'Sub-Zero {slot} native16 typed endpoint bridge / {variant} / packed / {view} / {tick}'
        margin = render(rows_at(tick,tracks), path, (0, 1, 2), low, high, label)
        records.append(dict(frame=tick, source_frame=tick, image=str(path), sha256=sha(path), margin_pixels=margin))
    repeat = output / 'repeat-first.png'
    render(rows_at(0,tracks), repeat, (0, 1, 2), low, high,
        f'Sub-Zero {slot} native16 typed endpoint bridge / {variant} / packed / {view} / 0', early_z=False)
    if sha(repeat) != records[0]['sha256']:
        raise ValueError('Existing early-depth optimization changed first image')
    return records, dict(actual_packed_triangles=741, original_RGBA16_tiles=list(textures.values()),
        raster_helper='scripts/subzero/render_motions_packed.py',
        raster_helper_sha256=sha(ROOT / 'scripts/subzero/render_motions_packed.py'),
        camera_basis=('X,Y,Z' if view == 'front' else '-Z,Y,X'),
        source_packet_sha256=hashlib.sha256(binaries[variant]).hexdigest(),
        actual_native_RSP_RDP_execution=False)


def source(author, study, view, output, package, frames, variant, slot):
    duration=DURATIONS[slot]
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
    if len(original['actions'])!=62 or compare(original,candidate_snapshot) or set(candidate_snapshot['actions'])!=set(original['actions'])|{RUN_ACTION,*ACTIONS.values()}:
        raise ValueError('Private source65 changed an original62 Action/asset or three exact additions')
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
    action_names={'current':bindings[slot]['action'],'candidate':ACTIONS[slot]}
    for name in action_names.values():
        for tick in range(duration+1):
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
    ap.add_argument('--slot',choices=tuple(ACTIONS),required=True)
    ap.add_argument('--mode',choices=('contact','complete'),required=True);ap.add_argument('--output-dir',type=Path,required=True)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:]if'--'in sys.argv else sys.argv[1:])
    package,study,output=args.package.resolve(),args.study_dir.resolve(),args.output_dir.resolve()
    if output.exists()or not output.is_relative_to((ROOT/'artifacts/subzero').resolve())or output.is_relative_to(study)or output.is_relative_to(package):
        raise ValueError('Fresh disjoint ignored preview directory required')
    author=verify(package,study);duration=DURATIONS[args.slot];frames=CONTACTS[args.slot]if args.mode=='contact'else list(range(duration+1))
    output.mkdir(parents=True);variants={}
    for variant in('current','candidate'):
        target=output/variant;target.mkdir()
        rows,details=(source if args.subject=='source'else packed)(author,study,args.view,target,package,frames,variant,args.slot)
        if [r['frame']for r in rows]!=frames:raise ValueError('Incomplete paired frames')
        variants[variant]=dict(records=rows,details=details)
    verify(package,study)
    result=dict(schema='subzero-source65-transitions-paired-preview-v3',slot=args.slot,subject=args.subject,view=args.view,
        mode=args.mode,frames=frames,paired_image_count=2*len(frames),variants=variants,
        authoring_sha256=sha(study/'authoring.json'),prefix_sha256=sha(study/'geometry-prefix.json'),
        helper_sha256=sha(Path(__file__)),source65_sha256=author['candidate_sha256'],
        current102_unchanged=True,shared_framing='union current+candidate all'+str(duration+1)+' poses per role/subject/view',
        native_world_movement_omitted=True,native_RSP_RDP_VI_gameplay_visual_or_install_accepted=False)
    (output/'preview-manifest.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps(dict(subject=args.subject,view=args.view,mode=args.mode,images=2*len(frames))))


if __name__=='__main__':main()
