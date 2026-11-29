"""Root-only banked96 TagTeam File ledger; no native execution or heap resizing.

Reuses the CSS owner's explicit compiled File-table reader, not CSS cache state.
All storage scenarios are source-backed predictions pending native match replay.
"""
import argparse
import hashlib
import itertools
import json
import os
from pathlib import Path
import re
import struct
import sys
import traceback

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from SSB import N64,NALE,NALEnum,fetch
from tests.css_native_files import compiled_file_table
from tests.test_tagteam_match_pool_runtime import TagTeamRom
from tests.blitz_mips import symbols

CAP=0x4C000
NONE=0x1C
PLACEHOLDER=0x1B
ROLES=('Main','main_motion','sub_motion','model','shield_pose','special1','special2','special3','special4')
SUBJECTS=('rom','symbols','File.asm','Character.asm','TagTeam.asm')
COMMON_WORDS={0x800D745C:0x3C040000,0x800D7464:0x248400A3,
 0x800D7474:0x0C0336F4,0x800D7480:0x0C001260,0x800D7484:0x24050010,
 0x800D7488:0x8FA40020,0x800D748C:0x0C033722,0x800D7490:0x00402825,
 0x800D7494:0x3C040000,0x800D749C:0x248400C9,0x800D74A4:0x0C0336F4,
 0x800D74B0:0x0C001260,0x800D74B4:0x24050010,0x800D74B8:0x8FA40024,
 0x800D74BC:0x0C033722,0x800D74C0:0x00402825}
SIZE50_WORDS=(0x27BDFF20,0x27AE0018,0x3C01800D,0xAC2E633C,0x3C01800D,
 0xAC206340,0xAFBF0014,0x3C01800D,0x240F0032,0x0C03368E,0xAC2F6344,
 0x8FBF0014,0x27BD00E0,0x03E00008,0)


def need(value,message):
    if not value:raise ValueError(message)


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def capture(record):
    need(record.get('schema')=='tagteam-banked96-match-ledger-inputs-v2','Exact new capture manifest required')
    need(set(record.get('paths',{}))==set(SUBJECTS)and set(record.get('RAW_sha256',{}))==set(SUBJECTS),'Complete matching capture subjects required')
    paths={}
    for key in SUBJECTS:
        value=record['paths'][key];digest=record['RAW_sha256'][key]
        need(isinstance(value,str)and value and isinstance(digest,str)and re.fullmatch('[0-9a-f]{64}',digest),'Actual path/RAW pin missing: '+key)
        paths[key]=Path(value).resolve();need(sha(paths[key])==digest,'Capture RAW mismatch: '+key)
    rom=TagTeamRom(paths['rom']);labels=symbols(paths['symbols']);raw=rom.data
    need(raw[0x20:0x34]==b'REMIX EXTRA SRAM96'.ljust(20,b' ')and raw[0x3C:0x40]==b'EDE\x40','Only explicit banked96 capture; never fake revision0')
    image=N64(raw);table_info=record.get('File_table',{})
    start=fetch(image,NALE[0][1][0]);count=image.getASMvalue(*NALEnum[0])
    need(set(table_info)=={'ROM_offset','count'}and all(type(v)is int and v>0 for v in table_info.values())and
         (start,count)==(table_info['ROM_offset'],table_info['count']),'Explicit File pos/count differs from compiled words')
    table=compiled_file_table(rom) # existing CSS helper calls SSBtbl.fromROM(...,pos=...,num=...) for ED40
    need(len(table)==count and start+(count+1)*12<=len(raw),'Actual File table extent/count differs')
    disk=[struct.unpack_from('>I4H',raw,start+i*12)for i in range(count+1)]
    offsets=[r[0]&0x7FFFFFFF for r in disk]
    need(offsets[0]==0 and offsets==sorted(offsets)and disk[-1][1:]==(0,0,0,0)and
         start+(count+1)*12+offsets[-1]<=len(raw),'Actual table order/terminal/extent invalid')
    for i,e in enumerate(table):
        need(len(e.data)==disk[i][2]*4 and len(e.idx)%2==0 and len(e.data)+len(e.idx)<=offsets[i+1]-offsets[i],
             'Actual payload/request span differs')
    named=[int(v,16)for v in re.findall(r'constant\s+\w+\(0x([0-9A-Fa-f]+)\)',paths['File.asm'].read_text(encoding='utf-8'))]
    need(named and max(named)<count,'Captured generated File.asm ID exceeds matching native table')
    return paths,rom,labels,table,disk,dict(ROM_offset=start,count=count,
        parser='tests.css_native_files.compiled_file_table',explicit_ED40_pos_num=True,header_never_changed=True,
        named_File_constants=len(named),maximum_named_File_ID=max(named))


class Graph:
    def __init__(self,table,disk):self.table,self.disk=table,disk;self.records={}
    def file(self,number):
        need(type(number)is int and 0<=number<len(self.table),'File ID outside actual table')
        if number not in self.records:
            entry=self.table[number];row=self.disk[number];allocated=row[4]*4
            compressed=bool(row[0]&0x80000000)
            need(compressed==(entry.data[:4]==b'vpk0'),'Compression flag/header mismatch')
            if compressed:
                actual=struct.unpack_from('>I',entry.data,4)[0]
                need(allocated-3<=actual<=allocated,'VPK header versus native decompressed words differs')
            else:need(len(entry.data)==allocated,'Raw native stored/decompressed word counts differ')
            requests=[x[0]for x in struct.iter_unpack('>H',entry.idx)]
            need(all(x<len(self.table)for x in requests),'Request outside actual table')
            self.records[number]=dict(file_id=number,native_decompressed_words=row[4],native_bytes=allocated,
                size_request_aligned16=(allocated+15)&~15,compressed=compressed,
                stored_payload_sha256=hashlib.sha256(entry.data).hexdigest(),ordered_requests=requests)
        return self.records[number]
    def load(self,first,seen):
        """Native size request: skip known cache IDs, preserve ordered recursion."""
        new=[]
        def visit(number):
            if number in seen:return
            row=self.file(number);seen.add(number);new.append(number)
            for child in row['ordered_requests']:visit(child)
        visit(first)
        return dict(root=first,request_bytes=sum(self.file(n)['size_request_aligned16']for n in new),
                    newly_required_files=new,native_size_scratch50_would_exceed=len(new)>50)


def corpus(rom,labels,paths,graph):
    count=(labels['Character.SEGMENT_SIZE_TABLE_END']-labels['Character.SEGMENT_SIZE_TABLE'])//12
    text=paths['Character.asm'].read_text(encoding='utf-8')
    add=re.search(r'constant ADD_CHARACTERS\((\d+)\)',text)
    need(add is not None and count==29+int(add.group(1))and 29<=count<=128,'Actual roster extent/byte-variant domain differs')
    source=paths['TagTeam.asm'].read_text(encoding='utf-8')
    need(re.search(r'constant MATCH_HEAP_COUNT\(4\)',source)and
         re.search(r'constant MATCH_HEAP_SIZE\(0x0*4C000\)',source),'Captured fixed four/4C000 source contract differs')
    loop=rom.block(labels['TagTeam.use_character_queues_on_load_._loop'],0x40)
    need(loop.count(bytes.fromhex('3C07000434E7C000'))==1,'Actual initial heap loop does not load a3=4C000')
    init=struct.unpack('>24I',rom.block(labels['TagTeam.use_character_queues_on_load_._init_heaps'],96))
    need(sum(w in(0x34120004,0x24120004)for w in init)==1,'Actual initial heap count s2=4 differs')
    names={}
    for name,address in labels.items():
        m=re.fullmatch(r'Character\.(\w+)_character_struct',name)
        if m:names.setdefault(address,[]).append(m.group(1))
    rows={};variant_table=labels['Character.variants_with_same_model.table'];preload_map=labels['TagTeam.preload_map']
    for fighter in range(count):
        if fighter in(PLACEHOLDER,NONE):continue
        data=rom.word(0x80116E10+fighter*4);ids=[rom.word(data+i*4)for i in range(9)]
        need(ids[0]>0 and all(v<len(graph.table)for v in ids),'FTData required File outside actual table')
        family=[fighter]
        for value in rom.block(variant_table+fighter*4,4):
            if value==NONE:break
            need(value<count and value not in(PLACEHOLDER,NONE),'Variant ID outside active signed-byte domain');family.append(value)
        pointer=rom.word(preload_map+fighter*4);preloads=[]
        if pointer:
            for unused in range(256):
                need(0x80400000<=pointer and pointer+2<=labels['custom_heap'],'Preload terminator outside actual custom image')
                value=int.from_bytes(rom.block(pointer,2),'big');pointer+=2
                if not value:break
                need(value<len(graph.table),'Queue preload File missing');preloads.append(value)
            else:raise ValueError('Actual preload list exceeds256 entries')
        roots=[dict(role=role,id=ids[i],FTData_field=i*4,pointer_field=0x28+i*4,
                    pointer_semantics='direct relocated field'if i==4 else'pointer to published cell')for i,role in enumerate(ROLES)]
        rows[fighter]=dict(fighter=fighter,names=names.get(data,[]),FTData=data,roots=roots,
            main_pointer_cell=rom.word(data+0x28),family=family,queue_preloads=preloads,
            actual_initial_pointer_values=[rom.word(data+0x28+i*4)for i in range(9)])
        need(0x80000000<=rows[fighter]['main_pointer_cell']<0x80800000,'Missing genuine Main pointer cell')
    for row in rows.values():need(all(n in rows for n in row['family']),'Variant references inactive fighter')
    sonic=[f for f,r in rows.items()if 'SONIC'in r['names']]
    need(len(sonic)==1,'Actual captured Sonic FTData must be uniquely identified')
    return rows,sonic[0]


def primary_common(rom,graph):
    actual={a:rom.word(a)for a in COMMON_WORDS}
    need(actual==COMMON_WORDS,'Native pre-match common File initialization fragment differs')
    # Same ovl0 ROM/VRAM delta used by NativePreviewFiles; TagTeamRom's base
    # fighter-overlay fallback must NOT be used for this different native bank.
    start=0x800CDBD0-0x80084620
    size_words=struct.unpack('>15I',rom.data[start:start+60])
    need(size_words==SIZE50_WORDS,'Actual GetFileSize50 scratch/ABI fragment differs')
    ids=[actual[0x800D7464]&65535,actual[0x800D749C]&65535];seen=set();loads=[]
    for file in ids:loads.append(graph.load(file,seen))
    return seen,dict(source='ftManagerAllocFighter before TagTeam actor setup',roots=ids,
        captured_words={hex(a):f'{v:08X}'for a,v in actual.items()},loads=loads,
        actual_GetFileSize50_words=[f'{w:08X}'for w in size_words],
        requested_common_bytes=sum(x['request_bytes']for x in loads),retained_File_ids=sorted(seen),
        actual_native_initialization_and_lifetime_proof=None)


def outside_for_queue(queues,rows,common,graph):
    seen=set(common);loads=[]
    need(len(queues)==4 and all(len(port)==6 for port in queues),'Exactly24 resolved TagTeam queue entries required')
    for port,queue in enumerate(queues):
        for slot,fighter in enumerate(queue):
            if fighter==NONE:continue
            need(fighter in rows,'Random must be resolved to actual valid fighter before this ledger')
            for file in rows[fighter]['queue_preloads']:
                load=graph.load(file,seen);load.update(port=port,queue_slot=slot,fighter=fighter);loads.append(load)
    return seen,dict(resolved_queues=queues,ordered_preload_requests=loads,
        additional_common_match_bytes=sum(x['request_bytes']for x in loads),retained_File_ids=sorted(seen),
        scope='Only real match common setup + actual24 queue preload scan, never CSS Main/cache retention')


def family_load(fighter,rows,outside,graph,cells):
    seen=set(outside);loads=[];borrow=[]
    for member in rows[fighter]['family']:
        info=rows[member];cell=info['main_pointer_cell']
        if cell in cells:
            loads.append(dict(fighter=member,main_pointer_cell=cell,skip_actual_nonNULL_Main_cell=True,owner=cells[cell]))
            if cells[cell]not in('outside',fighter):borrow.append(dict(fighter=member,from_slot_owner=cells[cell]))
            continue
        load=graph.load(info['roots'][0]['id'],seen)
        load.update(fighter=member,main_pointer_cell=cell,skip_actual_nonNULL_Main_cell=False)
        cells[cell]='outside'if info['roots'][0]['id']in outside else fighter;loads.append(load)
    missing=[dict(fighter=n,role=r['role'],file_id=r['id'])for n in rows[fighter]['family']for r in rows[n]['roots']if r['id']and r['id']not in seen]
    return dict(ordered_loads=loads,slot_request_bytes=sum(x.get('request_bytes',0)for x in loads),capacity=CAP,
        fits_fixed_slot=sum(x.get('request_bytes',0)for x in loads)<=CAP,
        owned_File_ids=sorted(seen-set(outside)),unreached_declared_FTData_roots=missing,
        cross_slot_nonNULL_Main_cell_borrows=borrow,
        note='Publication through a prior Main cell is recorded, never silently credited as immutable storage')


def measure(record):
    paths,rom,labels,table,disk,table_info=capture(record);graph=Graph(table,disk)
    rows,sonic=corpus(rom,labels,paths,graph);common,common_info=primary_common(rom,graph)
    singles=[]
    for fighter in rows:
        own_out,preloads=outside_for_queue([[fighter]*6]+[[NONE]*6 for unused in range(3)],rows,common,graph)
        scenarios={name:family_load(fighter,rows,out,graph,{})for name,out in(
            ('counterfactual_cold_no_retained_Files',set()),('genuine_primary_common_only',common),
            ('primary_common_plus_exact_own_queue_preloads',own_out))}
        singles.append(dict(**rows[fighter],own_queue=preloads,scenarios=scenarios))
    ranking=sorted(singles,key=lambda r:(r['scenarios']['primary_common_plus_exact_own_queue_preloads']['slot_request_bytes'],r['fighter']),reverse=True)
    top=[r['fighter']for r in ranking[:4]];plans=[]
    for p in itertools.permutations(top):plans.append(('largest_four_order_'+','.join(map(str,p)),list(p)))
    for fighter in [sonic,*top]:plans.append(('four_same_'+str(fighter),[fighter]*4))
    family=rows[sonic]['family'];plans.append(('Sonic_and_actual_variants',(family*4)[:4]))
    unique={}
    for name,active in plans:unique.setdefault(tuple(active),[]).append(name)
    combinations=[]
    for selection,names in unique.items():
        active=list(selection)
        queues=[[f]*6 for f in active];outside,preloads=outside_for_queue(queues,rows,common,graph)
        slots={};cells={};ports=[]
        for port,fighter in enumerate(active):
            existing=next((slot for slot,owner in slots.items()if fighter in rows[owner]['family']),None)
            if existing is not None:ports.append(dict(port=port,fighter=fighter,reuses_existing_slot=existing));continue
            load=family_load(fighter,rows,outside,graph,cells);slots[port]=fighter;ports.append(dict(port=port,fighter=fighter,slot=port,load=load))
        combinations.append(dict(names=names,active_fighters=active,queue_preload=preloads,ports=ports,
            fixed_pool_reservation=4*CAP,sum_actual_slot_requests=sum(p.get('load',{}).get('slot_request_bytes',0)for p in ports),
            all_allocated_slots_fit=all(p.get('load',{}).get('fits_fixed_slot',True)for p in ports),
            full_native_order_allocation_lifetimes_and_reserve_verified=None))
    required={n for r in singles for n in r['scenarios']['primary_common_plus_exact_own_queue_preloads']['owned_File_ids']}
    oversized=[graph.file(n)for n in sorted(required)if graph.file(n)['native_bytes']>CAP]
    segment=labels['Character.SEGMENT_SIZE_TABLE'];anim=max(rom.word(segment+i*12+j)for i in range(len(rows)+2)for j in(4,8))
    return dict(schema='tagteam-banked96-complete-match-File-ledger-v2',measurement_completed=True,
        input_RAW_sha256=record['RAW_sha256'],helper_sha256=sha(__file__),File_table=table_info,
        active_fighter_count=len(rows),fixed_heap_count=4,fixed_heap_capacity=CAP,fixed_pool_reservation=4*CAP,
        native_primary_common=common_info,entries=singles,largest_families=[dict(fighter=r['fighter'],names=r['names'],bytes=r['scenarios']['primary_common_plus_exact_own_queue_preloads']['slot_request_bytes'])for r in ranking[:12]],
        Sonic_row=next(r for r in singles if r['fighter']==sonic),four_player_combinations=combinations,
        named_combination_requests=len(plans),unique_ordered_four_player_combinations=len(combinations),
        required_uncached_single_Files_larger_than_slot=oversized,
        exact_queue_preload_family_over_capacity=[r['fighter']for r in singles if not r['scenarios']['primary_common_plus_exact_own_queue_preloads']['fits_fixed_slot']],
        all_visited_File_records=[graph.records[n]for n in sorted(graph.records)],
        conservative_four_largest_animation_reserve=4*anim,largest_both_motion_flag_animation=anim,
        memory_reserve_scope='Animation table max only, not complete free RAM: FTStruct/parts, DObj/AObj/MObj, particle banks, stage/UI/items/weapon and late allocations still need actual high-water proof',
        conditional_remedy='If an uncached required File alone exceeds4C000, no slot can contain it. A narrowly identified existing preload_map addition is a candidate only after immutable match lifetime and total RAM reserve proof; no heap/preload/source patch here.',
        scene_assumptions=['Actual ftManagerAllocFighter reset/reinitialize occurs; all Main cells cleared before new match',
          'A3/C9 initialization fragments executed and their storage remains live throughout match',
          'All24 resolved queue preloads execute outside all four slots before initial actor loads',
          'Other match-slot cache Files are rejected by actual TagTeam.load_all_files_; current-slot and genuine outside Files remain visible',
          'No stale CSS Main or prior-scene File status is treated as retained storage'],
        pending_native_controls=['Real scene File-manager reset + ftManagerAllocFighter common loads; no CSS.initialize reuse',
          'Actual24 queue preload scan then initial four actor/variant loads in listed orders, real lookup/relocation/malloc',
          'Observe all FTData role pointers and File status address ownership/alias cells, pool redzones and per-slot cursor bounds',
          'Poison prior CSS Main/status roots; verify actual scene resets prevent stale storage reuse',
          'Real retire/rebirth/compaction, shared variants, all4 retained actors and no-fit fallback',
          'Actual complete match RAM high-water incl particles/animation/fighter objects/items/UI and scene-return cleanup'],
        native_fixture_reference='Reuse tests.css_native_files.NativePreviewFiles File/DMA/VPK boundary and Mips mapping only; do NOT invoke its CSS initialize/load paths as TagTeam proof',
        source_package_heap_CSS_changed=False,native_capacity_gameplay_or_hardware_acceptance=None)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--manifest',type=Path,required=True)
    p.add_argument('--manifest-sha256',required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args()
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root sole existing resource lease required')
    need(not a.output_dir.exists(),'Fresh outside-package ledger output required')
    need((ROOT/'artifacts')in a.output_dir.resolve().parents,'Ledger output must stay in external artifacts')
    need(sha(a.manifest)==a.manifest_sha256,'Exact reviewed actual manifest SHA required')
    record=json.loads(a.manifest.read_text(encoding='utf-8'));result=dict(schema='tagteam-banked96-complete-match-File-ledger-v2',measurement_completed=False)
    a.output_dir.mkdir(parents=True)
    try:result=measure(record)
    except BaseException:
        result['exception']=traceback.format_exc();(a.output_dir/'exception.txt').write_text(result['exception'],encoding='utf-8');raise
    finally:(a.output_dir/'match-dependency-ledger.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':main()
