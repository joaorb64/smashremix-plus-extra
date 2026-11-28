"""Retarget the complete native bank by bounded absolute-translation shifts.

The fit preserves native joint axes, so rotations/rates/clocks/root programs
stay original. Only body translation targets may change; opaque sharing,
spline paths, range errors and changed frame/loop contracts fail closed.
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

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import model_files as MF
import figatree as FT


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def targets(data, start, links, wide):
    """Translation target fields, channel IDs; rates/lengths are never values."""
    pointer, seen = start, set()
    while pointer is not None and pointer not in seen:
        seen.add(pointer)
        if wide:
            word = struct.unpack_from('>I', data, pointer)[0]
            op, flags = word >> 25, (word >> 15) & 1023
            if op == 0:
                return
            if op in (1, 14):
                pointer = links.get(pointer + 4)
                if pointer is None:
                    raise ValueError('Unrelocated native32 jump')
                continue
            if op == 13:
                raise ValueError('Spline translation must be explicitly retargeted')
            pointer += 4
            if op in (3, 4, 5, 6, 7, 8, 9, 10, 11, 17):
                for channel in range(10):
                    if not flags >> channel & 1:
                        continue
                    if channel in (4, 5, 6) and op not in (7, 17):
                        yield pointer, channel, 4
                    pointer += 8 if op in (5, 6) else 4
            elif op not in (2, 12, 15, 16):
                raise ValueError('Unsupported native32 command: ' + str(op))
        else:
            word = struct.unpack_from('>H', data, pointer)[0]
            pointer += 2
            op, flags, payload = word >> 11, (word >> 1) & 1023, word & 1
            if op == 0:
                return
            if op == 13:
                destination = pointer + int(struct.unpack_from('>h', data, pointer)[0] / 2) * 2
                if destination not in seen:
                    raise ValueError('Native16 loop reaches an unvisited target program')
                return
            if op == 12:
                raise ValueError('Spline translation must be explicitly retargeted')
            if op not in range(1, 15):
                raise ValueError('Unsupported native16 command: ' + str(op))
            if payload:
                pointer += 2
            if op in range(2, 12):
                for channel in range(10):
                    if not flags >> channel & 1:
                        continue
                    if op == 11:
                        continue
                    if op == 6:
                        pointer += 2
                        continue
                    if channel in (4, 5, 6):
                        yield pointer, channel, 2
                    pointer += 4 if op in (4, 5) else 2
    if pointer is None:
        raise ValueError('Unexpected native script end')


def retarget(data, head, flags, native, deltas):
    wide = bool(flags & 8)
    scripts, links = FT.pointer_array(data, head if head is not None else FT.first_pointer_head(data))
    order = FT.joint_order(native, flags)
    if len(order) != len(scripts):
        raise ValueError('Exact native body/hidden array contract required')
    requests, animated = {}, set()
    for engine_joint, start in zip(order, scripts):
        if start is None:
            continue
        for offset, channel, width in targets(data, start, links, wide):
            delta = deltas[engine_joint - 4][channel - 4] if engine_joint >= 4 else 0.
            effective = delta if wide else round(delta * 4)
            key = (offset, width)
            if key in requests and abs(requests[key] - effective) > 1e-6:
                raise ValueError('One opaque target word is shared by incompatible body/hidden shifts')
            requests[key] = effective
            animated.add((engine_joint, channel))
    result, changed = bytearray(data), []
    for (offset, width), delta in requests.items():
        if width == 2:
            old = struct.unpack_from('>h', data, offset)[0]
            value = old + delta
            if not -32768 <= value <= 32767:
                raise ValueError('Retargeted translation exceeds native signed16 range')
            struct.pack_into('>h', result, offset, value)
        else:
            old = struct.unpack_from('>f', data, offset)[0]
            value = old + delta
            if not math.isfinite(value):
                raise ValueError('Retargeted translation is nonfinite')
            struct.pack_into('>f', result, offset, value)
        if result[offset:offset + width] != data[offset:offset + width]:
            changed.append(dict(field=offset, bytes=width, old=old, new=value,
                                shift_native=delta / 4 if width == 2 else delta))
    allowed = {i for row in changed for i in range(row['field'], row['field'] + row['bytes'])}
    if any(a != b and i not in allowed for i, (a, b) in enumerate(zip(result, data))):
        raise ValueError('Nontranslation native program byte changed')
    return bytes(result), changed, animated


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
        raise FileExistsError('Preserve all native retarget attempts')
    fit = json.loads((fit_dir / 'native-fit-study.json').read_text())
    bank = json.loads((bank_dir / 'native-bank.json').read_text())
    descriptor = json.loads((donor / 'manifest.json').read_text())
    files = descriptor['fighter_files']
    native = MF.load(donor / files['main'], donor / files['char'],
                     main_int_head=files['main_int_head'], main_ext_head=files['main_ext_head'],
                     char_int_head=files['char_int_head'])
    if fit['candidate_sha256'] != sha(fit['candidate']) or len(fit['joints']) != 28:
        raise ValueError('Actual reviewed Native28 fit required')
    shifted = copy.deepcopy(native)
    deltas = []
    for old, new, row in zip(native.details['hi']['joints'], shifted.details['hi']['joints'], fit['joints']):
        local = row['bind_local_native']
        expected = MF.rot_zyx(*old.r) * old.s
        if max(abs(local[r][c] - expected[r, c]) for r in range(3) for c in range(3)) > 2e-6:
            raise ValueError('Fit changed native joint axes/scales; translation-only retarget is insufficient')
        new.t[:] = [local[i][3] for i in range(3)]
        deltas.append([float(new.t[i] - old.t[i]) for i in range(3)])
    output.mkdir(parents=True)
    (output / 'animations').mkdir()
    records, body_samples, maximum = {}, 0, 0.
    for key, row in bank['original_resources'].items():
        data = Path(row['binary']).read_bytes()
        if sha(row['binary']) != row['binary_sha256']:
            raise ValueError('Original immutable native resource changed')
        if row['file_id'] == 0:
            # This is preserved, not imported as a malformed two-pointer Figa.
            # ftMainSetStatus's actual file0 -> figatreeNULL branch is recorded
            # separately in the worklog/source-bank evidence; every row remains.
            records[key] = dict(original_descriptor_preserved=True, no_animation_File=0,
                                original_binary_sha256=row['binary_sha256'], retargeted=False)
            continue
        if row.get('parser_note') or row.get('parser_error'):
            raise ValueError('Unresolved nonzero native resource cannot be omitted: ' + key)
        retargeted, changes, animated = retarget(data, row['internal_head'], row['flags'], native, deltas)
        before = FT.load(native, data, row['internal_head'], row['flags'])
        after = FT.load(shifted, retargeted, row['internal_head'], row['flags'])
        if any(before[k] != after[k] for k in ('frames', 'loop', 'loops', 'names', 'entries', 'note', 'keys')):
            raise ValueError('Native frame/loop/tree/key contract changed: ' + key)
        error = 0.
        for name, tracks in before['values'].items():
            engine_joint = int(name[6:]) + 4 if name.startswith('joint_') else None
            for channel, values in tracks.items():
                desired_delta = 0.
                if engine_joint is not None and channel in ('tx', 'ty', 'tz'):
                    index = ('tx', 'ty', 'tz').index(channel)
                    desired_delta = deltas[engine_joint - 4][index]
                    if (engine_joint, index + 4) in animated and not row['flags'] & 8:
                        desired_delta = round(desired_delta * 4) / 4
                for old, new in zip(values, after['values'][name][channel]):
                    difference = abs(new - old - desired_delta)
                    error = max(error, difference)
                    if difference > .002:
                        raise ValueError('Actual decoded constant-shift parity failed: ' + str((key, name, channel, difference)))
                body_samples += len(values)
        path = output / 'animations' / (format(row['file_id'], '04X') + '.bin')
        if path.exists() and path.read_bytes() != retargeted:
            raise ValueError('One native File needs incompatible per-descriptor translation shifts')
        path.write_bytes(retargeted)
        records[key] = dict(original_File=row['file_id'], flags=row['flags'],
            original_sha256=row['binary_sha256'], retargeted_sha256=sha(path), binary=str(path),
            original_internal_head=row['internal_head'], original_external_head=row['external_head'],
            unchanged_byte_length=len(data), changed_translation_fields=changes,
            every_other_program_byte_exact=True, maximum_decoded_shift_error_native=error,
            frames=after['frames'], loop=after['loop'], names=after['names'])
        maximum = max(maximum, error)
    result = dict(pass_all=True, native_fit_sha256=sha(fit_dir / 'native-fit-study.json'),
        original_bank_sha256=sha(bank_dir / 'native-bank.json'), local_translation_shifts=deltas,
        resources=records, actual_retargeted_nonzero_Files=sum('binary' in r for r in records.values()),
        actual_decoded_channel_observations=body_samples, maximum_decoded_shift_error_native=maximum,
        native_rotations_rates_clocks_loops_and_hidden_programs_exact=True,
        complete_original_parameter_rows=bank['actual_parameter_rows'],
        complete_original_action_rows=bank['native_action_rows'], complete_original_menu_rows=bank['native_menu_rows'],
        whole_body_vertex_native_playback_and_editable_Action_import_pending=True,
        native_model_export_and_gameplay_still_pending=True, installed=False)
    (output / 'native-bank-retarget.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(dict(pass_all=True, nonzero_Files=result['actual_retargeted_nonzero_Files'],
                          decoded_channel_observations=body_samples, maximum_shift_error=maximum,
                          native_fighter=False)))


if __name__ == '__main__':
    main()
