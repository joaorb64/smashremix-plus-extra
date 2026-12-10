"""Owned107 export with explicit profile transport and the same movement-CUB opt-in.

No artifact/source-cache reads. Existing original65/entry writers stay intact.
The six rotation targets are derived afresh from actual selected source poses.
"""
import hashlib
import math

import bpy
import numpy as np
from mathutils import Euler, Matrix

from scripts.skellington import movement_rotation_cubic_v1 as C
from scripts.skellington import polish_airborne as AIR
from scripts.skellington_humanoid.profile import set_walk_animation_length
from scripts.skellington_humanoid.rig import runtime_world_matrices
from scripts.skellington_humanoid.bindings import OUTPUTS, build_model_data
from scripts.skellington_humanoid.export_model import export_model
from scripts.skellington_humanoid.export_animation import export_action
from scripts.skellington_humanoid.animation import decode_tracks, unpack_pose
from scripts.skellington.movement_owned_moves_v1 import build_move_data
from scripts.skellington.movement_owned_native_transport_v1 import carry_native_tracks
from scripts.skellington.shield_pose import build_shield_pose


def derive_targets(profile, rig, action, slot, reference):
    C.need(slot in C.DURATIONS and tuple(action.frame_range) == (0., float(C.DURATIONS[slot])),
           'Actual unchanged source-clock role required')
    joints = profile['joints']
    C.need(len(joints) == 26 and [(j['index'],j['name']) for j in joints if j['index'] in (5,6,11,12)] ==
        [(5,'forearm.L'),(6,'hand.L'),(11,'forearm.R'),(12,'hand.R')], 'Actual measured rig identities required')
    linear = decode_tracks(reference,26)
    conversion = Matrix(profile['authoring_to_runtime']).to_4x4()
    inverse = conversion.inverted()
    bind = runtime_world_matrices(profile)
    rest_inverse = [rig.data.bones[j['name']].matrix_local.inverted() for j in joints]
    targets = {i:[] for i in C.ROTATIONS[slot]}
    minimum_cosine = 1.
    maximum_reconstruction = 0.
    for q in range(4*C.DURATIONS[slot]+1):
        AIR._sample(rig,action,q/4)
        evaluated = rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
        world = [conversion@(evaluated.pose.bones[j['name']].matrix@rest_inverse[j['index']])
                 @inverse@bind[j['index']] for j in joints]
        for i in targets:
            parent = joints[i]['parent']
            local = world[i] if parent is None else world[parent].inverted()@world[i]
            reference_angles = Euler(unpack_pose(linear[i].sample(q/4))[:3],'XYZ')
            angles = local.to_euler('XYZ',reference_angles)
            t,r,s = local.decompose()
            rebuilt = Matrix.LocRotScale(t,angles.to_quaternion(),s)
            error = float(max(abs(rebuilt[a][b]-local[a][b]) for a in range(4) for b in range(4)))
            maximum_reconstruction = max(maximum_reconstruction,error)
            minimum_cosine = min(minimum_cosine,abs(math.cos(float(angles.y))))
            C.need(error <= 2e-4 and all(math.isfinite(float(v)) for v in angles),
                   'Existing source TRS reconstruction/no-shear bound retained')
            C.need(abs(math.cos(float(angles.y))) > 1e-8,'Genuine nativeXYZ singularity requires separate review')
            targets[i].append([float(v) for v in angles])
    digest = hashlib.sha256()
    for i in sorted(targets):
        digest.update(np.asarray(targets[i],dtype='>f8').tobytes())
    return targets,dict(source_quarters=4*C.DURATIONS[slot]+1,
        selected_joint_scripts=list(C.ROTATIONS[slot]),target_BE_float64_sha256=digest.hexdigest(),
        minimum_absolute_cos_Y=minimum_cosine,maximum_source_TRS_reconstruction_residual=maximum_reconstruction,
        targets_from_actual_owned_scene=True,ignored_pose_archive_used=False)


def export_all(profile, rig, bindings, donor, *, enable_movement_codec=False):
    main,model,model_report = export_model(profile,rig,(donor/'main.bin').read_bytes(),(donor/'character.bin').read_bytes())
    C.need(len(model) <= 256000,'Original character model working budget retained')
    files,reports = {'main.bin':main,'character.bin':model},{}
    for slot,binding in bindings.items():
        action = bpy.data.actions[binding['action']]
        timing = {k:binding[k] for k in ('start','end','duration_ticks') if k in binding}
        data,report = export_action(profile,rig,action,loop=binding['loop'],**timing)
        data,report = carry_native_tracks(data,report,slot,donor,profile)
        markers = [(m.name,m.frame) for m in action.pose_markers]
        C.need(len(dict(markers)) == len(markers),'Duplicate source marker refused')
        report['markers'] = dict(markers)
        files['animations/'+slot+'.bin'],reports[slot] = data,report
    files['main.bin'] = set_walk_animation_length(files['main.bin'],profile,reports['WALK']['duration_ticks'])
    files['main.bin'],files['shield_pose.bin'],shield = build_shield_pose(profile,donor,files['animations/SHIELD.bin'],files['main.bin'])
    model_report['main_sha256'] = hashlib.sha256(files['main.bin']).hexdigest()
    files['model_data.asm'] = build_model_data(profile,model_report)
    files['moves_data.asm'] = build_move_data(reports,model_report,profile)
    C.need(set(files) == set(OUTPUTS),'Complete original68 resource output domain required')
    linear_RAW = {name:hashlib.sha256(raw).hexdigest() for name,raw in files.items()}
    if enable_movement_codec:
        C.need(len(bpy.data.actions) == 70 and len(bindings) == 63,'Explicit selected source70/63 movement layer required')
        for slot in C.DURATIONS:
            reference = files['animations/'+slot+'.bin']
            if not C.ROTATIONS[slot]:
                C.validate(slot,reference,reference)
                continue
            action = bpy.data.actions[bindings[slot]['action']]
            binding = bindings[slot]
            C.need(binding['loop'] is False,'Finite selected movement take required')
            targets,provenance = derive_targets(profile,rig,action,slot,reference)
            data,codec = C.build(slot,reference,targets)
            files['animations/'+slot+'.bin'] = data
            reports[slot] = dict(reports[slot],bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),
                movement_rotation_codec=dict(schema='skellington-six-finite-rotation-native16-v1',
                    native_flags=1,base_linear_sha256=linear_RAW['animations/'+slot+'.bin'],
                    value_and_rate_scale=512,profile=codec,**provenance))
    return files,reports,model_report,shield,linear_RAW
