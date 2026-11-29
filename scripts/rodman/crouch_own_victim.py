"""Rodman actual own11 victim controls; character-local primary-algorithm copy.

Original Mises helper is untouched. Only own subject data and actual captured
hook symbols are used; no Mises model, rig, attributes, tuning or runtime.
"""
import math
import struct
import numpy as np
from tests.blitz_mips import float_word
from scripts.rodman.kit_native_fixture import O,FP,TOP,body_pose

V,VFP,VT,VATTR=0x81710000,0x81711000,0x81713000,0x81714000
VNODES,VCACHE,ACACHE=0x81720000,0x81730000,0x81740000
BATTLE=0x81706000
HIT=FP+0x294

def need(ok,message):
    if not ok:raise ValueError(message)

def matrix(values):
    rx,ry,rz,tx,ty,tz,sx,sy,sz=values;a,b,c=math.sin(rx),math.sin(ry),math.sin(rz);x,y,z=math.cos(rx),math.cos(ry),math.cos(rz)
    result=np.array([[y*z,a*b*z-x*c,x*b*z+a*c,tx],[y*c,a*b*c+x*z,x*b*c-a*z,ty],[-b,a*y,x*y,tz],[0,0,0,1]],float)
    result[:3,:3]*=np.asarray((sx,sy,sz))[None,:];return result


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
    entry=subject.labels['CharacterSelectDebugMenu.DpadControl.set_shield_mask_']
    original=subject.labels['CharacterSelectDebugMenu.DpadControl.set_shield_mask_._end']+4
    guards={0x800D84DC:0x8C6C0104,0x800D84F0:0x0C000000|((entry>>2)&0x03FFFFFF),
        0x800D8588:0x1487FFD4,original:0x8C780104,original+4:0x2466011C}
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


def own_victim(subject, c, idle_values, center, radius, control, active_points):
    descriptors, corners, translation = own_hurtboxes(subject, c, idle_values, -c.facing, center, control == 'miss')
    previous = current = center.copy()
    if control == 'sweep':
        distance = float(np.linalg.norm(corners - center, axis=1).max() + radius * 4 + 100)
        current, previous = center + [distance, 0, 0], center - [distance, 0, 0]
    need(len(active_points) in (1,2) and np.array_equal(active_points[0][0],center),
         'Every actual active hand must retain its own point/priority')
    for index,(point,hand_radius) in enumerate(active_points):
        entry=HIT+index*0xC4
        need(c.float_at(entry+0x24)==hand_radius,'Actual active hand radius changed')
        c.write(entry,3 if control=='sweep'and index==0 else 2)
        for axis in range(3):
            c.float_at(entry+0x44+axis*4,float(current[axis]if index==0 else point[axis]))
            c.float_at(entry+0x50+axis*4,float(previous[axis]if index==0 else point[axis]))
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
    def collisions(hand=0):
        hits = []
        for i in range(11):
            c.r[5] = VFP + 0x5BC + i * 44
            c.run(0x800EFBA4, a0=HIT+hand*0xC4, limit=200000)
            hits.append(bool(c.r[2]))
        return hits
    actual = collisions()
    all_hands=[actual]+[collisions(i)for i in range(1,len(active_points))]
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
    # R uses a source-fitted hand, not the prior character's large prop.
    # Preserve all11 boxes and record their actual intersections; repeated
    # native search still must produce one group0 damage/stat contribution.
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
        need(c.read(0x801311C8 + 4) == HIT, 'Native own right-hand attribution differs')
    return dict(control=control, victim_kind=subject.own_id, own_full11_descriptors=descriptors,
        native_hurtbox_copy_and_halving_executed=True, controlled_victim_translation=translation.tolist(),
        actual_per_hurtbox_collision=actual, actual_endpoint_controls=endpoint_hits,
        actual_active_hand_per_hurtbox_collision=all_hands,
        active_hands=len(active_points),first_native_hand_priority=True,
        actual_victim_queue=queue, actual_owner_damage=c.read(FP + 0x7B0),
        actual_hitlog_count=c.read(0x801311C0), actual_AV_device_calls=av,
        repeated_search_group0_once=True, intact_volumes_not_resized=True)
