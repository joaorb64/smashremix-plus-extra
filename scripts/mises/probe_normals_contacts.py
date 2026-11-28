"""Prospective own book/Size/contact gate after actual input/window playback.

The intact own eleven-box victim uses the accepted own Main and a native-loaded
own Idle pose. Resource DObjs and decoded world/inverse caches are declared
services. Native point, full hurtbox initialization, collision/search/damage,
stale/group/log/stat code executes; no collision branch or damage sink is used.
"""
import argparse
import json
import math
import os
from pathlib import Path
import struct
import sys
import traceback

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
from tests.blitz_mips import float_word, word_float
from scripts.mises.normals_native_context import (NormalPlayer, ATTACKS, ROUTES,
    PINS, O, FP, TOP, NODES, need, sha, body_pose, fault_context)
from scripts.mises.audit_packed_motion import matrix

V, VFP, VT, VATTR = 0x81710000, 0x81711000, 0x81713000, 0x81714000
VNODES, VCACHE, ACACHE = 0x81720000, 0x81730000, 0x81740000
BATTLE = 0x81708000
HIT = FP + 0x294


def world_matrices(profile, values, prefix):
    result = []
    for joint, channels in zip(profile['joints'][:25], values):
        local = matrix(channels)
        result.append(prefix @ local if joint['parent'] is None else result[joint['parent']] @ local)
    return result


def cache(c, node, address, transform):
    """Declared decoded matrix service, including the actual inverse cache ABI."""
    c.write(node + 0x84, address)
    c.write(address + 0xD, (node - VNODES) // 0x100 + 4 if VNODES <= node < VNODES + 25 * 0x100 else 10, 1)
    inverse = np.linalg.inv(transform)
    for offset in (5, 6, 7):
        c.write(address + offset, 1, 1)
    for r in range(4):
        for k in range(4):
            c.float_at(address + 0x50 + r * 16 + k * 4, float(transform[k, r]))
            c.float_at(address + 0x9C + r * 16 + k * 4, float(inverse[k, r]))
    for axis in range(3):
        c.float_at(address + 0x90 + axis * 4, float(np.linalg.norm(transform[:3, axis])))


def book_point(subject, c):
    engine = subject.book['engine_joint']
    node = c.read(HIT + 0x14)
    need((c.read(HIT + 4), c.read(HIT + 8), c.read(HIT + 0x10)) == (0, engine, 0) and
         node == c.read(FP + 0x8E8 + engine * 4), 'Own parsed book joint/group/element differs')
    prefix = matrix([c.float_at(TOP + offset) for offset in
        (0x30, 0x34, 0x38, 0x1C, 0x20, 0x24, 0x40, 0x44, 0x48)])
    prefix[:3, 3] = (700, 300, 20)
    for axis in range(3):
        c.float_at(TOP + 0x1C + axis * 4, float(prefix[axis, 3]))
    transform = world_matrices(subject.profile, body_pose(c), prefix)[engine - 4]
    c.map(ACACHE, bytes(0xE0))
    cache(c, node, ACACHE, transform)
    for axis in range(3):
        c.write(HIT + 0x44 + axis * 4, c.read(HIT + 0x18 + axis * 4))
    c.r[5] = HIT + 0x44
    c.run(0x800EDF24, a0=node, limit=180000)
    center = np.asarray([c.float_at(HIT + 0x44 + i * 4) for i in range(3)])
    cloud = subject.book_vertices @ transform[:3, :3].T + transform[:3, 3]
    radius = c.float_at(HIT + 0x24)
    outside = float(np.linalg.norm(cloud - center, axis=1).max() - radius)
    need(outside <= 1e-4, 'Actual native book point/Size sphere fails the complete own48-face cloud')
    return center, radius, outside


def own_hurtboxes(subject, c, idle_values, facing, target, miss=False):
    """Actual MakeFighter eleven-descriptor copy/half-size loop, no tuning."""
    c.map(V, bytes(0x100))
    c.map(VFP, bytes(0xC00))
    c.map(VT, bytes(0x100))
    c.map(VATTR, subject.attributes)
    c.map(VNODES, bytes(25 * 0x100))
    c.map(VCACHE, bytes(25 * 0xE0))
    c.write(V + 0x84, VFP)
    c.write(V + 0x74, VT)
    c.write(VFP + 4, V)
    c.write(VFP + 8, subject.own_id)
    c.write(VFP + 0xC, 1, 1)
    c.write(VFP + 0xD, 1, 1)
    c.write(VFP + 0x44, facing & 0xFFFFFFFF)
    c.write(VFP + 0x9C8, VATTR)
    c.write(VFP + 0x8E8, VT)
    c.write(VT + 4, V)
    c.float_at(VFP + 0x81C, 1.)
    for off in (0x5AC, 0x5B4, 0x5B8):
        c.write(VFP + off, 1)
    for i, joint in enumerate(subject.profile['joints'][:25]):
        node = VNODES + i * 0x100
        c.write(VFP + 0x8E8 + (i + 4) * 4, node)
        c.write(node + 4, V)
        c.write(node + 0x14, VT if joint['parent'] is None else VNODES + joint['parent'] * 0x100)
        for off, value in zip((0x30, 0x34, 0x38, 0x1C, 0x20, 0x24, 0x40, 0x44, 0x48), idle_values[i]):
            c.float_at(node + off, float(value))
    # Real hook called inside the descriptor loop. The exact captured control
    # tables remain data inputs; no shield/debug/descriptor result is trapped.
    for name in ('CharacterSelectDebugMenu.DpadControl.dpad_controls_table', 'Joypad.taunt_mask_per_port'):
        address = subject.labels[name]
        c.map(address, subject.rom.block(address, 16))
    guards = {0x800D84DC: 0x8C6C0104, 0x800D84F0: 0x0C14BACD,
              0x800D8588: 0x1487FFD4, 0x8052EB90: 0x8C780104, 0x8052EB94: 0x2466011C}
    need(all(subject.rom.word(pc) == word for pc, word in guards.items()), 'Actual own hurtbox initialization/hook loop changed')
    saved = c.r.copy(), c.f.copy(), c.hi, c.lo, c.condition
    try:
        c.r[2], c.r[3], c.r[4], c.r[7] = VFP, VATTR, 0, 11 * 44
        c.r[16], c.r[21], c.f[0] = 1, VFP, float_word(.5)
        c.run(0x800D84DC, stop_at=0x800D8590, limit=160000)
        need(c.r[4] == 11 * 44 and c.r[2] == VFP + 11 * 44, 'Actual native loop did not consume exactly11 own descriptors')
    finally:
        c.r[:], c.f[:], c.hi, c.lo, c.condition = saved
    descriptors = []
    for index in range(11):
        raw = subject.attributes[0x104 + index * 36:0x104 + (index + 1) * 36]
        game, placement, grabbable, *values = struct.unpack('>3i6f', raw)
        entry = VFP + 0x5BC + index * 44
        need(4 <= game <= 28 and c.read(entry) == 1 and
             [c.read(entry + off) for off in (4, 8, 12, 16)] ==
             [game, VNODES + (game - 4) * 0x100, placement, grabbable],
             'Native own hurtbox joint/header mapping differs')
        need(c.read(entry + 20, 4) == int.from_bytes(raw[12:16], 'big') and
             c.read(entry + 24, 4) == int.from_bytes(raw[16:20], 'big') and
             c.read(entry + 28, 4) == int.from_bytes(raw[20:24], 'big') and
             all(c.float_at(entry + 32 + i * 4) == float(np.float32(values[3 + i]) * np.float32(.5)) for i in range(3)),
             'Native full-size-to-half-size copy differs from own actual descriptor')
        descriptors.append(dict(joint=game, placement=placement, grabbable=grabbable,
            offset=values[:3], original_full_size=values[3:], runtime_half_size=[v * .5 for v in values[3:]]))
    prefix = matrix([0., facing * math.pi / 2, 0., 0., 0., 0., subject.size, subject.size, subject.size])
    worlds = world_matrices(subject.profile, idle_values, prefix)
    first = descriptors[0]
    pelvis_center = worlds[first['joint'] - 4] @ np.array([*first['offset'], 1.])
    translation = target - pelvis_center[:3] + (np.asarray((0., 0., 10000.)) if miss else 0.)
    corners = []
    for i, world in enumerate(worlds):
        world[:3, 3] += translation
        cache(c, VNODES + i * 0x100, VCACHE + i * 0xE0, world)
    for axis in range(3):
        c.float_at(VT + 0x1C + axis * 4, float(translation[axis]))
    for box in descriptors:
        points = np.asarray([[box['offset'][i] + sign[i] * box['runtime_half_size'][i] for i in range(3)]
            for sign in ((x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1))])
        world = worlds[box['joint'] - 4]
        corners.extend(points @ world[:3, :3].T + world[:3, 3])
    return descriptors, np.asarray(corners), translation


def victim(subject, c, idle_values, center, radius, control):
    descriptors, corners, translation = own_hurtboxes(subject, c, idle_values, -c.facing, center, control == 'miss')
    previous = current = center.copy()
    if control == 'sweep':
        distance = float(np.linalg.norm(corners - center, axis=1).max() + radius * 4 + 100)
        current, previous = center + [distance, 0, 0], center - [distance, 0, 0]
    c.write(HIT, 3 if control == 'sweep' else 2)
    for axis in range(3):
        c.float_at(HIT + 0x44 + axis * 4, float(current[axis]))
        c.float_at(HIT + 0x50 + axis * 4, float(previous[axis]))
    c.write(O + 4, V)
    c.write(V + 4, 0)
    c.map(0x800466FC, struct.pack('>I', O))
    c.map(0x801311C0, bytes(4))
    c.map(0x801311C8, bytes(10 * 28))
    av = []
    announcer = subject.labels['PokemonAnnouncer.toggle_announcer_']
    clang = subject.labels['PokemonAnnouncer.clang_announcement_']
    original = subject.labels['Command.set_hitbox_fgm_.apply_fgm_._original']
    def device_announcer(state):
        need(state.r[31] == clang + 0x10, 'Unexpected native announcer device caller')
        state.r[2] = 1
    def device_impact(state):
        flags = state.read(HIT + 0x3C, 2)
        kind, level = flags >> 9 & 15, flags >> 13 & 7
        need(state.r[31] == original + 8 and kind < 8 and level < 3, 'Unexpected native original impact caller/flags')
        wanted = int.from_bytes(subject.rom.block(0x80128D00 + kind * 6 + level * 2, 2), 'big')
        need(state.r[4] == wanted, 'Native impact selection differs from actual own event flags')
        av.append(dict(caller_return=hex(state.r[31]), actual_original_resource=wanted))
        state.r[2] = 0
    c.traps[announcer], c.traps[0x800C8654] = device_announcer, device_impact
    def collisions():
        hits = []
        for i in range(11):
            c.r[5] = VFP + 0x5BC + i * 44
            c.run(0x800EFBA4, a0=HIT, limit=200000)
            hits.append(bool(c.r[2]))
        return hits
    actual = collisions()
    need(any(actual) == (control != 'miss'), 'Actual intact own11 point/sweep/miss collision differs')
    endpoint_hits = None
    if control == 'sweep':
        endpoint_hits = []
        c.write(HIT, 2)
        for position in (current, previous):
            for axis in range(3):
                c.float_at(HIT + 0x44 + axis * 4, float(position[axis]))
            endpoint_hits.append(collisions())
        need(not any(any(row) for row in endpoint_hits), 'Actual sweep must miss all11 boxes at both endpoint spheres')
        c.write(HIT, 3)
        for axis in range(3):
            c.float_at(HIT + 0x44 + axis * 4, float(current[axis]))
            c.float_at(HIT + 0x50 + axis * 4, float(previous[axis]))
    if control == 'hit':
        need(sum(actual) >= 2, 'Own group-once positive must actually intersect multiple intact own hurtboxes')
    expected = c.read(HIT + 0xC) if control != 'miss' else 0
    queue = []
    for repeat in range(2):
        c.run(0x800E4870, a0=V, limit=300000)
        queue.append(c.read(VFP + 0x7F0))
    need(queue == [expected, expected] and c.read(FP + 0x7B0) == expected and
         c.read(0x801311C0) == int(control != 'miss'), 'Native own victim/owner/group-once queue differs')
    need([c.read(BATTLE + off) for off in (0x54, 0xD0, 0xE4, 0xE8)] ==
         [expected, expected, expected, int(control != 'miss')] and len(av) == int(control != 'miss'),
         'Native own attacker statistics/impact count differs')
    if expected:
        need(c.read(0x801311C8 + 4) == HIT, 'Native own book attribution differs')
    return dict(control=control, victim_kind=subject.own_id, own_full11_descriptors=descriptors,
        native_hurtbox_copy_and_halving_executed=True, controlled_victim_translation=translation.tolist(),
        actual_per_hurtbox_collision=actual, actual_endpoint_controls=endpoint_hits,
        actual_victim_queue=queue, actual_owner_damage=c.read(FP + 0x7B0),
        actual_hitlog_count=c.read(0x801311C0), actual_AV_device_calls=av,
        repeated_search_group0_once=True, intact_volumes_not_resized=True)


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator sole existing heavy lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--phase', choices=('smoke', 'full'), required=True)
    parser.add_argument('--input-proof', type=Path, required=True)
    parser.add_argument('--input-sha256', required=True)
    parser.add_argument('--contact-smoke-proof', type=Path)
    parser.add_argument('--contact-smoke-sha256')
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    output = args.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='mises-prospective-own-book-Size-full11-victim-group-v1', phase=args.phase,
        pass_all=False, complete_native_gate=False, installed=False, surface_rows=[], victim_rows=[])
    c, active = None, None
    def save():
        (output / 'native-normals-contacts.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    try:
        need(sha(args.input_proof) == args.input_sha256, 'Actual reviewed full native input proof required')
        proof = json.loads(args.input_proof.read_text())
        need(proof['pass_all'] and proof['phase'] == 'full' and
             [len(proof[k]) for k in ('input_rows', 'body_rows', 'combo_rows', 'end_rows')] == [18, 450, 6, 14] and
             proof['player_sha256'] == sha(ROOT / 'scripts/mises/normals_native_context.py') and
             proof['helper_sha256'] == sha(ROOT / 'scripts/mises/probe_normals_input.py'),
             'Actual same-helper complete18/450/6/14 input/window/finite proof required')
        if args.phase == 'full':
            need(args.contact_smoke_proof is not None and args.contact_smoke_sha256 is not None and
                 sha(args.contact_smoke_proof) == args.contact_smoke_sha256, 'Actual same-helper contact smoke required')
            smoke = json.loads(args.contact_smoke_proof.read_text())
            need(smoke['pass_all'] and smoke['phase'] == 'smoke' and smoke['helper_sha256'] == sha(__file__) and
                 smoke['input_proof_sha256'] == args.input_sha256, 'Actual same-input/same-helper contact smoke required')
        subject = NormalPlayer(output)
        need(sha(output / 'normal-events.bin') == proof['actual_BASS_event_sha256'], 'Passed exact proposed native events changed')
        # This is observed ordinary native Idle output, not a borrowed skeleton
        # or inverse-fitted foreign pose. Only its DObj/cache service is supplied.
        idle = subject.fixture(0xA, 1, 1.)
        idle_values = np.asarray(body_pose(idle))
        need(np.array_equal(idle_values, subject.expected_pose('IDLE', 0)), 'Own native victim Idle differs')
        result.update(input_proof_sha256=args.input_sha256, actual_input_pins={str(p): h for p, h in PINS.items()},
            victim_idle_native25=idle_values.tolist(), victim_attributes_sha256=__import__('hashlib').sha256(subject.attributes).hexdigest(),
            own_default_Size=subject.size, actual_book_faces=48, actual_events_sha256=proof['actual_BASS_event_sha256'])
        poison = subject.labels['Size.fix_damage_._poison']
        need([subject.rom.word(poison - off) for off in (8, 4)] == [0x3C183F33, 0x3C183FA6],
             'Actual native Size damage coefficients changed')
        facings, factors, slots = ((1,), (1.,), ('JAB_1',)) if args.phase == 'smoke' else ((-1, 1), (.5, 1., 2.), ATTACKS)
        for facing in facings:
            for factor in factors:
                for slot in slots:
                    spec = ATTACKS[slot]
                    action = next(a for a, s in ROUTES.items() if s == slot)
                    c = subject.fixture(action, facing, factor)
                    for tick in range(spec['off']):
                        if tick:
                            subject.advance(c, callbacks=False)
                        if tick < spec['on']:
                            continue
                        active = dict(slot=slot, tick=tick, facing=facing, Size=factor, gate='book-surface')
                        center, radius, outside = book_point(subject, c)
                        coefficient = 1. if factor == 1 else word_float((subject.rom.word(poison - (8 if factor < 1 else 4)) & 65535) << 16)
                        expected_damage = round(float(np.float32(spec['damage']) * np.float32(coefficient)))
                        need(c.read(HIT + 0xC) == expected_damage and
                             abs(radius - math.trunc(subject.book['hitbox_radius'] * 2 * factor) / 2) <= 1e-4,
                             'Actual native Size damage/radius differs from own event/ROM coefficients')
                        result['surface_rows'].append(dict(**active, actual_center=center.tolist(), actual_radius=radius,
                            actual_damage=expected_damage, actual_book_surface_maximum_outside=outside))
                    for control in ('hit', 'miss', 'sweep'):
                        active = dict(slot=slot, facing=facing, Size=factor, control=control, gate='own-victim')
                        c = subject.fixture(action, facing, factor)
                        for tick in range(spec['on']):
                            subject.advance(c, callbacks=False)
                        center, radius, outside = book_point(subject, c)
                        result['victim_rows'].append(dict(active, **victim(subject, c, idle_values, center, radius, control)))
                        save()
        subject.unchanged()
        need([len(result[k]) for k in ('surface_rows', 'victim_rows')] ==
             ([3, 3] if args.phase == 'smoke' else [168, 126]), 'All scoped actual surface/own-victim rows required')
        result.update(pass_all=True, helper_sha256=sha(__file__), player_sha256=proof['player_sha256'],
            physical_contact_scope_complete=args.phase == 'full', live_gameplay_verified=False,
            boundaries=['Own source25/accepted native879/body1267/DTilt145 and actual full input450 are prerequisite evidence',
                'Actual own default Size/book48 cloud, point transform and native Size damage/radius execute',
                'Victim is actual own kind/attributes/native-loaded Idle; all eleven original union descriptors, joints, headers and full sizes retained',
                'Native MakeFighter hurtbox copy/halving, point/sweep, search/damage/stale/group/hitlog/stat execute',
                'Resource DObjs/decoded world+inverse caches, controlled actor/victim translations and sweep endpoints are supplied fixture inputs',
                'Only verified announcer/audio device outputs serviced; no collision, damage, owner or group trap',
                'New compiled File/heap/boot/GPU/physics feel/knockback/manual acceptance remain pending'])
        save()
        print(json.dumps(dict(pass_all=True, phase=args.phase, book_surfaces=len(result['surface_rows']), own_victims=len(result['victim_rows']))))
    except BaseException:
        result.update(exception=traceback.format_exc(), active_case=active,
            error_context=None if c is None else fault_context(c, 'Mises own book/Size/full11 victim gate'))
        save()
        raise


if __name__ == '__main__':
    main()
