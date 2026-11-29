"""Bounded actual-Main flags8 resource prefix: GROUND0, native details1/2.

Native model-unit points and scalar words are measured. Multiplication by the
declared2.5 is an external source-world comparison, not InitFighter/Size-hook
execution. Actual alias refresh/draw, File adoption and full578 stay separate.
"""
import argparse
import json
import os
from pathlib import Path
import struct
import sys
import time
import traceback

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
from scripts.godzilla import audit_atomic_float32_bytes_v1 as B
from scripts.godzilla import atomic_float32_native_fixture_v1 as N
from scripts.godzilla import probe_actual_main_constructor_v1 as K
from scripts.godzilla import constructor_loader_fixture as F
from scripts.godzilla import constructor_loader_fixture_v2 as G
from scripts.godzilla.alias_setup_v2 import graph_policy
from scripts.godzilla.constructor_fixture_v3 import O, FP, CHARACTER, ALIAS_IDS
from scripts.rodman.kit_native_fixture import fault_context, remember_fault

P, A, C = B.P, B.A, B.C
POINT = 0x817F0000
AUDIT = '6084843677e94230fbd2faf52e2782e25dc5fa57d06143ee7c423636eafc8807'
ROOT_REVIEW = 'a41a0e16b508079774441b860907d8a05928357df105cf2585391d6c3f24ee24'
MODEL = '7bcf2fcc39790dcbecf084b102460f5da62a437519a839276aa2f541c8e49e63'
CONSTRUCTOR = 'b10d0169a11bd0a4f507aec5bece8eec1cfa14afba21bb102dd496fea1ead492'
CONSTRUCTOR_ROOT = '13d9483d278e58f73a364146dc55e6acc3cf39326146a728a40158ab69736062'


def prerequisites(ready):
    for group in ('helper_sha256', 'actual_input_RAW_sha256'):
        for name, digest in ready[group].items():
            P.need(P.sha(ROOT/name) == digest, 'Frozen current native-prefix input changed: '+name)
    encoded = B.encoded_subjects(ready)
    subjects = ready['actual_native_prefix_subjects']; records = {}
    for name in ('byte578', 'byte578_root', 'actual_Main', 'actual_constructor', 'actual_constructor_root'):
        item = subjects[name]
        P.need(P.sha(ROOT/item['path']) == item['sha256'], 'Actual native-prefix subject changed: '+name)
        records[name] = P.read(ROOT/item['path'])
    audit, review = records['byte578'], records['byte578_root']
    P.need(subjects['byte578']['sha256'] == AUDIT and subjects['byte578_root']['sha256'] == ROOT_REVIEW
           and audit['measurements_completed'] and audit['pass_all'] and len(audit['rows']) == 578
           and len(audit['post_END']) == 48 and not audit['violations'], 'Actual full new-byte578/48 success required')
    P.need(review['schema'] == 'godzilla-root-Float32-new-byte578-review-v1'
           and review['actual_byte578_sha256'] == AUDIT
           and review['accepted_for_bounded_native_flags8_order30_preparation_only'],
           'Actual root approval is for this bounded uninstalled native scope only')
    P.need(subjects['actual_Main']['sha256'] == MODEL and subjects['actual_constructor']['sha256'] == CONSTRUCTOR
           and subjects['actual_constructor_root']['sha256'] == CONSTRUCTOR_ROOT,
           'Actual emitted-Main and executed constructor identities required')
    proof, ctor = records['actual_Main'], records['actual_constructor']
    P.need(proof['pass_emission'] and proof['actual_total_requests'] == 90 and ctor['pass_actual_Main_constructor']
           and ctor['actual_constructor_cases'] == 2 and ctor['actual_hidden_transition_executions'] == 66,
           'Actual Main/COMMON/descriptor constructor proof, not a static fixture')
    for record in (proof, ctor):
        for path, digest in record['actual_input_RAW_sha256'].items():
            P.need(P.sha(path) == digest, 'Actual Main/constructor input changed: '+path)
    candidate = proof['candidate']
    for key in ('main', 'character', 'main_reqlist'):
        P.need(P.sha(candidate[key]) == candidate[key+'_sha256'], 'Actual candidate resource changed: '+key)
    manifest = P.read(ROOT/subjects['donor_manifest']['path'])
    P.need(P.sha(ROOT/subjects['donor_manifest']['path']) == K.E.MANIFEST_SHA, 'Exact own donor reference metadata')
    fighter, attrs = K.E.validate_pair(candidate['main'], candidate['character'], candidate['main_internal_head'],
        candidate['main_external_head'], candidate['character_internal_head'], manifest)
    requests = Path(candidate['main_reqlist']).read_text().splitlines()
    P.need(requests[-1] == 'END OF FILE' and len(requests) == 91, 'All90 actual ordered Main requests')
    resources = {}
    for key, row in proof['actual_captured_dependencies'].items():
        P.need(P.sha(row['path']) == row['sha256'], 'Actual dependency File changed: '+key)
        resources[int(key)] = dict(data=Path(row['path']).read_bytes(), internal_head=row['internal_head'],
                                  external_head=row['external_head'], requests=row['requests'])
    P.need(len(resources) == 6 and P.MF.f32(fighter.main,fighter.attr) == 2.5, 'Actual six-resource/Main Size contract')
    desc = fighter.details['hi']['dobjdesc']
    raw = bytearray(fighter.char[desc:desc+32*44+4]); policy = N.trial_graph_policy(graph_policy(fighter, bytes(raw)))
    for i in range(32):
        field = desc+44*i+4
        P.need(field in fighter.char_int, 'Actual modelpart pre/post pair relocation required')
        struct.pack_into('>I', raw, 44*i+4, CHARACTER+fighter.char_int[field])
    return encoded, fighter, requests[:-1], resources, bytes(raw), policy


def native_point(c, node, value, label):
    saved = c.r.copy(), c.f.copy(), c.hi, c.lo, c.condition, c.pc
    try:
        for i, component in enumerate(value):
            c.float_at(POINT+4*i, float(component))
        c.r[5] = POINT
        c.run(0x800EDF24, a0=node, limit=500000)
        return np.asarray([c.float_at(POINT+4*i) for i in range(3)])
    except BaseException:
        remember_fault(c, 'Godzilla native point '+label+' before caller restore')
        raise
    finally:
        c.r[:], c.f[:], c.hi, c.lo, c.condition, c.pc = saved


def measured_case(rom, fighter, requests, resources, descriptors, policy, data, record, source, geometry, poses, detail, report):
    begin = time.monotonic()
    c, pools, anims, installed = N.install(rom, fighter, descriptors, fighter.char, detail, data,
        record['internal_head'], 8, policy=policy, requests=requests, resources=resources)
    report['current_cpu'] = c
    c.map(POINT, bytes(16)); ps = F.pointers(c, pools)
    observed = G.state(c, pools, anims, policy=policy)
    report['observations'] = dict(detail=detail,phase='loaded_first_player',actual_constructor_and_loader=installed,
                                  state_before_points=observed)
    P.need(c.float_at(O+0x78) == 0. and c.float_at(FP+0xF8) == 0. and c.float_at(FP+0xFC) == 1.,
           'Actual first player must observe source0/speed1 without clock rewind')
    P.need([c.float_at(ps[0]+off) for off in (0x40,0x44,0x48)] == [1.,1.,1.],
           'Constructor TopN must stay unit; no synthetic Size initialization')
    scalar_error = 0.; scalar_rows = []
    for body in range(28):
        game = body+4
        if game not in ps:
            P.need(body in (5,27), 'Unexpected missing native deformation node'); continue
        actual = np.asarray([c.float_at(ps[game]+off) for off in F.TRS]); wanted = poses[0,body]
        error = float(np.abs(actual-wanted).max()); scalar_error = max(scalar_error,error)
        scalar_rows.append(dict(body=body,game_joint=game,actual_words=[c.read(ps[game]+off) for off in F.TRS],
                                independent_encoded_values=wanted.tolist(),maximum_component_error=error))
    report['observations'].update(phase='independent_scalar_comparison',scalar_rows=scalar_rows,actual_scalar_maximum=scalar_error)
    P.need(scalar_error <= 1e-4, 'Actual native local scalar/independent encoded stream mismatch')
    owners, floats, packed, indices, faces = geometry
    weighted = sorted(set(owners.tolist()))
    P.need(len(weighted) == 20 and faces == 600, 'Actual20 weighted roles/source600 geometry')
    basis = {}; basis_rows = []; calls = 0
    phase = time.monotonic()
    for body in weighted:
        report['observations']['active_basis_body'] = body
        node = ps[body+4]; origin = native_point(c,node,(0,0,0),'basis origin body'+str(body)); calls += 1
        axes = []
        for axis in np.eye(3):
            axes.append(native_point(c,node,axis,'basis axis body'+str(body))-origin); calls += 1
        matrix = np.column_stack(axes); basis[body] = (matrix,origin)
        basis_rows.append(dict(body=body,game_joint=body+4,node=hex(node),basis=matrix.tolist(),origin=origin.tolist()))
    basis_seconds = time.monotonic()-phase
    unique = {}
    for corner, vertex in enumerate(indices):
        vertex = int(vertex); candidate = (int(owners[corner]),floats[corner])
        if vertex in unique:
            P.need(unique[vertex][0] == candidate[0] and np.array_equal(unique[vertex][1],candidate[1]),
                   'Original source vertex has inconsistent rigid-owner/local corners')
        else:
            unique[vertex] = candidate
    P.need(set(unique) == set(range(1094)), 'All1094 original source vertices must be queried')
    floating = []; affine_float = []; phase = time.monotonic()
    for vertex in range(1094):
        report['observations']['active_float_vertex'] = vertex
        body, local = unique[vertex]; m,t = basis[body]
        floating.append(native_point(c,ps[body+4],local,'source vertex'+str(vertex))); calls += 1
        affine_float.append(m@local+t)
    float_seconds = time.monotonic()-phase
    actual_packed = []; affine_packed = []; phase = time.monotonic()
    for corner, (body,local) in enumerate(zip(owners,packed)):
        report['observations']['active_packed_corner'] = corner
        body = int(body); m,t = basis[body]
        actual_packed.append(native_point(c,ps[body+4],local,'packed corner'+str(corner))); calls += 1
        affine_packed.append(m@local+t)
    packed_seconds = time.monotonic()-phase
    floating, actual_packed = np.asarray(floating), np.asarray(actual_packed)
    body_affine_error = max(float(np.abs(floating-np.asarray(affine_float)).max()),
                            float(np.abs(actual_packed-np.asarray(affine_packed)).max()))
    # This is deliberately an external comparison. Native TopN remains unit;
    # neither InitFighter nor the runtime Size hooks execute in this prefix.
    float_world, packed_world = 2.5*floating, 2.5*actual_packed
    total = float(np.linalg.norm(packed_world-source[indices],axis=1).max())
    motion = float(np.linalg.norm(float_world-source,axis=1).max())
    foot = np.isin(indices, A.D.anatomy()['foot_indices'])
    floor = float(packed_world[:,1].min())
    foot_error = float(np.linalg.norm(packed_world[foot]-source[indices[foot]],axis=1).max())
    foot_height = float(np.abs(packed_world[foot,1]).max())
    after = G.state(c,pools,anims,policy=policy)
    F.alias_null(c,pools,anims,installed['alias_descriptor_rest_TRS'],installed['alias_initial_inactive_clock_words'])
    for game in observed['graph']['nodes']:
        P.need(after['graph']['nodes'][game]['local_TRS_words'] == observed['graph']['nodes'][game]['local_TRS_words'],
               'Point queries changed actual local TRS instead of only native caches')
    P.need(calls == 2974, 'Exactly80 basis+1094 float+1800 actual packed point entries')
    row = dict(detail=detail,slot='GROUND',source_tick=0.,native_frame=c.float_at(O+0x78),
        native_speed=c.float_at(FP+0xFC),actual_first_player_without_rewind=True,actual_point_entries=calls,
        actual_basis_calls=80,actual_float_points=1094,actual_packed_corner_points=1800,
        actual_scalar_maximum=scalar_error,scalar_rows=scalar_rows,basis_rows=basis_rows,
        actual_TOTAL_external_Size2_5_world=total,actual_float_motion_external_Size2_5_world=motion,
        floor_external_Size2_5_world=floor,support_surface_error_external_Size2_5_world=foot_error,
        foot_absolute_height_diagnostic_only=foot_height,initial_only_support_drift=0.,
        native_point_vs_own_measured_affine_component_error=body_affine_error,
        actual_native_entry_counts={name:c.atomic_native_entries[pc] for name,pc in N.ENTRIES.items()},
        actual_native_call_phases=c.atomic_native_phases,actual_constructor_and_loader=installed,
        state_before_points=observed,state_after_points=after,
        timing=dict(total_seconds=time.monotonic()-begin,basis_seconds=basis_seconds,
                    float_point_seconds=float_seconds,packed_corner_seconds=packed_seconds),
        passed=scalar_error<=1e-4 and total<=2 and motion<=2 and floor>=-2 and foot_error<=2)
    arrays = dict(floating_model=floating,packed_model=actual_packed,source_world=source,
                  packed_source_vertex_indices=indices,owners=owners)
    return row, arrays


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--readiness',type=Path,required=True); parser.add_argument('--readiness-sha256',required=True)
    parser.add_argument('--output-dir',type=Path,required=True); args = parser.parse_args()
    P.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1' and P.sha(args.readiness) == args.readiness_sha256,
           'Exact current freeze and coordinator sole heavy lease required')
    out = args.output_dir.resolve(); P.need(not out.exists() and ROOT/'artifacts' in out.parents,'Fresh native-prefix output only')
    out.mkdir(parents=True); begin = time.monotonic(); current = {}; arrays = {}
    result = dict(schema='godzilla-source4-flags8-order30-actual-Main-native-pair-v1',measurements_completed=False,
        pass_bounded_native_pair=False,cases=[],actual_InitFighter_or_Size_execution=False,
        Size2_5_is_external_source_world_comparison=True,actual_alias_refresh_or_draw=False,
        alias_matrix_flattening_is_offline_semantic_only=True,actual_new_File_or_full578_or_firing_or_GPU_or_install=False)
    try:
        ready = P.read(args.readiness); encoded,fighter,requests,resources,descriptors,policy = prerequisites(ready)
        subjects = ready['actual_native_prefix_subjects']; rom = N.NativeRom(ROOT/subjects['ROM']['path'])
        P.need(P.sha(ROOT/subjects['ROM']['path']) == K.E.ROM_SHA,'Exact captured actual native engine')
        result['actual_native_literals'] = N.verify_native_literals(rom)
        payload = P.read(ROOT/'artifacts/godzilla/native-source-v5/source-geometry.json')
        geometry = A.actual_geometry(fighter,payload)
        with np.load(ROOT/ready['actual_source4_prerequisites']['transport_npz']['path'],allow_pickle=False) as archive:
            source = archive['source_world'][0].copy()
        record = encoded['packets']['GROUND']; binary = (ROOT/record['path']).read_bytes()
        P.need(P.sha(ROOT/record['path']) == record['sha256'],'Actual emitted flags8 GROUND packet')
        order = P.FT.joint_order(fighter,8)
        poses,keys,pointer_array = B.decode(binary,record['internal_head'],order,fighter.details['hi']['joints'][:28])
        P.need(order == record['actual_game_joint_order'] and len(order) == 30 and 1 not in order,
               'Exact own Main order30; no TransN/header32 guess')
        for detail in (1,2):
            result['active_detail'] = detail
            row,values = measured_case(rom,fighter,requests,resources,descriptors,policy,binary,record,
                                       source,geometry,poses,detail,current)
            result['cases'].append(row)
            for key,value in values.items(): arrays['detail'+str(detail)+'_'+key] = value
        result.update(measurements_completed=True,actual_point_entries=sum(r['actual_point_entries'] for r in result['cases']),
                      pass_bounded_native_pair=all(r['passed'] for r in result['cases']),
                      actual_byte578_sha256=AUDIT,actual_byte578_root_sha256=ROOT_REVIEW,
                      actual_encoding_sha256=ready['actual_float32_encoded_subjects']['encoding_report']['sha256'],
                      helper_sha256=P.sha(__file__),fixture_sha256=P.sha(ROOT/'scripts/godzilla/atomic_float32_native_fixture_v1.py'))
        P.need(result['actual_point_entries'] == 5948,'Both complete first-pair domains')
        np.savez_compressed(out/'native-flags8-pair.npz',**arrays)
        P.need(result['pass_bounded_native_pair'],'Actual native flags8 first-pair bounds failed; no wider credit')
    except BaseException as error:
        result['exception'] = traceback.format_exc()
        result['active_case_observations'] = current.get('observations')
        c = getattr(error,'actual_constructor_cpu',None) or current.get('current_cpu')
        if c is not None: result['fault_context'] = getattr(c,'actual_fault_context',fault_context(c,'native pair outer observer'))
        raise
    finally:
        result['elapsed_seconds'] = time.monotonic()-begin
        (out/'native-flags8-pair.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')


if __name__ == '__main__':
    main()
