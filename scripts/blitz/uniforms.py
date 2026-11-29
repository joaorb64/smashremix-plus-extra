"""Blitz-owned immutable team displays sharing the saved native body vertices."""
from __future__ import annotations

import hashlib
import struct

from scripts.blitz_humanoid.profile import chain, target, SENTINEL

MAGIC = 0x424C5531  # BLU1
TABLE = 0x40
EXTERNAL_HEAD = 0x1C
TEAMS = ('Chicago Bears', 'Miami Dolphins', 'San Francisco 49ers', 'Dallas Cowboys')


def main_requirements(profile, *, custom_shield_pose):
    dependencies = profile['donor']['main']['dependencies']
    if custom_shield_pose and dependencies.count(0x14E) != 9:
        raise ValueError('Blitz custom shield requires the nine native Falcon shield references')
    requirements = [
        '${CHARACTER}' if value == profile['donor']['character']['file_id']
        else '${SHIELD_POSE}' if custom_shield_pose and value == 0x14E
        else f'{value:04X} native donor resource'
        for value in dependencies]
    return requirements + ['${FILE_6}', 'END OF REQ LIST']


def build_uniforms(profile, main, model, report, costumes, animations):
    """Costume texture maps come exclusively from packed saved materials.

    Map canonical RGBA16 texture hashes to variant bytes; the display streams
    retain their original draw commands, UVs and vertex addresses. All external
    fields reference character.bin, never another fighter's global allocation.
    """
    if tuple(item['team'] for item in costumes) != TEAMS:
        raise ValueError('Save all four requested Blitz team material sets')
    joints = sorted(int(joint) for joint in report['display_offsets'])
    if not 1 <= len(joints) <= 16:
        raise ValueError('Uniform table requires one through sixteen body joints')
    stride = 1 << ((len(joints)+1)*4-1).bit_length()
    data = bytearray(TABLE+len(costumes)*stride)
    struct.pack_into('>7I', data, 0, MAGIC, TABLE//4, 1, len(costumes), len(joints), 0, stride)
    for index, joint in enumerate(joints):
        struct.pack_into('>H', data, 0x20+index*2, 0x8E8+profile['joints'][joint]['engine_id']*4)
    internal, external = [4], [EXTERNAL_HEAD]
    streams, images, variants, textures = {}, {}, {}, []
    canonical_textures = {item['offset']: item for item in report['textures']}

    def append(raw):
        data.extend(bytes((-len(data))%8)); offset=len(data); data.extend(raw); return offset

    for costume, saved in enumerate(costumes):
        for index, joint in enumerate(joints):
            start = report['display_offsets'].get(joint, report['display_offsets'].get(str(joint)))
            cursor = start
            while struct.unpack_from('>I', model, cursor)[0] != 0xDF000000:
                cursor += 8
                if cursor+8 > len(model):
                    raise ValueError('Unterminated saved body display')
            raw = model[start:cursor+8]
            # Cache by complete selected texture map; unchanged skin/shoes
            # and all Bears lists naturally share canonical external payloads.
            signature = (raw, tuple(sorted((key, hashlib.sha256(value).hexdigest())
                                           for key,value in saved['textures'].items())))
            if signature not in streams:
                output = append(raw); streams[signature] = output
                for relative in range(0, len(raw), 8):
                    command = output+relative
                    opcode = struct.unpack_from('>I', data, command)[0] >> 24
                    if opcode not in (0x01, 0xFD):
                        if opcode == 0xDE:
                            raise ValueError('Unexpected nested body display')
                        continue
                    field=command+4; destination=target(model, start+relative+4)
                    replacement=None
                    if opcode == 0xFD:
                        original=canonical_textures[destination]
                        replacement=saved['textures'].get(original['sha256'])
                        if replacement is not None:
                            if len(replacement) != original['bytes']:
                                raise ValueError('Team texture dimensions differ from the saved UV tile')
                            digest=hashlib.sha256(replacement).hexdigest()
                            if digest == original['sha256']:
                                replacement=None
                            elif digest not in images:
                                images[digest]=append(replacement)
                                textures.append(dict(offset=images[digest],bytes=len(replacement),sha256=digest,
                                                     width=original['width'],height=original['height']))
                    if replacement is None:
                        external.append(field)
                    else:
                        destination=images[hashlib.sha256(replacement).hexdigest()]
                        internal.append(field)
                    struct.pack_into('>H', data, field+2, destination//4)
            output=streams[signature]
            field=TABLE+costume*stride+index*4
            struct.pack_into('>H', data, field+2, output//4);internal.append(field)
            variants[f'{costume}:{joint}']=output
        # Held football calls the selected hand, then the unchanged original
        # ball geometry. Its matrix, UVs and projectile contract are preserved.
        hand=next(j['index'] for j in profile['joints'] if j['name']=='hand.R')
        output=append(struct.pack('>6I',0xDE000000,variants[f'{costume}:{hand}']//4,
            0xDE000000,report['variants']['football']['geometry_display_offset']//4,0xDF000000,0))
        internal.append(output+4);external.append(output+12)
        field=TABLE+costume*stride+len(joints)*4
        struct.pack_into('>H',data,field+2,output//4);internal.append(field)
        variants[f'{costume}:held']=output
    data.extend(bytes((-len(data))%8))
    if len(data)>=SENTINEL:
        raise ValueError(f'Uniform resource exceeds native relocation space: {len(data)} bytes')
    for fields in (internal,external):
        if len(fields)!=len(set(fields)):
            raise ValueError('Duplicate uniform relocation field')
        for index,field in enumerate(fields):
            following=fields[index+1] if index+1<len(fields) else SENTINEL
            struct.pack_into('>H',data,field,following//4)
        if chain(data,fields[0])!=fields:
            raise ValueError('Uniform relocation chain failed to round-trip')
    struct.pack_into('>I',data,20,len(data))
    output_main=bytearray(main);output_main.extend(bytes((-len(output_main))%4))
    dependency=len(output_main);output_main.extend(struct.pack('>I',0xFFFF0000))
    main_external=chain(main,profile['donor']['main']['resource_head'])
    struct.pack_into('>H',output_main,main_external[-1],dependency//4)
    if chain(output_main,profile['donor']['main']['resource_head'])!=main_external+[dependency]:
        raise ValueError('Uniform main dependency did not round-trip')
    requirements = main_requirements(profile, custom_shield_pose='shield_pose' in report)
    markers=animations['NSP_GROUND']['markers']
    float_bits=lambda value:struct.unpack('>I',struct.pack('>f',value))[0]
    constants=dict(ATTRIBUTES_DEPENDENCY=dependency-profile['engine']['attribute_offset'],
        COSTUME_COUNT=len(costumes),JOINT_COUNT=len(joints),COSTUME_SHIFT=stride.bit_length()-1,
        HELD_OFFSET=len(joints)*4,BALL_SHOW_BITS=float_bits(markers['BALL_SHOW']),
        BALL_RELEASE_BITS=float_bits(markers['BALL_RELEASE']))
    assembly=['// Generated from packed team materials and saved Action markers.','scope BlitzUniformData {']
    assembly += [f'    constant {name}(0x{value:X})' for name,value in constants.items()]
    assembly += ['}','']
    metadata=dict(schema='blitz-uniforms-v1',bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),
        internal_head=4,external_head=EXTERNAL_HEAD,internal_fields=len(internal),external_fields=len(external),
        table_offset=TABLE,costume_stride=stride,joints=joints,teams=list(TEAMS),variants=variants,textures=textures,
        constants=constants,canonical_model_sha256=hashlib.sha256(model).hexdigest(),
        geometry_and_actions_unchanged=True)
    return bytes(output_main),bytes(data),('\n'.join(requirements)+'\n').encode('ascii'),(
        '${CHARACTER}\n'*len(external)+'END OF REQ LIST\n').encode('ascii'),(
        '\n'.join(assembly)).encode('ascii'),metadata
