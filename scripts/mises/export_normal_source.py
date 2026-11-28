"""Regenerate all17 Mises clips/core and validate all1267 final source quarters.

Runs in Blender through the existing resource lease. The complete41 template is
either the reviewed first composition or the installed canonical package. No
ignored study/NPZ/native log is needed for canonical-only regeneration: authored
source25, original profile and compact approved own11-box source data suffice.
"""
import argparse
import json
import math
import os
from pathlib import Path
import struct
import sys

import bpy
import numpy as np
from mathutils import Matrix, Euler

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import figatree as FT
import gamedata as GD
from scripts.mises.source_contract import PACKAGE, sha, scene_fingerprint, action_fingerprint, actual_book_contract
from scripts.mises.normal_layer import (CHANGED_OLD, ALL_CLIPS, NEW_CLIPS, CROUCH, baseline, history, digest,
    need, json_bytes, main_asm, native_bindings, move_data, normal_contract, source_main, validate_stage)
from scripts.mises.attack_data import ATTACKS
from scripts.mises.signature_data import SLOTS
from scripts.mises.cubic_interval import BITS, fit_rates, encode_interval
from scripts.mises.audit_attack_source_v2 import hurtbox_distance
from scripts.mises.witness_cubic_interval import world
from scripts.godzilla.motion_samples import sample16
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.blitz_humanoid.export_model import export_model
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose, serialize_tracks


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole heavy lease required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--template', type=Path, required=True)
    p.add_argument('--record-sha256', required=True)
    p.add_argument('--donor-dir', type=Path, required=True)
    p.add_argument('--output-dir', type=Path, required=True)
    p.add_argument('--receipt', type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    template, output, receipt = a.template.resolve(), a.output_dir.resolve(), a.receipt.resolve()
    _, record = validate_stage(template, a.record_sha256)
    original, _ = baseline(record)
    source = Path(bpy.data.filepath).resolve()
    need(sha(source) == record['actual_source25_sha256'] and len(bpy.data.actions) == 25 and
         scene_fingerprint() == record['preserved_assets'] and
         all(action_fingerprint(bpy.data.actions[n]) == h for n, h in record['preserved24_actions'].items()),
         'Exact actual saved25 and protected24/body/book/rig required')
    need(not output.exists() and not receipt.exists() and output != receipt and PACKAGE.resolve() not in output.parents and
         PACKAGE.resolve() not in receipt.parents and output not in receipt.parents and template not in receipt.parents,
         'Fresh separate complete41 output/receipt outside canonical package required')
    profile = load_profile(PACKAGE / 'profile.json')
    need(sha(PACKAGE / 'profile.json') == original['profile.json'], 'Exact original own profile required')
    rig, scene = bpy.data.objects['HumanoidRig'], bpy.context.scene
    old_main, model, _ = export_model(profile, rig, (a.donor_dir / 'main.bin').read_bytes(),
                                    (a.donor_dir / 'character.bin').read_bytes())
    need(digest(old_main) == original['main.bin'] and digest(model) == original['character.bin'],
         'Actual source must regenerate the original native body/Main before own descriptor overlay')
    main_data = source_main(old_main, profile, record['own11_source_boxes'])
    need(digest(main_data) == record['payload39_RAW']['main.bin'], 'Actual approved own11-box source changed')
    book = actual_book_contract(profile, model)
    need(json.loads(json.dumps(book, allow_nan=False)) == record['actual_book'],
         'Actual full48-face held book/defaultSize/physical sphere changed')
    bindings = record['actual17_bindings']
    conversion = Matrix(profile['authoring_to_runtime']).to_4x4()
    inverse = conversion.inverted()
    bind = runtime_world_matrices(profile)
    rest = [rig.data.bones[j['name']].matrix_local.inverted() for j in profile['joints']]
    mapping, by_object = [], {}
    owners_by_name = {j['name']: j['index'] for j in profile['joints']}
    for obj in scene.objects:
        if obj.type != 'MESH':
            continue
        for v in obj.data.vertices:
            weights = [(obj.vertex_groups[g.group].name, g.weight) for g in v.groups if g.weight > 1e-6]
            need(len(weights) == 1 and weights[0][1] == 1., 'Actual original rigid own source ownership required')
            owner = owners_by_name[weights[0][0]]
            point = np.asarray(bind[owner].inverted() @ conversion @ obj.matrix_world @ v.co)
            by_object.setdefault(obj.name, []).append(len(mapping))
            mapping.append((obj.name, v.index, owner, point))
    need(len(mapping) == 723 and max(r[2] for r in mapping) < 25, 'Complete own723 ordinary25 source vertices required')
    owner_ids = np.array([r[2] for r in mapping])
    points = np.array([r[3] for r in mapping])
    rounded = np.rint(points)
    body_ids = np.array([i for i, r in enumerate(mapping) if r[0] != book['source_object']])
    book_ids = np.array(by_object[book['source_object']])
    feet = np.array([i for i, r in enumerate(mapping) if profile['joints'][r[2]]['name'] in ('foot.L', 'foot.R')])
    size = book['actual_default_size']
    need(size == struct.unpack_from('>f', main_data, profile['engine']['attribute_offset'])[0], 'Actual Size unchanged')

    def select(name):
        rig.animation_data.action = None
        for bone in rig.pose.bones:
            bone.matrix_basis = Matrix.Identity(4)
        action = bpy.data.actions[name]
        rig.animation_data.action = action
        rig.animation_data.action_slot = action.slots[0]
        return action

    def source_sample(frame, reference):
        scene.frame_set(math.floor(frame), subframe=frame % 1)
        graph = bpy.context.evaluated_depsgraph_get()
        evaluated = rig.evaluated_get(graph)
        true = [conversion @ evaluated.pose.bones[j['name']].matrix @ rest[j['index']] @ inverse @ bind[j['index']]
                for j in profile['joints']]
        values = []
        for joint in profile['joints']:
            i, parent = joint['index'], joint['parent']
            local = true[i] if parent is None else true[parent].inverted() @ true[i]
            ref = unpack_pose(reference[i].sample(frame))
            angle = local.to_euler('XYZ', Euler(ref[:3], 'XYZ'))
            values.append([*angle, *local.translation, *local.to_scale()])
        objects = {}
        for name in by_object:
            obj = bpy.data.objects[name].evaluated_get(graph)
            mesh = obj.to_mesh()
            try:
                objects[name] = np.array([tuple(size * (conversion @ obj.matrix_world @ v.co)) for v in mesh.vertices])
            finally:
                obj.to_mesh_clear()
        skin = np.array([objects[n][i] for n, i, owner, point in mapping])
        return np.asarray(values), skin, np.asarray(true)

    def transform(local_points, pose):
        matrices = np.asarray(pose)[owner_ids]
        return size * (np.einsum('nij,nj->ni', matrices[:, :3, :3], local_points) + matrices[:, :3, 3])

    output_data = {n: (template / n).read_bytes() for n in original if n not in CHANGED_OLD}
    output_data.update({'character.bin': model, 'main.bin': main_data, 'mises.blend': source.read_bytes(),
        'main.asm': (template / 'main.asm').read_bytes(), 'MisesNormals.asm': native_bindings(),
        'animation_sources.json': json_bytes(bindings)})
    # Reconstruct the additive ASM from its exact original body as well.
    new_asm = output_data['main.asm']
    newline = b'\r\n' if b'\r\n' in new_asm else b'\n'
    include = b'include "./MisesNormals.asm"' + newline
    need(new_asm.count(include) == 1, 'Exactly one additive normal include required')
    original_asm = new_asm.replace(include, b'')
    need(digest(original_asm) == original['main.asm'] and main_asm(original_asm) == new_asm,
         'Original main.asm outside exact include must remain RAW')
    linear, native_values, reports = {}, {}, {}
    for slot in ALL_CLIPS:
        action = select(bindings[slot]['action'])
        binary, exported = export_action(profile, rig, action, loop=bindings[slot]['loop'])
        linear[slot] = decode_tracks(binary, 26)
        if slot in SLOTS:
            need(digest(binary) == original['animations/' + slot + '.bin'], 'Original7 source/native reproduction changed: ' + slot)
            output_data['animations/' + slot + '.bin'] = binary
            continue
        duration = exported['duration_ticks']
        select(bindings[slot]['action'])
        if slot in ATTACKS:
            desired = np.array([source_sample(q / 4, linear[slot])[0] for q in range(duration * 4 + 1)])
            fixed = np.array([[linear[slot][j].sample(t) for j in range(26)] for t in range(duration + 1)])
            scripts = {}
            for j in range(26):
                segments = []
                for t in range(duration):
                    interval = encode_interval(fixed[t:t + 2, j], fit_rates(desired[t * 4:t * 4 + 5, j], fixed[t:t + 2, j]))
                    if not segments:
                        segments.append(interval[:20])
                    segments.append(interval[20:80])
                script = b''.join(segments) + b'\0\0'
                scripts[j] = script + bytes(-len(script) % 4)
            binary = serialize_tracks(scripts, 26)
            values = np.empty((duration * 4 + 1, 26, 9))
            for j in range(26):
                pointer = (int.from_bytes(binary[j * 4:j * 4 + 4], 'big') & 65535) * 4
                parsed, end = sample16(binary, pointer, duration * 4 + 1, step=.25)
                integer, integer_end = FT.simulate16(binary, pointer, duration + 1)
                need(end == duration * 4 and integer_end == duration, 'Finite native END clock changed')
                values[:, j] = [[row[b] for b in BITS] for row in parsed]
                need(np.array_equal(np.array([[row[b] for b in BITS] for row in integer]),
                                    np.array([unpack_pose(v[j]) for v in fixed])), 'Every original packed integer endpoint must stay exact')
            native_values[slot] = values
            reports[slot] = dict(duration_ticks=duration, source_fps=60, loop=False,
                                 markers={m.name: m.frame for m in action.pose_markers})
        else:
            need(slot in CROUCH, 'Only exact17 supported slots accepted')
            native_values[slot] = np.array([[unpack_pose(linear[slot][j].sample(q / 4)) for j in range(26)]
                                           for q in range(duration * 4 + 1)])
        need(digest(binary) == record['payload39_RAW']['animations/' + slot + '.bin'],
             'Actual source no longer reproduces the accepted matched packet: ' + slot)
        output_data['animations/' + slot + '.bin'] = binary
    output_data['normal_data.asm'] = move_data(reports, book)
    output_data['normal-contract.json'] = json_bytes(normal_contract(reports, book))
    boxes = GD.read_hurtboxes(main_data, profile['engine']['attribute_offset'])
    select(bindings['IDLE']['action'])
    _, idle, true_idle = source_sample(0, linear['IDLE'])
    idle_pose = world(np.array([unpack_pose(linear['IDLE'][j].sample(0)) for j in range(26)]), profile)
    packed_idle = transform(rounded, idle_pose)
    idle_floor = float(idle[:, 1].min())
    maximum = dict(source_packed=0., codec=0., source_foot=0., packed_foot=0., body_gap=0.)
    minimum = dict(floor=0., active_book_margin=float('inf'))
    count = 0

    def audit(skin, true, pose, slot, frame):
        nonlocal count
        packed, unrounded = transform(rounded, pose), transform(points, pose)
        observations = dict(source_packed=float(np.linalg.norm(skin - packed, axis=1).max()),
            codec=float(np.linalg.norm(transform(points, true) - unrounded, axis=1).max()),
            source_foot=float(np.linalg.norm(skin[feet] - idle[feet], axis=1).max()),
            packed_foot=float(np.linalg.norm(packed[feet] - packed_idle[feet], axis=1).max()),
            body_gap=max(float(hurtbox_distance(cloud[body_ids], pose, boxes, size).max()) for cloud in (skin, packed)))
        floor = min(float(skin[:, 1].min() - idle_floor), float(packed[:, 1].min() - packed_idle[:, 1].min()))
        need(all(v <= 2 for v in observations.values()) and floor >= -2,
             'Unchanged complete source/native/foot/floor/body bounds failed: ' + str((slot, frame, observations, floor)))
        if slot in ATTACKS and ATTACKS[slot]['on'] <= frame < ATTACKS[slot]['off']:
            hand = pose[book['joint_index']]
            center = size * (hand[:3, :3] @ np.array(book['hitbox_center']) + hand[:3, 3])
            margin = min(float(book['hitbox_radius'] - np.linalg.norm(cloud[book_ids] - center, axis=1).max()) for cloud in (skin, packed))
            need(margin >= 0, 'Actual whole book must remain within its physical native sphere')
            minimum['active_book_margin'] = min(minimum['active_book_margin'], margin)
        for k, v in observations.items():
            maximum[k] = max(maximum[k], v)
        minimum['floor'] = min(minimum['floor'], floor)
        count += 1

    audit(idle, true_idle, idle_pose, 'IDLE', 0.)
    for slot in NEW_CLIPS:
        select(bindings[slot]['action'])
        for q, values in enumerate(native_values[slot]):
            _, skin, true = source_sample(q / 4, linear[slot])
            audit(skin, true, world(values, profile), slot, q / 4)
    need(count == 1267 and set(output_data) == set(record['payload39_RAW']) and
         all(digest(data) == record['payload39_RAW'][n] for n, data in output_data.items()),
         'Actual complete39 regenerated/protected payload must match the reviewed source representation')
    need(sha(source) == record['actual_source25_sha256'] and scene_fingerprint() == record['preserved_assets'] and
         all(action_fingerprint(bpy.data.actions[n]) == h for n, h in record['preserved24_actions'].items()),
         'Routine source export changed the actual saved25/protected24 assets')
    output_data['normal-source.json'] = (template / 'normal-source.json').read_bytes()
    output_data['export-manifest.json'] = (template / 'export-manifest.json').read_bytes()
    output.mkdir(parents=True)
    for name, data in output_data.items():
        path = output / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    validate_stage(output, a.record_sha256)
    files41 = {p.relative_to(output).as_posix(): sha(p) for p in sorted(output.rglob('*')) if p.is_file()}
    result = dict(schema='mises-actual-source17-complete41-export-v1', pass_all=True, source_regenerated=True,
        source25_sha256=sha(source), normal_source_sha256=a.record_sha256, native_clips=17, registered_resources=19,
        actual_source_quarter_poses=count, actual_source_vertices=723, geometry_support_body_book_pass=True,
        maximum=maximum, minimum=minimum, files41_RAW=files41, helper_sha256=sha(__file__),
        original7_native_and_model_RAW_exact=True, only264_Main_bytes_permitted=True,
        no_ignored_study_inputs_needed_for_canonical_regeneration=True, installed=False,
        canonical_only_repeat_required_after_install_before_build=True, GPU_or_live_gameplay_verified=False)
    receipt.parent.mkdir(parents=True, exist_ok=True)
    receipt.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(pass_all=True, physical_files=41, clips=17, source_quarters=count, installed=False)))


if __name__ == '__main__':
    main()
