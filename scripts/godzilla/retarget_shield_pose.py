"""Retarget the actual Giga Bowser shield lookup and eight sectors to own binds."""
import argparse
import copy
import json
import os
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
from SSB import N64, SSBtbl
import model_files as MF
import shieldpose as SP
from scripts.godzilla.retarget_native_bank import sha, targets


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing heavy lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--donor-dir', type=Path, required=True)
    parser.add_argument('--fit-dir', type=Path, required=True)
    parser.add_argument('--retarget-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    donor, fit_dir, retarget_dir, output = (p.resolve() for p in
        (args.donor_dir, args.fit_dir, args.retarget_dir, args.output_dir))
    if output.exists():
        raise FileExistsError('Preserve every actual shield fit attempt')
    manifest = json.loads((donor / 'manifest.json').read_text())
    fit = json.loads((fit_dir / 'native-fit-study.json').read_text())
    bank = json.loads((retarget_dir / 'native-bank-retarget.json').read_text())
    if not bank['pass_all'] or bank['native_fit_sha256'] != sha(fit_dir / 'native-fit-study.json'):
        raise ValueError('Use the same reviewed own-bind complete bank')
    files = manifest['fighter_files']
    native = MF.load(donor / files['main'], donor / files['char'],
                     files['main_int_head'], files['main_ext_head'], files['char_int_head'])
    shifted = copy.deepcopy(native)
    for old, new, row, delta in zip(native.details['hi']['joints'], shifted.details['hi']['joints'],
                                    fit['joints'], bank['local_translation_shifts']):
        new.t[:] = [row['bind_local_native'][i][3] for i in range(3)]
        if max(abs(new.t[i] - old.t[i] - delta[i]) for i in range(3)) > 1e-6:
            raise ValueError('Actual model/bank own bind mismatch')
    rom = Path(manifest['source']['rom'])
    rom_before = sha(rom)
    table = SSBtbl.fromROM(N64(rom.read_bytes()))
    main_entry = table[0xA80]
    if bytes(main_entry.extract('data')) != native.main:
        raise ValueError('Original actual Giga main must match the reviewed donor')
    ids = [int.from_bytes(main_entry.idx[i:i + 2], 'big') for i in range(0, len(main_entry.idx), 2)]
    actual_id = ids[list(native.main_ext).index(native.attr + SP.A_LOOKUP)]
    if actual_id != 0xA77 or manifest['shield']['source'] != 'ROM file 0xA77':
        raise ValueError('Use the measured original shield File')
    entry = table[actual_id]
    data = bytes(entry.extract('data'))
    before = SP.load(native, data, entry.tbl)
    links = MF.chain(data, entry.tbl)
    requests = {}

    def request(offset, delta):
        if offset in requests and abs(requests[offset] - delta) > 1e-6:
            raise ValueError('Shield target shared by incompatible own-body/hidden shifts')
        requests[offset] = float(delta)

    lookup = native.main_ext[native.attr + SP.A_LOOKUP]
    for i, game_joint in enumerate(before['order']):
        delta = bank['local_translation_shifts'][game_joint - 4] if game_joint >= 4 else [0., 0., 0.]
        for channel in range(3):
            request(lookup + MF.DOBJDESC_SIZE * i + 8 + channel * 4, delta[channel])
        for sector in before['sectors']:
            script = sector['scripts'][i]
            if script is not None:
                for offset, channel, width in targets(data, script, links, True):
                    if width != 4:
                        raise ValueError('Shield sectors must remain native32')
                    request(offset, delta[channel - 4])
    result, changes = bytearray(data), []
    for offset, delta in requests.items():
        old = MF.f32(data, offset)
        struct.pack_into('>f', result, offset, old + delta)
        if result[offset:offset + 4] != data[offset:offset + 4]:
            changes.append(dict(field=offset, old=old, new=MF.f32(result, offset), shift_native=delta))
    after = SP.load(shifted, bytes(result), entry.tbl)
    maximum, observations = 0., 0
    if before['order'] != after['order'] or before['keys'] != after['keys'] or MF.chain(result, entry.tbl) != links:
        raise ValueError('Shield order, keys or pointers changed')
    for original_sector, own_sector in zip(before['poses'], after['poses']):
        for i, (original_joint, own_joint) in enumerate(zip(original_sector, own_sector)):
            joint = before['order'][i]
            for old, new in zip(original_joint, own_joint):
                if old.keys() != new.keys():
                    raise ValueError('Shield channel set changed')
                for channel in old:
                    delta = bank['local_translation_shifts'][joint - 4][channel - 4] if joint >= 4 and 4 <= channel <= 6 else 0.
                    error = abs(new[channel] - old[channel] - delta)
                    maximum = max(maximum, error)
                    observations += 1
                    if error > .002:
                        raise ValueError('Actual shield sector constant-shift parity failed: ' + str((joint, channel, error)))
    allowed = {p for row in changes for p in range(row['field'], row['field'] + 4)}
    if any(a != b and p not in allowed for p, (a, b) in enumerate(zip(data, result))):
        raise ValueError('Nontranslation shield byte changed')
    if sha(rom) != rom_before:
        raise ValueError('Original ROM changed')
    output.mkdir(parents=True)
    (output / 'shield_pose.bin').write_bytes(result)
    report = dict(pass_all=True, actual_original_File=actual_id, original_ROM_sha256=rom_before,
        original_bytes_sha256=__import__('hashlib').sha256(data).hexdigest(),
        output_sha256=sha(output / 'shield_pose.bin'), unchanged_byte_length=len(result),
        internal_head=entry.tbl, external_head=entry.res, dependencies_hex=bytes(entry.idx).hex(),
        native_bank_retarget_sha256=sha(retarget_dir / 'native-bank-retarget.json'),
        actual_shield_joint_order=before['order'], changed_translation_fields=changes,
        decoded_sector_channel_observations=observations, maximum_shift_error_native=maximum,
        all_hidden_rotations_rates_clocks_pointers_and_nontranslation_bytes_exact=True,
        installed=False, gameplay_acceptance=False)
    (output / 'shield-retarget.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(dict(pass_all=True, shield_File=hex(actual_id), observations=observations,
                          maximum_shift_error=maximum, installed=False)))


if __name__ == '__main__':
    main()
