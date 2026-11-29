"""Read-only packet/descriptor heap forecast; no Main edit or native allocation.

Uses Mises's immutable own capture and exact uninstalled25 packet set. Static
image tailroom is never labelled observed free low/expansion RAM.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import sys
import traceback

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from SSB import N64,SSBtbl
from tests.blitz_mips import symbols


def need(ok,message):
    if not ok:raise ValueError(message)


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def aligned(n):return(n+15)&~15


class Image:
    def __init__(self,rom,symbols_path):
        self.data=Path(rom).read_bytes();self.labels=symbols(symbols_path)
        need(self.data[:4]==bytes.fromhex('80371240')and self.data[0x3E:0x40]==b'E\0','Exact original US own capture, not a relabelled banked ROM')
        word=struct.unpack_from('>I',self.data,0x1040)[0];need(word>>16==0x3C04,'Actual custom DMA header missing')
        self.extra=(word&65535)<<16
    def block(self,a,n):
        if 0x80400000<=a<0x80800000:off=self.extra+a-0x80400000
        elif 0x80390000<=a<0x80400000:off=a-0x80288A20 # exact menu overlay mapping in own heap reader
        elif 0x80000400<=a<0x80084800:off=a-0x7FFFF400
        elif 0x80084800<=a<0x80390000:off=a-0x80084800
        else:raise ValueError('Unmapped metadata address '+hex(a))
        need(0<=off and off+n<=len(self.data),'Actual image byte range missing')
        return self.data[off:off+n]
    def word(self,a):return struct.unpack('>I',self.block(a,4))[0]


def packet_metadata(path,duration):
    data=Path(path).read_bytes();need(104<=len(data)<=0x3FFFC,'Actual native File cap unchanged')
    fields=struct.unpack_from('>26I',data);pointers=[(w&65535)*4 if w else None for w in fields]
    need(all(p is None or 104<=p<len(data)for p in pointers),'Actual26 pointer extent differs')
    starts=sorted(set(p for p in pointers if p is not None));ends=starts[1:]+[len(data)]
    scripts={p:data[p:q]for p,q in zip(starts,ends)};clusters={};constant=[]
    for joint,p in enumerate(pointers):
        if p is None:continue
        script=scripts[p];clusters.setdefault(hashlib.sha256(script).hexdigest(),dict(bytes=len(script),joints=[]))['joints'].append(joint)
        # Recognition ONLY: original26 finite per-tick all-channel CUBIC grammar.
        # No new packet/constant program is emitted or credited.
        if len(script)!=24+60*duration or script[:2]!=struct.pack('>H',0x57EE)or script[-4:]!=bytes(4):continue
        initial=script[2:20];exact=True
        for tick in range(duration):
            s=20+tick*60;rate=script[s:s+20];cub=script[s+20:s+60]
            if rate!=struct.pack('>H',0x37EE)+bytes(18)or cub[:4]!=struct.pack('>HH',0x27EF,1):exact=False;break
            if any(cub[4+i*4:6+i*4]!=initial[i*2:i*2+2]or cub[6+i*4:8+i*4]!=b'\0\0'for i in range(9)):exact=False;break
        if exact:constant.append(dict(joint=joint,old_script_bytes=len(script),all_original_value_words_exact=True,
            all_original_rate_words_zero=True,finite_STEP_WAIT_END_size_hypothesis=28))
    pooled=104+sum(c['bytes']for c in clusters.values())
    return dict(raw_bytes=len(data),native_File_request_aligned16=aligned(len(data)),pointer_header_bytes=104,
        original_nonNULL_program_count=sum(p is not None for p in pointers),unique_complete_programs=len(clusters),
        complete_program_byte_identical_pooling_size_hypothesis=pooled,
        complete_program_groups=list(clusters.values()),exact_zero_rate_constant_finite_CUBIC_programs=constant,
        constant_stream_size_hypothesis=len(data)-sum(r['old_script_bytes']-28 for r in constant),
        any_optimized_packet_or_scalar_cache_END_geometry_proof=None)


def scan(image,table):
    labels=image.labels;segment=labels['Character.SEGMENT_SIZE_TABLE'];end=labels['Character.SEGMENT_SIZE_TABLE_END']
    count=(end-segment)//12;need(12<=count<=128,'Actual own scan extent differs')
    cache={}
    def size(first):
        if first in cache:return cache[first]
        seen=set()
        def visit(i):
            if i in seen:return 0
            need(0<=i<len(table),'Actual descriptor File absent');seen.add(i);entry=table[i]
            data=entry.data;n=struct.unpack_from('>I',data,4)[0]if data[:4]==b'vpk0'else len(data)
            need(len(entry.idx)%2==0,'Odd actual external request list')
            return aligned(n)+sum(visit(v[0])for v in struct.iter_unpack('>H',entry.idx))
        cache[first]=visit(first);return cache[first]
    mises=image.labels['Character.MISES_character_struct'];ids=[i for i in range(count)if image.word(0x80116E10+i*4)==mises]
    need(len(ids)==1,'Actual Mises ID not unique');own=ids[0];rows=[]
    for fighter in range(count):
        ft=image.word(0x80116E10+fighter*4);motion=image.word(ft+0x64);mn=image.word(ft+0x6C)
        menu=image.word(ft+0x68);sn=image.word(image.word(ft+0x70));need(mn<=1024 and sn<=64,'Actual descriptor count outside native profile')
        routes=[];maxima=[]
        for family,array,n in(('main',motion,mn),('menu',menu,sn)):
            maximum=0
            for slot in range(n):
                file,unused,flags=struct.unpack('>3I',image.block(array+slot*12,12))
                if file and not flags&2:
                    length=size(file);maximum=max(maximum,length)
                    if fighter==own:routes.append(dict(family=family,index=slot,File=file,flags=flags,aligned_File_closure_bytes=length))
            maxima.append(maximum)
        rows.append(dict(fighter=fighter,FTData=ft,main_motion_max=maxima[0],menu_inclusive_max=max(maxima),
            initial_compiled_FTData_0x74=image.word(ft+0x74),actual_routes=routes))
    return own,rows,size


def measure(manifest):
    need(manifest['schema']=='mises-animation-heap25-source-inputs-v1','Exact scoped inputs required')
    for p,h in manifest['RAW_sha256'].items():need(sha(ROOT/p)==h,'Exact immutable input changed: '+p)
    image=Image(ROOT/manifest['capture']['rom'],ROOT/manifest['capture']['symbols']);table=SSBtbl.fromROM(N64(image.data))
    own,scanned,size=scan(image,table);baseline=scanned[own];packets=[]
    for row in manifest['packets25']:
        p=ROOT/row['path'];need(sha(p)==row['sha256'],'Exact packet changed')
        if row['new_study']:metadata=packet_metadata(p,row['duration'])
        else:metadata=dict(raw_bytes=p.stat().st_size,native_File_request_aligned16=aligned(p.stat().st_size))
        packets.append(dict(**row,**metadata))
    need(len(packets)==25 and sum(r['new_study']for r in packets)==8,'Exact old17+new8 packets required')
    old17=max(r['native_File_request_aligned16']for r in packets if not r['new_study'])
    main_new=max(r['native_File_request_aligned16']for r in packets if r['new_study']and r['family']in('taunt','entry'))
    menu_new=max(r['native_File_request_aligned16']for r in packets if r['new_study']and r['family']in('selected','group'))
    original_global_main=max(r['main_motion_max']for r in scanned);original_global_menu=max(r['menu_inclusive_max']for r in scanned)
    normal_main=max(baseline['main_motion_max'],old17);normal_menu=max(baseline['menu_inclusive_max'],normal_main)
    proposed_main=max(normal_main,main_new);proposed_menu=max(normal_menu,proposed_main,menu_new)
    other_main=max(r['main_motion_max']for r in scanned if r['fighter']!=own)
    other_menu=max(r['menu_inclusive_max']for r in scanned if r['fighter']!=own)
    global_main=max(other_main,proposed_main);global_menu=max(other_menu,proposed_menu)
    tail=0x80800000-image.labels['custom_heap'];initial_heap=struct.unpack('>4I',image.block(0x800465E8,16))
    return dict(schema='mises-presentation25-animation-heap-ledger-v1',measurement_completed=True,
        immutable_capture=manifest['capture'],input_RAW_sha256=manifest['RAW_sha256'],helper_sha256=sha(__file__),
        current_capture_fighter_id=own,current_capture_scanned_fighters=len(scanned),current_capture_own=baseline,
        all_native_descriptor_maxima=scanned,packets25=packets,
        max_rule='Per File closure aligned16, maximum across non-shield descriptors; never sum25 packet bytes for one actor',
        Main_attribute_animation_heap_field=None,heap_authority='FTData+0x74 from ftManagerSetupFileSize segment maxima and ftManagerAllocFighter flags; fp+9D0 points to external animation heap',
        no_Main_edit_required_just_for_automatic_native_scan=True,
        predicted_source17_normal41=dict(main_heap=normal_main,menu_inclusive_heap=normal_menu,compiled_or_registered=False),
        predicted_uninstalled_presentation25=dict(main_heap=proposed_main,menu_inclusive_heap=proposed_menu,
            current_global_main=original_global_main,current_global_menu=original_global_menu,
            proposed_global_main=global_main,proposed_global_menu=global_menu,
            four_actor_main_aligned_bytes=4*aligned(global_main),four_CSS_menu_aligned_bytes=4*aligned(global_menu),
            one_story_CSS_menu_aligned_bytes=aligned(global_menu),
            four_CSS_increment_vs_capture=4*(aligned(global_menu)-aligned(original_global_menu)),
            binding_scope='Unbound sizing hypothesis only; not compiled row overlays, not source33 merge/actual File registration'),
        parser_overhead=dict(pointer_table_already_inside_each_packet=104,
            extra_per_File_payload_bytes_needed_for_parser=0,File_status_rows_and_AObjs_DObjs_MObjs='separate native object/manager allocations; not inside figatree File arena',
            all_channel_AObj_upper_arithmetic_per_actor=26*9*0x24,actual_AObj_count_or_lifetime=None),
        static_image_bounds=dict(custom_heap=image.labels['custom_heap'],expansion_ceiling=0x80800000,
            image_tailroom_upper_bound=tail,initial_compiled_main_heap_words=list(initial_heap),
            four_CSS_proposal_less_than_image_tailroom=4*aligned(global_menu)<=tail,
            observed_runtime_low_or_expansion_free_RAM=None,
            warning='ROM initial words/image tailroom are NOT runtime reserve; existing normal41_heap malloc fixture starts81400000 outside8MiB'),
        scene_allocation_scope=dict(VS_CSS='4*global menu-inclusive heap',Training_CSS='4*global menu-inclusive heap',
            Story_CSS='1*global menu-inclusive heap',match='per actor FTData size; TagTeam explicitly uses global maximum',
            old_own_ROM_is_not_current_all28_reserve=True),
        source33_merge_complete=None,actual_new_File_binding_scan=None,actual_8MiB_native_budget_or_safety=None,
        source_Main_packet_profile_and_package_written=False)


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--manifest',type=Path,required=True)
    ap.add_argument('--manifest-sha256',required=True);ap.add_argument('--output-dir',type=Path,required=True);a=ap.parse_args()
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole lease required')
    need(not a.output_dir.exists()and(ROOT/'artifacts')in a.output_dir.resolve().parents,'Fresh external output required')
    need(sha(a.manifest)==a.manifest_sha256,'Exact reviewed input manifest required')
    a.output_dir.mkdir(parents=True);result=dict(schema='mises-presentation25-animation-heap-ledger-v1',measurement_completed=False)
    try:result=measure(json.loads(a.manifest.read_text(encoding='utf-8')))
    except BaseException:
        result['exception']=traceback.format_exc();(a.output_dir/'exception.txt').write_text(result['exception'],encoding='utf-8');raise
    finally:(a.output_dir/'animation-heap-ledger.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':main()
