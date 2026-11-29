"""Separate neutral-only x2 model-units/Size1.25 Dragonite candidate.

In-place source VTX-position/descriptor-translation changes keep every existing
DL, matrix context, cache slot, material, UV, normal and relocation byte fixed.
Requires the real native-bind witness before any candidate is emitted.
"""
import argparse
import copy
from pathlib import Path
import struct
import sys
import os
import traceback

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
import model_files as MF
import jointattrs as JAT
from scripts.dragonite import native_model_data_v1 as D
from scripts.dragonite import diagnose_native_bind_v2 as W
from scripts.dragonite.audit_prepost_model_v5 import packed_passes, contexts_for

ACTUAL_NATIVE_WITNESS_SHA256 = 'e00ca15b71e49bb502e3fcc31eb78a1349f18161ba34d979b8431f7d1158e950'
ACTUAL_CANDIDATE_SHA256 = None
FACTOR, SIZE = 2., 1.25


def prospective_records():
    diagnosis, graph, local, owners = W.static_diagnosis()
    fit, payload = D.read(W.FIT), D.read(W.PAYLOAD)
    tiles = D.read(ROOT/'artifacts/dragonite/runtime-texture256-v1/runtime-texture-candidate.json')
    original_passes = packed_passes(payload, fit, tiles)
    first_pass = {}
    for row in original_passes:
        first_pass.setdefault(row['face'], row)
    world = W.compose(graph, local)
    scaled = {k:m.copy() for k,m in local.items()}
    for m in scaled.values():
        m[:3, 3] *= FACTOR
    records, corners, maximum = {}, [], 0.
    for face in payload['faces']:
        for k, vertex in enumerate(face['vertices']):
            owner = face['owners'][k]; game = owner+4
            source = np.asarray(payload['source_positions_native'][vertex])
            coordinate = np.rint((np.linalg.inv(world[game]) @ np.r_[source, 1])[:3] * FACTOR).astype(int)
            D.need(np.abs(coordinate).max() <= 32767, 'Actual proposed native local coordinate exceeds unchanged int16')
            old = first_pass[face['face']]['corners'][k][1]
            new = struct.pack('>3h', *coordinate) + bytes.fromhex(old)[6:]
            key = (owner, old)
            D.need(key not in records or records[key] == new, 'Distinct source corners collide in a shared old owner/VTX identity')
            records[key] = new
            actual = W.sequential_point(graph, scaled, game, coordinate)
            error = float(np.linalg.norm(actual-source*FACTOR)*SIZE)
            maximum = max(maximum, error)
            corners.append(dict(face=face['face'], corner=k, vertex=vertex, owner=owner,
                source_native=(source*FACTOR).tolist(), candidate_local=coordinate.tolist(),
                saved_native_reference_point=actual.tolist(), error_world=error))
    D.need(maximum <= 2., 'Proposed combined native LUT/Float32/int16 source error exceeds unchanged2')
    D.need(len(records) == 1363 and len(corners) == 4662, 'Complete actual source record/corner counts changed')
    return records, corners, scaled, diagnosis


def changed_bytes(before, after):
    D.need(len(before) == len(after), 'Neutral correction may not change File size')
    return {i for i,(a,b) in enumerate(zip(before,after)) if a != b}


def emit(output, witness, witness_sha):
    D.need(ACTUAL_NATIVE_WITNESS_SHA256 is not None and witness_sha == ACTUAL_NATIVE_WITNESS_SHA256 and
           D.sha(witness) == witness_sha, 'Literal actual reviewed native witness pin required; prospective positive remainsNone')
    native = D.read(witness)
    D.need(native['native_executed'] and native['native_runtime_witness_positive'] and
           native['all_present_native_local12_matrices_bit_exact_to_primary_lookup'] and
           len(native['actual_native_representative_points']) == 24 and
           native['preserved_failed_receipt_sha256'] == D.sha(W.FAILURE), 'Actual same-failure/24-owner/native lookup proof required')
    old = D.read(W.MODEL/'native-model.json')
    fighter = MF.load(W.MODEL/'main.bin',W.MODEL/'character.bin',*old['main_heads'],old['character_head'])
    fit, payload = D.read(W.FIT), D.read(W.PAYLOAD)
    records, corners, scaled, diagnosis = prospective_records()
    char, main = bytearray(fighter.char), bytearray(fighter.main)
    char_allowed, main_allowed, target_records = set(), set(), {}
    loads, loaded_records = 0, 0
    for context in old['actual_contexts']:
        at, owner = context['DL'], context['matrix_owner']
        for _ in range(200000):
            w0,w1 = struct.unpack_from('>II',fighter.char,at); op = w0 >> 24
            if op == 0xDF:
                break
            if op == 1:
                count = (w0 >> 12) & 255; start = fighter.char_int[at+4]
                D.need(count > 0 and 0 <= ((w0&255)>>1)-count <= 31 and count <= 32, 'Actual native VTX range changed')
                loads += 1
                for i in range(count):
                    field = start+i*16; old_record = fighter.char[field:field+16]
                    key = owner,old_record.hex()
                    D.need(key in records, 'Actual cache load is not an original source owner/VTX')
                    new = records[key]
                    D.need(field not in target_records or target_records[field] == new,
                           'Shared physical VTX allocation needs incompatible per-owner updates; no silent split or cap waiver')
                    target_records[field] = new; char[field:field+16] = new
                    char_allowed.update(range(field,field+6)); loaded_records += 1
            at += 8
        else:
            raise ValueError('Actual native top-level DL has no bounded END')
    D.need((loads,loaded_records,len(target_records)) == (1796,5168,3588), 'Actual in-place VTX allocation identity changed')
    descriptor = old['descriptor']
    for index in range(32):
        field = descriptor+44*index+8
        values = struct.unpack_from('>3f',fighter.char,field)
        struct.pack_into('>3f',char,field,*[v*FACTOR for v in values])
        char_allowed.update(range(field,field+12))
    def put(field,values):
        struct.pack_into('>'+str(len(values))+'f',main,field,*values)
        main_allowed.update(range(field,field+4*len(values)))
    D.need(MF.f32(main,fighter.attr) == 2.5, 'Original defaultSize must remain actual2.5')
    put(fighter.attr,[SIZE])
    for field in (JAT.A_RFOOT_LEN,JAT.A_LFOOT_LEN):
        put(fighter.attr+field,[MF.f32(main,fighter.attr+field)*FACTOR])
    for index in range(11):
        field = fighter.attr+0x104+36*index+12
        put(field,[v*FACTOR for v in struct.unpack_from('>6f',fighter.main,field)])
    D.need(changed_bytes(fighter.char,char) <= char_allowed and changed_bytes(fighter.main,main) <= main_allowed,
           'Candidate altered a non-position/non-length contract byte')
    D.need(old['appended_source_base'] == 64064 and char[:64064] == fighter.char[:64064] and
           min(char_allowed) >= 64064, 'Original64064-byte donor prefix must remainRAW exact')
    D.need(not any(set(range(p,p+4)) & char_allowed for p in fighter.char_int), 'Position patch overlaps relocation words')
    D.need(not any(set(range(p,p+4)) & main_allowed for p in set(fighter.main_int)|set(fighter.main_ext)),
           'Length patch overlaps Main relocation words')
    D.need(len(char) == 259920 <= D.CAP and MF.chain(char,old['character_head']) == fighter.char_int and
           MF.chain(main,old['main_heads'][0]) == fighter.main_int and MF.chain(main,old['main_heads'][1]) == fighter.main_ext,
           'Complete File cap/relocation chains must remain exact')
    (output/'character.bin').write_bytes(char); (output/'main.bin').write_bytes(main)
    (output/'main_reqlist.txt').write_bytes((W.MODEL/'main_reqlist.txt').read_bytes())
    candidate = MF.load(output/'main.bin',output/'character.bin',*old['main_heads'],old['character_head'])
    D.need(candidate.char_int == fighter.char_int and candidate.main_int == fighter.main_int and
           candidate.main_ext == fighter.main_ext and candidate.skeletons == fighter.skeletons,
           'Actual Main resource order/forms/relocations changed')
    pairs = {int(k):v for k,v in old['pair_tables'].items()}
    before_contexts = contexts_for(fighter,fighter.details['hi']['joints'],pairs,old['appended_source_base'])
    after_contexts = contexts_for(candidate,candidate.details['hi']['joints'],pairs,old['appended_source_base'])
    D.need(before_contexts == after_contexts, 'Actual matrix/cache schedule changed')
    before,_ = MF.decode_model(fighter,fighter.details['hi']['joints'],{},[(c['owner'],c['DL'])for c in before_contexts if c['DL'] is not None],carry_state=True)
    after,_ = MF.decode_model(candidate,candidate.details['hi']['joints'],{},[(c['owner'],c['DL'])for c in after_contexts if c['DL'] is not None],carry_state=True)
    D.need(len(before.tris) == len(after.tris) == 2343 and before.materials == after.materials,
           'Independent decoder changed complete source passes or exact material state')
    for a,b in zip(before.tris,after.tris):
        D.need(a.joint == b.joint and a.material == b.material, 'Actual source draw/material ordering changed')
        for ca,cb in zip(a.corners,b.corners):
            D.need(ca[0] == cb[0] and ca[2:] == cb[2:], 'Actual source owner/normal/ST/color changed')
    profile = copy.deepcopy(fit)
    profile.update(schema='dragonite-neutral-native-LUT-bind-x2-profile-prepared-v1',
        pass_neutral_fit=False, actual_new_native_neutral_fit_positive=None,
        original_source_fit_sha256=D.sha(W.FIT), original_source_UNCHANGED=True,
        source_model_units_factor=FACTOR, proposed_default_actor_Size=SIZE,
        original_default_Size=2.5, neutral_only=True, full_motion578_positive=None,
        actual_native_bind_witness_sha256=witness_sha,
        encoded_rotations_scale_modes_locks_original=True,
        source_world_dimensions_preserved_by_explicit_unit_change=True,
        original_source_geometry785_1554_27_24_UNCHANGED=True,
        runtime_VTX_normals_UV_pixels_cache_programs_UNCHANGED=True)
    profile['original_saved_scene_reference'] = profile.pop('candidate')
    profile['original_saved_scene_reference_sha256'] = profile.pop('candidate_sha256')
    profile['candidate_model_directory'] = str(output.resolve())
    profile['protected_carrier_helper_local_TRS_exact'] = False
    profile['original_protected_helper_reference_retained'] = True
    profile['explicit_unit_conversion_scales_all_helper_local_translations_too'] = True
    profile['original_source_views'] = profile.pop('views')
    profile['original_source_fit_maximum_neutral_source_vertex_error'] = profile.pop('maximum_neutral_source_vertex_error')
    profile['original_source_slope_contract'] = profile.pop('actual_slope_contract')
    profile['actual_new_slope_contract_positive'] = None
    profile['original_saved_Blender_frame_measurements'] = profile.pop('saved_Blender_proper_native_unit_frame_measurements')
    profile['protected_helper_exactness_is_authoritative_profile_not_Blender_Float32'] = False
    profile['reversible_scale_policy'] = 'Explicit x2 original model units withSize1.25 preserves original source world dimensions; only a neutral packet candidate'
    conversion = np.asarray(profile['authoring_to_runtime']); conversion[:3,:] *= FACTOR
    profile['authoring_to_runtime'] = conversion.tolist()
    profile['uniform_native_units_per_source_unit'] *= FACTOR
    for hand in profile['own_source_hand_pivot_measurements'].values():
        hand['own_native_pivot'] = (np.asarray(hand['own_native_pivot'])*FACTOR).tolist()
    scaled_world = W.compose(D.read(W.FAILURE)['actual_native_graph_at_fault']['nodes'],scaled)
    for row in profile['joints']:
        for key in ('tx','ty','tz'):
            row['bind_local_values'][key] *= FACTOR
        # Authored continuous bind is retained separately from observed native
        # LUT basis; packing uses the latter and cannot pretend it is orthogonal.
        matrix = np.asarray(row['bind_world_native']); matrix[:3,3] *= FACTOR
        row['bind_world_native'] = matrix.tolist()
        row['actual_native_LUT_bind_reference'] = scaled_world.get(row['index']+4,None)
        if row['actual_native_LUT_bind_reference'] is not None:
            row['actual_native_LUT_bind_reference'] = row['actual_native_LUT_bind_reference'].tolist()
    profile['native_joint_attributes'] = JAT.joint_attrs(candidate)
    D.need(profile['native_joint_attributes']['joints'] == 32 and
           profile['native_joint_attributes']['texture_parts'] == [[0,0,0],[0,0,0]],
           'New profile must match actual own Main/native Float32 attributes, not historical source fit')
    profile['unit_policy'] = dict(model_local_lengths='all descriptor translations, foot lengths and local hurtbox offsets/full-widths doubled',
        world_physics='map collision, world broadphase ranges, velocity/acceleration/time/weight fields retainedRAW; native ftmanager849 copies map_coll, gmcollision1139 uses world hit_detect_range',
        item_attachment='both item game IDs unchanged; all own hand pivots/translations doubled andSize halved; external item/held-object local callbacks still require actual own fit gate',
        shield_and_motion='old animations/shield bytes intentionally not silently adapted; native callbacks/full578/physics/item compatibility remain unaccepted',
        unknown_length_fields='unchangedRAW and explicitly pending before functional adoption')
    D.write(output/'native-profile.json',profile)
    maximum = max(c['error_world']for c in corners)
    result = dict(schema='dragonite-neutral-native-LUT-bind-x2-candidate-v1',emitted=True,
        actual_native_candidate_verified=False, full_motion_or_functional_or_GPU_positive=None,
        helper_sha256=D.sha(__file__), original_model_proof_sha256=D.sha(W.MODEL/'native-model.json'),
        native_witness_sha256=witness_sha, profile_sha256=D.sha(output/'native-profile.json'),
        main_sha256=D.sha(output/'main.bin'),character_sha256=D.sha(output/'character.bin'),
        main_heads=old['main_heads'],character_head=old['character_head'],main_requests_sha256=D.sha(output/'main_reqlist.txt'),
        original_main_requests_SHA_exact=True,complete_character_bytes=len(char),unchanged_cap=D.CAP,
        source_faces=1554,source_vertices=785,source_reference27=27,weighted_owners24=24,own_descriptors32=32,
        original_triangle_material_passes2343_and7029_corners_decoded=True,actual_VTX_loads=loads,
        actual_loaded_records=loaded_records,actual_distinct_physical_VTX_records=len(target_records),
        changed_character_bytes=len(changed_bytes(fighter.char,char)),changed_Main_bytes=len(changed_bytes(fighter.main,main)),
        original_VTX_nonposition_bytes_exact=True,original_material_pixels_UV_normals_commands_and_relocations_exact=True,
        original64064_byte_donor_character_prefix_RAW_exact=True,
        cache32_MIN9_and_parent_pre_current_post_unchanged=True,
        original_1x_Size2_5_simple_regrid_error_world=diagnosis['maximum_hypothetical_native_regrid_error_world'],
        proposed_2x_Size1_25_saved_native_combined_error_world=maximum,
        actual_new_constructor_native_all_source_points_positive=None,root_8views_positive=None,
        original_source_and_reference_package_unchanged=True,world_dimensions_preserved=True,
        actualSize_pipeline_or_MakeFighter_executed=False,
        boundary='Neutral candidate only. New native constructor/full source point audit, eight native-matrix CPU views, full578 moving surfaces and own native callback/physics/item/heap/GPU gates remain required.')
    D.write(output/'neutral-bind-candidate.json',result)


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator sole existing helper required for candidate emission')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--native-witness',type=Path,required=True)
    p.add_argument('--native-witness-sha256',required=True)
    p.add_argument('--readiness',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a = p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
    try:
        ready = D.read(a.readiness)
        D.need(all(D.sha(ROOT/k) == h for k,h in ready['helper_sha256'].items()) and
               all(D.sha(k) == h for k,h in ready['actual_input_RAW_sha256'].items()), 'Frozen correction inputs/helpers changed')
        emit(a.output,a.native_witness,a.native_witness_sha256)
    except BaseException:
        (a.output/'exception.txt').write_text(traceback.format_exc(),encoding='utf-8')
        raise


if __name__ == '__main__':
    main()
