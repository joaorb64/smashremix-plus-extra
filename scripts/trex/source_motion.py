"""Selected Mech Alpha43 source controls; no native fighter assumptions."""
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
SOURCE_SHA = 'd429d315448d857fe2623502422f8494e4f9a3ac133efe73729e049724e14863'
SOURCE_PROOF = '7ac7f8c0c456693ffe4fd28bc00d53e1927f7938bd028d6b5ddc467a21105cf8'
BENCHMARK = '3cd25f6d7679f8036082e3d9cdbadca1777f4c6132768332642e0dcb823fde71'
LEDGER = '60d01b5d9008632102c27c83b5a8505ce8aafebd2b17b879256d75db4af63b78'
SOURCE_REVIEW = 'abfe8f28de3db2284647cbf8fdc426e6360b3117e9e5cdc7afde093b4dc46e9e'
SPECS = {'IDLE': dict(action='TREX_IDLE_SOURCE43', duration=120, loop=True),
         'FIVE_GUN': dict(action='TREX_FIVE_GUN_SOURCE43', duration=96, loop=False, return_tick=80)}
SHOTS = {'Left rotary': [18, 26, 34, 42, 50, 58], 'Right rotary': [21, 29, 37, 45, 53, 61],
         'forehead': [20, 36, 52], 'left flank': [22, 38, 54], 'right flank': [24, 40, 56]}
MERGES = {'Bone_34': 'Bone_32', 'Bone_35': 'Bone_33',
          'TrexRotaryL_Mount': 'Bone_9', 'TrexRotaryR_Mount': 'Bone_9'}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def need(value, message):
    if not value:
        raise ValueError(message)


def curves(action):
    if action.is_action_legacy:
        return list(action.fcurves)
    return [curve for layer in action.layers for strip in layer.strips for bag in strip.channelbags for curve in bag.fcurves]


def action_fingerprint(action):
    return digest(dict(curves=[(c.data_path, c.array_index, c.extrapolation,
        [(list(k.co), list(k.handle_left), list(k.handle_right), k.interpolation) for k in c.keyframe_points]) for c in curves(action)],
        markers=[(m.name, m.frame) for m in action.pose_markers], fake_user=action.use_fake_user))


def assets():
    import bpy
    from scripts.trex.rig_armed_source import mesh_fingerprint
    materials = {}
    for material in bpy.data.materials:
        nodes, links = [], []
        if material.node_tree:
            for node in material.node_tree.nodes:
                sockets = []
                for socket in node.inputs:
                    value = getattr(socket, 'default_value', None)
                    if hasattr(value, '__iter__') and not isinstance(value, str):
                        value = tuple(value)
                    sockets.append((socket.name, str(value)))
                nodes.append((node.name, node.type, getattr(getattr(node, 'image', None), 'name', None), sockets))
            links = [(l.from_node.name, l.from_socket.name, l.to_node.name, l.to_socket.name) for l in material.node_tree.links]
        materials[material.name] = digest((tuple(material.diffuse_color), nodes, links))
    return dict(meshes={o.name: dict(mesh=mesh_fingerprint(o),
        weights=[[(o.vertex_groups[g.group].name, g.weight) for g in v.groups] for v in o.data.vertices],
        modifiers=[(m.type, m.object.name if m.type == 'ARMATURE' and m.object else None) for m in o.modifiers])
        for o in bpy.data.objects if o.type == 'MESH'},
        rigs={o.name: dict(world=[list(r) for r in o.matrix_world],
            bones={b.name: dict(parent=b.parent.name if b.parent else None, matrix=[list(r) for r in b.matrix_local]) for b in o.data.bones})
            for o in bpy.data.objects if o.type == 'ARMATURE'},
        materials=materials,
        images={i.name: hashlib.sha256(bytes(i.packed_file.data)).hexdigest() for i in bpy.data.images if i.packed_file})


def baseline(source_dir, benchmark_dir):
    proof, bench = read(source_dir / 'source-rig.json'), read(benchmark_dir / 'native33-feasibility.json')
    need(sha(source_dir / 'source-rig.json') == SOURCE_PROOF and proof['pass_all'] and sha(proof['candidate']) == SOURCE_SHA and
         sha(source_dir / 'root-source-visual-review-v1.json') == SOURCE_REVIEW and sha(benchmark_dir / 'native33-feasibility.json') == BENCHMARK,
         'Actual selected/reviewed source43 and original negative139 benchmark required')
    need(bench['diagnosis_completed'] and not bench['within_native2_bound'] and bench['source_pose_probes'] == 139 and
         sha(bench['original35_owner_and_weight_maps_preserved']) == LEDGER,
         'Preserve actual rejected original35/proposed31 benchmark; do not relabel it')
    need(all(sha(p) == h for p, h in proof['original_files'].items()), 'Original selected source files changed')
    return proof, bench, read(bench['original35_owner_and_weight_maps_preserved'])


class SourceScene:
    def __init__(self, proof, bench, ledger):
        import bpy
        from mathutils import Vector
        self.proof, self.bench, self.ledger = proof, bench, ledger
        self.rig = bpy.data.objects['TrexAuthoringRig43']
        self.actors = {o.name: o for o in bpy.context.scene.objects if o.type == 'MESH' and not o.hide_render}
        need(len(self.rig.data.bones) == 43 and sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in self.actors.values()) == 2526,
             'All43 source bones/2526 visible triangles/five guns required')
        need(len(ledger) == 1388 and set(self.actors) == {r['object'] for r in ledger}, 'Complete actual37-mesh/1388-vertex source ledger required')
        self.rest = {b.name: np.asarray(b.matrix_local) for b in self.rig.data.bones}
        self.inverse = {n: np.linalg.inv(m) for n, m in self.rest.items()}
        self.rig_world = np.asarray(self.rig.matrix_world)
        self.inverse_rig_world = np.linalg.inv(self.rig_world)
        self.bind = np.asarray([r['original_world_point'] for r in ledger])
        positive = set()
        for row in ledger:
            obj = self.actors[row['object']]
            actual = [(obj.vertex_groups[g.group].name, float(g.weight)) for g in obj.data.vertices[row['vertex']].groups if g.weight > 1e-6]
            total = sum(v for n, v in actual)
            actual = [(n, v / total) for n, v in actual]
            need(actual == [tuple(v) for v in row['original_weights']], 'Exact original full blended skin/ledger changed')
            positive.update(n for n, w in actual)
        need(len(positive) == 35 and {'TrexRotaryL_Spin', 'TrexRotaryR_Spin'} <= positive, 'All35 weighted roles and independent rotary owners required')
        self.positive = positive
        self.scale = bench['native_units_per_source_unit']
        body = bpy.data.objects['TrexRetainedSourceBody1614']
        reference = bpy.data.objects['TrexCompleteOriginalReference1650']
        original_to_visible = {old: i for i, old in enumerate(proof['retained_source_vertex_indices'])}
        self.muzzles = {}
        self.axes = {}
        for label, row in proof['actual_five_muzzles'].items():
            forward = Vector(row['forward_axis']).normalized()
            if 'component_original_faces' in row:
                ids = sorted({v for f in row['component_original_faces'] for v in reference.data.polygons[f].vertices})
                points = {i: reference.matrix_world @ reference.data.vertices[i].co for i in ids}
                front, back = max(p.dot(forward) for p in points.values()), min(p.dot(forward) for p in points.values())
                ends = [[(body.name, original_to_visible[i]) for i, p in points.items() if abs(p.dot(forward) - plane) <= 2e-5] for plane in (front, back)]
            else:
                side = label.split()[0]
                ends = []
                for token, extreme in ((' bore ', max), (' barrel ', min)):
                    rows = [(o.name, v.index, o.matrix_world @ v.co) for o in self.actors.values()
                            if o.name.startswith(side + token) for v in o.data.vertices]
                    plane = extreme(p.dot(forward) for name, i, p in rows)
                    ends.append([(name, i) for name, i, p in rows if abs(p.dot(forward) - plane) <= 1e-6])
                bone = self.rig.data.bones[row['source_bone']]
                axis = (self.rig.matrix_world @ bone.matrix_local).to_3x3().inverted() @ forward
                axis.normalize()
                self.axes[row['source_bone']] = tuple(axis)
            need(all(ends), 'Both actual muzzle/breech physical planes required: ' + label)
            self.muzzles[label] = dict(front=ends[0], back=ends[1], source_bone=row['source_bone'])
        self.support = {}
        for side, roles in {'left': {'Bone_14', 'Bone_19', 'Bone_27'}, 'right': {'Bone_15', 'Bone_23', 'Bone_29'}}.items():
            choices = [i for i, r in enumerate(ledger) if sum(w for n, w in r['original_weights'] if n in roles) >= .5]
            need(bool(choices), 'Actual own foot support vertices missing')
            bottom = float(self.bind[choices, 2].min())
            self.support[side] = [i for i in choices if self.bind[i, 2] <= bottom + .01]

    def cloud(self):
        import bpy
        graph = bpy.context.evaluated_depsgraph_get()
        evaluated = {}
        for name, obj in self.actors.items():
            actor = obj.evaluated_get(graph)
            mesh = actor.to_mesh()
            try:
                evaluated[name] = np.asarray([list(actor.matrix_world @ v.co) for v in mesh.vertices])
            finally:
                actor.to_mesh_clear()
        return np.asarray([evaluated[r['object']][r['vertex']] for r in self.ledger]), evaluated

    def muzzle_points(self, evaluated):
        result = {}
        for label, row in self.muzzles.items():
            front, back = [np.mean([evaluated[n][i] for n, i in row[end]], axis=0) for end in ('front', 'back')]
            direction = front - back
            need(np.linalg.norm(direction) > .001, 'Measured physical barrel length collapsed')
            result[label] = dict(position=front.tolist(), forward=(direction / np.linalg.norm(direction)).tolist())
        return result


def smooth(value):
    x = max(0., min(1., value))
    return x * x * x * (10 + x * (-15 + 6 * x))


def recoil(tick, shots):
    return sum(math.sin(math.pi * (tick - shot) / 6) ** 2 for shot in shots if 0 <= tick - shot <= 6)


def apply_design(scene, slot, tick):
    from mathutils import Quaternion, Vector
    rig = scene.rig
    for bone in rig.pose.bones:
        bone.rotation_mode = 'QUATERNION'
        bone.location = (0, 0, 0)
        bone.rotation_quaternion = (1, 0, 0, 0)
        bone.scale = (1, 1, 1)
    def translate(name, world_vector):
        bone = rig.data.bones[name]
        axis = (rig.matrix_world @ bone.matrix_local).to_3x3().inverted() @ Vector(world_vector)
        rig.pose.bones[name].location = axis
    def rotate(name, world_axis, angle):
        axis = (rig.matrix_world @ rig.data.bones[name].matrix_local).to_3x3().inverted() @ Vector(world_axis)
        rig.pose.bones[name].rotation_quaternion = Quaternion(axis.normalized(), angle)
    if slot == 'IDLE':
        if tick in (0, 120):
            return
        wave = math.sin(2 * math.pi * tick / 120)
        translate('Bone_9', (0., 0., .0018 * wave))
        rotate('Bone_20', (1, 0, 0), math.radians(.12) * wave)
        rotate('Bone_8', (0, 0, 1), math.radians(.08) * wave)
    else:
        if tick <= 0 or tick >= 80:
            return
        envelope = smooth(tick / 12) * (1 - smooth((tick - 64) / 16))
        translate('Bone_9', (0., .0015 * envelope, 0.))
        rotate('Bone_9', (1, 0, 0), math.radians(.25) * envelope)
        for label, row in scene.proof['actual_five_muzzles'].items():
            name = ('TrexRotaryL_Mount' if label == 'Left rotary' else 'TrexRotaryR_Mount' if label == 'Right rotary' else row['source_bone'])
            translate(name, (0., .002 * recoil(tick, SHOTS[label]), 0.))
        for name, turns in (('TrexRotaryL_Spin', 6), ('TrexRotaryR_Spin', -4)):
            angle = 2 * math.pi * turns * smooth((tick - 8) / 72)
            rig.pose.bones[name].rotation_quaternion = Quaternion(Vector(scene.axes[name]), angle)
