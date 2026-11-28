"""Reversible photographed-Hangtime visual adaptation on the preserved native rig.

The head and body texture colors derive from the acquired original sprites.
The fitted volume is newly authored 3D geometry; the game supplied 2D art.
This study never installs, changes gameplay, or edits an original Action.
"""
from __future__ import annotations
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

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.rodman.create_source import material, mesh_object
from scripts.rodman.author_kit import action_record, digest, assets
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.export_model import collect_triangles
from scripts.render_action_preview import use_native_unlit_surfaces

PACKAGE = ROOT/'extra_characters/Rodman'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def inventory():
    return {p.relative_to(PACKAGE).as_posix(): sha(p) for p in PACKAGE.rglob('*') if p.is_file()}


def rig_record(rig):
    return [(b.name, b.parent.name if b.parent else None, [list(r) for r in b.matrix_local], b.use_deform)
            for b in rig.data.bones]


def tube(name, owner, rig, start, end, rings, mats, sides=12, flip=False):
    start, end = Vector(start), Vector(end); axis = end-start
    direction = axis.normalized()
    across = Vector((1, 0, 0))
    if abs(direction.dot(across)) > .8:
        across = Vector((0, 0, 1))
    across = (across-direction*direction.dot(across)).normalized()
    forward = direction.cross(across).normalized()
    if forward.y > 0:
        forward = -forward
    vertices, faces, indices, face_uvs = [], [], [], []
    for fraction, width, depth in rings:
        for n in range(sides):
            theta = n*2*math.pi/sides
            vertices.append(tuple(start+axis*fraction+across*(math.sin(theta)*width)+forward*(math.cos(theta)*depth)))
    for row in range(len(rings)-1):
        for n in range(sides):
            angle = (n+.5)*2*math.pi/sides
            # Use explicit front/back/side photographic regions on each volume.
            sector = 0 if math.cos(angle) > .45 else 1 if math.cos(angle) < -.45 else min(2, len(mats)-1)
            sector = min(sector, len(mats)-1)
            corners = [(row, n), (row, (n+1)%sides), (row+1, (n+1)%sides), (row+1, n)]
            uv = []
            for ring, column in corners:
                theta = column*2*math.pi/sides
                u = .5+.49*(math.sin(theta) if sector == 0 else -math.sin(theta) if sector == 1 else math.cos(theta))
                fraction = rings[ring][0]
                normalized = (fraction-rings[0][0])/(rings[-1][0]-rings[0][0])
                uv.append((u, 1-normalized if flip else normalized))
            ids = [r*sides+c for r, c in corners]
            midpoint = start+axis*((rings[row][0]+rings[row+1][0])/2)
            normal = (Vector(vertices[ids[1]])-Vector(vertices[ids[0]])).cross(Vector(vertices[ids[2]])-Vector(vertices[ids[0]]))
            reverse = normal.dot(Vector(vertices[ids[0]])-midpoint) < 0
            for triangle in [(0, 1, 2), (0, 2, 3)]:
                if reverse:
                    triangle = tuple(reversed(triangle))
                faces.append(tuple(ids[i] for i in triangle)); indices.append(sector)
                face_uvs.append([uv[i] for i in triangle])
    for row, reverse in [(0, True), (len(rings)-1, False)]:
        center = len(vertices); vertices.append(tuple(start+axis*rings[row][0]))
        for n in range(sides):
            a, b = row*sides+n, row*sides+(n+1)%sides
            face = (center, a, b)
            normal = (Vector(vertices[a])-Vector(vertices[center])).cross(Vector(vertices[b])-Vector(vertices[center]))
            wanted = -direction if reverse else direction
            if normal.dot(wanted) < 0:
                face = tuple(reversed(face))
            faces.append(face); indices.append(0)
            cap_v = 0. if row == 0 else 1.
            if flip:
                cap_v = 1-cap_v
            face_uvs.append([(.5, cap_v)]*3)
    obj = mesh_object(name, vertices, faces, owner, rig, mats, indices=indices)
    layer = obj.data.uv_layers.new(name='HangtimePhotoUV')
    for polygon, coordinates in zip(obj.data.polygons, face_uvs):
        for loop, uv in zip(polygon.loop_indices, coordinates):
            layer.data[loop].uv = uv
    return obj


def apply_action(rig, name, tick):
    rig.animation_data.action = None
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    action = bpy.data.actions[name]; rig.animation_data.action = action
    if action.slots:
        rig.animation_data.action_slot = action.slots[0]
    bpy.context.scene.frame_set(math.floor(tick), subframe=tick%1)
    bpy.context.view_layer.update()


def render_preview(rig, output, action='RODMAN_IDLE', ticks=(0,), views=('front', 'side', 'three-quarter')):
    scene = bpy.context.scene
    for obj in list(scene.objects):
        if obj.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(obj, do_unlink=True)
    meshes = [o for o in scene.objects if o.type == 'MESH']
    use_native_unlit_surfaces(meshes)
    scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'; scene.cycles.samples = 2
    scene.cycles.use_denoising = False; scene.cycles.max_bounces = 1
    scene.render.threads_mode = 'FIXED'; scene.render.threads = 2
    scene.render.resolution_x = 384; scene.render.resolution_y = 448
    scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'Standard'; scene.render.film_transparent = False
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (.045, .055, .075, 1)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = .6
    bpy.ops.object.camera_add(); camera = bpy.context.object; camera.data.type = 'ORTHO'
    camera.data.ortho_scale = 2.55; scene.camera = camera
    rows = []
    ball = bpy.data.objects['Rodman_basketball']
    for view in views:
        camera.location = {'front': (0, -6, 1.05), 'side': (6, 0, 1.05), 'three-quarter': (3, -6, 1.05)}[view]
        camera.rotation_euler = (Vector((0, 0, 1.05))-camera.location).to_track_quat('-Z', 'Y').to_euler()
        for tick in ticks:
            apply_action(rig, action, tick)
            # Held mesh phase only; projectile physics are not depicted.
            ball.hide_render = not (action.startswith('RODMAN_PASS') and 2 <= tick < 12 or
                                    action.startswith('RODMAN_DUNK') and 2 <= tick < 20)
            path = output/(action.lower()+'-'+view+'-'+f'{tick:03d}'+'.png')
            scene.render.filepath = str(path); bpy.ops.render.render(write_still=True)
            rows.append(dict(action=action, tick=tick, view=view, image=path.name, sha256=sha(path)))
    return rows


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole outer heavy lease required')
    parser = argparse.ArgumentParser(); parser.add_argument('--textures', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True); parser.add_argument('--render', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    # Blender resolves relative image paths against the newly opened scene;
    # anchor the supplied texture directory before loading that source.
    args.textures = args.textures.resolve()
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError('Fresh ignored candidate required')
    output.mkdir(parents=True); canonical = inventory()
    (output/'progress.txt').write_text('Canonical inventory recorded; opening original source.\n')
    source = PACKAGE/'rodman.blend'; bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
    rig = bpy.data.objects['HumanoidRig']; profile = load_profile(PACKAGE/'profile.json')
    actions = {a.name: digest(action_record(a)) for a in bpy.data.actions}
    original_rig = digest(rig_record(rig))
    ball_record = next(r for r in assets(rig)['meshes'] if r['name'] == 'Rodman_basketball')
    bindings = json.loads((PACKAGE/'animation_sources.json').read_text())['bindings']
    if len(actions) != 13 or len(bindings) != 12:
        raise ValueError('Expected current original13 Actions/12 clips')
    (output/'progress.txt').write_text('Original13 Actions/12 bindings/ball/rig inventoried; authoring visual geometry.\n')
    for obj in list(bpy.data.objects):
        if obj.type == 'MESH' and obj.name != 'Rodman_basketball':
            bpy.data.objects.remove(obj, do_unlink=True)
    rig.animation_data.action = None
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    texture_manifest = json.loads((args.textures/'textures.json').read_text())
    materials = {}
    for name, record in texture_manifest['records'].items():
        path = args.textures/(name+'.png')
        if sha(path) != record['sha256']:
            raise ValueError('Original-photo derivative changed: '+name)
        materials[name] = material('Rodman_original_photo_'+name, (1, 1, 1, 1), path)
    ms = lambda *names: [materials[n] for n in names]
    p = lambda name: rig.data.bones[name].matrix_local.translation.copy()
    skin = ms('upper_arm'); calf = ms('calf'); thigh = ms('thigh')
    shirt = ms('torso_front', 'torso_back', 'torso_side')
    shorts = ms('shorts_front', 'shorts_back', 'shorts_side')
    tube('Rodman_photo_tank', 'spine', rig, (0, .035, 1.24), (0, .045, 1.65),
         [(0, .184, .118), (.22, .183, .120), (.55, .223, .142), (.80, .250, .145), (1, .228, .126)], shirt)
    tube('Rodman_photo_waist', 'pelvis', rig, (0, .030, 1.15), (0, .035, 1.29),
         [(0, .182, .117), (1, .184, .119)], shorts)
    tube('Rodman_photo_neck', 'neck', rig, (0, .065, 1.59), (0, .065, 1.705),
         [(0, .064, .058), (.65, .057, .056), (1, .054, .054)], ms('neck'))
    for side, sign in [('L', 1), ('R', -1)]:
        upper, fore, hand = [p(n+'.'+side) for n in ['upper_arm', 'forearm', 'hand']]
        # A shoulder volume bridges the old empty gap and overlaps the arm cap.
        tube('Rodman_connected_deltoid_'+side, 'upper_arm.'+side, rig,
             upper+Vector((-sign*.145, -.050, -.025)), upper+Vector((0, -.008, -.045)),
             [(0, .066, .067), (.55, .077, .072), (1, .069, .067)], ms('shoulder'))
        tube('Rodman_photo_upper_arm_'+side, 'upper_arm.'+side, rig, upper, fore,
             [(-.08, .067, .066), (.15, .066, .064), (.48, .060, .057), (.82, .049, .048), (1.05, .045, .044)], skin, flip=True)
        tube('Rodman_photo_forearm_'+side, 'forearm.'+side, rig, fore, hand,
             [(-.04, .046, .045), (.25, .053, .048), (.62, .043, .041), (1.05, .034, .035)], ms('forearm'), flip=True)
        direction = (hand-fore).normalized()
        tube('Rodman_photo_hand_'+side, 'hand.'+side, rig, hand, hand+direction*.11,
             [(-.10, .038, .037), (.35, .049, .032), (1, .035, .024)], ms('forearm'), sides=10, flip=True)
        hip, knee, foot = [p(n+'.'+side) for n in ['thigh', 'shin', 'foot']]
        tube('Rodman_photo_thigh_'+side, 'thigh.'+side, rig, hip, knee,
             [(0, .094, .091), (.4, .087, .082), (.8, .065, .064), (1.04, .057, .057)], thigh, flip=True)
        tube('Rodman_photo_shorts_'+side, 'thigh.'+side, rig, hip+Vector((0, 0, .08)), knee,
             [(0, .110, .115), (.30, .116, .111), (.57, .106, .102)], shorts, flip=True)
        tube('Rodman_photo_calf_'+side, 'shin.'+side, rig, knee, foot,
             [(-.035, .058, .058), (.25, .071, .065), (.56, .058, .054), (.85, .041, .043), (1.04, .038, .039)], calf, flip=True)
        tube('Rodman_photo_sock_'+side, 'shin.'+side, rig, knee, foot,
             [(.83, .043, .046), (1.04, .043, .045)], ms('shoe_front'), flip=True)
        tube('Rodman_photo_shoe_'+side, 'foot.'+side, rig,
             foot+Vector((0, .055, -.005)), foot+Vector((0, -.145, -.005)),
             [(0, .062, .044), (.25, .070, .045), (.72, .071, .036), (1, .057, .031)],
             ms('shoe_front', 'shoe_front', 'shoe_side'), flip=True)
    tube('Rodman_green_original_head', 'head', rig, (0, .045, 1.665), (0, .045, 1.935),
         [(0, .050, .054), (.18, .081, .075), (.42, .093, .090), (.76, .092, .088), (.94, .069, .064), (1, .025, .026)],
         ms('head_front', 'head_back', 'head_side'), sides=16)
    # Texture-contained green scalp follows the original photograph; no bright
    # separate solid-color cap hides the photographed head shading.
    if any(digest(action_record(bpy.data.actions[n])) != h for n, h in actions.items()):
        raise ValueError('Visual author changed an original Action')
    if digest(rig_record(rig)) != original_rig:
        raise ValueError('Visual author changed the native skeleton')
    if next(r for r in assets(rig)['meshes'] if r['name'] == 'Rodman_basketball') != ball_record:
        raise ValueError('Visual author changed the original basketball')
    reexports = {}
    (output/'progress.txt').write_text('Authored visual geometry; checking original12 native clip reexports.\n')
    for slot, row in bindings.items():
        data, report = export_action(profile, rig, bpy.data.actions[row['action']], loop=row['loop'])
        if data != (PACKAGE/'animations'/(slot+'.bin')).read_bytes():
            raise ValueError('Actual preserved clip reexport differs: '+slot)
        reexports[slot] = report['sha256']
    triangles = collect_triangles(profile, rig)
    apply_action(rig, 'RODMAN_IDLE', 0)
    bpy.context.scene['rodman_visual_adaptation'] = 'Original photographed arcade body/head regions fitted to newly authored 3D volume; no source-game3D model/motion'
    candidate = output/'rodman-photo-study.blend'
    (output/'progress.txt').write_text('All12 clips exact; collected native triangles; saving/reloading candidate.\n')
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate))
    bpy.ops.wm.open_mainfile(filepath=str(candidate), load_ui=False)
    rig = bpy.data.objects['HumanoidRig']
    if {a.name: digest(action_record(a)) for a in bpy.data.actions} != actions or digest(rig_record(rig)) != original_rig:
        raise ValueError('Saved study did not preserve exact original Actions/rig')
    result = dict(pass_all=True, installed=False, candidate=str(candidate), candidate_sha256=sha(candidate),
                  canonical62_RAW=canonical, all13_Actions=actions, original_rig_sha256=original_rig,
                  all12_clip_reexports_RAW_exact=reexports, original_ball_mesh_exact=True,
                  original_source_sprites_sha256=sha(args.textures/'textures.json'),
                  authored_3d_adaptation=True, source_game_3d_model=False, source_game_motion_imported=False,
                  total_triangles=len(triangles), body_triangles=sum(not t.get('role') for t in triangles),
                  live_gameplay_verified=False, previews=[])
    if args.render:
        result['previews'] = render_preview(rig, output)
    if inventory() != canonical:
        raise ValueError('Read-only study changed current matched canonical62')
    (output/'visual-study.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(dict(pass_all=True, candidate=str(candidate), source_Actions=13,
                         preserved_clip_reexports=12, triangles=len(triangles), previews=len(result['previews']))))


if __name__ == '__main__':
    try:
        main()
    except BaseException:
        detail = traceback.format_exc()
        # Blender's Windows background process can omit Python stderr from a
        # redirected parent console, so preserve the actual failure directly.
        try:
            destination = Path(sys.argv[sys.argv.index('--output')+1])
            destination.mkdir(parents=True, exist_ok=True)
            (destination/'exception.txt').write_text(detail, encoding='utf-8')
        except BaseException:
            pass
        print(detail, flush=True)
        raise
