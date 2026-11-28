"""V5: preserve genuine native16 STEP-only body programs at fractional times.

Body motion is relative to each joint's rest: ownRestR * oldRestR^-1 * oldR;
translation displacement scales by the ratio of actual local bind lengths.
Original hidden/control/helper programs are carried with relocation only.
Actual integer playback is checked for two cycles. Fractional full-surface
playback remains a separate requirement before any fighter qualification.
"""
import argparse
import copy
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import model_files as MF
import jointanim as JA
import figatree as FT
import shieldpose as SP

PROTECTED = {5, 14, 27}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def transport(old, own, pose, previous=None):
    before, after = JA.rest_values(old), JA.rest_values(own)
    rotation = MF.rot_zyx(*own.r) @ MF.rot_zyx(*old.r).T @ MF.rot_zyx(*(pose[k] for k in JA.ROT))
    old_length, own_length = np.linalg.norm(old.t), np.linalg.norm(own.t)
    factor = own_length / old_length if old_length > 1e-6 else 1.
    matrix = np.eye(4)
    matrix[:3, :3] = rotation * np.array([pose[k] for k in ('sx', 'sy', 'sz')])
    matrix[:3, 3] = [after[k] + (pose[k] - before[k]) * factor for k in ('tx', 'ty', 'tz')]
    return JA.decompose(matrix, previous)


def normalized(data, pointers):
    result = bytearray(data)
    for field in pointers:
        result[field:field + 4] = bytes(4)
    return bytes(result)


def source_controls(data, start, pointers, wide):
    """Reject controls that a body pose-only encoder cannot preserve."""
    cursor, visited = start, set()
    control = dict(only_step_values=True, has_value_commands=False,
                   resets_initial_step=False, native16=not wide)
    while cursor not in visited:
        visited.add(cursor)
        if wide:
            word = MF.u32(data, cursor)
            op, flags = word >> 25, (word >> 15) & 1023
            if op == 0:
                return control
            if op in (1, 14):
                cursor = pointers[cursor + 4]
                continue
            if op not in range(2, 12):
                raise ValueError('Native32 body path/control requires explicit preservation: ' + str(op))
            if op in (3, 4, 5, 6, 8, 9, 10, 11):
                control['has_value_commands'] = True
                control['only_step_values'] &= op in (10, 11)
            cursor += 4
            if op in range(3, 12):
                cursor += flags.bit_count() * (8 if op in (5, 6) else 4)
        else:
            word = MF.u16(data, cursor)
            cursor += 2
            op, flags, duration = word >> 11, (word >> 1) & 1023, word & 1
            if op == 0:
                return control
            if op == 13:
                target = cursor + FT.s16(data, cursor)
                control.update(loop_target=target,
                    starts_with_step=(MF.u16(data, start) >> 11) in (FT.STEP, FT.STEP_BLOCK),
                    resets_initial_step=(target == start and
                        (MF.u16(data, start) >> 11) in (FT.STEP, FT.STEP_BLOCK)))
                return control
            if op not in range(1, 12) or flags & 8:
                raise ValueError('Native16 body path/control requires explicit preservation: ' + str(op))
            if op in (2, 3, 4, 5, 7, 8, 9, 10):
                control['has_value_commands'] = True
                control['only_step_values'] &= op in (FT.STEP, FT.STEP_BLOCK)
            cursor += 2 if duration else 0
            if op in range(2, 11):
                cursor += flags.bit_count() * (4 if op in (4, 5) else 2)
    return control


def step_eligible(rows, loop, wide, control):
    """Finite STEP-only native16 programs, or measured closed original reset loops."""
    if wide or not control or not control['only_step_values'] or not control['has_value_commands']:
        return False
    if not loop:
        return True
    if not control['resets_initial_step']:
        return False
    rotation = float(np.max(np.abs(MF.rot_zyx(*(rows[0][k] for k in JA.ROT)) -
                                       MF.rot_zyx(*(rows[-1][k] for k in JA.ROT)))))
    translation = max(abs(rows[0][k] - rows[-1][k]) for k in ('tx', 'ty', 'tz'))
    scale = max(abs(rows[0][k] - rows[-1][k]) for k in ('sx', 'sy', 'sz'))
    return rotation <= 1e-6 and translation <= 1e-6 and scale <= 1e-6 and \
        np.max(np.abs(JA.matrix(rows[0]) - JA.matrix(rows[-1]))) <= 1e-6


def encode_step(tracks, loop):
    """Actual native16 STEP at0, then STEP_BLOCK1 per original integer boundary."""
    order = sorted(tracks)
    flags = sum(1 << t for t in order)
    raw = bytearray(FT._cmd(FT.STEP, flags))

    def values(frame):
        return b''.join(struct.pack('>h', FT._q(tracks[t][frame], FT.VALUE_SCALE[FT._kind(t)])) for t in order)

    raw.extend(values(0))
    final = len(next(iter(tracks.values()))) - 1
    keys = [0] + [frame for frame in range(1, final + 1)
                  if any(tracks[t][frame] != tracks[t][frame - 1] for t in order)]
    if keys[-1] != final:
        keys.append(final)
    for a, frame in zip(keys, keys[1:]):
        raw.extend(FT._cmd(FT.STEP_BLOCK, flags, frame - a))
        raw.extend(values(frame))
    if loop:
        displacement = -(len(raw) + 2)
        if displacement < -32768:
            raise ValueError('Original initial-STEP loop exceeds signed native16 displacement')
        raw.extend(FT._cmd(FT.LOOP, 0) + struct.pack('>h', displacement))
    else:
        raw.extend(FT._cmd(FT.END, 0))
    raw.extend(bytes(-len(raw) % 4))
    return bytes(raw)


def encode_body(rows, rest, loop, wide, original_control=None):
    values = {key: [row[key] for row in rows] for key in JA.EDITABLE}
    if wide:
        script, links, _ = JA.build(dict(frames=len(rows) - 1, loop=loop, loop_start=0, samples=values),
                                    rest, keep_tracks=JA.EDITABLE)
        return script, links
    tracks = {JA.NAMES.index(key): seq for key, seq in values.items()
              if any(abs(value - rest[key]) > 1e-7 for value in seq)}
    if not tracks:
        tracks = {0: values['rx']}
    if step_eligible(rows, loop, wide, original_control):
        return encode_step(tracks, loop), []
    # Use the existing writer, with interpolation error kept below the physical
    # fixed-point packing step. No shared writer tolerances are changed.
    matrix = np.array(list(tracks.values()))
    tolerance = np.array([.0001 if track < 3 else .005 if track < 7 else .00001
                          for track in tracks])[:, None]
    keys = FT._linear_keys(matrix, tolerance, ())
    raw = FT.encode_linear(tracks, keys, loop)
    # 09DA's original LOOP replays its initial STEP. Nearest-Euler transport
    # unwraps its full turn to -2pi; looping past STEP would interpolate from
    # that endpoint into the first cycle's keys. Reset only this measured class
    # of closed full-turn loops, never a different original loop entry.
    branch_turn = any(abs(rows[-1][k] - rows[0][k]) > math.pi for k in JA.ROT)
    if loop and branch_turn and original_control and original_control['resets_initial_step']:
        first, last = JA.matrix(rows[0]), JA.matrix(rows[-1])
        rotation = float(np.max(np.abs(MF.rot_zyx(*(rows[0][k] for k in JA.ROT)) -
                                           MF.rot_zyx(*(rows[-1][k] for k in JA.ROT)))))
        translation = max(abs(rows[0][k] - rows[-1][k]) for k in ('tx', 'ty', 'tz'))
        scale = max(abs(rows[0][k] - rows[-1][k]) for k in ('sx', 'sy', 'sz'))
        if rotation > 1e-6 or translation > 1e-6 or scale > 1e-6 or np.max(np.abs(first-last)) > 1e-6:
            raise ValueError('Original initial-STEP full-turn loop does not close in physical TRS')
        # Locate the terminal instruction from the actual writer layout, not
        # by searching value bytes that might resemble an opcode.
        initial_step_bytes = 2 + 2 * len(tracks)
        terminal = initial_step_bytes + (len(keys) - 1) * (4 + 2 * len(tracks))
        if FT.u16(raw, terminal) != FT.LOOP << 11 or \
                terminal + 2 + FT.s16(raw, terminal + 2) != initial_step_bytes:
            raise ValueError('Actual native16 linear writer terminal layout changed')
        if terminal + 2 > 32768:
            raise ValueError('Initial-STEP loop displacement exceeds signed native16 range')
        reset = bytearray(raw)
        struct.pack_into('>h', reset, terminal + 2, -(terminal + 2))
        raw = bytes(reset)
    return raw, []


def build_resource(native, own, data, head, flags):
    scripts, pointers = FT.pointer_array(data, head)
    order, wide = FT.joint_order(native, flags), bool(flags & 8)
    if len(scripts) != len(order):
        raise ValueError('Complete actual native joint/control array required')
    out, destinations, originals, checks = bytearray(4 * len(order)), {}, [], []
    step_bodies = []
    expected_frames = FT.load(native, data, head, flags)['frames']
    for slot, (game_joint, script) in enumerate(zip(order, scripts)):
        body = game_joint - 4
        if script is None:
            continue
        if body < 0 or body in PROTECTED:
            originals.append((slot, script))
            continue
        original_control = source_controls(data, script, pointers, wide)
        old_joint, own_joint = native.details['hi']['joints'][body], own.details['hi']['joints'][body]
        playback = FT.play(data, pointers, script, JA.rest_values(old_joint), anim_joint=wide)
        rows, previous = [], None
        for frame in range(playback['frames'] + 1):
            pose = {key: playback['samples'][key][frame] for key in JA.EDITABLE}
            row = transport(old_joint, own_joint, pose, previous)
            rows.append(row)
            previous = row
        raw, links = encode_body(rows, JA.rest_values(own_joint), playback['loop'], wide, original_control)
        if step_eligible(rows, playback['loop'], wide, original_control):
            step_bodies.append(body)
        if raw is None:
            raise ValueError('An original body script disappeared')
        offset = len(out)
        destinations[slot * 4] = offset
        out.extend(raw)
        out.extend(bytes(-len(out) % 4))
        destinations.update({offset + field: offset + target for field, target in links})
        checks.append((game_joint, script, offset, playback['frames'], playback['loop']))
    blob_start = len(out)
    out.extend(data)
    out.extend(bytes(-len(out) % 4))
    for field, destination in pointers.items():
        destinations[blob_start + field] = blob_start + destination
    for slot, script in originals:
        destinations[slot * 4] = blob_start + script
    fields = sorted(destinations)
    if not fields or len(out) >= 0x3FFFC:
        raise ValueError('Own axis-retargeted animation exceeds native resource range')
    for i, field in enumerate(fields):
        following = fields[i + 1] if i + 1 < len(fields) else 0x3FFFC
        if field % 4 or destinations[field] % 4:
            raise ValueError('Native axis retarget relocation is unaligned')
        struct.pack_into('>HH', out, field, following // 4, destinations[field] // 4)
    result = bytes(out)
    links = MF.chain(result, fields[0])
    if links != destinations or normalized(result[blob_start:blob_start + len(data)], pointers) != normalized(data, pointers):
        raise ValueError('Original hidden/control/helper blob changed outside relocation fields')
    errors = dict(rotation_matrix=0., translation=0., scale=0.)
    observations = 0
    for game_joint, old_start, own_start, frames, loop in checks:
        body = game_joint - 4
        old_joint, own_joint = native.details['hi']['joints'][body], own.details['hi']['joints'][body]
        own_playback = FT.play(result, links, own_start, JA.rest_values(own_joint), anim_joint=wide)
        if own_playback['frames'] != frames or own_playback['loop'] != loop:
            raise ValueError('Native body duration/loop changed: ' + str((body, frames, own_playback['frames'])))
        count = 2 * (frames + 1) + 1
        before = MF.simulate_anim(data, pointers, old_start, count)[0] if wide else FT.simulate16(data, old_start, count)[0]
        after = MF.simulate_anim(result, links, own_start, count)[0] if wide else FT.simulate16(result, own_start, count)[0]
        old_state, own_state, previous = JA.rest_values(old_joint), JA.rest_values(own_joint), None
        for frame, (old_raw, own_raw) in enumerate(zip(before, after)):
            old_state.update({JA.NAMES[key]: value for key, value in old_raw.items() if key != 3})
            own_state.update({JA.NAMES[key]: value for key, value in own_raw.items() if key != 3})
            wanted = transport(old_joint, own_joint, old_state, previous)
            previous = wanted
            rotation = float(np.max(np.abs(MF.rot_zyx(*(own_state[k] for k in JA.ROT)) -
                                            MF.rot_zyx(*(wanted[k] for k in JA.ROT)))))
            translation = max(abs(own_state[k] - wanted[k]) for k in ('tx', 'ty', 'tz'))
            scale = max(abs(own_state[k] - wanted[k]) for k in ('sx', 'sy', 'sz'))
            errors['rotation_matrix'] = max(errors['rotation_matrix'], rotation)
            errors['translation'] = max(errors['translation'], translation)
            errors['scale'] = max(errors['scale'], scale)
            observations += 9
            if rotation > .0021 or translation > .131 or scale > .00014:
                raise ValueError('Actual two-cycle axis retarget exceeds fixed-point packing bounds: ' +
                                 str((body, frame, rotation, translation, scale)))
    decoded = FT.load(own, result, fields[0], flags)
    if decoded['note'] or decoded['frames'] != expected_frames:
        raise ValueError('Whole-file native joint/duration contract changed')
    return result, dict(internal_head=fields[0], external_head=0x3FFFC, bytes=len(result),
        source_blob_offset=blob_start, source_blob_bytes=len(data), original_normalized_blob_sha256=hashlib.sha256(normalized(data, pointers)).hexdigest(),
        hidden_control_helper_programs_preserved=True, body_tracks_retargeted=len(checks),
        actual_native16_STEP_only_body_programs_preserved=step_bodies,
        genuine_LINEAR_CUBIC_body_programs_keep_prior_writer_and_guards=True,
        inherited_scripts=len(originals), decoded_frames=expected_frames,
        actual_two_cycle_channel_observations=observations, maximum_errors=errors)


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing heavy lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--donor-dir', type=Path, required=True)
    parser.add_argument('--fit-dir', type=Path, required=True)
    parser.add_argument('--bank-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    donor, fit_dir, bank_dir, output = (p.resolve() for p in
        (args.donor_dir, args.fit_dir, args.bank_dir, args.output_dir))
    if output.exists():
        raise FileExistsError('Preserve every real axis-bank attempt')
    fit = json.loads((fit_dir / 'native-fit-study.json').read_text())
    bank = json.loads((bank_dir / 'native-bank.json').read_text())
    sentinel_path = bank_dir / 'file-zero-engine-proof.json'
    sentinel = json.loads(sentinel_path.read_text())
    if sentinel['captured_ROM_sha256'] != bank['native_roster_ROM_sha256'] or \
            len(sentinel['actual_engine_words']) != 6 or len(sentinel['actual_action_rows']) != 12 or \
            [row['slot'] for row in sentinel['actual_menu_rows']] != [7]:
        raise ValueError('Actual native File0 loader/NULL-body branch and unchanged rows required')
    descriptor = json.loads((donor / 'manifest.json').read_text())
    files = descriptor['fighter_files']
    if fit['schema'] != 'godzilla-bowser-native28-axis-fit-study-v2' or sha(fit['candidate']) != fit['candidate_sha256']:
        raise ValueError('Exact fresh axis-correct own fit required')
    native = MF.load(donor / files['main'], donor / files['char'], files['main_int_head'],
                     files['main_ext_head'], files['char_int_head'])
    own = copy.deepcopy(native)
    for old, new, row in zip(native.details['hi']['joints'], own.details['hi']['joints'], fit['joints']):
        values = row['bind_local_values']
        new.t[:] = [values[k] for k in ('tx', 'ty', 'tz')]
        new.r[:] = [values[k] for k in JA.ROT]
        new.s[:] = [values[k] for k in ('sx', 'sy', 'sz')]
        new.world[:] = row['bind_world_native']
        if old.index in PROTECTED and np.max(np.abs(JA.matrix(JA.rest_values(old)) - JA.matrix(JA.rest_values(new)))) > 2e-5:
            raise ValueError('Protected actual hidden/item helper local contract changed')
    output.mkdir(parents=True)
    (output / 'animations').mkdir()
    records = {}
    for key, row in bank['original_resources'].items():
        if sha(row['binary']) != row['binary_sha256']:
            raise ValueError('Original immutable native resource changed')
        if row['file_id'] == 0:
            records[key] = dict(original_descriptor_preserved=True, retargeted=False, no_animation_File=0)
            continue
        if row.get('parser_note') or row.get('parser_error'):
            raise ValueError('Unresolved actual nonzero resource cannot be omitted: ' + key)
        print('retargeting ' + key, flush=True)
        result, report = build_resource(native, own, Path(row['binary']).read_bytes(), row['internal_head'], row['flags'])
        path = output / 'animations' / (format(row['file_id'], '04X') + '.bin')
        if path.exists() and path.read_bytes() != result:
            raise ValueError('One File requires incompatible per-route own retargets')
        path.write_bytes(result)
        records[key] = dict(report, original_File=row['file_id'], flags=row['flags'], binary=str(path),
                            original_sha256=row['binary_sha256'], binary_sha256=sha(path))
    report = dict(pass_all=True, native_fit_sha256=sha(fit_dir / 'native-fit-study.json'),
        original_bank_sha256=sha(bank_dir / 'native-bank.json'), resources=records,
        actual_File0_engine_proof_sha256=sha(sentinel_path),
        own_axis_rotation_and_length_scaled_translation=True, inherited_hidden_controls_helpers_exact=True,
        parameter_rows=bank['actual_parameter_rows'], action_rows=bank['native_action_rows'], menu_rows=bank['native_menu_rows'],
        actual_retargeted_nonzero_Files=sum('binary' in r for r in records.values()),
        fractional_full_surface_and_source_Action_review_pending=True,
        shield_retarget_and_native_model_export_pending=True, native_fighter=False, installed=False)
    (output / 'native-axis-bank.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(dict(pass_all=True, resources=report['actual_retargeted_nonzero_Files'], native_fighter=False)))


if __name__ == '__main__':
    main()
