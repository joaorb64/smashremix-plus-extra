"""Original Gyarados Idle/slither defaults and source-only study support.

All design rotations use the actual source vertical, around measured source
pivots. No donor animation, native root/helper ABI, speed or callbacks implied.
"""
import hashlib
import json
import math
from pathlib import Path

SOURCE = '92dc295b75c3e665ff9613316b525c9e7a87fd37811741c296eae619662e12df'
RECOVERY = '8dc4baf86e41eeb2e07fe35b8c1143ea21d3fa4aa85f27493c07109503f5e29b'
PLAN = 'c2a1c068335d9161fe48ea4f6965d32edae09b73a3e7720c6434801ec224459c'
INVENTORY = 'f226997f3842b2f90f3479449c72492a93f371802c0dd0f666923bf700417f79'
CLIPS = {'IDLE': dict(duration=96, loop=True), 'WALK': dict(duration=64, loop=True)}
SUBJECTS = {
    'soft62': dict(rig='Gyarados_MotionSoft62StudyRig', mesh='Gyarados_MotionSoft62Study'),
    'rigid33': dict(rig='Gyarados_MotionRigid33StudyRig', mesh='Gyarados_MotionRigid33Study')}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def need(value, message):
    if not value:
        raise ValueError(message)


def action_name(subject, slot):
    return 'GYARADOS_' + subject.upper() + '_' + slot + '_SOURCE_V1'


def angles(slot, tick):
    """Source-Z yaw only, so full source belly heights stay invariant.

    Both loops share the supplied neutral pose at0/EOF. The spatial phase
    offset is subtracted, preserving the cyclic derivative without an EOF hold.
    """
    phase = 2 * math.pi * (tick % CLIPS[slot]['duration']) / CLIPS[slot]['duration']
    tail, spine, feeler = (.006, .003, .002) if slot == 'IDLE' else (.025, .012, .006)
    result = {}
    for i in range(1, 10):
        offset = .58 * i
        result['Tail' + str(i)] = tail * (math.sin(phase - offset) + math.sin(offset))
    for i in range(1, 6):
        offset = .45 * i
        result['Spine' + str(i)] = -spine * (math.sin(phase + offset) - math.sin(offset))
    result['Head'] = -.003 * math.sin(phase)
    for side, sign in [('L', 1), ('R', -1)]:
        for i in range(1, 7):
            offset = .6 * i
            result[side + 'FeelerA' + str(i)] = sign * feeler * (math.sin(phase - offset) + math.sin(offset))
    return result


def curves(action):
    return list(action.fcurves) if action.is_action_legacy else [c for layer in action.layers
        for strip in layer.strips for bag in strip.channelbags for c in bag.fcurves]


def actions_record(bpy):
    return {a.name: digest(dict(curves=[(c.data_path, c.array_index,
        [(list(k.co), k.interpolation) for k in c.keyframe_points]) for c in curves(a)],
        markers=[(m.name, m.frame) for m in a.pose_markers])) for a in bpy.data.actions}


def assign(bpy, subject, slot):
    rig = bpy.data.objects[SUBJECTS[subject]['rig']]
    rig.animation_data_create()
    rig.animation_data.action = bpy.data.actions[action_name(subject, slot)]
    if rig.animation_data.action.slots:
        rig.animation_data.action_slot = rig.animation_data.action.slots[0]
    return rig


def vertices(bpy, actor):
    evaluated = actor.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = evaluated.to_mesh()
    try:
        need(len(mesh.vertices) == 2940 and len(mesh.polygons) == 5598,
             'Actual full source2940 vertices/5598 faces required')
        return [list(evaluated.matrix_world @ v.co) for v in mesh.vertices]
    finally:
        evaluated.to_mesh_clear()


def image_records(bpy):
    return {im.name: hashlib.sha256(bytes(im.packed_file.data)).hexdigest()
        for im in bpy.data.images if im.packed_file}


def original_records(bpy):
    from scripts.gyarados.recover_source_rig import mesh_record, bone_record
    return {label: dict(mesh=mesh_record(bpy.data.objects[mesh]), bones=bone_record(bpy.data.objects[rig]),
        rig_world=[list(r) for r in bpy.data.objects[rig].matrix_world],
        basis={b.name: [list(r) for r in b.matrix_basis] for b in bpy.data.objects[rig].pose.bones})
        for label, mesh, rig in [('source62', 'GyaradosM', 'Armature'),
            ('provisional33', 'Gyarados_Rigid33Study', 'Gyarados_Runtime33Study')]}


def verify_source(bpy, recovery, plan):
    need(recovery['pass_all'] and recovery['source_recovery_only'] and not recovery['native_compatibility_accepted'] and
         recovery['original_FBX_bones'] == 62 and recovery['original_weighted_joints'] == 40 and
         recovery['source_faces'] == 5598 and plan['proposed_body_joints'] == 33,
         'Actual selected original62/40/full5598 and separate provisional33 required')
    need(len(bpy.data.objects['Armature'].data.bones) == 62 and
         len(bpy.data.objects['Gyarados_Runtime33Study'].data.bones) == 33,
         'Actual source ancestry/bone counts changed')
    pixels = {**recovery['packed_original_PNGs'], **recovery['packed_shiny_PNGs']}
    need(all(image_records(bpy).get(name) == h for name, h in pixels.items()), 'Original packed normal/shiny bytes changed')


