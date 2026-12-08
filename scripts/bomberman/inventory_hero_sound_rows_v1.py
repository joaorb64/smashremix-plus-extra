"""Read-only complete Hero sound-row graph; no guessed voice or playback rates."""
import argparse
import collections
import hashlib
import json
import os
from pathlib import Path
import struct
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman.extract_hero_explosion_audio_v1 import ROM_SHA,COMMIT


def sha(raw):return hashlib.sha256(raw).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--rom',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1'or a.output.exists():raise ValueError('Existing sole lease and fresh inventory required')
    rom=a.rom.read_bytes()
    if sha(rom)!=ROM_SHA:raise ValueError('Exact owned Hero US revision0 required')
    mapping=rom[0x229650:0x229A60];control=rom[0x229A60:0x230D50];table=rom[0x230D50:0x38A1F0]
    if struct.unpack_from('>HH',mapping)!=(0x5431,129)or struct.unpack_from('>HH',control)!=(0x4231,2):raise ValueError('Pinned mapping/control domains differ')
    def data(at,size):
        if not isinstance(at,int)or not 0<=at<=len(control)-size:raise ValueError('Control-relative pointer escaped its owning region')
        return control[at:at+size]
    def u32(at):return struct.unpack('>I',data(at,4))[0]
    rows=[]
    for index in range(129):
        raw=mapping[4+index*8:12+index*8];bank_id,program,sound_index,flags,reserved,pitch=struct.unpack('>4B2H',raw)
        row=dict(row_id=index,row_id_hex=hex(index),mapping_entry_hex=raw.hex(),bank_id=bank_id,program=program,sound_index=sound_index,mapping_flags=flags,mapping_reserved=reserved,mapping_pitch_field=pitch,semantic_voice_or_playback_rate_assigned=False,graph_valid=False)
        try:
            if bank_id>=2:raise ValueError('Bank index exceeds actual bank array')
            bank=u32(4+bank_id*4);count,bflags,pad,rate,percussion=struct.unpack('>HBBII',data(bank,12))
            row.update(bank=bank,bank_program_count=count,bank_flags=bflags,bank_padding=pad,bank_sample_rate=rate,bank_percussion_pointer=percussion)
            if program>=count:raise ValueError('Program index exceeds actual instrument array')
            instrument=u32(bank+12+program*4)
            if not instrument:raise ValueError('Selected instrument is NULL')
            instrument_raw=data(instrument,16);sound_count=struct.unpack_from('>H',instrument_raw,14)[0]
            row.update(instrument=instrument,instrument_header_hex=instrument_raw.hex(),instrument_sound_count=sound_count)
            if sound_index>=sound_count:raise ValueError('Sound index exceeds actual ALSound array')
            sound=u32(instrument+16+sound_index*4)
            if not sound:raise ValueError('Selected ALSound is NULL')
            envelope,keymap,wave=struct.unpack('>III',data(sound,12))
            if not envelope or not keymap or not wave:raise ValueError('Selected ALSound has a NULL required graph pointer')
            row.update(sound=sound,envelope=envelope,keymap=keymap,wavetable=wave,envelope_hex=data(envelope,16).hex(),keymap_hex=data(keymap,6).hex(),sound_header_hex=data(sound,16).hex())
            key=data(keymap,6);row.update(key_base=key[4],key_detune_signed=struct.unpack('>b',key[5:6])[0])
            base,length,kind,wflags,wpad,loop,book=struct.unpack('>IIBBHII',data(wave,20))
            if not 0<=base<=len(table)-length or length==0:raise ValueError('Wave sample escaped its actual sample-table region')
            sample=table[base:base+length];row.update(wave_header_hex=data(wave,20).hex(),sample_base_relative=base,sample_ROM_begin=0x230D50+base,sample_bytes=length,encoded_sha256=sha(sample),wave_type=kind,wave_flags=wflags,wave_padding=wpad,loop_pointer=loop,book_or_union_word=book,decoder_supported=False)
            if kind==0:
                if not book:raise ValueError('ADPCM wave has a NULL predictor book')
                order,predictors=struct.unpack('>II',data(book,8))
                if not 1<=order<=8 or not 1<=predictors<=16:raise ValueError('Unbounded ADPCM book dimensions')
                coefficients=data(book+8,order*predictors*16);row.update(adpcm_order=order,adpcm_predictors=predictors,book_sha256=sha(data(book,8)+coefficients))
                # Pointer-graph validity and decoder support are different.
                # Some source lengths include bytes beyond whole9-byte blocks.
                # Preserve them without assuming padding or decoding a partial
                # frame. Their native length semantics need separate evidence.
                full_bytes=length//9*9;headers=sample[:full_bytes:9];valid_headers=all(h>>4<=12 and h&15<predictors for h in headers)
                row.update(whole_ADPCM_blocks=length//9,whole_block_sample_count=length//9*16,trailing_encoded_bytes_hex=sample[full_bytes:].hex(),adpcm_headers_qualified=valid_headers,decoder_supported=order==2 and valid_headers and full_bytes==length)
                if full_bytes!=length:row['decoder_hold']='Native byte-length/tail semantics unqualified; no frame truncation or dummy audio'
                if loop:
                    loop_raw=data(loop,44);start,end,count=struct.unpack_from('>III',loop_raw);row['loop']=dict(start=start,end=end,count_raw=count,state_hex=loop_raw[12:].hex(),raw_hex=loop_raw.hex())
            elif kind==1:
                if length%2:raise ValueError('Raw16 data has a partial sample')
                row.update(raw16_sample_count=length//2,decoder_supported=False)
                if loop:
                    loop_raw=data(loop,12);start,end,count=struct.unpack('>III',loop_raw);row['loop']=dict(start=start,end=end,count_raw=count,raw_hex=loop_raw.hex())
            else:row['unsupported_wave_format']=kind
            row['graph_valid']=True
        except(ValueError,struct.error)as error:row['error']=str(error)
        rows.append(row)
    anchor=rows[0x29]
    expected=dict(mapping_entry_hex='0029003000001f40',bank=0x70D0,instrument=0x2518,sound=0x2508,envelope=0x2450,keymap=0x2460,wavetable=0x24F0,sample_base_relative=0x5F4F8,sample_bytes=0xC06,wave_type=0,loop_pointer=0,book_or_union_word=0x2468,adpcm_order=2,adpcm_predictors=4)
    if not anchor['graph_valid']or any(anchor.get(k)!=v for k,v in expected.items()):raise ValueError('Known source-traced explosion29 graph no longer reproduces')
    aliases={}
    for name,keys in [('sound',['sound']),('wave',['wavetable']),('sample_span',['sample_base_relative','sample_bytes']),('encoded_bytes',['encoded_sha256'])]:
        groups=collections.defaultdict(list)
        for row in rows:
            if all(k in row for k in keys):groups[tuple(row[k]for k in keys)].append(row['row_id'])
        aliases[name]=[dict(identity=list(key),rows=value)for key,value in groups.items()if len(value)>1]
    overlaps=[]
    for i,left in enumerate(rows):
        if 'sample_base_relative'not in left:continue
        for right in rows[i+1:]:
            if 'sample_base_relative'not in right:continue
            l,r=left['sample_base_relative'],right['sample_base_relative']
            if (l,left['sample_bytes'])!=(r,right['sample_bytes'])and max(l,r)<min(l+left['sample_bytes'],r+right['sample_bytes']):overlaps.append([left['row_id'],right['row_id']])
    report=dict(schema='bomberman-Hero-complete-source-sound-graph-v1',inventory_complete=len(rows)==129,source_ROM_sha256=ROM_SHA,primary_commit=COMMIT,mapping_sha256=sha(mapping),control_sha256=sha(control),sample_table_bounds=[0x230D50,0x38A1F0],rows=rows,all_graphs_valid=all(x['graph_valid']for x in rows),valid_graph_rows=sum(x['graph_valid']for x in rows),qualified_ADPCM_decoder_rows=sum(x['decoder_supported']for x in rows),alias_groups=aliases,overlapping_distinct_sample_spans=overlaps,known_normal29_anchor_exact=True,semantic_voice_assignment_or_audio_extraction_or_playback_rate_or_install_accepted=False)
    a.output.mkdir(parents=True);(a.output/'inventory.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:report[k]for k in('inventory_complete','valid_graph_rows','qualified_ADPCM_decoder_rows','all_graphs_valid','known_normal29_anchor_exact')}),flush=True)


if __name__=='__main__':main()
