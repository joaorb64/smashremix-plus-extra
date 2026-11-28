"""Actual captured ordinary25 native player at anim_speed=.25 for one witness.

Fixture supplies DObj/AObj construction, local diagnostic resource lookup and
FTParts/GPU-cache construction. Actual native reset/load,16-bit parser and
ordinary body player execute from Mises's immutable qualified capture. No
new File installation, GPU, events, physical collision or gameplay claim.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import traceback
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
import numpy as np
from scripts.mises.audit_packed_motion import matrix
from scripts.mises.source_contract import PACKAGE, sha
from scripts.rodman.kit_native_fixture import (
    KitRom, KitMips, O, FP, TOP, ATTR, NODES, body_pose, install_body, fault_context)

ROM_SHA = 'b9a5a400ae19534d4b1de54eb8184c65160b254d4e1e323d8e38c48a0a94ed97'
QUIET = 0x81600000


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole lease required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--witness-dir', type=Path, required=True)
    p.add_argument('--rom', type=Path, required=True)
    p.add_argument('--output-dir', type=Path, required=True)
    a = p.parse_args()
    folder, output = a.witness_dir.resolve(), a.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='mises-actual-native-ordinary25-CUBIC-quarter-witness-v1',
                  pass_all=False, installed=False, whole879_qualified=False, rows=[])
    c = None
    def save():
        (output / 'native-quarter-witness.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    try:
        proof = json.loads((folder / 'witness.json').read_text())
        if not proof['pass_codec_geometry'] or proof['actual_vertices'] != 723 or proof['actual_sample_count'] != 5:
            raise ValueError('Actual five-pose all723 source witness must pass first')
        packet = folder / 'UTILT7-8-CUBIC-DIAGNOSTIC.bin'
        points = folder / 'actual-five-pose-surface.npz'
        if sha(packet) != proof['packet_sha256'] or sha(points) != proof['surface_npz_sha256']:
            raise ValueError('Actual accepted diagnostic bytes changed')
        if sha(a.rom) != ROM_SHA:
            raise ValueError('Actual immutable own Mises qualified native engine required')
        before = proof['canonical27_RAW']
        if len(before) != 27 or any(sha(PACKAGE/n) != h for n,h in before.items()):
            raise ValueError('Preserved physical27 package changed')
        profile = json.loads((PACKAGE / 'profile.json').read_text())
        if sha(PACKAGE/'profile.json') != proof['canonical_profile_sha256']:
            raise ValueError('Actual own native profile changed')
        surface = np.load(points, allow_pickle=False)
        owners, local_points = surface['owners'], surface['packed_local_points']
        if owners.min() < 0 or owners.max() >= 25:
            raise ValueError('Actual visible vertices require unsupported nonordinary body node')
        if surface['source_points'].shape != (5,723,3):
            raise ValueError('All actual source quarter vertices required')
        main, model = (PACKAGE/'main.bin').read_bytes(), (PACKAGE/'character.bin').read_bytes()
        start = profile['engine']['attribute_offset']
        attributes = main[start:start+profile['engine']['attribute_size']]
        size = struct.unpack_from('>f', attributes)[0]
        if size != proof['actual_Size'] or size != float(surface['actual_Size']):
            raise ValueError('Actual own native Size mismatch')
        rom = KitRom(a.rom)
        descriptor = profile['descriptor']['high_offset']
        case = SimpleNamespace(rom=rom, profile=profile, descriptor=model[descriptor:descriptor+27*44])
        c = KitMips(rom)
        c.map(O,bytes(0x10000)); c.map(ATTR,attributes); c.map(QUIET,bytes(4))
        c.write(O+0x84,FP); c.write(O+0x74,TOP); c.write(FP+4,O)
        c.write(FP+0x9C8,ATTR); c.write(FP+0x44,1); c.write(FP+0x8E8,TOP)
        c.write(FP+0x78,TOP+0x1C); c.write(TOP+0x84,0x8100E000)
        c.traps[0x800EB648] = lambda state: None  # declared FTParts/GPU cache service
        binary = packet.read_bytes()
        install_body(case,c,binary,0xB8,0xB8,QUIET,1)
        # Load executes actual frame0 at native speed1. Change only the actual
        # native per-DObj/player rates for subsequent quarter-tick advances.
        c.float_at(TOP+0x78,.25); c.float_at(FP+0xFC,.25)
        for i in range(25):
            c.float_at(NODES+i*0x100+0x78,.25)
        final_pose = None
        for k in range(6):
            t = k/4
            if k:
                c.run(0x800E07D4,a0=O,limit=160000)
            values = np.asarray(body_pose(c))
            expected = surface['local_native_values'][min(k,4),:25]
            error = float(np.abs(values-expected).max())
            if error > 1e-4:
                raise ValueError('Actual native quarter TRS differs from independent packet/source witness: '+str((t,error)))
            if k in (0,4) and not np.array_equal(values,expected):
                raise ValueError('Actual native integer7/8 endpoint channels are not bit exact')
            worlds = []
            for joint, value in zip(profile['joints'][:25], values):
                local = matrix(value)
                worlds.append(local if joint['parent'] is None else worlds[joint['parent']] @ local)
            m = np.asarray(worlds)[owners]
            cloud = size*(np.einsum('nij,nj->ni',m[:,:3,:3],local_points)+m[:,:3,3])
            if k <= 4:
                total = float(np.linalg.norm(surface['source_points'][k]-cloud,axis=1).max())
                packed_difference = float(np.linalg.norm(surface['packed_clouds'][k]-cloud,axis=1).max())
                if total > 2.:
                    raise ValueError('Actual native body/source all723 surface exceeds unchanged2: '+str((t,total)))
            else:
                total = None
                packed_difference = float(np.linalg.norm(surface['packed_clouds'][4]-cloud,axis=1).max())
                if not np.array_equal(values,final_pose):
                    raise ValueError('Actual native finite END extrapolated after terminal pose')
            if k == 4:
                final_pose = values.copy()
            result['rows'].append(dict(packet_time=t,source_frame=7+min(t,1),
                actual_native25_TRS_error=error,actual_native_source723_maximum_error=total,
                actual_native_vs_independent_packed_cloud_difference=packed_difference,
                observed_native_body_values=values.tolist()))
        if any(sha(PACKAGE/n)!=h for n,h in before.items()) or sha(packet)!=proof['packet_sha256']:
            raise ValueError('Read-only native witness changed preserved inputs')
        result.update(pass_all=True,actual_ordinary25_nodes=True,actual_source_vertices=723,
            actual_native_anim_speed=.25,actual_integer7_8_endpoint_channels_preserved=True,
            actual_finite_END_after_interval_holds=True,rom_sha256=sha(a.rom),
            source_witness_sha256=sha(folder/'witness.json'),packet_sha256=sha(packet),
            native_player_entry='0x800E07D4',native_load_entry='0x800E0830',
            helper_sha256=sha(__file__),fixture_sha256=sha(ROOT/'scripts/rodman/kit_native_fixture.py'),
            boundaries=['DObj/AObj/resource construction and FTParts/GPU cache are fixture services',
                'Native reset/load/ordinary25 player/16-bit STEP RATE CUB_BLOCK END execute from immutable own ROM',
                'One uninstalled diagnostic interval; original failed879/387 and feet/hurtbox refinements remain pending',
                'No new File/resource loading, events, contact volumes, rendering or live gameplay acceptance'])
        save()
        print(json.dumps(dict(pass_all=True,native_quarters=5,actual_vertices=723,
            maximum_actual_source_error=max(r['actual_native_source723_maximum_error'] for r in result['rows'] if r['actual_native_source723_maximum_error'] is not None))))
    except BaseException:
        result['exception'] = traceback.format_exc()
        if c is not None:
            result['native_fault_context'] = fault_context(c,'bounded Mises native CUBIC quarter witness')
        save()
        raise


if __name__ == '__main__':
    main()
