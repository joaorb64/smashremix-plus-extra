"""Private Gengar native-controls + appended saved-Action startup study.

Regenerates the complete HOVER_JUMP using the existing normal generator. Only
its first control pose changes: measured LANDING5 -> unchanged HOVER_JUMP4.
The editable library is a separate sparse Action authority, as in the current
pipeline. No legacy body-baseline exporter, packet splice or canonical write.
"""
from __future__ import annotations
import argparse
from array import array
from collections import Counter
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import shutil
import struct
import sys
import time

import bpy

ROOT = Path(__file__).absolute().parents[2]
ORIGINAL_SYS_PATH = list(sys.path)
sys.path.insert(0, str(ROOT))
PACKAGE = ROOT/'extra_characters/Gengar'
SCHEMA = 'gengar-private-measured-KneeBend5-jump-startup-Action-v1'
ACTION = 'GENGAR_GHOST_HOVER_JUMP_STARTUP_V1'
KNEE = ROOT/'artifacts/gengar-current-native-KneeBend-Jump-first-clock-20261210-v1'
KNEE_RECEIPT = KNEE/'kneebend-direct-first-clock/native-KneeBend-Jump-first-clock.json'
KNEE_SHA = '2ee2eaf8b9d2828d8be593f271d96f3b7e494cc5d3b5ac08a6a7e4b22f2d2fae'
KNEE_CONTEXT_SHA = '26b13c12446ed07afb8b1a1df25d513dc9ad5740e719683cd92b06228977d90c'
LIBRARY_SHA = '6f78bf9047001251570772eb5a2196a62e9eaec3f3df05849b3d365ef796c95c'
BASE_PREVIEW_SHA = '8c1e6ba44e3c0ff0ac2001ecc0fca51fc01641ba54372a1cc919cfceb963c367'
AUTHORITY = ROOT/'artifacts/near-completion-full29-20261210-r3/Gengar-capture-authority.json'
AUTHORITY_SHA = 'f5e8ec97cf1d93071cb84b4f98b65a02c5d17dd823e81540e2667673fe075534'


def need(ok, text):
    if not ok:
        raise ValueError(text)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024*1024), b''):
            h.update(block)
    return h.hexdigest()


def locked_pure_yaml():
    """Load only locked PyYAML source, without exposing venv site-packages.

    PyYAML's own ImportError fallback selects its real Python loader/dumper.
    Its optional C extension is deliberately unavailable to this source-only
    import; no YAML function is replaced and sys.path is never modified here.
    """
    package = ROOT/'.venv/Lib/site-packages/yaml'
    need('yaml' not in sys.modules, 'Unexpected prior YAML module in Blender context')
    class NoYamlExtension:
        def find_spec(self, fullname, path=None, target=None):
            if fullname == 'yaml._yaml':
                raise ModuleNotFoundError('This locked PyYAML import is explicitly source-only')
            return None
    finder = NoYamlExtension()
    spec = importlib.util.spec_from_file_location('yaml', package/'__init__.py',
                                                 submodule_search_locations=[str(package)])
    module = importlib.util.module_from_spec(spec)
    sys.modules['yaml'] = module
    sys.meta_path.insert(0, finder)
    try:
        spec.loader.exec_module(module)
    finally:
        sys.meta_path.remove(finder)
    need(module.__with_libyaml__ is False and 'yaml._yaml' not in sys.modules,
         'Only actual locked pure-Python PyYAML is allowed in Blender')
    return dict(path=str(package), version=module.__version__, compiled_extension_loaded=False)


def chain(path):
    path = path.absolute()
    for p in [*reversed(path.parents), path]:
        if p.exists():
            need(not p.is_symlink() and not getattr(p.lstat(), 'st_file_attributes', 0) & 0x400,
                 'Reparse source/output path refused')
    return path


def inventory(root):
    result = {}
    for p in sorted(root.rglob('*')):
        chain(p)
        if p.is_file():
            result[p.relative_to(root).as_posix()] = sha(p)
        need(len(result) <= 1024, 'Exact bounded Gengar source domain exceeded')
    return result


def plain(value):
    if hasattr(value, 'to_dict'):
        value = value.to_dict()
    elif hasattr(value, 'to_list'):
        value = value.to_list()
    if isinstance(value, dict):
        return {k: plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(v) for v in value]
    return value


def props(value):
    return {k: plain(value[k]) for k in value.keys()}


def curves(action):
    return [c for layer in action.layers for strip in layer.strips
            for bag in strip.channelbags for c in bag.fcurves]


def point_record(k):
    return dict(co=list(k.co), left=list(k.handle_left), right=list(k.handle_right),
                interpolation=k.interpolation, left_type=k.handle_left_type,
                right_type=k.handle_right_type, easing=k.easing)


def action_record(action):
    return dict(name=action.name, fake=action.use_fake_user, properties=props(action),
        slots=[(s.identifier, s.target_id_type) for s in action.slots],
        markers=[(m.name, m.frame) for m in action.pose_markers],
        curves=[dict(path=c.data_path, index=c.array_index, extrapolation=c.extrapolation,
                     keys=[point_record(k) for k in c.keyframe_points]) for c in curves(action)])


def tail_record(action):
    value = action_record(action)
    return [dict(path=c['path'], index=c['index'], extrapolation=c['extrapolation'],
                 keys=[k for k in c['keys'] if k['co'][0] >= 4]) for c in value['curves']]


def assets(rig):
    objects, meshes, materials, images = [], [], [], []
    for o in sorted(bpy.context.scene.objects, key=lambda x: x.name):
        objects.append(dict(name=o.name, type=o.type, matrix=[list(r) for r in o.matrix_world],
            parent=o.parent.name if o.parent else None, parent_type=o.parent_type,
            parent_bone=o.parent_bone, data=o.data.name if o.data else None,
            properties=props(o), hidden=[o.hide_get(), o.hide_viewport, o.hide_render],
            constraints=[(c.name, c.type, c.influence, c.mute) for c in o.constraints]))
        if o.type == 'MESH':
            meshes.append(dict(name=o.name, properties=props(o.data),
                vertices=[(list(v.co), [(g.group, g.weight) for g in v.groups]) for v in o.data.vertices],
                faces=[(list(p.vertices), p.material_index, p.use_smooth, p.hide) for p in o.data.polygons],
                uv=[(uv.name, [list(x.uv) for x in uv.data]) for uv in o.data.uv_layers],
                groups=[g.name for g in o.vertex_groups],
                materials=[m.name if m else None for m in o.data.materials],
                modifiers=[(m.name, m.type, m.show_viewport, m.show_render,
                    m.object.name if m.type == 'ARMATURE' and m.object else None) for m in o.modifiers]))
    for m in sorted(bpy.data.materials, key=lambda x: x.name):
        nodes, links = [], []
        if m.node_tree:
            for n in m.node_tree.nodes:
                values = []
                for socket in n.inputs:
                    if hasattr(socket, 'default_value'):
                        v = socket.default_value
                        if not isinstance(v, (str, int, float, bool)):
                            try:
                                v = list(v)
                            except TypeError:
                                continue
                        values.append((socket.name, v))
                nodes.append((n.name, n.type, n.mute, values,
                              n.image.name if n.type == 'TEX_IMAGE' and n.image else None))
            links = [(l.from_node.name, l.from_socket.name, l.to_node.name, l.to_socket.name)
                     for l in m.node_tree.links]
        materials.append((m.name, m.use_fake_user, props(m), nodes, links))
    for im in sorted(bpy.data.images, key=lambda x: x.name):
        pixels = array('f', [0.])*len(im.pixels)
        im.pixels.foreach_get(pixels)
        images.append((im.name, im.source, list(im.size), im.channels, im.alpha_mode,
            im.colorspace_settings.name, im.filepath_raw, im.use_fake_user,
            hashlib.sha256(pixels.tobytes()).hexdigest(),
            hashlib.sha256(bytes(im.packed_file.data)).hexdigest() if im.packed_file else None))
    return dict(objects=objects, meshes=meshes, materials=materials, images=images,
        rig=dict(name=rig.name, properties=props(rig), bones=[dict(name=b.name,
            parent=b.parent.name if b.parent else None, rest=[list(r) for r in b.matrix_local],
            deform=b.use_deform, inherit_scale=b.inherit_scale, local_location=b.use_local_location,
            properties=props(b)) for b in rig.data.bones]))


def context(rig):
    a = rig.animation_data
    return dict(action=a.action.name if a and a.action else None,
        slot=a.action_slot.identifier if a and a.action and a.action_slot else None,
        frame=bpy.context.scene.frame_current, subframe=bpy.context.scene.frame_subframe,
        channels={b.name: (b.rotation_mode, list(b.location), list(b.rotation_euler),
            list(b.rotation_quaternion), list(b.rotation_axis_angle), list(b.scale)) for b in rig.pose.bones})


def restore(rig, state):
    rig.animation_data.action = bpy.data.actions.get(state['action']) if state['action'] else None
    if state['action']:
        rig.animation_data.action_slot = next(s for s in rig.animation_data.action.slots if s.identifier == state['slot'])
    bpy.context.scene.frame_set(state['frame'], subframe=state['subframe'])
    for name, (mode, t, e, q, a, s) in state['channels'].items():
        b = rig.pose.bones[name]
        b.rotation_mode, b.location, b.rotation_euler = mode, t, e
        b.rotation_quaternion, b.rotation_axis_angle, b.scale = q, a, s
    bpy.context.view_layer.update()


def sample_source(rig, action, time_):
    rig.animation_data.action = None
    rig.animation_data.action = action
    rig.animation_data.action_slot = action.slots[0]
    bpy.context.scene.frame_set(math.floor(time_), subframe=time_ % 1)
    bpy.context.view_layer.update()
    return {b.name: dict(matrix=[list(r) for r in b.matrix], location=list(b.location),
            quaternion=list(b.rotation_quaternion), scale=list(b.scale)) for b in rig.pose.bones}


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing sole heavy lease required')
    out = chain(a.output)
    need(out.is_relative_to(ROOT/'artifacts') and not out.exists(), 'Fresh ignored private output required')
    before = inventory(PACKAGE)
    need(len(before) == 511, 'Exact current511 matched package required')
    need(sha(AUTHORITY) == AUTHORITY_SHA and before == json.loads(AUTHORITY.read_bytes())['canonical511_RAW'],
         'Current matched511 must equal the actual accepted R3 source authority')
    metadata = json.loads((PACKAGE/'animation-actions.json').read_bytes())
    book = json.loads((PACKAGE/'ghost-pose-book.json').read_bytes())
    scene = PACKAGE/metadata['derivative_scene']
    need(Path(bpy.data.filepath).absolute() == scene.absolute() and sha(scene) == LIBRARY_SHA,
         'Open exact current saved ghost Action library')
    need(sha(KNEE_RECEIPT) == KNEE_SHA and sha(KNEE/'native-battle-context.json') == KNEE_CONTEXT_SHA,
         'Actual measured KneeBend boundary identity required')
    native = json.loads(KNEE_RECEIPT.read_bytes())
    need(native['passed'] and native['direct_KneeBend_boundary_before_Jump_call']['clock'] == 5
         and native['Jump_initializer_return']['clock'] == 0,
         'Exact direct-call LANDING5 -> Jump0 evidence required')
    out.mkdir(parents=True)
    started = time.monotonic()
    report = dict(schema=SCHEMA, passed=False, source_saved=False, canonical_changed=False,
        native_GPU_or_Man_or_gameplay_accepted=False, direct_boundary_not_last_visible=True,
        actual_boundary_SHA256=KNEE_SHA, source_before=before, phase='imports')
    protected = {str(KNEE_RECEIPT): KNEE_SHA, str(KNEE/'native-battle-context.json'): KNEE_CONTEXT_SHA,
                 str(AUTHORITY): AUTHORITY_SHA,
                 str(ROOT/'src/InputDelay.asm'): sha(ROOT/'src/InputDelay.asm'),
                 str(ROOT/'smashremix/src/InputDelay.asm'): sha(ROOT/'smashremix/src/InputDelay.asm')}
    helper_before = {}
    try:
        import numpy
        need(sys.version_info[:2] == (3, 13) and numpy.__version__ == '2.3.4'
             and Path(numpy.__file__).absolute().is_relative_to(Path(bpy.app.binary_path).absolute().parent),
             'Exact existing Blender-bundled Python3.13/NumPy2.3.4 required')
        report['dependency_context'] = dict(numpy_file=numpy.__file__, numpy_version=numpy.__version__,
            Python=list(sys.version_info[:3]), yaml=locked_pure_yaml(), whole_venv_site_packages_exposed=False)
        from scripts import build_gengar_ghost_animations as G
        from scripts import gengar_action_contract as AC
        from scripts import gengar_figatree_runtime as FR
        from scripts import gengar_runtime_layout as L
        from scripts.godzilla.motion_samples import sample16
        from scripts.gengar.audit_movement_transitions_v2 import typed_domain
        from scripts.gengar.audit_movement_transitions_v3 import geometry_api
        from scripts import preview_gengar_ghost_animations as Preview
        need(sha(ROOT/'scripts/preview_gengar_ghost_animations.py') == BASE_PREVIEW_SHA,
             'Exact tested local/native to Blender conversion required')
        helper_before = {str(Path(m.__file__).absolute()): sha(Path(m.__file__).absolute())
            for m in list(sys.modules.values()) if getattr(m, '__file__', None)
            and Path(m.__file__).absolute().is_relative_to(ROOT) and Path(m.__file__).suffix == '.py'
            and Path(m.__file__).is_file()}
        need(all(p in sys.path for p in ORIGINAL_SYS_PATH)
             and str(ROOT/'.venv/Lib/site-packages') not in sys.path,
             'Original Blender paths must remain; whole venv site-packages must stay unexposed')
        rig = bpy.data.objects['GengarRuntimeRig']
        need(len(rig.pose.bones) == 32 and 'GengarArticulated' in bpy.data.objects,
             'Actual selected mesh/native32 rig required')
        need(len(metadata['blender_actions']) == len(book['clips']) == 161,
             'Exact161 authored clip/Action bindings required')
        need(set(metadata['blender_actions'].values()) <= set(bpy.data.actions.keys()) and ACTION not in bpy.data.actions,
             'Complete actual saved source Actions required')
        old = {x.name: action_record(x) for x in bpy.data.actions}
        report.update(old_saved_Action_count=len(old), old_saved_Action_names=sorted(old),
                      old_named_authored_Action_count=161)
        control = context(rig)
        asset_sha = digest(assets(rig))
        original = bpy.data.actions[metadata['blender_actions']['HOVER_JUMP']]
        original_tail = tail_record(original)
        tail_source = {str(n/4): sample_source(rig, original, n/4) for n in range(16, 145)}
        restore(rig, control)
        need(digest(assets(rig)) == asset_sha, 'Original source sampling did not restore full control')
        stage = out/'Gengar'
        shutil.copytree(PACKAGE, stage)
        # In this private process only, bind actual generator read/write roots to
        # the exact private copy. Never call its globally writing main().
        AC.PACKAGE = stage
        AC.fighter.cache_clear()
        for name, value in dict(PACKAGE=stage, ANIMATIONS=stage/'animations',
                SOURCES=stage/'assets/animation_sources', LEDGER=stage/'animation-coverage.json',
                POSE_BOOK=stage/'ghost-pose-book.json').items():
            setattr(G, name, value)
        L.PACKAGE, L.CHARACTER, L.ANIMATIONS = stage, stage/'character.bin', stage/'animations'
        typed = typed_domain(AC.fighter())
        f = AC.fighter()
        detail = f.details['hi']
        geo, cache = AC.MF.decode_model(f, detail['joints'], detail['mobjs'],
            [(j.index, j.dl) for j in detail['joints'] if j.dl is not None])
        geometry_api(AC.MF, geo, cache)
        expected_counts = {int(k): v for k, v in L.CONTRACT['geometry']['expected_counts']['runtime_triangles_by_joint'].items() if int(k) != 15}
        need(len(geo.tris) == 1370 and dict(Counter(t.joint for t in geo.tris)) == expected_counts,
             'Exact default1370 movement geometry required; no tongue/cavity route substitution')
        geometry_digest = digest([(t.joint, t.corners, t.material, t.tile_ul, t.link) for t in geo.tris])
        need(geometry_digest == 'c7e0ccfcff4c5c085922c4815ad2a79ca734b37d55444bbd7791bc70e02236a9',
             'Actual previously reviewed movement geometry changed')
        bindings = G.installed_bindings()
        rows = [r for r in bindings if r['animation'] == 'HOVER_JUMP']
        need(len(bindings) == 229 and len(rows) == 2, 'Exact229 bindings / two Jump uses required')
        preserved = (G.SOURCES/'HOVER_JUMP.bin').read_bytes()
        art = json.loads((stage/'assets/animation-direction-sources.json').read_bytes())
        old_raw = (stage/'animations/HOVER_JUMP.bin').read_bytes()
        baseline, baseline_entry = G.build_clip('HOVER_JUMP', rows, preserved, art)
        need(baseline == old_raw, 'Fresh full HOVER_JUMP baseline must reproduce actual old RAW before authoring')
        landing = book['clips']['LANDING']
        p0 = G.pose_for_frame('LANDING', landing['family'],
            [(v['frame'], v['pose']) for v in landing['key_poses']], 5, landing['duration'], art)
        original_choreography = G.choreography
        def selected_choreography(stem, duration, **kwargs):
            keys = original_choreography(stem, duration, **kwargs)
            need(stem == 'HOVER_JUMP' and keys[0][0] == 0 and keys[1][0] == 4,
                 'Only one declared HOVER_JUMP control prefix is authorized')
            return [(0., p0), *keys[1:]]
        G.choreography = selected_choreography
        candidate, entry = G.build_clip('HOVER_JUMP', rows, preserved, art)
        G.choreography = original_choreography
        need(candidate != old_raw and entry['duration'] == 36 and entry['flags'] == 1 and not entry['loop'],
             'One finite36-frame native16 startup candidate required')
        character = (stage/'character.bin').read_bytes()
        old_p, old_links = AC.directory(old_raw)
        new_p, new_links = AC.directory(candidate)
        need(len(old_p) == len(new_p) == 33 and old_p[32] is None and new_p[32] is None
             and all(old_p[i] is not None and new_p[i] is not None for i in range(32))
             and AC.runtime_order(1) == tuple(range(4, 36)),
             'Exact actual32 live script domain required')
        quarter_checks = 0
        for j in range(32):
            slot = AC.model_slots(1)[j]
            oq, _ = sample16(old_raw, old_p[slot], 149, step=.25)
            nq, _ = sample16(candidate, new_p[slot], 149, step=.25)
            oi, _ = AC.FT.simulate16(old_raw, old_p[slot], 38)
            ni, _ = AC.FT.simulate16(candidate, new_p[slot], 38)
            need(oq[::4] == oi and nq[::4] == ni, 'Quarter reader integer parity differs on actual own scripts')
            need(oq[16:145] == nq[16:145], 'Native tail4..36 quarter values changed')
            quarter_checks += 129
        old_landing = FR.simulate((stage/'animations/LANDING.bin').read_bytes(), character, 5, 1)
        new_start = FR.simulate(candidate, character, 0, 1)
        need(all(old_landing['world'][j] == new_start['world'][j] for j in G.VISIBLE),
             'New start must reproduce all measured LANDING5 visible-chain matrices')
        observed = native['direct_KneeBend_boundary_before_Jump_call']['body32']
        for j in G.VISIBLE:
            expected = old_landing['values'][j]
            order = (3, 4, 5, 0, 1, 2, 6, 7, 8)
            factors = (512, 512, 512, 4, 4, 4, 4096, 4096, 4096)
            actual = [struct.unpack('>f', struct.pack('>I', w))[0] for w in observed[j]['TRS_words']]
            need([round(x*f) for x, f in zip(actual, factors)] ==
                 [round(expected[k]*f) for k, f in zip(order, factors)],
                 'Actual native direct boundary differs from source LANDING5 on a visible joint')
        def points(worlds):
            return [tuple(sum(worlds[c[0]][r][k]*c[1][k] for k in range(3))+worlds[c[0]][r][3]
                          for r in range(3)) for t in geo.tris for c in t.corners]
        def distance(a_, b_):
            values = [math.dist(x, y) for x, y in zip(points(a_), points(b_))]
            at = max(range(len(values)), key=values.__getitem__)
            return dict(maximum_vertex_model=values[at], triangle=at//3, corner=at%3,
                        owner=geo.tris[at//3].corners[at%3][0])
        old_start = FR.simulate(old_raw, character, 0, 1)['world']
        incoming = {}
        for clock in (4, 5):
            previous = FR.simulate((stage/'animations/LANDING.bin').read_bytes(), character, clock, 1)['world']
            incoming[str(clock)] = dict(old=distance(previous, old_start), candidate=distance(previous, new_start['world']))
            need(incoming[str(clock)]['candidate']['maximum_vertex_model'] <= incoming[str(clock)]['old']['maximum_vertex_model'],
                 'Candidate worsens an explicitly reviewed incoming LANDING4/5 model-space join')
        report.update(phase='editable_take', baseline_full_clip_RAW_exact=True,
            candidate_native16_SHA256=hashlib.sha256(candidate).hexdigest(),
            native_tail4_to36_exact_quarter_scalar_rows=quarter_checks,
            typed_descriptor_domain=typed, measured_start_visible_chain_matrices_exact=True,
            exact_default1370_geometry_SHA256=geometry_digest, incoming_LANDING4_and5_model_joins=incoming,
            source_controls_start=p0, old_saved_Action_count=len(old), old_named_authored_count=161)
        trial = original.copy()
        trial.name = ACTION
        trial.use_fake_user = True
        trial['binary_sha256'] = hashlib.sha256(candidate).hexdigest()
        trial['startup_source_layer'] = SCHEMA
        # Original tail points stay; only prefix points are reauthored. The
        # normal source library uses LINEAR quaternion/location/scale curves.
        need(all(k.interpolation == 'LINEAR' for c in curves(trial) for k in c.keyframe_points),
             'Exact existing linear saved Action contract required')
        for c in curves(trial):
            for k in list(c.keyframe_points):
                if k.co.x < 4:
                    c.keyframe_points.remove(k)
        for frame in range(4):
            rig.animation_data.action = None
            bpy.context.scene.frame_set(frame)
            value = FR.simulate(candidate, character, frame, 1)
            bones = Preview.set_pose(rig, value['world'], f'trial:{frame}', value['local'], value['values'])
            rig.animation_data.action = trial
            rig.animation_data.action_slot = trial.slots[0]
            for bone in bones.values():
                for channel in ('rotation_quaternion', 'location', 'scale'):
                    bone.keyframe_insert(channel, frame=frame, group=bone.name)
            rig.animation_data.action = None
        for c in curves(trial):
            tail = next(r for r in original_tail if (r['path'], r['index']) == (c.data_path, c.array_index))
            for k in c.keyframe_points:
                if k.co.x < 4:
                    k.interpolation = 'LINEAR'
                else:
                    saved = next(r for r in tail['keys'] if r['co'][0] == k.co.x)
                    k.handle_left_type, k.handle_right_type = saved['left_type'], saved['right_type']
                    k.handle_left, k.handle_right = saved['left'], saved['right']
                    k.interpolation, k.easing = saved['interpolation'], saved['easing']
        need(canonical(tail_record(trial)) == canonical(original_tail), 'Saved curve tail metadata4..36 changed')
        need(all(sample_source(rig, trial, n/4) == tail_source[str(n/4)] for n in range(16, 145)),
             'Actual saved-Action tail4..36 quarter poses changed')
        need(canonical({n: action_record(bpy.data.actions[n]) for n in old}) == canonical(old),
             'Original complete saved Action history changed')
        need(len(bpy.data.actions) == len(old)+1, 'Exactly one appended source Action required')
        source_prefix = {str(n/4): sample_source(rig, trial, n/4) for n in range(33)}
        restore(rig, control)
        need(digest(assets(rig)) == asset_sha, 'Actual selected assets/rig/materials/control changed')
        (stage/'animations/HOVER_JUMP.bin').write_bytes(candidate)
        book['clips']['HOVER_JUMP'] = entry
        (stage/'ghost-pose-book.json').write_text(json.dumps(book, indent=2)+'\n', encoding='utf-8')
        metadata['blender_actions']['HOVER_JUMP'] = ACTION
        metadata['startup_source_layer'] = SCHEMA
        save_versions = bpy.context.preferences.filepaths.save_version
        try:
            bpy.context.preferences.filepaths.save_version = 0
            bpy.ops.wm.save_as_mainfile(filepath=str(stage/metadata['derivative_scene']),
                                      check_existing=False, relative_remap=False)
        finally:
            bpy.context.preferences.filepaths.save_version = save_versions
        report['source_saved'] = True
        metadata['blender_library_sha256'] = sha(stage/metadata['derivative_scene'])
        (stage/'animation-actions.json').write_text(json.dumps(metadata, indent=2)+'\n', encoding='utf-8')
        bpy.ops.wm.open_mainfile(filepath=str(stage/metadata['derivative_scene']))
        rig = bpy.data.objects['GengarRuntimeRig']
        trial = bpy.data.actions[ACTION]
        need(canonical({n: action_record(bpy.data.actions[n]) for n in old}) == canonical(old),
             'Reload lost original saved Action history')
        need(len(bpy.data.actions) == len(old)+1, 'Reloaded source must retain exact old census plus one take')
        need(canonical(tail_record(trial)) == canonical(original_tail) and
             all(sample_source(rig, trial, n/4) == tail_source[str(n/4)] for n in range(16, 145)),
             'Reloaded saved tail metadata/quarter poses differ')
        need(all(sample_source(rig, trial, n/4) == source_prefix[str(n/4)] for n in range(33)),
             'Reloaded actual saved startup0..8 quarter poses differ')
        restore(rig, control)
        need(digest(assets(rig)) == asset_sha, 'Reloaded selected source assets/complete control differ')
        expected_changes = {metadata['derivative_scene'], 'animations/HOVER_JUMP.bin',
                            'ghost-pose-book.json', 'animation-actions.json'}
        after = inventory(stage)
        need(set(after) == set(before) and {n for n in before if after[n] != before[n]} == expected_changes,
             'Private matched package changed outside the four declared source/native roles')
        profile = dict(schema=SCHEMA, original511_RAW=before, candidate511_RAW=after,
            original_Action_digests={n: digest(r) for n, r in old.items()},
            original_Action_aggregate_SHA256=digest(old), trial_Action_record=action_record(trial),
            actual_saved_Action_count=len(bpy.data.actions), named_authored_Action_count=162,
            authored_native_clips=161, bindings=229, native_control_recipe=dict(first_pose=p0,
                rejoin_clock=4, base_generator_sha256=sha(ROOT/'scripts/build_gengar_ghost_animations.py')),
            editable_Action_is_separate_sparse_authority=True, actual_boundary_SHA256=KNEE_SHA,
            native_tail4_to36_quarters_exact=True, saved_tail4_to36_quarters_exact=True,
            all_other161_packets_RAW_exact=True, runtime_or_physics_or_model_changed=False,
            other160_authored_clips_and_retained_ARTICULATION_TEST_RAW_exact=True,
            native_or_visual_adoption_accepted=False)
        (stage/'jump_startup_source.json').write_text(json.dumps(profile, indent=2)+'\n', encoding='utf-8')
        (out/'source-quarter-observations.json').write_text(json.dumps(dict(
            schema='gengar-actual-saved-trial-Action-startup-quarter-observations-v1',
            source_prefix0_to8=source_prefix, saved_reloaded_exact=True,
            space='Actual source bone matrices/channels; not native TopN/facing/floor or draw'), indent=2)+'\n', encoding='utf-8')
        report.update(passed=True, phase='complete', source_reloaded=True,
            actual_saved_Action_count=len(bpy.data.actions), named_authored_Action_count=162,
            matched_private_files=inventory(stage), changed_preexisting_paths=sorted(expected_changes),
            source_profile_SHA256=sha(stage/'jump_startup_source.json'),
            source_scene_SHA256=metadata['blender_library_sha256'],
            all_original_Actions_and_assets_exact=True, visual_review_pending=True)
    except BaseException as e:
        report['error'] = dict(type=type(e).__name__, message=str(e))
        raise
    finally:
        checks = dict(canonical511_exact=inventory(PACKAGE) == before,
            native_evidence_and_InputDelay_exact=all(sha(Path(n)) == h for n, h in protected.items()),
            consumed_helpers_exact=all(sha(Path(n)) == h for n, h in helper_before.items()))
        report.update(protections=checks, passed=report['passed'] and all(checks.values()),
                      elapsed_seconds=time.monotonic()-started)
        (out/'jump-startup-study.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
        if 'error' not in report:
            need(all(checks.values()), 'Protected source/evidence/helper changed')


if __name__ == '__main__':
    main()
