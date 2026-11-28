"""Bounded captured Main texture-container relocation for the V5 witness.

Only recorded attr+330 and its actual part0 three-byte target are supplied.
Other Main internal/external fields remain unmaterialized and are not mapped.
The native retained SetTexturePartID event/hook/body execute without a trap.
"""
import struct
from scripts.cu_chulainn.hurley_compiled import sha, digest
from scripts.cu_chulainn.hurley_event_resources_v5 import RelocatedCapturedHurley, strict_chain, need
from scripts.cu_chulainn.hurley_player_null_v2 import load_actual_body as typed_load_actual_body
from scripts.rodman.kit_native_fixture import ATTR, FP, NODES

TEXTURE_PARTS = 0x81270000
TEXTURE_PART_BYTES = 3  # Actual selected part0 {u8 joint,u8 detail[2]}; next section starts1B8.


def texture_container(data, internal_head, external_head, field):
    internal = strict_chain(data, internal_head)
    external = strict_chain(data, external_head)
    inside = dict(internal)
    need(len(inside) == len(internal) and not set(inside).intersection(f for f,t in external),
         'Actual Main internal/external chains overlap')
    need(field in inside, 'Texture-parts field is not in actual recorded Main internal chain')
    target = inside[field]
    need(0 <= target <= len(data)-TEXTURE_PART_BYTES, 'Actual full part0 entry outside Main')
    pointer_bytes = {i for f,t in internal+external for i in range(f,f+4)}
    need(not pointer_bytes.intersection(range(target,target+TEXTURE_PART_BYTES)),
         'Texture-container plain bytes overlap an actual relocation word')
    return data[target:target+TEXTURE_PART_BYTES], dict(actual_recorded_field=field,
        raw_pointer_word=struct.unpack_from('>I',data,field)[0],actual_target_offset=target,
        actual_internal_head=internal_head,actual_external_head=external_head,
        actual_internal_field_count=len(internal),actual_external_field_count=len(external),
        actual_pointer=TEXTURE_PARTS,bytes=TEXTURE_PART_BYTES)


def texture_part_resource(subject):
    field = subject.profile['engine']['attribute_offset']+0x330
    need((subject.profile['engine']['attribute_offset'],field)==(0x488,0x7B8),
         'Actual own Main attribute/texture pointer contract changed')
    file = subject.files['CUCHULAINN_MAIN']
    entry = subject.table[file]
    old_file = subject.old_rom.word(subject.old_struct)
    old_entry = subject.old_table[old_file]
    raw, old_raw = bytes(entry.extract('data')), bytes(old_entry.extract('data'))
    need(raw==subject.main, 'Supplied Main differs from actual captured SSB resource')
    container, record = texture_container(raw,entry.tbl,entry.res,field)
    old_container, old_record = texture_container(old_raw,old_entry.tbl,old_entry.res,field)
    need(record==old_record and container==old_container,
         'Actual current/baseline texture pointer metadata or full part0 bytes differ')
    need((len(raw),entry.tbl,entry.res,record['raw_pointer_word'],record['actual_target_offset'])==
         (2004,0x164,0,0x01F0006D,0x1B4) and container==bytes.fromhex('0c0000'),
         'Exact witnessed own Main packed pointer/texture-container bytes required')
    need(subject.motion[0xC44:0xC48]==bytes.fromhex('ac000006'),
         'Actual retained texturepart0/id6 event after native GO_TO required')
    guards={0x800E0060:0x0C03A58B,0x800E0064:0x01213024,
        0x800E9634:0x0305C023,0x800E9638:0x8C4E09C8,0x800E963C:0x9059000E,
        0x800E9644:0x8DCF0330,0x800E9650:0x01F81821,0x800E9654:0x906A0000,
        0x800E9658:0x00794821,0x800E965C:0x91270000,0x800E9668:0x8D8808E8,
        0x800E9674:0x8D030080}
    need(all(subject.rom.word(pc)==word for pc,word in guards.items()),
         'Actual native SetTexturePartID caller/attribute/container/joint/MObj words changed')
    hook=subject.labels['Command.texture_form_fix_']
    need(subject.rom.word(0x800E962C)==0x08000000|((hook>>2)&0x03FFFFFF) and
         subject.rom.word(hook)==0x8C820084 and subject.rom.word(hook+4)==0x0005C080,
         'Actual original texture-form hook must retain native FP/3-byte index preparation')
    record.update(actual_File=file,actual_baseline_File=old_file,raw_Main_sha256=digest(raw),
        baseline_raw_Main_sha256=digest(old_raw),actual_container_sha256=digest(container),
        actual_container_hex=container.hex(),actual_native_guard_words={hex(k):hex(v)for k,v in guards.items()},
        actual_texture_form_hook=hex(hook),baseline_recorded_field_and_all3_part0_bytes_exact=True,
        scope='Only actual recorded Main attr+330 and selected part0 entry3 bytes; second part is not supplied',
        remaining_Main_pointer_fields_not_materialized_or_mapped=True)
    return container,record


class TexturePartCapturedHurley(RelocatedCapturedHurley):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.actual_texture_part_bytes,self.actual_texture_part_resource=texture_part_resource(self)


def load_actual_body(player,c,binding,events,facing,*,status_flags=0):
    before=bytes(c.read(ATTR+i,1) for i in range(len(player.attributes)))
    packed=struct.unpack_from('>I',player.attributes,0x330)[0]
    need(c.read(ATTR+0x330) in (packed,TEXTURE_PARTS), 'Unknown preexisting attribute texture pointer replacement')
    need(not c.region(0x01F0006D,1), 'Packed Main pointer must never become a memory region')
    c.map(TEXTURE_PARTS,player.actual_texture_part_bytes)
    c.write(ATTR+0x330,TEXTURE_PARTS)
    after=bytes(c.read(ATTR+i,1) for i in range(len(player.attributes)))
    need(all(a==b for i,(a,b) in enumerate(zip(before,after)) if not 0x330<=i<0x334),
         'Texture-container service changed an unrelated actual attribute byte')
    c.actual_texture_part_pointer_preparation=dict(only_recorded_attr330_changed=True,
        all_other_attribute_bytes_exact=True,actual_supplied_bytes=TEXTURE_PART_BYTES,
        original_packed_pointer=hex(packed),actual_pointer=hex(TEXTURE_PARTS))
    return typed_load_actual_body(player,c,binding,events,facing,status_flags=status_flags)


def verify_texture_parts(subject,c):
    need(c.read(ATTR+0x330)==TEXTURE_PARTS and not c.region(0x01F0006D,1) and
         0x01F0006D not in c.reads, 'Packed Main texture word hidden or original actual pointer lost')
    match=c.region(TEXTURE_PARTS,TEXTURE_PART_BYTES)
    need(match is not None and bytes(match[0][match[1]:match[1]+TEXTURE_PART_BYTES])==subject.actual_texture_part_bytes,
         'Native execution changed the supplied immutable three-byte part0 entry')
    need(TEXTURE_PARTS in c.reads and TEXTURE_PARTS+1 in c.reads,
         'Actual native joint and high-detail material index reads missing')
    need(all(pc not in c.traps for pc in(0x800E962C,0x800E9634,0x800E9654,
         subject.labels['Command.texture_form_fix_'])), 'Actual native texture event/hook/body must not be trapped')
    joint=subject.actual_texture_part_bytes[0]
    node=c.read(FP+0x8E8+joint*4)
    need(node==NODES+(joint-4)*0x100, 'Actual descriptor-order texture joint differs')
    return dict(pass_all=True,actual_texture_joint_engine_id=joint,
        actual_joint_MObj_pointer=hex(c.read(node+0x80)),actual_full_material_construction_supplied=False,
        actual_captured_part0_3byte_entry_read=True,original_native_texture_hook_and_body_not_trapped=True,
        source_Main_and_container_bytes_unchanged=True,invalid_packed_Main_pointer_not_mapped_or_read=True,
        actual_pointer_preparation=c.actual_texture_part_pointer_preparation)
