"""Carry native movement/guard root tracks beside Blitz's body poses.

Roll displacement is native TransN motion. Guard uses hidden XRotN/YRotN
tracks for the shield bubble. These streams stay byte-exact, including relative
spline payloads: retain their entire small donor animation blob after the new
body tracks and point only the required compatibility slots into it.
"""
from pathlib import Path
import hashlib
import json
import struct

MOTIONS = {'ROLL_F': (0x9C, 0x40000000), 'ROLL_B': (0x9D, 0x40000000),
           'SHIELD_ON': (0x98, 0xA0000000), 'SHIELD_OFF': (0x9A, 0xA0000000),
           'LEDGE_ATTACK_QUICK_1': (0x5C, 0x40000000),
           'LEDGE_ATTACK_QUICK_2': (0x5D, 0x40000000),
           'LEDGE_ATTACK_SLOW_1': (0x5E, 0x40000000),
           'LEDGE_ATTACK_SLOW_2': (0x5F, 0x40000000)}
NATIVE_DURATIONS = {'LEDGE_ATTACK_QUICK_1': 7, 'LEDGE_ATTACK_QUICK_2': 33,
                    'LEDGE_ATTACK_SLOW_1': 18, 'LEDGE_ATTACK_SLOW_2': 24}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def offsets(data):
    head = next((o for o in range(0, len(data), 4)
                 if struct.unpack_from('>I', data, o)[0]), None)
    if head is None:
        raise ValueError('Animation has no relocation head')
    fields, seen = {}, set()
    while head != 0x3FFFC:
        if head in seen or head % 4 or not 0 <= head <= len(data)-4:
            raise ValueError('Invalid native animation relocation chain')
        seen.add(head)
        nxt, target = struct.unpack_from('>HH', data, head)
        fields[head] = target*4
        head = nxt*4
    count = min(fields.values())//4
    if any(o >= count*4 for o in fields):
        raise ValueError('Expected a FigaTree pointer array')
    return [fields.get(i*4) for i in range(count)]


def stage_native_support(rom_path, directory):
    """The ordinary Python pipeline extracts these verified native inputs."""
    from SSB import N64, SSBtbl
    from scripts.blitz_humanoid.profile import chain, load_profile
    rom = Path(rom_path).read_bytes()
    table = SSBtbl.fromROM(N64(rom))
    def offset(address):
        if 0x80400000 <= address < 0x80800000:
            return 0x2C00000 + address-0x80400000
        if 0x80084800 <= address < 0x80400000:
            return address-0x80084800
        raise ValueError('Native pointer outside verified ROM segments')
    def word(address):
        return struct.unpack_from('>I',rom,offset(address))[0]
    captain = struct.unpack_from('>I', rom, 0x92610+7*4)[0]
    params = word(captain+0x64)
    report = {'rom_sha256': digest(rom), 'motions': {}}
    directory = Path(directory)
    for slot, (action, expected_flags) in MOTIONS.items():
        index = struct.unpack_from('>H',rom,0xA45D8+action*20)[0] >> 6
        resource, _, flags = struct.unpack_from('>III',rom,offset(params+index*12))
        if flags != expected_flags:
            raise ValueError(f'{slot}: donor compatibility flags changed')
        data = bytes(table[resource].extract('data'))
        (directory/f'{slot}.bin').write_bytes(data)
        report['motions'][slot] = dict(resource=resource, flags=flags,
            bytes=len(data), sha256=digest(data), pointers=len(offsets(data)))
    profile = load_profile()
    main = (directory/'main.bin').read_bytes()
    fields = chain(main, profile['donor']['main']['resource_head'])
    dependencies = dict(zip(fields,profile['donor']['main']['dependencies']))
    shield_fields = [profile['engine']['attribute_offset']+0x2D8+i*4 for i in range(9)]
    shield_ids = {dependencies[field] for field in shield_fields}
    if len(shield_ids) != 1:
        raise ValueError('Native shield references disagree')
    shield_id = shield_ids.pop()
    shield = bytes(table[shield_id].extract('data'))
    (directory/'shield_pose.bin').write_bytes(shield)
    report['shield'] = dict(resource=shield_id, table_head=table[shield_id].tbl,
                            bytes=len(shield),sha256=digest(shield))
    (directory/'native-support.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


def carry_native_tracks(data, report, slot, donor_dir):
    if slot not in MOTIONS:
        return data, report
    from scripts.blitz_humanoid.animation import encode_track, pack_pose
    from scripts.blitz_humanoid.profile import load_profile
    donor = (Path(donor_dir)/f'{slot}.bin').read_bytes()
    native, body = offsets(donor), offsets(data)
    if len(body) != 26:
        raise ValueError('Blitz body must have 26 complete tracks')
    translation_only = MOTIONS[slot][1] == 0x40000000
    if slot in NATIVE_DURATIONS and report['duration_ticks'] != NATIVE_DURATIONS[slot]:
        raise ValueError('Ledge attack duration must preserve the native traversal timing')
    active = [j['index'] for j in load_profile()['joints'] if j['setup']]
    count = len(active)+(1 if translation_only else 2)
    if len(native) != count:
        raise ValueError('Native compatibility tree differs from active body setup')
    out = bytearray(count*4)
    body_start = len(out)
    out.extend(data[26*4:])
    native_start = len(out)
    out.extend(donor)
    destinations = {i+1: body_start+(body[joint]-26*4) for i,joint in enumerate(active)}
    compatibility = {0: native[0]}
    if not translation_only:
        compatibility[count-1] = native[-1]
    for index, ptr in compatibility.items():
        if ptr is not None:
            destinations[index] = native_start+ptr
        else:
            destinations[index] = len(out)
            pose = pack_pose((0,0,0,0,0,0,1,1,1))
            out.extend(encode_track([pose]*(report['duration_ticks']+1),loop=False))
    for index, target in destinations.items():
        successor = index+1 if index+1 < count else 0xFFFF
        struct.pack_into('>HH',out,index*4,successor,target//4)
    result = bytes(out)
    report = dict(report, pointer_count=count, bytes=len(result),sha256=digest(result),
                  native_compatibility=dict(flags=MOTIONS[slot][1]|1,
                    source_sha256=digest(donor),source_blob_offset=native_start,
                    source_blob_bytes=len(donor),body_blob_offset=body_start,
                    body_sha256=digest(data),body_pointer_count=26,
                    body_track_offsets=[ptr-26*4 for ptr in body],
                    active_body_indices=active,
                    carried_joint_slots=sorted(compatibility)))
    return result, report
