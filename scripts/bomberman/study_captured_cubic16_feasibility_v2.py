"""One finite native16 RATE/CUBIC fit on qualified56; in-memory only.

Preserves the frozen linear-control endpoint words. The source Action, flags,
bindings, old198 packets and runtime are never changed. Reuses the frozen
whole-mesh/carrier diagnostic in a private namespace, not shared globals.
"""
import argparse
import ast
import inspect
import json
from pathlib import Path
import struct
import sys
import textwrap

import numpy as np

ROOT = Path(__file__).absolute().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman import study_captured_codec_precision_v1 as B
from scripts.mises import cubic_interval as C
from scripts.godzilla import motion_samples as G

BASE_SHA = '22340ca864ffef9b5b938eea96d417e404aa6c073820fc4fef67c7d09facd3e3'
MATH_SHA = '1fc3bd84e0de068030eb3667b48a21cd62e5e8ccf12a2aba4fe98ca4fc35c0b5'
READER_SHA = '7fb5b910c8f5fc3c0b19650e7331ad66597d751a388da1874066871c1d91a964'
MERGED_SHA = '71dfbc59f1edd6a50d7099c8b7a1fcdee57a6bf9b6f3848abc917fafd7c60043'
LINEAR_SHA = 'a4dfff192aac64c59c4924308cb4eb09437cf6c51b78e4408407382a77aa73a7'
DENSE_BYTES_SHA = 'd5fa61674b3f8d440fb4951746fd50127a2a24f798be6dab5a1958b91abd7020'
VALUE = np.array([512.]*3+[4.]*3+[4096.]*3)
RATE = np.array([512.]*3+[32.]*3+[8192.]*3)
BITS = (0, 1, 2, 4, 5, 6, 7, 8, 9)
TIMES = np.array([.25, .5, .75])
BASIS = np.column_stack((TIMES**3-2*TIMES**2+TIMES, TIMES**3-TIMES**2))
# Exact rational pseudoinverse of the predeclared3x2 Hermite rate basis.
PSEUDOINVERSE = np.array([[344/51, 32/17, -200/51], [200/51, -32/17, -344/51]])
STATE = {}
EXTRA = ('scripts/bomberman/study_captured_cubic16_feasibility_v2.py',
    'scripts/bomberman/study_captured_cubic16_feasibility_v1.py',
    'scripts/mises/cubic_interval.py', 'scripts/godzilla/motion_samples.py',
    'artifacts/achilles/research/native/ftanim.c', 'artifacts/scorpion/research/objanim.c',
    'artifacts/bomberman/runtime-draft/native/objdef.h',
    'artifacts/subzero/run-cubic-feasibility-20261208-v1/primitive-controls.json',
    'artifacts/bomberman/captured-tuck-codec-feasibility-20261208-v1/codec-feasibility.json')


def observed_fit():
    """Exact pinned fit_rates; return its internal rates too, without refitting."""
    tree = ast.parse(textwrap.dedent(inspect.getsource(C.fit_rates)))
    returns = [n for n in ast.walk(tree) if isinstance(n, ast.Return)]
    B.need(len(returns) == 1 and ast.unparse(returns[0].value) == 'packed.astype(int)', 'Pinned one-solve math changed')
    returns[0].value = ast.Tuple(elts=[returns[0].value, ast.Name(id='rates', ctx=ast.Load()),
        ast.Name(id='values', ctx=ast.Load())], ctx=ast.Load())
    namespace = dict(C.__dict__)
    exec(compile(ast.fix_missing_locations(tree), '<private exact LS rate observation>', 'exec'), namespace)
    return namespace['fit_rates']


def signed_words(values):
    values = np.asarray(values)
    B.need(np.isfinite(values).all() and np.equal(values, np.rint(values)).all()
        and (values >= -32768).all() and (values <= 32767).all(), 'Signed16 values/rates must not clamp')
    return struct.pack('>'+'h'*values.size, *map(int, values.flat))


def strict_script(initial, intervals, selected):
    flags = sum(1 << BITS[i] for i in selected)
    out = bytearray(struct.pack('>H', (B.FT.STEP << 11)|(flags << 1)))
    out += signed_words(initial[selected])
    for endpoints, rates in intervals:
        out += struct.pack('>H', (B.FT.RATE << 11)|(flags << 1)) + signed_words(rates[0, selected])
        out += struct.pack('>HH', (B.FT.CUB_BLOCK << 11)|(flags << 1)|1, 1)
        out += signed_words(np.column_stack((endpoints[1, selected], rates[1, selected])))
    out += b'\0\0'; out += bytes(-len(out)%4)
    return bytes(out)


def parse_script(raw, start, end):
    """Only STEP,3×(RATE,CUB_BLOCK1),END and atmost3zero pad bytes."""
    pc = start
    def word(signed=False):
        nonlocal pc
        B.need(pc+2 <= end, 'Truncated finite cubic script')
        value = struct.unpack_from('>h' if signed else '>H', raw, pc)[0]; pc += 2
        return value
    first = word(); flags = (first >> 1)&1023
    B.need(first == (B.FT.STEP << 11)|(flags << 1) and flags and not flags&8, 'Expected nonempty STEP')
    selected = [i for i, bit in enumerate(BITS) if flags & (1 << bit)]
    initial = [word(True) for _ in selected]; intervals = []
    for _ in range(3):
        B.need(word() == (B.FT.RATE << 11)|(flags << 1), 'Each interval needs its own RATE')
        start_rates = [word(True) for _ in selected]
        B.need(word() == (B.FT.CUB_BLOCK << 11)|(flags << 1)|1 and word() == 1, 'Expected finite CUB_BLOCK duration1')
        pairs = np.array([[word(True), word(True)] for _ in selected])
        intervals.append((pairs[:, 0], np.array(start_rates), pairs[:, 1]))
    B.need(word() == 0 and 0 <= end-pc <= 3 and not any(raw[pc:end]), 'Unexpected finite end/padding')
    return selected, np.array(initial), intervals


def encode_controls(fighter, source):
    linear, _ignored32, _old_intrinsic, encoding = B.encode_controls(fighter, source)
    B.need(B.sha(linear) == DENSE_BYTES_SHA, 'Actual dense16control endpoint authority changed')
    baseline = B.FT.load(fighter, linear, flags=B.SOURCE_FLAGS)
    order = B.FT.joint_order(fighter, B.SOURCE_FLAGS); fit = observed_fit(); scripts = []; ledger = []; ideals = {}
    for game, track_row in zip(order, encoding['track_ledger']):
        name = B.SP.joint_name(game); selected = [B.JA.EDITABLE.index(k) for k in track_row['channels']]
        rest = B.rest_for(fighter, name)
        integer = []; previous = None
        for q in (0, 4, 8, 12):
            v = B.JA.decompose(source[q][name], previous); integer.append(v); previous = v
        desired = []
        for q in range(13):
            t = q/4; left, right = min(int(t), 3), min(int(t)+1, 3); weight = t-left
            reference = {k: (1-weight)*integer[left][k]+weight*integer[right][k] for k in B.JA.EDITABLE}
            values = B.JA.decompose(source[q][name], reference)
            desired.append([values[k] for k in B.JA.EDITABLE])
        desired = np.asarray(desired)
        packed = np.array([[round(baseline['values'].get(name, {}).get(k, [rest[k]]*4)[t]*VALUE[i])
            for i, k in enumerate(B.JA.EDITABLE)] for t in range(4)], dtype=int)
        signed_words(packed)
        intervals = []; ideal_rows = []
        for interval in range(3):
            target = desired[4*interval:4*interval+5]; endpoints = packed[interval:interval+2]
            rates, unrounded, quantized_values = fit(target, endpoints)
            # Linearity of the exact fixed3x2 LS problem gives the unquantized
            # endpoint reference without another candidate fit or rate round.
            unquantized_values = np.array([[integer[interval+i][k] for k in B.JA.EDITABLE] for i in (0, 1)])
            fixed_q = (2*TIMES**3-3*TIMES**2+1)[:, None]*quantized_values[0] + (-2*TIMES**3+3*TIMES**2)[:, None]*quantized_values[1]
            fixed_u = (2*TIMES**3-3*TIMES**2+1)[:, None]*unquantized_values[0] + (-2*TIMES**3+3*TIMES**2)[:, None]*unquantized_values[1]
            ideal_rates = unrounded + PSEUDOINVERSE @ (fixed_q-fixed_u)
            intervals.append((endpoints, rates)); ideal_rows.append((unquantized_values, ideal_rates))
            ledger.append(dict(game=game, name=name, interval=interval, selected_channels=track_row['channels'],
                frozen_endpoint_words=endpoints.tolist(), fitted_unrounded_rates=unrounded.tolist(),
                signed16_rates=rates.tolist(), ideal_endpoint_reference_rates=ideal_rates.tolist()))
        ideals[name] = ideal_rows
        scripts.append(strict_script(packed[0], intervals, selected) if selected else None)
    cubic = B.FT.write_file(scripts); intrinsic = []
    for clock in B.CLOCKS:
        interval = min(int(clock), 2); t = min(clock-interval, 1.)
        local = dict(TransN=np.eye(4), XRotN=np.eye(4), YRotN=np.eye(4))
        for j in fighter.details['hi']['joints']:
            local[f'joint_{j.index:02d}'] = B.matrix(B.JA.rest_values(j))
        for name, rows in ideals.items():
            values, rates = rows[interval]; row = C.hermite(values[0], values[1], rates[0], rates[1], t)
            local[name] = B.matrix(dict(zip(B.JA.EDITABLE, row)))
        intrinsic.append(local)
    STATE['rate_fit'] = ledger
    STATE['linear_control_reproduced_sha256'] = B.sha(linear)
    encoding.update(candidate='native16 independent-rate cubic3intervals', one_candidate_fit_and_rate_round_per_interval=True,
        source_Action_changed=False, fixed_endpoint_words_from_actual_dense16=True,
        native_VALUE_factors=VALUE.tolist(), native_RATE_factors=RATE.tolist())
    return linear, cubic, intrinsic, encoding


def decode_quarters(fighter, raw, flags):
    if B.sha(raw) == DENSE_BYTES_SHA:
        return B.decode_quarters(fighter, raw, flags)
    B.need(flags == 0x80000001, 'No formatbit8 promotion in cubic16study')
    decoded = B.FT.load(fighter, raw, flags=flags)
    array, _ = B.FT.pointer_array(raw, B.FT.first_pointer_head(raw))
    B.need(decoded['frames'] == 4 and decoded['note'] is None and len(array) == 25
        and B.FT.joint_order(fighter, flags) == [2, *range(4, 28)], 'Exact finite25-array/4clock consumer required')
    starts = sorted({x for x in array if x is not None}); ends = dict(zip(starts, starts[1:]+[len(raw)]))
    out = [dict(TransN=np.eye(4), XRotN=np.eye(4), YRotN=np.eye(4)) for _ in B.CLOCKS]; checks = 0; sampled = {}
    for name, script in zip(decoded['names'], array):
        rest = B.rest_for(fighter, name)
        if script is None:
            rows = [{} for _ in range(33)]
        else:
            selected, initial, intervals = parse_script(raw, script, ends[script])
            rows = G.sample16(raw, script, 33, step=.25)[0]
            integers = B.FT.simulate16(raw, script, 9)[0]
            native_integer = G.sample16(raw, script, 9, step=1.)[0]
            B.need(integers == native_integer, 'Independenttypedreader integer semantics mismatch')
            for q, row in enumerate(rows):
                interval, t = min(q//4, 2), min(q/4-min(q//4, 2), 1.)
                values = initial if interval == 0 else intervals[interval-1][0]
                target, start_rate, end_rate = intervals[interval]
                analytic = C.hermite(values/VALUE[selected], target/VALUE[selected], start_rate/RATE[selected], end_rate/RATE[selected], t)
                B.need(all(abs(float(row[BITS[i]])-float(value)) <= 1e-9 for i, value in zip(selected, analytic)),
                    'Typedquarterreader differs from finitegrammar Hermite evaluation')
        current = dict(rest); sequences = {k: [] for k in B.JA.EDITABLE}
        for row in rows:
            for k in B.JA.EDITABLE:
                current[k] = float(row.get(B.JA.NAMES.index(k), current[k])); sequences[k].append(current[k])
        for k, sequence in sequences.items():
            reference = decoded['values'].get(name, {}).get(k, [rest[k]]*4)
            for t in range(4):
                B.need(struct.pack('>d', sequence[4*t]) == struct.pack('>d', reference[t]), 'Cubicinteger/quarter parity failed')
                checks += 1
        sampled[name] = sequences
    for i, clock in enumerate(B.CLOCKS):
        at = int(clock*4)
        for j in fighter.details['hi']['joints']:
            name = f'joint_{j.index:02d}'; values = B.JA.rest_values(j)
            values.update({k: seq[at] for k, seq in sampled.get(name, {}).items()}); out[i][name] = B.matrix(values)
        values = B.rest_for(fighter, 'XRotN'); values.update({k: seq[at] for k, seq in sampled['XRotN'].items()}); out[i]['XRotN'] = B.matrix(values)
    B.need(all(all(np.array_equal(out[i][n], out[12][n]) for n in out[i]) for i in (13, 14, 15)), 'Cubicheld4/5/8 doesnotfreezeexactendpoint')
    return out, dict(method='Typedstep.25 native16reader +independentfiniteHermite grammar',
        rate_division_or_duration_magnifier_used=False, exact_integer_channel_comparisons=checks), decoded


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--merged-receipt-sha256', required=True)
    args, _ = parser.parse_known_args()
    B.need(args.merged_receipt_sha256 == MERGED_SHA, 'Only genuinequalified71dfmerged56 is eligible')
    for module, expected in ((B, BASE_SHA), (C, MATH_SHA), (G, READER_SHA)):
        B.need(B.sha(Path(module.__file__).read_bytes()) == expected, 'Frozengeometry/primary-math/reader changed')
    old = ROOT/'artifacts/bomberman/captured-tuck-codec-feasibility-20261208-v1/codec-feasibility.json'
    B.need(B.sha(old.read_bytes()) == LINEAR_SHA, 'Actualcompletedlinearnegative mustremainintact')
    B.need(np.array_equal(VALUE, C.VALUE_FACTORS) and np.array_equal(RATE, C.RATE_FACTORS)
        and np.max(np.abs(PSEUDOINVERSE@BASIS-np.eye(2))) < 1e-14, 'Primarynativeunits/fixedLSbasis changed')
    # Reuse only the frozen diagnostic main. Its roles/flags are renamed in a
    # private function namespace; the actual base module remains unchanged.
    tree = ast.parse(Path(B.__file__).read_bytes()); function = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'main')
    keyword_changes = []
    class Roles(ast.NodeTransformer):
        def visit_keyword(self, node):
            if node.arg == 'uniform32linear_HOST_CF':
                keyword_changes.append(node.lineno)
                node.arg = 'cubic16_HOST_CF'
            return self.generic_visit(node)
        def visit_Constant(self, node):
            if isinstance(node.value, str):
                value = node.value.replace('uniform32linear', 'cubic16').replace('uniform32', 'cubic16')
                if value == 'bomberman-actual56-captured-dense16-cubic16-linear-feasibility-v1':
                    value = 'bomberman-actual56-finite-native16-cubic-quarter-feasibility-v2'
                if value == 'intrinsic_to_dense16': value = 'cubic_intrinsic_to_linear16_control_not_storage'
                return ast.copy_location(ast.Constant(value=value), node)
            return node
    function = Roles().visit(function)
    B.need(len(keyword_changes) == 1, 'Exact one cubic16 helmet keyword boundary required')
    addition = ast.parse("""
report['rate_fit'] = CUBIC_STATE['rate_fit']
report['linear_control_reproduced_sha256'] = CUBIC_STATE['linear_control_reproduced_sha256']
report['prior_linear_factor_receipt_sha256'] = CUBIC_LINEAR_SHA
report['existing_pose_cap_native_game_units'] = 2.
report['existing2_and_direct_contact_feasible'] = {
    name: maxima[key] <= 2. and all(r[field]['touching_or_intersecting_surface_pairs_at1e6'] == 0
        and r[field]['transverse_surface_crossing_pairs'] == 0 for r in report['helmet_surfaces'])
    for name,key,field in [('dense16','source_to_dense16','dense16_HOST_CF'),('cubic16','source_to_cubic16','cubic16_HOST_CF')]}
report['factor_scope'] = 'source_to_intrinsic is idealHermite fit with unquantizedsourceendpoints. intrinsic_to_cubic16 includes frozenendpointquantization/refit+once-ratequantization. cubic_intrinsic_to_linear16_control_not_storage is explicitly not storage-only.'
report['no_candidate_rate_search_or_source_or_binding_change'] = True
""").body
    hits = []
    for n in ast.walk(function):
        if isinstance(n, ast.Try):
            for i, node in enumerate(n.body):
                if isinstance(node, ast.Assign) and ast.unparse(node.targets[0]) == "report['completed']" and isinstance(node.value, ast.Constant) and node.value.value is True:
                    n.body[i:i] = addition; hits.append(i); break
    B.need(len(hits) == 1, 'One diagnosticcompletion addition required')
    namespace = dict(B.__dict__, FLOAT_FLAGS=0x80000001, encode_controls=encode_controls, decode_quarters=decode_quarters,
        CUBIC_STATE=STATE, CUBIC_LINEAR_SHA=LINEAR_SHA, HELPERS=tuple(dict.fromkeys((*B.HELPERS, *EXTRA))))
    exec(compile(ast.fix_missing_locations(ast.Module(body=[function], type_ignores=[])), '<private frozengeometry cubic16role adapter>', 'exec'), namespace)
    namespace['main']()


if __name__ == '__main__':
    main()
