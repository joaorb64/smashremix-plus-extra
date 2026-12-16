"""Exercise raw Run+A and follow the real Up-B into its native airborne fall animation."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import figatree
from scripts.bomberman import probe_native_run_stop_v1 as battle
from scripts.bomberman.runtime.smash_reach import geometry
from tests.blitz_mips import signed

R11 = '127819264b5964e6567b1322faf95052e46c9e6d8cd95c2fc4794d818f0d116b'

def sample(cpu, rom, labels, files, actor, fp, run, report, baseline):
    fighter = labels['Character.BOMBERMAN_character_struct']
    model, _ = geometry(*(files.table[rom.word(fighter + i)] for i in (0, 12, 0x18)))
    device, top = 0x80045228, cpu.read(actor + 0x74)
    histories = report['dash_recovery'] = {'dash': {}, 'jet': {}}
    clips = {}
    for status in (0xC0, 0x3A):
        desc = rom.word(fighter+0x64) + 12*(rom.word(0x80128DD8+20*status) >> 22)
        fid, flags = rom.word(desc), rom.word(desc+8)
        payload = bytes(files.table[fid].extract('data'))
        clip = figatree.load(model, payload, flags=flags)
        if clip['note']:
            raise ValueError('Native fall/dash joint pointer order mismatch')
        clips[status] = clip
        histories[hex(status)] = dict(file=fid, flags=flags, frames=clip['frames'], loop=clip['loop'],
            sha256=hashlib.sha256(payload).hexdigest(), moving_joints=[name for name, tracks in clip['values'].items()
                if any(np.ptp(v) > .001 for v in tracks.values())])
    if clips[0xC0]['loop'] or not clips[0x3A]['loop']:
        raise ValueError('Expected a finite dash attack and looping helpless fall')

    def tick(x=0, button=False):
        cpu.write(device, 0x8000 if button else 0, 2)
        cpu.write(device+2, 0x8000 if button else 0, 2)
        cpu.write(device+8, x & 255, 1)
        run(0x8000A5E4, limit=12000000)

    def status():
        return cpu.read(fp + 0x24)

    for facing in (1, -1):
        if status() != 0x0A:
            raise ValueError('Dash control requires grounded Wait')
        route = []
        for _ in range(45):
            tick(facing * 80)
            route.append(status())
            if status() == 0x10 and signed(cpu.read(fp+0x44)) == facing:
                break
        else:
            raise ValueError('Raw controller did not reach intended Run')
        if 0x0F not in route:
            raise ValueError('Run control missed Dash')
        start = cpu.float_at(top+0x1C)
        tick(facing * 80, button=True)
        if status() != 0xC0:
            raise ValueError(f'Native Run+A failed to request DashAttack, got {status():#x}')
        rows = []
        for _ in range(clips[0xC0]['frames'] + 6):
            if status() != 0xC0:
                break
            hit = fp+0x294
            rows.append(dict(clock=cpu.float_at(actor+0x78), x=facing*(cpu.float_at(top+0x1C)-start),
                transn=cpu.read(fp+0x8EC), active=bool(cpu.read(hit)),
                radius=cpu.float_at(hit+0x24) if cpu.read(hit) else None,
                offset=[cpu.float_at(hit+0x18+4*i) for i in range(3)] if cpu.read(hit) else None,
                joint=cpu.read(hit+8) if cpu.read(hit) else None))
            tick()
        if status() != 0x0A or not any(row['active'] for row in rows) or not all(row['transn'] for row in rows):
            raise ValueError('Dash attack lost its joint, attack window or idle exit')
        distance = facing*(cpu.float_at(top+0x1C)-start)
        carrier_z = clips[0xC0]['values'].get('TransN', {}).get('tz', [0])
        histories['dash'][str(facing)] = dict(approach=route, input='held and newly pressed A at full run',
            attack=rows, stage_travel=distance,
            packed_travel=(carrier_z[-1]-carrier_z[0])*cpu.float_at(top+0x48))

    joints = [4, 5, 6, 8, 11, 12, 14, 15, 16, 19, 20, 22, 24, 25, 27]
    for variant, target in (('Ground', 0xE1), ('Air', 0xE2)):
        if variant == 'Air':
            for _ in range(160):
                if status() == 0x0A and cpu.read(fp+0x14C) == 0:
                    break
                tick()
            else:
                raise ValueError('First Jet did not finish its native landing')
            run(0x8013F408, actor, 2, limit=12000000)
            for _ in range(30):
                if cpu.read(fp+0x14C) and cpu.float_at(fp+0x4C) > 0:
                    break
                tick()
            else:
                raise ValueError('Normal ground jump failed to reach aerial Jet entry')
        jet = histories['jet'][variant] = {}
        run(labels[f'Bomberman.BombermanJet{variant}.initial_'], actor, limit=12000000)
        if status() != target:
            raise ValueError('Actual Up-B initializer did not enter its Jet status')
        for _ in range(75):
            tick()
            if status() == 0x3A:
                break
        else:
            raise ValueError('Jet failed to enter native helpless fall')
        jet['exit_status'] = status()
        frames = jet['fall'] = []
        for _ in range(clips[0x3A]['frames'] + 2):
            if status() != 0x3A:
                break
            if not cpu.read(fp+0x14C):
                raise ValueError('Helpless-fall slice no longer airborne')
            pose = {}
            for index in joints:
                node = cpu.read(fp + 0x8E8 + 4*index)
                if node:
                    pose[str(index)] = [cpu.float_at(node+offset) for offset in (0x1C,0x20,0x24,0x30,0x34,0x38)]
            frames.append(dict(clock=cpu.float_at(actor+0x78), y=cpu.float_at(top+0x20), pose=pose))
            tick()
        if len(frames) < 8 or len({row['clock'] for row in frames}) < 8:
            raise ValueError('Insufficient airborne post-Jet motion samples')
        jet['moving_joints'] = [joint for joint in frames[0]['pose'] if
            np.max(np.ptp(np.asarray([row['pose'][joint] for row in frames]), axis=0)) > .001]
    if baseline:
        old = json.loads(baseline.read_bytes())
        if not old['passed'] or old['schema'] != report['schema'] or old['rom_sha256'] != R11:
            raise ValueError('Unmatched native dash/fall control')
        original = old['dash_recovery']
        for facing, row in histories['dash'].items():
            actual = [r for r in row['attack'] if r['active']]
            if ([r['clock'] for r in actual] != [10, 11, 12, 13] or
                    any((r['joint'], r['offset'], r['radius']) != (22,[20,0,-8],40) for r in actual)
                    or abs(row['stage_travel']-row['packed_travel']) > max(1., .02*row['packed_travel'])
                    or row['stage_travel'] <= original['dash'][facing]['stage_travel'] + 1):
                raise ValueError('Dash attack failed to carry its physical advance through recovery')
        ordinary = rom.word(fighter+0x64) + 12*(rom.word(0x80128DD8+20*0x1A) >> 22)
        if histories['0x3a']['file'] != rom.word(ordinary):
            raise ValueError('Helpless fall does not select the ordinary airborne motion')
        if any(len(v['moving_joints']) <= len(original['jet'][k]['moving_joints'])
               for k, v in histories['jet'].items()):
            raise ValueError('Post-Jet native fall still lacks articulated movement')
        report['baseline_rom_sha256'] = old['rom_sha256']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--baseline-receipt', type=Path)
    args = parser.parse_args()
    def scenario(cpu, rom, labels, files, own, actor, fp, run, report):
        report['schema'] = 'bomberman-native-run-A-and-jet-fall-v1'
        sample(cpu, rom, labels, files, actor, fp, run, report, args.baseline_receipt)
    sys.argv = [battle.__file__, '--capture', str(args.capture), '--output', str(args.output)]
    battle.main(battle_scenario=scenario)


if __name__ == '__main__':
    main()
