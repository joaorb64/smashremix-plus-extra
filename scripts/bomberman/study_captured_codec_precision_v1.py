"""Qualified56 -> in-memory dense16 / uniform32 linear precision diagnostic.

No packet file, binding, native call, render or AObj budget qualification. The
actual aligned278 carrier and preserved native presentation mesh supply the
geometric comparison. A failed precision result is retained as a result.
"""
import argparse
import ast
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import traceback

import numpy as np

ROOT = Path(__file__).absolute().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
import figatree as FT
import jointanim as JA
import matanim as MA
import shieldpose as SP
from scripts.bomberman import render_aligned_capture_tuck_v1 as A

V, S, SUBJECT = A.V, A.S, A.SUBJECT
sha, need, path, hashes = A.sha, A.need, A.path, A.hashes
SOURCE_FLAGS, FLOAT_FLAGS = 0x80000001, 0x80000009
CLOCKS = [i/4 for i in range(13)] + [4, 5, 8]
ALIGNED_SHA = 'b91b2e0b7bc8ab70278c84af517f591e070fff6a7a6d4f0883bb8762c42b3eae'
CAPTURE_ACTION = 'BOMBERMAN_CAPTURE_TORSO90_NECK15_V1'
ACTION_SHA = 'e51e8e4fa59979b2ce7c5a9874ab8e2eec0cacc847af5de8344f778fb9cef743'
HELPERS = ('scripts/bomberman/study_captured_codec_precision_v1.py',
    'scripts/bomberman/render_aligned_capture_tuck_v1.py',
    'scripts/bomberman/grab_fractional_decoder_v1.py',
    'scripts/ssb64_model/figatree.py', 'scripts/ssb64_model/jointanim.py',
    'scripts/ssb64_model/matanim.py', *A.HELPERS)


def matrix(values):
    return JA.matrix(values)


def magnify32(raw, array):
    """Private linear-only duration×4 instrument; all payload floats preserved."""
    original = bytes(raw); result = bytearray(raw); occupied = set(); commands = []; allowed = set()
    for start in sorted({x for x in array if x is not None}):
        pc = start
        while True:
            need(pc % 4 == 0 and 4*len(array) <= pc <= len(raw)-4 and pc not in occupied,
                 'Invalid/overlapping32 command')
            word = struct.unpack_from('>I', raw, pc)[0]; op, flags, duration = word >> 25, (word >> 15)&1023, word&32767
            need(op in (0, 2, 4, 11) and not flags & 8, 'Only explicit linear32/step/wait/end diagnostic supported')
            need(op not in (0, 2) or flags == 0, 'Unexpected32 end/wait flags')
            count = flags.bit_count() if op in (4, 11) else 0; end = pc+4+4*count
            need(end <= len(raw) and not any(x in occupied for x in range(pc, end)), 'Overlapping/truncated32 operands')
            need(duration <= 32767//4, '32 duration-times-four overflow')
            if op == 0:
                need(word == 0, 'Unsupported32 END bits')
            elif duration:
                struct.pack_into('>I', result, pc, (word&~32767)|(duration*4)); allowed.update((pc+2, pc+3))
            commands.append(dict(at=pc, opcode=op, flags=flags, duration=duration)); occupied.update(range(pc, end))
            if op == 0:
                break
            pc = end
    changed = [i for i, (x, y) in enumerate(zip(original, result)) if x != y]
    need(set(changed) <= allowed and result[:4*len(array)] == original[:4*len(array)], '32 instrumentation changed non-duration bytes')
    return bytes(result), dict(factor=4, commands=commands, changed_bytes=changed,
        all_pointer_and_value_bytes_unchanged=True, candidate_resource=False)


def rest_for(fighter, name):
    if name.startswith('joint_'):
        return JA.rest_values(fighter.details['hi']['joints'][int(name[6:])])
    return dict(rx=0., ry=0., rz=0., tx=0., ty=0., tz=0., sx=1., sy=1., sz=1.)


def decode_quarters(fighter, raw, flags):
    decoded = FT.load(fighter, raw, flags=flags)
    need(decoded['note'] is None and decoded['frames'] == 4, 'Exact four-clock encoded capture required')
    array, pointers = FT.pointer_array(raw, FT.first_pointer_head(raw))
    need(len(array) == 25 and FT.joint_order(fighter, flags) == [2, *range(4, 28)], 'Actual25-entry victim traversal required')
    if flags & 8:
        private, instrument = magnify32(raw, array)
    else:
        from scripts.bomberman.grab_fractional_decoder_v1 import magnify
        private, instrument = magnify(raw, array, 4*len(array))
    local = [dict(TransN=np.eye(4), XRotN=np.eye(4), YRotN=np.eye(4)) for _ in CLOCKS]
    values = {}; comparisons = 0
    for name, script in zip(decoded['names'], array):
        rest = rest_for(fighter, name)
        if script is None:
            rows = [{} for _ in range(33)]
        elif flags & 8:
            rows = V.R.MF.simulate_anim(private, pointers, script, 33)[0]
        else:
            rows = FT.simulate16(private, script, 33)[0]
        sequences = {}; current = dict(rest)
        for row in rows:
            for k in JA.EDITABLE:
                current[k] = float(row.get(JA.NAMES.index(k), current[k]))
                sequences.setdefault(k, []).append(current[k])
        for k, seq in sequences.items():
            reference = decoded['values'].get(name, {}).get(k, [rest[k]]*4)
            for i in range(4):
                need(struct.pack('>d', seq[4*i]) == struct.pack('>d', reference[i]), 'Instrumented integer parity failed')
                comparisons += 1
        values[name] = sequences
    for i, clock in enumerate(CLOCKS):
        at = round(clock*4)
        for j in fighter.details['hi']['joints']:
            name = f'joint_{j.index:02d}'; v = rest_for(fighter, name)
            v.update({k: seq[at] for k, seq in values.get(name, {}).items()}); local[i][name] = matrix(v)
        for name in ('XRotN',):
            v = rest_for(fighter, name); v.update({k: seq[at] for k, seq in values.get(name, {}).items()}); local[i][name] = matrix(v)
    need(all(all(np.array_equal(local[i][n], local[12][n]) for n in local[i]) for i in (13, 14, 15)), 'Decoded held4/5/8 suffix changed')
    instrument['exact_integer_channel_comparisons'] = comparisons
    return local, instrument, decoded


def encode_controls(fighter, source):
    order = FT.joint_order(fighter, SOURCE_FLAGS); inputs = {}; decomposition = []; scripts16 = []; scripts32 = []; tracks = []
    for game in order:
        name = SP.joint_name(game); previous = None; values = []
        for t in (0, 4, 8, 12):
            v = JA.decompose(np.asarray(source[t][name]), previous); previous = v; values.append(v)
            decomposition.append(dict(name=name, clock=t/4, maximum_matrix_error=float(np.max(np.abs(matrix(v)-source[t][name])))))
        inputs[name] = values
        rest = rest_for(fighter, name)
        # No epsilon/rest snapping: omit only when every Float32 value word is
        # exactly the actual reset/rest word. No source scale normalization.
        kept = [k for k in JA.EDITABLE if any(struct.pack('>f', v[k]) != struct.pack('>f', rest[k]) for v in values)]
        tracks.append(dict(game=game, name=name, channels=kept))
        if not kept:
            scripts16.append(None); scripts32.append(None); continue
        values16 = {JA.NAMES.index(k): [v[k] for v in values] for k in kept}
        for track, seq in values16.items():
            need(all(-32768 <= round(x/FT.VALUE_SCALE[FT._kind(track)]) <= 32767 for x in seq), 'Dense16 input would clamp')
        scripts16.append(FT.encode_linear(values16, [0, 1, 2, 3], loop=False))
        keys = {k: [(i, float(v[k]), 'LINEAR', 0., 0.) for i, v in enumerate(values)] for k in kept}
        scripts32.append(MA.encode(keys, 3, False, names=JA.NAMES))
    raw16, raw32 = FT.write_file(scripts16), FT.write_file(scripts32)
    intrinsic = []
    for clock in CLOCKS:
        a, b = min(math.floor(clock), 3), min(math.floor(clock)+1, 3); weight = min(clock-a, 1.)
        local = dict(TransN=np.eye(4), XRotN=np.eye(4), YRotN=np.eye(4))
        for j in fighter.details['hi']['joints']:
            name = f'joint_{j.index:02d}'; local[name] = matrix(JA.rest_values(j))
        for name, seq in inputs.items():
            local[name] = matrix({k: (1-weight)*seq[a][k]+weight*seq[b][k] for k in JA.EDITABLE})
        intrinsic.append(local)
    return raw16, raw32, intrinsic, dict(track_ledger=tracks, decomposition=decomposition,
        total_distinct_joint_tracks=sum(len(r['channels']) for r in tracks), integer_keys=[0, 1, 2, 3],
        reduction_applied=False, global_writer_or_tolerance_mutated=False)


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for n in ('source-package', 'merged-study', 'samples', 'capture', 'lower-study', 'lower-packets', 'native-control', 'native-preview', 'output'):
        p.add_argument('--'+n, type=Path, required=True)
    p.add_argument('--merged-receipt-sha256', required=True)
    a = p.parse_args(); need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing sole root lease required')
    source, merged_dir, sample_dir, capture, lower, packets, native_path, media = (
        path(getattr(a, n)) for n in ('source_package', 'merged_study', 'samples', 'capture', 'lower_study', 'lower_packets', 'native_control', 'native_preview'))
    out = path(a.output, True); need(not out.exists() and out.is_relative_to(ROOT/'artifacts/bomberman'), 'Fresh own diagnostic output required')
    for protected in (source, merged_dir, sample_dir, capture, lower, packets, native_path.parent, media):
        need(not (out == protected or out.is_relative_to(protected) or protected.is_relative_to(out)), 'Output overlaps inputs')
    merged_path, sample_path = merged_dir/'combined-source56.json', sample_dir/'source-samples.json'
    aligned_path = ROOT/'artifacts/bomberman/aligned-capture-tuck-paired-preview-20261208-v1/aligned-capture-preview.json'
    watched = {x: x.read_bytes() for x in (merged_path, sample_path, native_path, aligned_path, media/'paired-preview.json')}
    need(sha(watched[merged_path]) == a.merged_receipt_sha256 and len(a.merged_receipt_sha256) == 64
        and sha(watched[sample_path]) == A.SAMPLES_SHA and sha(watched[native_path]) == A.NATIVE_SHA
        and sha(watched[aligned_path]) == ALIGNED_SHA and sha(watched[media/'paired-preview.json']) == V.BASE_PREVIEW_SHA,
        'Exact actual merged56/source/native prerequisites required')
    merged, samples, native, aligned, preview = (json.loads(watched[x]) for x in (merged_path, sample_path, native_path, aligned_path, media/'paired-preview.json'))
    need(merged['schema'].startswith('bomberman-actual55-plus-reviewed-captured-action-source56-v')
        and merged['passed'] is True and merged['source_saved'] is True and type(merged['source_Actions']) is int
        and merged['source_Actions'] == 56 and merged['all55_actions_exact'] is True and merged['captured_Action_exact'] is True
        and merged['captured_Action'] == CAPTURE_ACTION and merged['captured_Action_record_sha256'] == ACTION_SHA
        and merged['all13_quarters_and_held4_5_8_exact'] is True and merged['final_protection']['all_exact'] is True,
        'A genuinely qualified merged56 is required; no54/55 projection or failedsource is accepted')
    need(len(merged['protected55_Action_records']) == 55 and len(merged['protected53_Action_records']) == 53
        and all(merged['protected55_Action_records'][n] == v for n, v in merged['protected53_Action_records'].items()), 'Full55/history record domains required')
    scene = path(merged['candidate']); watched[scene] = scene.read_bytes()
    need(scene.is_relative_to(merged_dir) and sha(watched[scene]) == merged['candidate_sha256'], 'Actual saved56 scene differs')
    rows = merged['captured_readbacks']['saved56-reload']
    need([r['clock'] for r in rows] == CLOCKS and all(r['source_local'] == s['source_local']
        for r, s in zip(rows, samples['samples']+samples['held_suffix'])), 'Actual56 source readbacks differ from reviewed54')
    need(aligned['passed'] is True and aligned['all5_host_counterfactual_helmets_surface_clear'] is True
        and aligned['final_protection']['all_exact'] is True and native['passed'] is True, 'Actual aligned carrier/source review required')
    subject = SUBJECT.read_subject(capture, predecessor_source=source, study=lower, packets=packets,
        expected_rom_sha256=A.ROM_SHA, expected_symbols_sha256=A.SYMBOLS_SHA)
    need(dict(subject.report) == native['subject'] and subject.report['new_captured_posture_bound'] is False, 'Actual untouched278 carrier required')
    package, decode = path(capture/'package'), path(media/'compiled-model-decode')
    m, c = preview['Main_file'], preview['model_file']
    need(sha((package/'main.bin').read_bytes()) == m['sha256'] == subject.report['Main_sha256']
        and sha((package/'character.bin').read_bytes()) == c['sha256'] == subject.report['model_sha256'], 'Actual native presentation mesh identity differs')
    f = V.R.MF.load(package/'main.bin', package/'character.bin', m['internal_head'], m['external_head'], c['internal_head'])
    need(FT.joint_order(f, SOURCE_FLAGS) == [2, *range(4, 28)] == FT.joint_order(f, FLOAT_FLAGS), 'Actual uniformformat consumer domain differs')
    model, sprites = V.R.AnimatedModel(package, decode, f, 0), V.R.AttachedSprites(package, f)
    primitives = [r for r in model.primitives if r.variant is None]
    need(sum(len(r.triangles) for r in primitives) == 286 and all(24 not in r.owners for r in primitives)
        and len(sprites.parts) == 3 and all(j != 24 for j, _, _ in sprites.parts), 'Actual286body/3sprites must not consume unboundheavy24')
    head = [r for r in primitives if r.draw_joint == 8]
    need(sum(len(r.triangles) for r in head) == 88 and all(set(r.owners) == {8} for r in head), 'Exact88 head domain required')
    owners = np.concatenate([r.owners[r.triangles].reshape(-1) for r in primitives])
    points = np.concatenate([r.points[r.triangles].reshape(-1, 3) for r in primitives])
    need(len(points) == 858, 'Full286-triangle corner domain required')
    tree, _ = V.ADAPTER.adapted_tree(V.ADAPTER.BASE.read_bytes(), V.ADAPTER.PRIMARY.read_bytes()); ns = dict(np=np, struct=struct, R=V.R)
    exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n, ast.FunctionDef)
        and n.name in {'need', 'vector', 'graph_pose', 'marker'}], type_ignores=[]), str(V.ADAPTER.BASE), 'exec'), ns)
    graphs = {r['tick']: (r, {role: ns['graph_pose'](actor, f) for role, actor in r['actors'].items()}) for r in native['paired_pose_snapshots']}
    for tick in A.CLOCKS:
        r, _ = graphs[tick]; need(r['actors']['target']['joint_slots32'][28] == 0
            and r['actors']['owner']['joint_slots32'][28] != 0, 'Actual victimabsent/captorowned heavy28 domain changed')
    source_local = [{n: np.asarray(v, dtype=float) for n, v in r['source_local'].items()} for r in rows]
    need(all(np.max(np.abs(r[n]-np.eye(4))) <= 2e-5 for r in source_local for n in ('TransN', 'YRotN')),
         'Unbound commonroots must be identity in this source domain')
    original = V.V2.snapshot(source, 275); protected = {str(q): hashes(q) for q in (capture/'inputs', package, decode)}
    helper_paths = {path(ROOT/n) for n in set(HELPERS)} | {path(n) for n in merged['helpers']}
    helpers = {str(q): sha(q.read_bytes()) for q in helper_paths}
    need(all(sha(path(n).read_bytes()) == v for n, v in merged['helpers'].items()), 'Qualified56 author helper bytes changed')
    out.mkdir(parents=True, exist_ok=False)
    report = dict(schema='bomberman-actual56-captured-dense16-uniform32-linear-feasibility-v1', completed=False,
        packet_written=False, packet_selected=False, native_parser_or_AObj_or_GPU_accepted=False,
        merged56_receipt_sha256=a.merged_receipt_sha256, merged56_scene_sha256=merged['candidate_sha256'],
        native_control_sha256=A.NATIVE_SHA, source_Action_metadata_flags=SOURCE_FLAGS,
        consumer_flags={'dense16': SOURCE_FLAGS, 'uniform32linear': FLOAT_FLAGS}, helpers=helpers,
        actual_consumer_order=[2, *range(4, 28)], body_triangles=286, body_corner_occurrences=858,
        attached_sprite_joints=[int(j) for j, _, _ in sprites.parts], head_triangles_each=88,
        source_hidden24_not_encoded_or_used_by_geometry=True,
        actual_victim_heavy28_absent_and_owner_heavy28_present_ticks=list(A.CLOCKS),
        diagnostic_transport_budget_native_game_units=.01, samples=[], helmet_surfaces=[],
        limits=['Candidate resources exist in memory only. Nativeparser/globalAObj/FT heap/load and cleanup remain unproved.',
            'The host parser uses native command semantics, not an instruction-rounded nativeFPU execution claim.',
            'All13quarter comparisons use actualt20TopN as a declared diagnostic carrier; only five captured samples have actual observednative carriers.',
            'No descriptor or177/old150/sourceflags/runtime/physics changes are made.'])
    try:
        raw16, raw32, intrinsic, encoding = encode_controls(f, source_local)
        decode16, proof16, _ = decode_quarters(f, raw16, SOURCE_FLAGS)
        decode32, proof32, _ = decode_quarters(f, raw32, FLOAT_FLAGS)
        report['encoding'] = encoding; report['instrumentation'] = {'dense16': proof16, 'uniform32linear': proof32}
        report['in_memory_resources'] = {name: dict(bytes=len(raw), sha256=sha(raw), internal_head=FT.first_pointer_head(raw))
            for name, raw in (('dense16', raw16), ('uniform32linear', raw32))}
        row20, g20 = graphs[20]; top = g20['target'][1][row20['actors']['target']['TopN']]
        def pose(local, carrier=top):
            return V.source_pose(local, f, carrier, float(np.linalg.norm(carrier[:3, 0])))
        def body(p):
            return np.einsum('nij,nj->ni', p[0][owners], np.c_[points, np.ones(len(points))])[:, :3]
        def error(a, b):
            aa, bb = body(a), body(b); distances = np.linalg.norm(bb-aa, axis=1); at = int(np.argmax(distances))
            joint = int(owners[at]); chain = []
            while joint is not None:
                chain.append(joint); joint = f.details['hi']['joints'][joint].parent
            maximum = float(distances[at]); witness = dict(domain='body', corner_occurrence=at, owner=int(owners[at]),
                body_descriptor_chain_from_root=chain[::-1], native_game_chain=[0, 2, *[i+4 for i in chain[::-1]]],
                local=points[at].tolist(), before=aa[at].tolist(), after=bb[at].tolist())
            sprite_error = 0.
            for yaw in V.VIEWS.values():
                x = np.asarray([t[0] for t in sprites.geometry(a, yaw)]).reshape(-1, 3)
                y = np.asarray([t[0] for t in sprites.geometry(b, yaw)]).reshape(-1, 3)
                dd = np.linalg.norm(x-y, axis=1); q = int(np.argmax(dd)); sprite_error = max(sprite_error, float(dd[q]))
                if float(dd[q]) > maximum:
                    maximum = float(dd[q]); witness = dict(domain='sprite', corner=q, WORLD_yaw=yaw, before=x[q].tolist(), after=y[q].tolist())
            return dict(maximum_native_game_unit_distance=maximum, maximum_body_distance=float(distances[at]),
                maximum_sprite_distance=sprite_error, argmax=witness)
        maxima = {k: 0. for k in ('source_to_intrinsic', 'intrinsic_to_dense16', 'intrinsic_to_uniform32', 'source_to_dense16', 'source_to_uniform32')}
        for i, clock in enumerate(CLOCKS):
            s, e, p16, p32 = (pose(x[i]) for x in (source_local, intrinsic, decode16, decode32))
            comparisons = {k: error(x, y) for k, x, y in (
                ('source_to_intrinsic', s, e), ('intrinsic_to_dense16', e, p16), ('intrinsic_to_uniform32', e, p32),
                ('source_to_dense16', s, p16), ('source_to_uniform32', s, p32))}
            for k, value in comparisons.items(): maxima[k] = max(maxima[k], value['maximum_native_game_unit_distance'])
            report['samples'].append(dict(clock=clock, errors=comparisons))
        report['maximum_errors_native_game_units'] = maxima
        def helmet(p):
            return np.concatenate([np.einsum('nij,nj->ni', p[0][r.owners], np.c_[r.points, np.ones(len(r.points))])[:, :3][r.triangles]
                for r in head])
        for tick, clock in A.CLOCKS.items():
            row, g = graphs[tick]; carrier = g['target'][1][row['actors']['target']['TopN']]; at = int(clock*4)
            own = helmet(g['owner'][0]); actual = helmet(g['target'][0])
            report['helmet_surfaces'].append(dict(tick=tick, source_clock=clock,
                actual_native_inherited_body=S.surfaces(own, actual), source56_HOST_CF=S.surfaces(own, helmet(pose(source_local[at], carrier))),
                dense16_HOST_CF=S.surfaces(own, helmet(pose(decode16[at], carrier))),
                uniform32linear_HOST_CF=S.surfaces(own, helmet(pose(decode32[at], carrier)))))
        report['precision_geometry_feasible'] = {name: maxima[key] <= .01 and all(
            r[field]['touching_or_intersecting_surface_pairs_at1e6'] == 0 and r[field]['transverse_surface_crossing_pairs'] == 0
            for r in report['helmet_surfaces']) for name, key, field in (
                ('dense16', 'source_to_dense16', 'dense16_HOST_CF'), ('uniform32linear', 'source_to_uniform32', 'uniform32linear_HOST_CF'))}
        report['completed'] = True
    except BaseException:
        report['exception'] = traceback.format_exc(); raise
    finally:
        checks = {'original275_RAW_exact': V.V2.snapshot(source, 275) == original,
            **{n: hashes(Path(n)) == h for n, h in protected.items()},
            **{str(q): q.read_bytes() == raw for q, raw in watched.items()},
            'all_helpers_exact': all(sha(Path(n).read_bytes()) == h for n, h in helpers.items())}
        report['final_protection'] = dict(checks=checks, all_exact=all(checks.values()))
        report['completed'] = report['completed'] and all(checks.values())
        with (out/'codec-feasibility.json').open('x', encoding='utf-8') as stream:
            json.dump(report, stream, indent=2, allow_nan=False); stream.write('\n')
        need(all(checks.values()), 'Codec diagnostic input protection failed')
    print(json.dumps(dict(completed=True, packet_written=False, maxima=report['maximum_errors_native_game_units'],
        feasibility=report['precision_geometry_feasible'])))


if __name__ == '__main__':
    main()
