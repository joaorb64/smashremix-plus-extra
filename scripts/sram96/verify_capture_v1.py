"""Read-only explicit banked96 capture verifier; no save/device/native execution."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
import sys
import traceback

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from SSB import N64, SSBtbl, NALE, NALEnum
from tests.blitz_mips import symbols
from tests.test_sram96_runtime import SramRom, BLOCKS
from smashremix_extra.smashremix.sram import layout_record, assembly_profile, FORMAT_VERSION, CAPACITY, TITLE

REQUIRED=('rom','symbols','file_asm','layout_json','generated_layout','character_asm','bonus_asm','toggles_asm',
          'input_delay','canonical_input_delay','baseline_rom')
TABLE_POINTER_ROM=0x41F08
TABLE_COUNT_IMMEDIATES=(0x527E8,0x527F8)
GATE=bytes.fromhex('3C088000 8D192E10 13200003 00000000 03200008 00000000 03E00008 2402FFFF')+bytes(24)


def need(condition,message):
    if not condition:raise ValueError(message)


def sha(data):return hashlib.sha256(data).hexdigest()


def manifest_guard(record):
    need(record.get('schema')=='banked96-fresh-capture-inputs-v1','Exact capture manifest schema required')
    need(set(record.get('paths',{}))==set(REQUIRED)and set(record.get('RAW_sha256',{}))==set(REQUIRED),
         'Complete exact capture subject list required')
    for name in REQUIRED:
        need(isinstance(record['paths'][name],str)and record['paths'][name], 'Actual capture path missing: '+name)
        value=record['RAW_sha256'][name]
        need(isinstance(value,str)and re.fullmatch('[0-9a-f]{64}',value), 'Actual RAW pin missing: '+name)
    table=record.get('File_table',{})
    need(set(table)=={'ROM_offset','count'}and all(type(table[k])is int and table[k]>0 for k in table),
         'Actual positive compiled File table ROM offset/count required; no automatic detector fallback')


def header_guard(raw,baseline):
    need(raw[:4]==bytes.fromhex('80371240'),'Big-endian actual N64 ROM required')
    need(raw[0x20:0x34]==TITLE.encode().ljust(20,b' '),'Explicit distinct SRAM96 candidate title required')
    need(raw[0x3C:0x3E]==b'ED'and raw[0x3F]==0x40 and raw[0x3E]==0x45,'Only explicit US ED40 banked96 candidate supported')
    need(raw[0x34:0x3C]==baseline[0x34:0x3C]and raw[0x3E]==baseline[0x3E],
         'Unknown/manufacturer/country header bytes changed')


def profile_guard(record):
    need(record.get('schema')=='smash-extra-explicit-SRAM-profile-v1'and record.get('profile')=='banked96',
         'Actual generated opt-in banked96 profile required')
    q=record['banked96']
    need((q['logical_capacity'],q['bank_bytes'],q['physical_bank_shift'],q['official_Pro_enum'],q['official_Pro_brm_size'])==
         (0x18000,0x8000,18,4,0x18000),'Exact banked96 capacity/Pro profile facts required')
    need(q['candidate_ROM_title']==TITLE and q['candidate_cartridge_ID']=='ED'and q['ED_header_config']==0x40,
         'Namespace/profile mismatch')
    need(record['identity_subject']['format_version']==0xF8 and re.fullmatch('[0-9a-f]{16}',record['identity_u64']),
         'Exact F8+64-bit layout identity required')
    need(q['Pro_automatic_ED_header_parsing_proven']is False and q['Pro_manual_profile_and_hardware_acceptance']is None,
         'Generated profile cannot borrow hardware/automatic-header acceptance')


def file_table(raw,pos,num):
    need(type(pos)is int and type(num)is int and pos>0 and 0<num<0x10000,'Positive explicit table pos/num required')
    need(NALE[0][1][0]==TABLE_POINTER_ROM and NALEnum[0]==TABLE_COUNT_IMMEDIATES,
         'Pinned existing SSB metadata address contract changed')
    n64=N64(raw)
    need(int.from_bytes(raw[TABLE_POINTER_ROM:TABLE_POINTER_ROM+4],'big')==pos and
         n64.getASMvalue(*TABLE_COUNT_IMMEDIATES)==num,'File table metadata differs from actual compiled pointer/count words')
    header=(num+1)*12;need(pos+header<=len(raw),'File table outside ROM')
    entries=[struct.unpack_from('>I4H',raw,pos+i*12)for i in range(num+1)]
    offsets=[r[0]&0x7FFFFFFF for r in entries]
    need(offsets[0]==0 and offsets==sorted(offsets)and pos+header+offsets[-1]<=len(raw),
         'File table extent/order/EOF outside actual ROM')
    need(entries[-1][1:]==(0,0,0,0),'Actual terminal table marker required')
    for i,row in enumerate(entries[:-1]):
        need(row[2]*4<=offsets[i+1]-offsets[i],'File payload exceeds actual adjacent table span')
    table=SSBtbl.fromROM(n64,pos=pos,num=num) # explicit API; ED40 is NEVER relabelled version0
    need(len(table)==num,'Explicit SSB parser count differs')
    return table,dict(ROM_offset=pos,count=num,table_header_sha256=sha(raw[pos:pos+header]),
        terminal_payload_bytes=offsets[-1],pointer_word_ROM=TABLE_POINTER_ROM,
        count_immediate_ROM=list(TABLE_COUNT_IMMEDIATES),
        count_instruction_words=[raw[a:a+4].hex()for a in TABLE_COUNT_IMMEDIATES])


def verify(record):
    manifest_guard(record)
    paths={name:Path(path).resolve()for name,path in record['paths'].items()}
    blobs={name:p.read_bytes()for name,p in paths.items()}
    for name,data in blobs.items():need(sha(data)==record['RAW_sha256'][name],'Actual capture RAW mismatch: '+name)
    raw=blobs['rom'];header_guard(raw,blobs['baseline_rom'])
    layout=json.loads(blobs['layout_json']);profile_guard(layout)
    folder=paths['character_asm'].parent
    need(all(paths[k].parent==folder for k in('file_asm','generated_layout','bonus_asm','toggles_asm','input_delay')),
         'One exact matching generated source capture required')
    need({paths[k].name for k in('file_asm','generated_layout','character_asm','bonus_asm','toggles_asm','input_delay')}==
         {'File.asm','ExtraSRAMLayout.asm','Character.asm','Bonus.asm','Toggles.asm','InputDelay.asm'},'Exact generated filenames required')
    expected=layout_record(folder,layout['identity_subject']['ordered_extra_roster'],'banked96')
    need(layout==expected,'Layout JSON differs from current captured generated source/ordered roster')
    need(blobs['generated_layout'].decode('utf-8').replace('\r\n','\n')==assembly_profile(layout),'Generated assembly profile differs')
    need(blobs['input_delay']==blobs['canonical_input_delay'],'Canonical InputDelay changed')
    rom=SramRom(paths['rom']);labels=symbols(paths['symbols'])
    need(labels.get('SRAM.native_write_target')==0x80002E10 and rom.block(0x80002DE0,56)==GATE,
         'Resident early gate footprint/zero initial target differs')
    need(rom.block(0x80002DA4,0x3C)==blobs['baseline_rom'][0x39A4:0x39E0], 'Original bank0 native read wrapper changed')
    need(rom.block(0x80002E18,0x20)==blobs['baseline_rom'][0x3A18:0x3A38], 'Resident gate exceeded original write footprint')
    tag=layout['identity_u64'];expected_header=struct.pack('>4I',1,FORMAT_VERSION,int(tag[:8],16),int(tag[8:],16))
    need(rom.block(labels['SRAM.mark_saved_.true'],16)==expected_header,'Compiled F8/layout header differs from actual emitter')
    need(rom.word(labels['SRAM.write_allowed'])==0 and rom.word(labels['SRAM.save_mode'])==0xFFFFFFFF,
         'Candidate must start write-disabled before compatibility check')
    count=layout['identity_subject']['fighter_slots'];stages=layout['identity_subject']['bonus_stage_rows']
    expected_sizes={'Character.EXTENDED_HIGH_SCORE_TABLE_BLOCK':(count-12)*32,
      **{'Character.'+n+'_HIGH_SCORE_TABLE_BLOCK':count*32 for n in('REMIX_1P','ALLSTAR')},
      **{'Character.'+n+'_HIGH_SCORE_TABLE_BLOCK':count*4 for n in('MULTIMAN','CRUEL','BONUS3','HRC')},
      'Bonus.REMIX_BONUS_HIGH_SCORE_TABLE_BLOCK':stages*count*6,'Bonus.REMIX_BONUS3_HIGH_SCORE_TABLE_BLOCK':count*4}
    blocks=[]
    for name in BLOCKS:
        logical,ram,size,padding=struct.unpack('>4I',rom.block(labels[name],16))
        need(size>=16 and logical>=0x5F0 and logical+size<=CAPACITY and size%2==0 and padding==0,'Unbounded/invalid block: '+name)
        need(ram==labels[name]+16 and 0x80400000<=ram and ram+size<=labels['custom_heap'],
             'Block source is not its actual inline allocation: '+name)
        if name in expected_sizes:need(size==max(16,expected_sizes[name]),'Original full record domain changed: '+name)
        blocks.append(dict(name=name,logical=logical,RAM=ram,size=size))
    blocks.sort(key=lambda r:r['logical'])
    need(len(blocks)==16 and blocks[0]['name']=='SRAM.save_info'and blocks[0]['logical']==0x5F0 and blocks[0]['size']==16,
         'All16 original blocks/metadata required')
    for left,right in zip(blocks,blocks[1:]):
        need(right['logical']==(left['logical']+left['size']+15)&~15,'Unexpected block overlap/gap')
    table,metadata=file_table(raw,record['File_table']['ROM_offset'],record['File_table']['count'])
    ids=[int(v,16)for v in re.findall(r'constant\s+\w+\(0x([0-9A-Fa-f]+)\)',blobs['file_asm'].decode('utf-8'))]
    need(ids and max(ids)<len(table),'Generated File.asm ID outside captured real File table')
    return dict(schema='banked96-read-only-capture-verification-v1',pass_all=True,
        input_RAW_sha256=record['RAW_sha256'],File_table=metadata,actual16_blocks=blocks,
        final_logical_end=(blocks[-1]['logical']+blocks[-1]['size']+15)&~15,
        actual_layout_identity=tag,actual_File_asm_constant_count=len(ids),maximum_named_File_ID=max(ids),
        actual_parsed_File_count=len(table),SSB_explicit_pos_num=True,header_never_modified=True,
        backend_save_hardware_or_complete_character_File_qualification=False,
        namespace_path_manual_acceptance=None,native8_acceptance=None)


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--manifest',type=Path,required=True);ap.add_argument('--manifest-sha256',required=True)
    ap.add_argument('--output-dir',type=Path,required=True);a=ap.parse_args()
    need(not a.output_dir.exists(),'Fresh external verification output required')
    raw=a.manifest.read_bytes();need(sha(raw)==a.manifest_sha256,'Exact actual capture manifest SHA required')
    record=json.loads(raw);manifest_guard(record)
    out=a.output_dir.resolve();need(all(out!=Path(p).resolve()and Path(p).resolve()not in out.parents for p in record['paths'].values()),
        'Output must not overwrite input subject')
    generated=Path(record['paths']['character_asm']).resolve().parent
    need(out!=generated and generated not in out.parents,'Verification output must stay outside captured generated sources')
    out.mkdir(parents=True);result=dict(schema='banked96-read-only-capture-verification-v1',pass_all=False)
    try:result=verify(record)
    except BaseException:
        result['exception']=traceback.format_exc();(out/'exception.txt').write_text(result['exception'],encoding='utf-8');raise
    finally:(out/'capture-verification.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')

if __name__=='__main__':main()
