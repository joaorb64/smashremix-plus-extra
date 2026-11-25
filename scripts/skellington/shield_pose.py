"""Build native shield angles with a custom base body and the original orb.

The guard controller samples a separate 32-bit event file, not its FigaTree
action. Keep native hidden-joint sectors for shield positioning, replace the
body with the saved SHIELD pose, and retain the native controller/health rules.
"""
from pathlib import Path
import hashlib
import json
import struct
import sys


def build_shield_pose(profile, donor_dir, action_data, main):
    from scripts.skellington_humanoid.animation import decode_tracks, unpack_pose
    root = Path(__file__).resolve().parents[2]
    sys.path.insert(0,str(root/'scripts/ssb64_model'))
    import model_files as MF
    import shieldpose as SP
    donor_dir = Path(donor_dir)
    source = (donor_dir/'shield_pose.bin').read_bytes()
    metadata = json.loads((donor_dir/'native-support.json').read_text())
    f = MF.load(donor_dir/'main.bin', donor_dir/'character.bin',
        main_int_head=profile['donor']['main']['table_head'],
        main_ext_head=profile['donor']['main']['resource_head'],
        char_int_head=profile['donor']['character']['table_head'])
    native = SP.load(f, source, metadata['shield']['table_head'])
    native_index = {g:i for i,g in enumerate(native['order'])}
    tracks = decode_tracks(action_data,26)
    joints = profile['joints']
    order = [2, *(j['engine_id'] for j in joints if j['setup']), 3]
    poses = {}
    depths = {j['index']: (0 if j['parent'] is None else 1) for j in joints}
    for j in joints:
        depths[j['index']] = 1 if j['parent'] is None else depths[j['parent']]+1
        values = unpack_pose(tracks[j['index']].sample(0))
        poses[j['engine_id']] = dict(depth=depths[j['index']],r=values[:3],
                                    t=values[3:6],s=values[6:])
    out = bytearray()
    for g in order:
        pose = native['lookup'][native_index[g]] if g in (2,3) else poses[g]
        out.extend(struct.pack('>2I9f',pose['depth'],0,*pose['t'],*pose['r'],*pose['s']))
    out.extend(struct.pack('>I',0x12)+bytes(40))
    arrays = []
    for _ in range(8):
        arrays.append(len(out)); out.extend(bytes(len(order)*4))
    fields = []
    cache = {}
    for sector in range(8):
        for i,g in enumerate(order):
            if g in (2,3):
                ptr = native['sectors'][sector]['scripts'][native_index[g]]
                if ptr is None:
                    continue
                script = SP.script_bytes(source,ptr)
                if script is None:
                    raise ValueError('Native shield compatibility sector contains relocatable jumps')
            else:
                pose = poses[g]
                # SetValAfter (instant), Wait45, End. All TRS channels defined.
                script = struct.pack('>I9fII',(11<<25)|(0x3F7<<15),
                    *pose['r'],*pose['t'],*pose['s'],(2<<25)|45,0)
            if script not in cache:
                cache[script] = len(out); out.extend(script)
            fields.append((arrays[sector]+i*4,cache[script]))
    fields.sort()
    for i,(field,target) in enumerate(fields):
        following = fields[i+1][0]//4 if i+1 < len(fields) else 0xFFFF
        struct.pack_into('>HH',out,field,following,target//4)
    patched = bytearray(main)
    for i,target in enumerate([0,*arrays]):
        struct.pack_into('>H',patched,profile['engine']['attribute_offset']+0x2D8+i*4+2,target//4)
    data = bytes(out)
    report = dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),
        table_head=fields[0][0],resource_head=0x3FFFC,lookup=0,sectors=arrays,
        joint_order=order,body_action_sha256=hashlib.sha256(action_data).hexdigest(),
        native_orb_sectors_preserved=True,body_direction_followthrough='static custom base pose')
    return bytes(patched),data,report
