"""Materialize actual captured original motion/color relocation resources.

The frozen reader's raw motion bytes remain raw for provenance/VOICE checks.
Only the captured FileEB/C9 recorded pointer fields become RAM pointers, as
primary lbRelocLoadAndRelocFile specifies. Native GO_TO/Command code executes.
"""
from pathlib import Path
import struct
from scripts.cu_chulainn.hurley_compiled import CapturedHurley,sha,digest

MOTION_BASE=0x81250000
COLOR_BASE=0x81260000
RAW_MOTION_FILE=0xEB
RAW_COLOR_FILE=0xC9


def need(ok,message):
    if not ok:raise ValueError(message)


def strict_chain(data,head):
    if head is None:return []
    fields=[];seen=set();field=head
    while True:
        need(type(field)is int and field%4==0 and 0<=field<=len(data)-4 and field not in seen,
             'Invalid/out-of-bounds/cyclic captured relocation chain')
        seen.add(field);next_word,target_word=struct.unpack_from('>HH',data,field);fields.append((field,target_word*4))
        if next_word==0xFFFF:break
        field=next_word*4
    return fields


def materialize(data,internal_head,external_head,dependency_ids,base,dependency_data):
    internal=strict_chain(data,internal_head);external=strict_chain(data,external_head)
    need(len(external)==len(dependency_ids),'Every recorded external field requires one actual dependency in table order')
    need(not({f for f,t in internal}&{f for f,t in external}),'Captured internal/external pointer fields overlap')
    output=bytearray(data);rows=[]
    for field,target in internal:
        need(0<=target<len(data),'Captured internal pointer target outside its actual resource')
        struct.pack_into('>I',output,field,base+target);rows.append(dict(field=field,target_offset=target,actual_pointer=base+target,kind='internal'))
    for(field,target),file in zip(external,dependency_ids):
        need(file in dependency_data,'Undeclared captured external File; no ignored dependency fallback');dep_base,dep_raw=dependency_data[file]
        need(0<=target<len(dep_raw),'Captured external pointer outside its actual dependency')
        struct.pack_into('>I',output,field,dep_base+target);rows.append(dict(field=field,target_offset=target,actual_pointer=dep_base+target,kind='external',actual_File=file))
    pointer_bytes={i for r in rows for i in range(r['field'],r['field']+4)}
    need(len(output)==len(data)and all(a==b for i,(a,b)in enumerate(zip(data,output))if i not in pointer_bytes),
         'Captured materialization changed nonpointer bytes/opcodes')
    return bytes(output),rows


def resource_pair(subject):
    entry=subject.labels['Command.load_command_'];call=subject.rom.word(0x800E0388)
    need(call>>26==3 and(0x80000000|((call&0x3FFFFFF)<<2))==entry and subject.rom.word(entry+0x70)==0x90470000 and subject.rom.word(0x8012FC10)==0x800DFF44,
         'Actual native GO_TO dispatch and original Command pointer-read contract changed')
    need([subject.rom.word(pc)for pc in range(0x800DFF44,0x800DFF5C,4)]==[0x8E0D0004,0x25B90004,0xAE190004,0x8F2F0000,0x100000CF,0xAE0F0004],
         'Actual native GO_TO must load recorded absolute pointer and store next script unchanged')
    current_id=subject.rom.word(subject.struct+4);old_id=subject.old_rom.word(subject.old_struct+4)
    need(current_id==old_id==RAW_MOTION_FILE,'Only actual preserved original FileEB event resource declared')
    result={};records={};raws={}
    for file in(RAW_COLOR_FILE,RAW_MOTION_FILE):
        entry=subject.table[file];old_entry=subject.old_table[file];data=bytes(entry.extract('data'));old_data=bytes(old_entry.extract('data'))
        need(data==old_data and entry.tbl==old_entry.tbl and entry.res==old_entry.res and entry.idx==old_entry.idx,
             'Captured/baseline motion/color raw bytes or complete relocation/dependency metadata changed')
        raws[file]=data;dependencies=[n for(n,)in struct.iter_unpack('>H',entry.idx)]
        if file==RAW_COLOR_FILE:need((len(data),entry.tbl,entry.res,dependencies)==(2096,1880,None,[]),'Exact actual FileC9 dependency-free color resource required')
        else:need((len(data),entry.tbl,entry.res)==(7600,224,628)and dependencies==[RAW_COLOR_FILE]*23,'Exact actual FileEB full23 external-color declaration required')
        base=COLOR_BASE if file==RAW_COLOR_FILE else MOTION_BASE
        loaded,fields=materialize(data,entry.tbl,entry.res,dependencies,base,{RAW_COLOR_FILE:(COLOR_BASE,raws[RAW_COLOR_FILE])}if dependencies else {})
        need(sum(r['kind']=='internal'for r in fields)==(54 if file==RAW_COLOR_FILE else 37)and sum(r['kind']=='external'for r in fields)==(0 if file==RAW_COLOR_FILE else 23),
             'Exact actual color/motion recorded pointer inventory changed')
        result[file]=loaded;records[file]=dict(actual_File=file,bytes=len(data),raw_sha256=digest(data),materialized_sha256=digest(loaded),internal_head=entry.tbl,external_head=entry.res,external_dependency_order=dependencies,base=base,recorded_pointer_fields=fields,all_nonpointer_bytes_and_opcodes_exact=True,baseline_raw_payload_and_metadata_exact=True)
    need(raws[RAW_MOTION_FILE]==subject.motion,'Original raw motion field must remain raw and unchanged')
    need(raws[RAW_MOTION_FILE][0xC8C:0xC90]==result[RAW_MOTION_FILE][0xC8C:0xC90]==bytes.fromhex('4400015f')and raws[RAW_MOTION_FILE][0xC94:0xC98]==result[RAW_MOTION_FILE][0xC94:0xC98]==bytes.fromhex('90000000'),'Actual native VOICE/GO_TO opcode changed')
    need(struct.unpack_from('>I',raws[RAW_MOTION_FILE],0xC98)[0]==0x03280311 and struct.unpack_from('>I',result[RAW_MOTION_FILE],0xC98)[0]==MOTION_BASE+0xC44,'Actual witnessed packed link must resolve to its recorded same-file GO_TO target')
    return result,records,raws


class RelocatedCapturedHurley(CapturedHurley):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.actual_event_materialized,self.actual_event_resource_records,self.actual_event_raw=resource_pair(self)
        self.actual_inherited_event_cpus=[]

    def event_pointer(self,row,c):
        event=row['event']
        if event>=0x80000000:return super().event_pointer(row,c)
        need(0<=event<len(self.motion),'Captured event offset outside actual original motion File')
        for file,base in((RAW_COLOR_FILE,COLOR_BASE),(RAW_MOTION_FILE,MOTION_BASE)):
            need(not c.region(0x03280311,1),'Invalid packed relocation word was mapped as memory')
            c.map(base,self.actual_event_materialized[file])
        c.actual_event_resource_records=self.actual_event_resource_records
        if row['action']==0x9E and c not in self.actual_inherited_event_cpus:self.actual_inherited_event_cpus.append(c)
        return MOTION_BASE+event


def verify_event_resources(subject,c):
    for file,base in((RAW_COLOR_FILE,COLOR_BASE),(RAW_MOTION_FILE,MOTION_BASE)):
        data=subject.actual_event_materialized[file];match=c.region(base,len(data));need(match is not None,'Actual declared event/color resource missing');buffer,offset=match
        need(bytes(buffer[offset:offset+len(data)])==data,'Native playback modified immutable materialized event bytes')
    need(0x03280311 not in c.reads and not c.region(0x03280311,1),'Unrelocated command link was hidden by a mapping')
    need(MOTION_BASE+0xC98 in c.reads and MOTION_BASE+0xC44 in c.reads,'Actual native GO_TO link and target command were not both read')
    entry=subject.labels['Command.load_command_']
    need(all(pc not in c.traps for pc in(0x800DFF44,entry,entry+0x70)),'Native GO_TO/Command load must never be trapped')
    return dict(actual37_motion_internal_and23_color_external_materialized=True,actual54_color_internal_materialized=True,actual_GO_TO_recorded_link_and_target_read=True,all_original_nonpointer_bytes_and_VOICE4400015F_exact=True,native_GO_TO_and_Command_loader_not_trapped=True,invalid_packed_pointer_not_mapped_or_read=True)
