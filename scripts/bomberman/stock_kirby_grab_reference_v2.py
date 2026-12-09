"""Current-ROM original Kirby metadata; lazy readback under Root's lease."""
import hashlib
import struct
from dataclasses import replace
from types import MappingProxyType

from scripts.bomberman import owned_grab_step58_compiled_v1 as SUBJECT
import model_files as MF
import jointattrs as J
import figatree as FT


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()




EFFECT38_PRIMARY = {'ftdef.h': '14637cd13e624d153f3d2809a51c11d5a228d12aa3595cb3dec1456ac5319fd6', 'fttypes.h': '1747acfb43c474f8e40dc2e981ef197d4e07f2deb09b733c2e08bb88ac12a67b', 'ftmain.c': '16b94385756eba833da25f09c35a5566d9196c4026b482698f862f06422757b8'}
EFFECT38_WORDS = {
    0x800DF0FC:0x2CE10034,0x800DF118:0x00077080,0x800DF11C:0x3C018013,
    0x800DF120:0x002E0821,0x800DF124:0x8C2EFB80,0x800DF128:0x01C00008,
    0x8012FC18:0x800DFA9C,0x800DFAD8:0x24780004,0x800DFADC:0xAE180004,
    0x800DFB24:0x27190004,0x800DFB28:0xAE190004,0x800DFB5C:0x272E0004,
    0x800DFB60:0xAE0E0004,0x800DFB94:0x25CF0004,0x800DFB9C:0xAE0F0004,
    0x800DFBCC:0x8E190004,0x800DFBD0:0x272E0010,0x800DFBD8:0xAE0E0004}


def effect38_authority(rom):
    from pathlib import Path
    root = Path(__file__).absolute().parents[2]
    need(all(sha((root/'artifacts/bomberman/research/native'/n).read_bytes()) == h
             for n,h in EFFECT38_PRIMARY.items()), 'Pinned primary Effect38 format changed')
    need(all(rom.word(pc) == w for pc,w in EFFECT38_WORDS.items()),
         'Matching native Effect38 dispatch/stream-advance differs')
    return dict(opcode=38, primary_name='nFTMotionEventEffect', words=4, bytes=16,
        primary_aggregate='FTMotionEventMakeEffect contains four32-bit structs',
        native_dispatch_table=0x8012FB80, native_handler=0x800DFA9C,
        native_active_stream_advance='four separately witnessed +4 stores',
        native_skip_stream_advance='single witnessed +16 store',
        matched_words={f'{pc:08X}':f'{w:08X}'for pc,w in EFFECT38_WORDS.items()},
        primary_SHA256=EFFECT38_PRIMARY, no_native_or_source_change=True)


def inspect(subject):
    rom, table = subject.rom, subject.table
    effect38 = effect38_authority(rom)
    st = rom.word(0x80116E10 + 8 * 4)
    need(rom.fighter_id(st) == 8, 'Actual original Kirby identity required')
    mid, cid, attr = rom.word(st), rom.word(st + 12), rom.word(st + 0x60)
    main, char = (bytes(table[i].extract('data')) for i in (mid, cid))
    head = lambda h: 0x3FFFC if h is None else h
    f = MF.Fighter(main, char, MF.chain(main, head(table[mid].tbl)),
                   MF.chain(main, head(table[mid].res)), MF.chain(char, head(table[cid].tbl)), attr)
    cp = f.ptr_main(attr + MF.A_COMMONPARTS); array = f.ptr_main(cp[1])
    joints = MF.read_skeleton(char, f.char_int, array[1]); f.details['hi'] = dict(joints=joints)
    attrs = J.joint_attrs(f)
    need(mid == 229 and cid == 328 and len(joints) == 27 and attrs['item_heavy'] == 30
         and [30, 4, 1, 0] in attrs['hidden'] and joints[26].parent == 0,
         'Exact stock Kirby heavy30/27-descriptor topology differs')
    motion, count = rom.word(st + 0x64), rom.word(st + 0x6C)
    bindings, authored = {}, {}
    for action in (166, 167):
        status = struct.unpack('>5I', rom.block(0x80128DD8 + action * 20, 20))
        index = status[0] >> 22
        need(index == action - 20 and index < count, 'Original stock common status parameter differs')
        fid, command, flags = struct.unpack('>3I', rom.block(motion + index * 12, 12))
        need(fid == (1324 if action == 166 else 1325) and flags == 0x10000000,
             'Original Kirby Catch/Pull File/flags differ')
        raw = bytes(table[fid].extract('data'))
        bindings[action] = dict(file_id=fid, parameter=index, flags=flags, command=command,
                                packet_bytes=len(raw), packet_sha256=sha(raw))
        parsed = FT.load(f, raw, flags=flags)
        authored[str(action)] = dict(frames=parsed['frames'], decoder_note=parsed.get('note'),
            heavy_source_joint26_tracks=parsed['values'].get('joint_26', {}),
            parser_is_not_native_cache_or_contact_proof=True)
    need(bindings[166]['command'] == 0xE84 and bindings[167]['command'] == 0x80000000,
         'Exact original Kirby event offset/none semantics differ')
    event_fid = rom.word(st + (8 if bindings[166]['flags'] & 0x10 else 4))
    event_raw = bytes(table[event_fid].extract('data')); at = bindings[166]['command']
    need(at % 4 == 0 and at + 4 <= len(event_raw), 'Original mainmotion event offset outside File')
    start, walked, attack = at, [], None
    # A bounded source event walk: reject unsupported opcodes, never scan an
    # immediate as though it were an instruction. Native execution is separate.
    lengths = {1: 1, 2: 1, 3: 5, 4: 5, 5: 1, 6: 1, 12: 2, 14: 1, 43: 1, 38: 4}
    for _ in range(24):
        need(at + 4 <= len(event_raw), 'Truncated stock Catch event')
        word = struct.unpack_from('>I', event_raw, at)[0]; opcode = word >> 26
        need(opcode in lengths, 'Unreviewed original Catch opcode: ' + hex(opcode))
        n = lengths[opcode]; need(at + n * 4 <= len(event_raw), 'Truncated multiword event')
        walked.append(dict(offset=at, opcode=opcode, RAW=event_raw[at:at+n*4].hex()))
        if opcode in (3, 4):
            radius_half = struct.unpack_from('>H', event_raw, at + 4)[0]
            joint = (word >> 13) & 127; joint = joint - 128 if joint & 64 else joint
            resolved = attrs['item_light'] if joint == -2 else joint
            need(0 <= resolved < 32 and 0 < radius_half <= 2000, 'Bounded actual stock catch joint/radius required')
            attack = dict(encoded_joint=joint, game_joint=resolved,
                          radius_halfword=radius_half, radius=radius_half * .5,
                          radius_word=struct.unpack('>I', struct.pack('>f', radius_half * .5))[0],
                          local_offset=list(struct.unpack_from('>3h', event_raw, at + 6)),
                          event_offset=at, RAW=event_raw[at:at+20].hex())
            break
        at += n * 4
    need(attack is not None, 'No statically walked original Kirby catch event')
    report = dict(schema='bomberman-current-ROM-original-Kirby-grab-reference-static-v2',
        opcode38_authority=effect38, kind=8, FTData=st, Main_File=mid, model_File=cid, Main_sha256=sha(main), model_sha256=sha(char),
        attributes_offset=attr, descriptor_count=27, actual_joint_attributes=attrs,
        native_rest_TRS=[dict(source=j.index, game=j.index+4,
                             translate=j.t.tolist(), rotate=j.r.tolist(), scale=j.s.tolist()) for j in joints],
        joint_parents=[dict(source=j.index, game=j.index+4, parent=None if j.parent is None else j.parent+4) for j in joints],
        motion_count=count, bindings=bindings, event_File=event_fid, event_File_sha256=sha(event_raw),
        event_script_offset=start, walked_to_attack=walked, compiled_catch=attack, authored_packet_readback=authored,
        current_Bom_subject_remains_resource_preflight_only=True, native_cache_frame_or_contact_accepted=False)
    context = dict(subject.report); context['stock_Kirby_reference'] = report
    return replace(subject, bindings=MappingProxyType(bindings), report=MappingProxyType(context)), report
