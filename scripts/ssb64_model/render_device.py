"""In Blender: how still pictures of an export are rendered. CPU (Cycles) unless --gpu: a batch of EEVEE renders
can hang or take down a small graphics card."""
import os

import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import n64_panel  # noqa: E402  (the export tool's; a .blend opened headless hasn't run it)


def setup(scene):
    if os.environ.get('TSH_GPU'):
        return
    scene.render.engine = 'CYCLES'
    c = scene.cycles
    c.device = 'CPU'
    c.samples = 16                      # (the materials only emit: samples are just antialiasing)
    c.use_adaptive_sampling = False
    c.use_denoising = False
    c.transparent_max_bounces = 64      # (stacked cut-out textures: trees, fences)
    if hasattr(scene.render, 'compositor_device'):
        scene.render.compositor_device = 'CPU'
    threads = int(os.environ.get('TSH_THREADS', 0))
    if threads:
        scene.render.threads_mode, scene.render.threads = 'FIXED', threads


def emulator_memory(scene):
    """The preview draws like a console: a blend with Read Framebuffer (IM_RD) off gets black for
    what's behind. Emulators read it anyway (translucent effects, not dark patches), which is what
    the game is normally seen as: rebuild those materials that way for still pictures."""
    scene['n64_emulator_memory'] = True
    for m in bpy.data.materials:
        if m.node_tree and m.get('n64_state'):              # (only these can set a render mode)
            n64_panel.update_view(m)


def lift_decals(scene, offset=0.4):
    """Cycles skips a surface lying exactly behind a transparent one, so a decal (Young Link's
    shield face, ZMODE_DEC) would leave a hole: lift decal faces off the surface they're on."""
    done = set()
    for o in scene.objects:
        if o.type != 'MESH' or o.data in done:
            continue
        done.add(o.data)
        decal = {i for i, s in enumerate(o.material_slots)
                 if s.material and 'ZMODE_DEC' in str(s.material.get('n64_state', ''))}
        if not any(p.material_index in decal for p in o.data.polygons):
            continue
        bm = bmesh.new()
        bm.from_mesh(o.data)
        faces = [f for f in bm.faces if f.material_index in decal]
        split = bmesh.ops.split(bm, geom=faces)['geom']
        lifted = [f for f in split if isinstance(f, bmesh.types.BMFace)]
        bm.normal_update()
        moves = {}
        for f in lifted:
            for v in f.verts:
                moves[v] = moves.get(v, f.normal * 0) + f.normal
        for v, n in moves.items():
            v.co += n.normalized() * offset
        bm.to_mesh(o.data)
        bm.free()


def paint_order(scene, step=0.5):
    """The stage in one picture, in the game's draw order: layer 0 behind, 1 with depth compare,
    2 and 3 on top, and within a layer the surfaces without depth compare painted one run after
    the other. Everything is ordered by sliding it along the camera's lines of sight, which leaves
    it at the same spot in the picture (rendering the layers apart and stacking them would leave
    see-through hairlines where two of them meet). Returns face(camera position, direction),
    to call before each picture."""
    layers = [v for v in scene.view_layers if v.name.startswith('Stage Layer')]
    main = next((v for v in scene.view_layers if v not in layers), None)
    if main is not None:
        main.use = True
        for v in layers:
            v.use = False
        scene.render.use_compositing = False
    view = main or bpy.context.view_layer

    def show(lc):
        if not lc.collection.hide_render:
            lc.exclude = lc.hide_viewport = lc.collection.hide_viewport = False
        for c in lc.children:
            show(c)
    show(view.layer_collection)
    objects = sorted((o for o in scene.objects if o.type == 'MESH' and o.name.startswith('L') and not o.hide_render
                      and not any(c.hide_render for c in o.users_collection)), key=lambda o: o.name)
    for o in objects:
        o.hide_viewport = False                 # (hidden ones are left unposed)
        o.hide_set(False, view_layer=view)
    view.update()
    depsgraph = view.depsgraph
    pieces = []
    for o in objects:
        # as posed, in world space
        evaluated = o.evaluated_get(depsgraph)
        mesh = bpy.data.meshes.new_from_object(evaluated, preserve_all_data_layers=True, depsgraph=depsgraph)
        mesh.transform(evaluated.matrix_world)
        for i, slot in enumerate(o.material_slots):
            mesh.materials[i] = slot.material
        flat = [m is not None and 'Z_CMP' not in str(m.get('n64_state', '')) for m in mesh.materials]
        joint = int(o.name.split('_j')[1].split('.')[0])
        bm = bmesh.new()
        bm.from_mesh(mesh)
        faces = [f for f in bm.faces if flat[f.material_index]]
        run, last, order = 0, None, {}
        if faces:
            split = bmesh.ops.split(bm, geom=faces)['geom']
            for f in [f for f in split if isinstance(f, bmesh.types.BMFace)]:
                if f.material_index != last:
                    run, last = run + 1, f.material_index
                for v in f.verts:
                    order.setdefault(v, joint * 32 + run)
        bm.verts.index_update()
        moved = {v.index: k for v, k in order.items()}
        bm.to_mesh(mesh)
        bm.free()
        piece = bpy.data.objects.new('TSH ' + o.name, mesh)
        for c in o.users_collection:
            c.objects.link(piece)
        o.hide_render = True
        pieces.append((int(o.name[1:o.name.index('_')]), mesh, [v.co.copy() for v in mesh.vertices], moved))

    def face(camera, forward):
        eye, forward = Vector(camera), Vector(forward).normalized()
        distance = max(eye.length, 1.0)
        layer_depths = {}
        for layer, _mesh, points, _moved in pieces:
            layer_depths.setdefault(layer, []).extend(d for d in ((p - eye).dot(forward) for p in points) if d > 1.0)
        near, far = None, None                  # the depth range taken so far
        scale = {}
        for layer in sorted(layer_depths, key=lambda n: (n != 1, n)):       # 1 stays, then 0, 2, 3
            depths = layer_depths[layer]
            if not depths:
                continue
            lo, hi = min(depths), max(depths)
            if near is None:
                k = 1.0
            elif layer == 0:
                k = max(1.0, 1.1 * far / lo)
            else:
                k = min(1.0, 0.9 * near / hi)
            scale[layer] = k
            near, far = min(near or lo * k, lo * k), max(far or hi * k, hi * k)
        for layer, mesh, points, moved in pieces:
            k = scale.get(layer, 1.0)
            for i, p in enumerate(points):
                mesh.vertices[i].co = eye + (p - eye) * (k * (1.0 - step * moved.get(i, 0) / distance))
            mesh.update()
        camera_data = scene.camera.data
        camera_data.clip_start = max(1.0, min(128.0, (near or 128.0) * 0.5))
        camera_data.clip_end = max(400000.0, (far or 0.0) * 2.0)
    return face


def cull_faces():
    """Cycles draws both sides of every face (backface culling is the viewport's / EEVEE's): make
    the faces the game culls see-through from behind."""
    for m in bpy.data.materials:
        if not m.node_tree or not m.name.startswith('mat_') or m.get('n64_cull', 'back') not in ('back', 'front'):
            continue
        nodes, links = m.node_tree.nodes, m.node_tree.links
        out = next((n for n in nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output), None)
        if out is None or nodes.get('TSH Cull') is not None or not out.inputs['Surface'].links:
            continue
        surface = out.inputs['Surface'].links[0].from_socket
        geometry, clear, mix = (nodes.new(t) for t in ('ShaderNodeNewGeometry', 'ShaderNodeBsdfTransparent',
                                                       'ShaderNodeMixShader'))
        mix.name = 'TSH Cull'
        culled = geometry.outputs['Backfacing']
        if m['n64_cull'] == 'front':
            flip = nodes.new('ShaderNodeMath')
            flip.operation, flip.inputs[0].default_value = 'SUBTRACT', 1.0
            links.new(culled, flip.inputs[1])
            culled = flip.outputs[0]
        links.new(culled, mix.inputs[0])
        links.new(surface, mix.inputs[1])
        links.new(clear.outputs[0], mix.inputs[2])
        links.new(mix.outputs[0], out.inputs['Surface'])


def texgen_for_camera(right, up):
    """The preview's reflective (metal) texture coordinates read the normal in camera space,
    which Cycles leaves flat: take it against this camera's right / up vectors instead."""
    for m in bpy.data.materials:
        nodes = m.node_tree.nodes if m.node_tree else None
        if nodes is None or m.get('n64_texgen', 'off') == 'off':
            continue
        if nodes.get('N64 TexGen Camera') is None:      # (the other costumes' copies: not built yet)
            n64_panel.update_view(m)
        if nodes.get('N64 TexGen Camera') is None:
            continue
        uv = nodes['N64 TexGen Separate'].inputs[0]
        if uv.links and uv.links[0].from_node.name != 'N64 TexGen Camera':
            continue                                    # (already done)
        normal = nodes['N64 TexGen Geometry'].outputs['Normal']
        both = nodes.new('ShaderNodeCombineXYZ')
        for i, axis in enumerate((right, up)):
            dot = nodes.new('ShaderNodeVectorMath')
            dot.operation = 'DOT_PRODUCT'
            dot.inputs[1].default_value = axis
            m.node_tree.links.new(normal, dot.inputs[0])
            m.node_tree.links.new(dot.outputs['Value'], both.inputs[i])
        m.node_tree.links.new(both.outputs[0], nodes['N64 TexGen Separate'].inputs[0])
