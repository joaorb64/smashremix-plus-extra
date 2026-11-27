"""Original physical cleaver-leading shoulder dash; inherited native carry stays separate."""
import hashlib
import struct
from scripts.blitz_humanoid.animation import decode_tracks, serialize_tracks

DASH = dict(duration=40, on=9, off=17, damage=12, shoulder_damage=8, angle=50, kbg=80, bkb=30)


def content_digest(name, data):
    """Durable tracked-text identity; fresh exports retain separate raw checks."""
    if name.lower().endswith(('.asm', '.json', '.txt', '.yaml', '.yml', '.md')):
        data = data.replace(b'\r\n', b'\n')
    return hashlib.sha256(data).hexdigest()


def markers():
    return dict(END=DASH['duration'], HIT_ON=DASH['on'], HIT_OFF=DASH['off'],
                CLEAVER_SHOULDER_CONTACT=DASH['on'], INHERITED_ROOT_END=DASH['duration'])


def executable_root_bytes(root):
    """Bound the actual finite16-bit root script within its carried opaque span.

    Calibrated bank preservation can place the original source tail after the
    first root script. Keep that entire span unchanged, but report the native
    End separately instead of calling all trailing bytes executed root events.
    """
    offset=0
    for unused in range(256):
        if offset+2>len(root):raise ValueError('Native root has no finite End')
        word=struct.unpack_from('>H',root,offset)[0];offset+=2
        opcode,flags,toggle=word>>11,(word>>1)&1023,word&1
        if opcode==0:return offset
        if not 1<=opcode<=14 or opcode in (12,13):raise ValueError('Unexpected root path/loop/control opcode')
        if toggle:offset+=2
        if opcode in (2,3,4,5,6,7,8,9,10):
            offset+=flags.bit_count()*(4 if opcode in (4,5)else 2)
        elif opcode not in (1,11,14):raise ValueError('Unbounded native root command')
        if offset>len(root):raise ValueError('Root command exceeds captured source span')
    raise ValueError('Root script command budget exceeded')


def native_clip(body, root, reference):
    """Keep current captured TransN then owned descriptor4..28, excluding unused29."""
    if hashlib.sha256(root).hexdigest() != reference['root_sha256'] or len(root) != reference['root_bytes']:
        raise ValueError('Actual classic Mundo captured root script differs')
    if reference['joint_order'] != [1, *range(4, 29)] or reference['pointer_count'] != 26:
        raise ValueError('Actual classic Mundo C0 tree contract differs')
    decode_tracks(body, 26)
    offsets = [(struct.unpack_from('>I', body, i*4)[0] & 65535)*4 for i in range(26)]
    if offsets != sorted(set(offsets)) or offsets[0] != 104:
        raise ValueError('Owned body requires ordered26-pointer layout')
    data = serialize_tracks({0: root, **{i+1: body[offsets[i]:offsets[i+1]] for i in range(25)}}, 26)
    return data


def split_body(native, body, reference):
    a = [(struct.unpack_from('>I', native, i*4)[0] & 65535)*4 for i in range(26)] + [len(native)]
    b = [(struct.unpack_from('>I', body, i*4)[0] & 65535)*4 for i in range(26)] + [len(body)]
    if a != sorted(set(a)) or a[0] != 104:
        raise ValueError('Mixed native pointer layout differs')
    root = native[a[0]:a[1]]
    if native_clip(body, root, reference) != native:
        raise ValueError('Mixed native body/root correspondence differs')
    rebuilt = serialize_tracks({**{i: native[a[i+1]:a[i+2]] for i in range(25)},
                                25: body[b[25]:b[26]]}, 26)
    if rebuilt != body:
        raise ValueError('Actual native body scripts differ from saved body')
    return decode_tracks(rebuilt, 26), root
