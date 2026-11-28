"""Retarget the actual native shield through the existing pose-file writer."""
import argparse
import copy
import json
import os
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
from SSB import N64, SSBtbl
import model_files as MF
import jointanim as JA
import shieldpose as SP
from scripts.godzilla.retarget_axis_bank import sha, transport, PROTECTED


def named(values):
    return {JA.NAMES[key]: value for key, value in values.items() if key != 3}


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
        raise FileExistsError('Preserve every actual own-axis shield attempt')
    fit = json.loads((fit_dir / 'native-fit-study.json').read_text())
    bank = json.loads((bank_dir / 'native-axis-bank.json').read_text())
    descriptor = json.loads((donor / 'manifest.json').read_text())
    files = descriptor['fighter_files']
    if not bank['pass_all'] or bank['native_fit_sha256'] != sha(fit_dir / 'native-fit-study.json'):
        raise ValueError('Complete actual own-axis bank for the same reviewed fit required')
    native = MF.load(donor / files['main'], donor / files['char'], files['main_int_head'],
                     files['main_ext_head'], files['char_int_head'])
    own = copy.deepcopy(native)
    for joint, row in zip(own.details['hi']['joints'], fit['joints']):
        values = row['bind_local_values']
        joint.t[:] = [values[key] for key in ('tx', 'ty', 'tz')]
        joint.r[:] = [values[key] for key in JA.ROT]
        joint.s[:] = [values[key] for key in ('sx', 'sy', 'sz')]
        joint.world[:] = row['bind_world_native']
    table = SSBtbl.fromROM(N64(Path(descriptor['source']['rom']).read_bytes()))
    main = table[0xA80]
    if bytes(main.extract('data')) != native.main:
        raise ValueError('Actual original matched Giga main required')
    ids = [int.from_bytes(main.idx[i:i + 2], 'big') for i in range(0, len(main.idx), 2)]
    file_id = ids[list(native.main_ext).index(native.attr + SP.A_LOOKUP)]
    if file_id != 0xA77:
        raise ValueError('Actual measured original native shield File changed')
    entry = table[file_id]
    original = bytes(entry.extract('data'))
    before = SP.load(native, original, entry.tbl)
    timeline = SP.timeline(before)
    blend = dict(turn={}, neutral={}, edited=[])
    wanted_neutral, wanted_turn = {}, {}
    for i, game_joint in enumerate(before['order']):
        body = game_joint - 4
        if body < 0 or body in PROTECTED:
            continue
        name = before['names'][i]
        old_joint, own_joint = native.details['hi']['joints'][body], own.details['hi']['joints'][body]
        neutral = transport(old_joint, own_joint, named(SP.values_of(before['lookup'][i])))
        blend['neutral'][name] = JA.matrix(neutral).reshape(-1).tolist()
        wanted_neutral[i] = neutral
        values, previous = [], None
        for frame in timeline[i]:
            value = transport(old_joint, own_joint, named(frame), previous)
            values.append(value)
            previous = value
        wanted_turn[i] = values
        blend['turn'][name] = [JA.matrix(value).reshape(-1).tolist() for value in values]
        blend['edited'].extend([['neutral', name], ['turn', name]])
    built = SP.build_file(before, blend, data=original)
    if built is None:
        raise ValueError('Own-axis native shield unexpectedly unchanged')
    for k, offset in enumerate(built['sectors']):
        own.main_ext[own.attr + SP.A_SECTORS + k * 4] = offset
    own.main_ext[own.attr + SP.A_LOOKUP] = built['lookup']
    after = SP.load(own, built['data'], built['int_head'])
    if before['order'] != after['order']:
        raise ValueError('Actual native guard joint order changed')
    own_timeline = SP.timeline(after)
    maximum, observations, preserved = dict(rotation_matrix=0., translation=0., scale=0.), 0, 0

    def compare(wanted, actual):
        nonlocal observations
        errors = dict(rotation_matrix=float(np.max(np.abs(MF.rot_zyx(*(wanted[k] for k in JA.ROT)) -
                                                       MF.rot_zyx(*(actual[k] for k in JA.ROT))))),
            translation=max(abs(wanted[k] - actual[k]) for k in ('tx', 'ty', 'tz')),
            scale=max(abs(wanted[k] - actual[k]) for k in ('sx', 'sy', 'sz')))
        for key in errors:
            maximum[key] = max(maximum[key], errors[key])
        if errors['rotation_matrix'] > .00065 or errors['translation'] > .055 or errors['scale'] > .00011:
            raise ValueError('Actual own-axis shield exceeds existing float writer packing bounds: ' + str(errors))
        observations += 9

    for i, game_joint in enumerate(before['order']):
        body = game_joint - 4
        if body < 0 or body in PROTECTED:
            if SP.values_of(before['lookup'][i]) != SP.values_of(after['lookup'][i]):
                raise ValueError('Hidden/control/helper shield neutral changed')
            for old_sector, new_sector in zip(before['sectors'], after['sectors']):
                old_script, new_script = old_sector['scripts'][i], new_sector['scripts'][i]
                if (old_script is None) != (new_script is None):
                    raise ValueError('Original hidden/control/helper shield NULL script changed')
                if old_script is not None:
                    old_raw, new_raw = SP.script_bytes(original, old_script), SP.script_bytes(built['data'], new_script)
                    if old_raw is None or old_raw != new_raw:
                        raise ValueError('Original hidden/control/helper shield program bytes changed')
                    preserved += 1
            continue
        compare(wanted_neutral[i], named(SP.values_of(after['lookup'][i])))
        for wanted, actual in zip(wanted_turn[i], own_timeline[i]):
            compare(wanted, named(actual))
    output.mkdir(parents=True)
    (output / 'shield_pose.bin').write_bytes(built['data'])
    report = dict(pass_all=True, native_fit_sha256=sha(fit_dir / 'native-fit-study.json'),
        native_axis_bank_sha256=sha(bank_dir / 'native-axis-bank.json'), actual_original_File=file_id,
        original_bytes=len(original), output_bytes=len(built['data']),
        shield_pose_sha256=sha(output / 'shield_pose.bin'), internal_head=built['int_head'], external_head=0x3FFFC,
        lookup=built['lookup'], sectors=built['sectors'], actual_guard_order=before['order'],
        decoded_pose_channel_observations=observations, maximum_errors=maximum,
        original_hidden_control_helper_programs_byte_exact=preserved,
        existing_writer='scripts/ssb64_model/shieldpose.py:build_file',
        installed=False, native_fighter=False, fractional_surface_review_pending=True)
    (output / 'native-axis-shield.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(dict(pass_all=True, actual_shield_file=hex(file_id), observations=observations,
                          maximum_errors=maximum, native_fighter=False)))


if __name__ == '__main__':
    main()
