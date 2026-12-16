"""Measure compiled smash hitboxes, animated body geometry and stage travel on a native actor."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import tempfile

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import figatree
import model_files
from scripts.bomberman import probe_native_run_stop_v1 as battle
from scripts.bomberman import render_preview
from tests.blitz_mips import signed

MOVES = {'FSMASH': (0xCC, 0x8014FFE0), 'USMASH': (0xCF, 0x801505F0), 'DSMASH': (0xD0, 0x80150760)}
ACTIVE = {'FSMASH': range(14, 19), 'USMASH': range(13, 18), 'DSMASH': (*range(14, 19), *range(23, 28))}


def geometry(main, character, sprites):
    with tempfile.TemporaryDirectory() as temp:
        main_path, body_path = Path(temp) / 'main.bin', Path(temp) / 'character.bin'
        main_path.write_bytes(main.extract('data'))
        body_path.write_bytes(character.extract('data'))
        fighter = model_files.load(main_path, body_path, main.tbl, main.res, character.tbl)
        (Path(temp) / 'sprites.bin').write_bytes(sprites.extract('data'))
        attached = render_preview.AttachedSprites(Path(temp), fighter)
    joints = fighter.details['hi']['joints']
    geo, _ = model_files.decode_model(fighter, joints, fighter.details['hi']['mobjs'],
                                      [(j.index, j.dl) for j in joints if j.dl is not None])
    clouds = {}
    for joint in (8, 18, 23):
        points = sorted({tuple(point[1]) for tri in geo.tris if tri.joint == joint
                         for point in tri.corners if point[0] == joint})
        if not points:
            raise ValueError(f'No compiled fighter geometry on joint {joint}')
        clouds[joint + 4] = np.asarray(points)
    # The glove is a camera-facing textured quad. Its center stays fixed under
    # camera rotation. Confirm that point is opaque in its actual compiled texture.
    joint, center, pieces = next(row for row in attached.parts if row[0] == 12)
    for piece in pieces:
        positions = piece[0]
        weights = np.linalg.solve(np.vstack((positions[:, :2].T, np.ones(3))), [0., 0., 1.])
        if np.min(weights) < -1e-10:
            continue
        uv, texture = piece[1:3]
        height, width = texture.shape[:2]
        xy = np.floor((weights @ uv) * [width, height]).astype(int)
        x, y = np.clip(xy, 0, [width-1, height-1])
        linear = piece[6][1][:, :3]
        srgb = np.where(linear <= .0031308, linear * 12.92,
                        1.055 * np.clip(linear, 0, 1) ** (1 / 2.4) - .055)
        combiner, prim, env = piece[8][:3]
        rgba = render_preview.PV.combine(combiner, texture[y, x] / 255.,
                                         np.minimum(weights @ srgb, 1.), prim, env)
        if rgba[3] >= 1.-1e-10:
            clouds[joint + 4] = np.array([center])
            break
    if joint + 4 not in clouds:
        raise ValueError('Could not locate an opaque point at the drawn glove center')
    return fighter, clouds


def collect(cpu, rom, labels, files, actor, fp, run, report):
    fighter = labels['Character.BOMBERMAN_character_struct']
    model, clouds = geometry(*(files.table[rom.word(fighter + offset)] for offset in (0, 12, 0x18)))
    controller, scratch = 0x80045228, 0x81005600
    top = cpu.read(actor + 0x74)
    traces = report['smash_reach'] = {}
    physics_loads = []

    def observe(pc):
        if pc == 0x800D8C58 and cpu.read(fp + 0x24) in range(0xCA, 0xCF):
            physics_loads.append(cpu.read(fp + 0x8EC))

    cpu.native_entry_observer = observe

    def frame():
        run(0x8000A5E4, limit=12000000)

    def point(node, xyz):
        for i, value in enumerate(xyz):
            cpu.float_at(scratch + 4*i, float(value))
        run(0x800EDF24, node, scratch)
        return np.array([cpu.float_at(scratch + 4*i) for i in range(3)])

    def root():
        return np.array([cpu.float_at(top + 0x1C + 4*i) for i in range(3)])

    for facing in (1, -1):
        if signed(cpu.read(fp + 0x44)) != facing:
            # Normal idle turn with no dash or attack. Release as soon as facing flips.
            cpu.write(controller + 8, (facing * 40) & 255, 1)
            for _ in range(30):
                frame()
                if signed(cpu.read(fp + 0x44)) == facing:
                    break
            else:
                raise ValueError('Controller could not turn the fighter for the mirrored test')
            cpu.write(controller + 8, 0, 1)
            for _ in range(40):
                frame()
                if cpu.read(fp + 0x24) == 0x0A:
                    break
        for slot, (status, setter) in MOVES.items():
            if cpu.read(fp + 0x24) != 0x0A or cpu.read(fp + 0x14C) or signed(cpu.read(fp + 0x44)) != facing:
                raise ValueError(f'{slot} must start from a grounded idle facing {facing}')
            desc = rom.word(fighter + 0x64) + (rom.word(0x80128DD8 + 20*status) >> 22) * 12
            file_id, script, flags = (rom.word(desc + i) for i in (0, 4, 8))
            if script != labels['Bomberman.BombermanMoves.' + slot]:
                raise ValueError('Native attack motion descriptor has the wrong moveset')
            packed = bytes(files.table[file_id].extract('data'))
            motion = figatree.load(model, packed, flags=flags)
            if motion['note'] or motion['loop']:
                raise ValueError('Malformed native smash motion')
            start = root()
            contacts, positions = [], []
            trace = traces.setdefault(slot, {})[str(facing)] = dict(
                status=status, setup_entry=hex(setter), file=file_id, flags=flags, frames=motion['frames'],
                packed_sha256=hashlib.sha256(packed).hexdigest(), contacts=contacts, positions=positions)
            if flags & 0x40000000:
                z = motion['values']['TransN']['tz']
                trace['packed_step_distance'] = float((z[-1] - z[0]) * cpu.float_at(top + 0x48))
            physics_loads.clear()
            run(setter, actor, limit=12000000)
            if cpu.read(fp + 0x24) != status:
                raise ValueError(f'Native {slot} initializer selected {cpu.read(fp + 0x24):#x}')
            for _ in range(motion['frames'] + 6):
                if cpu.read(fp + 0x24) != status:
                    break
                if cpu.read(fp + 0x14C) or signed(cpu.read(fp + 0x44)) != facing:
                    raise ValueError('Active smash lost the ground or changed direction')
                now = root()
                tick = cpu.float_at(actor + 0x78)
                positions.append([tick, float(facing * (now[0] - start[0]))])
                for i in range(4):
                    hit = fp + 0x294 + 0xC4*i
                    if not cpu.read(hit):
                        continue
                    joint, node = cpu.read(hit + 8), cpu.read(hit + 0x14)
                    if joint not in clouds or not node or node != cpu.read(fp + 0x8E8 + 4*joint):
                        raise ValueError(f'Unexpected active {slot} native collision-joint binding {joint}')
                    offset = [cpu.float_at(hit + 0x18 + 4*j) for j in range(3)]
                    center = point(node, offset)
                    origin = point(node, (0, 0, 0))
                    basis = np.column_stack([(point(node, axis) - origin) / 64 for axis in np.eye(3)*64])
                    points = clouds[joint] @ basis.T + origin
                    radius = cpu.float_at(hit + 0x24)
                    # Relative to original position for forward approach, and current floor
                    # for vertical reach. This removes the native platform's gentle slope.
                    signed_x = float(facing * (center[0] - start[0]))
                    contacts.append(dict(tick=tick, id=i, joint=joint, offset=offset, radius=radius,
                        damage=cpu.read(hit+0xC), forward=signed_x+radius, backward=radius-signed_x,
                        top=float(center[1]-now[1])+radius, bottom=float(center[1]-now[1])-radius,
                        center_relative=[float(facing*(center[0]-now[0])), float(center[1]-now[1]),
                                         float(center[2]-now[2])],
                        closest_sampled_mesh_or_glove_point=float(np.min(np.linalg.norm(points-center, axis=1)))))
                frame()
            if cpu.read(fp+0x24) != 0x0A:
                raise ValueError(f'{slot} did not finish naturally in Wait')
            trace['transn_physics_loads'] = len(physics_loads)
            trace['stage_travel'] = float(facing * (root()[0] - start[0]))
            if any(not p for p in physics_loads) or not contacts:
                raise ValueError('Missing active native smash contact or null forward step carrier')


def compare(old, new, candidate_label):
    summary = {}
    for slot in MOVES:
        rows = {}
        for facing in ('1', '-1'):
            a, b = old[slot][facing], new[slot][facing]
            for version in (a, b):
                observed = [r['tick'] for r in version['contacts']]
                if observed != list(ACTIVE[slot]):
                    raise ValueError(f'{slot} facing {facing} active ticks {observed} differ from original')
            hits = b['contacts']
            joint = {'FSMASH': 16, 'USMASH': 12, 'DSMASH': 27}[slot]
            if any(r['joint'] != joint or r['closest_sampled_mesh_or_glove_point'] > r['radius']+0.5 for r in hits):
                raise ValueError(f'{slot} did not contact its intended visible limb')
            if [r['damage'] for r in hits] != [r['damage'] for r in a['contacts']]:
                raise ValueError(f'{slot} altered native damage')
            def peaks(move):
                contacts = move['contacts']
                return dict(forward=max(r['forward'] for r in contacts if r['tick'] < 23),
                            backward=max(r['backward'] for r in contacts if slot != 'DSMASH' or r['tick'] >= 23),
                            top=max(r['top'] for r in contacts), travel=move['stage_travel'])
            previous, current = peaks(a), peaks(b)
            if slot == 'FSMASH':
                expected = b['packed_step_distance']
                if (not b['transn_physics_loads'] or a['transn_physics_loads'] or expected <= 0
                        or abs(current['travel'] - expected) > max(1., .02 * expected)
                        or current['forward'] <= previous['forward']):
                    raise ValueError('Forward smash did not physically execute its packed step and extend beyond R11')
            if slot == 'USMASH' and current['top'] <= previous['top']:
                raise ValueError('Up smash did not improve overhead collision reach')
            if slot == 'DSMASH' and any(current[k] <= max(0., previous[k]) for k in ('forward', 'backward')):
                raise ValueError('Down smash did not clear both previous forward and backward reach')
            rows[facing] = {'R11': previous, candidate_label: current}
        summary[slot] = rows
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--baseline-receipt', type=Path)
    parser.add_argument('--candidate-label', choices=('R12', 'R13'), default='R12')
    args = parser.parse_args()
    def scenario(cpu, rom, labels, files, own, actor, fp, run, report):
        report['schema'] = 'bomberman-native-smash-reach-v1'
        collect(cpu, rom, labels, files, actor, fp, run, report)
        if args.baseline_receipt:
            baseline = json.loads(args.baseline_receipt.read_bytes())
            if not baseline['passed'] or baseline['schema'] != report['schema']:
                raise ValueError('Invalid baseline smash receipt')
            report['comparison'] = compare(baseline['smash_reach'], report['smash_reach'], args.candidate_label)
    sys.argv = [battle.__file__, '--capture', str(args.capture), '--output', str(args.output)]
    battle.main(battle_scenario=scenario)


if __name__ == '__main__':
    main()
