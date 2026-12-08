"""Execute owned Hero ROM alLoadParam on typed source wave/book/loop inputs."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import traceback

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from tests.blitz_mips import Mips,STACK,signed
from scripts.bomberman.extract_hero_explosion_audio_v1 import ROM_SHA


class HeroBoot:
    def __init__(self,raw):self.data=raw
    @staticmethod
    def offset(address):
        if not 0x80000400<=address<0x8004D3F0:raise ValueError('Outside pinned Hero boot-code mapping')
        return address-0x7FFFF400
    def block(self,address,length):
        offset=self.offset(address)
        if address+length>0x8004D3F0:raise ValueError('Read crosses Hero boot-code boundary')
        return self.data[offset:offset+length]
    def word(self,address):return struct.unpack('>I',self.block(address,4))[0]


class HeroCpu(Mips):
    def ordinary(self,pc):
        if pc==0x8003FC68:
            if self.read(pc,instruction=True)!=0x0305001A or not 0<=signed(self.r[24]) or self.r[5]!=9:raise ValueError('Only actual nonnegative native length DIV-by9 is qualified')
            self.pc=pc;self.lo,self.hi=divmod(self.r[24],9);return
        return super().ordinary(pc)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in('rom','inventory','primary','output'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1'or a.output.exists():raise ValueError('Existing sole lease and fresh native observation required')
    raw=a.rom.read_bytes();digest=hashlib.sha256(raw).hexdigest();inv=json.loads(a.inventory.read_bytes())
    if digest!=ROM_SHA or inv['source_ROM_sha256']!=digest or not inv['all_graphs_valid']or len(inv['rows'])!=129:raise ValueError('Exact source ROM/complete reachable129 graph required')
    tree={r['path']:r['sha']for r in json.loads((a.primary/'tree.json').read_bytes())['tree']if r['type']=='blob'}
    for source in('src/libultra/audio/load.c','src/libultra/audio/synthInternals.h','splat.yaml'):
        data=(a.primary/source.replace('/','__')).read_bytes()
        if hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()!=tree[source]:raise ValueError('Pinned primary byte identity differs')
    text=(a.primary/'src__libultra__audio__load.c').read_text()
    if 'a->table->len = ADPCMFBYTES * ((s32) (a->table->len / ADPCMFBYTES));'not in text:raise ValueError('Native frame-length source contract differs')
    a.output.mkdir(parents=True);rom=HeroBoot(raw);control=raw[0x229A60:0x230D50];report=dict(schema='Hero-actual-native-wave-length-consumer-v1',passed=False,ROM_sha256=digest,inventory_sha256=hashlib.sha256(a.inventory.read_bytes()).hexdigest(),rows=[],boundary='Typed filter/wave/book/loop function arguments; no full audio engine, DMA, decoder, mixing or semantic voice accepted')
    witness=HeroCpu(rom)
    for numerator,quotient,remainder in[(0,0,0),(8,0,8),(9,1,0),(25120,2791,1),(2147483647,238609294,1)]:
        witness.r[24]=numerator;witness.r[5]=9;witness.ordinary(0x8003FC68)
        if(witness.lo,witness.hi)!=(quotient,remainder):raise ValueError('Private DIV-by9 witness differs')
    report['private_native_nonnegative_DIV9_witnesses']=5
    def save():(a.output/'native-length.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    for row in inv['rows']:
        q=HeroCpu(rom);base=0x81000000;filter_at=base+0x40;wave_at=base+0x200;book_at=base+0x400;loop_at=base+0x600;lstate_at=base+0x800
        data=bytearray(bytes([0xA5])*0x1000);data[0x40:0x88]=bytes(0x48);struct.pack_into('>I',data,0x40+0x18,lstate_at);data[0x800:0x820]=bytes(32)
        wave=bytearray(bytes.fromhex(row['wave_header_hex']));struct.pack_into('>I',wave,0,row['sample_ROM_begin']);struct.pack_into('>I',wave,12,loop_at if row['loop_pointer']else 0);struct.pack_into('>I',wave,16,book_at)
        data[0x200:0x214]=wave;book=row['book_or_union_word'];size=8+row['adpcm_order']*row['adpcm_predictors']*16;data[0x400:0x400+size]=control[book:book+size]
        if row['loop_pointer']:data[0x600:0x62C]=bytes.fromhex(row['loop']['raw_hex'])
        q.map(base,data);q.r[5]=5;q.r[6]=wave_at
        entry=dict(row_id=row['row_id'],original_source_bytes=row['sample_bytes'],returned=False,entry='0x8003FC00',source_loop_present=bool(row['loop_pointer']))
        report['rows'].append(entry)
        try:
            q.run(0x8003FC00,a0=filter_at,limit=12000)
            length=q.read(wave_at+4);expected=bytearray(wave);struct.pack_into('>I',expected,4,9*(row['sample_bytes']//9))
            actual=bytes(q.read(wave_at+i,1)for i in range(20))
            if actual!=expected or q.read(filter_at+4)!=0x800402AC or q.read(filter_at+0x28)!=wave_at or q.read(filter_at+0x44)!=row['sample_ROM_begin']or q.read(filter_at+0x2C)!=2*row['adpcm_order']*row['adpcm_predictors']*8:raise ValueError('Actual native wave normalization/handler/book/memin differs')
            if row['loop_pointer']:
                loop=bytes.fromhex(row['loop']['raw_hex'])
                if bytes(q.read(filter_at+0x1C+i,1)for i in range(12))!=loop[:12]or bytes(q.read(lstate_at+i,1)for i in range(32))!=loop[12:]:raise ValueError('Actual native loop/state copy differs')
            allowed=[(filter_at,filter_at+0x48),(wave_at+4,wave_at+8),(STACK-0x1000,STACK+0x100)]+([(lstate_at,lstate_at+32)]if row['loop_pointer']else[])
            if any(not any(begin<=at and at+width<=end for begin,end in allowed)for at,width in q.writes):raise ValueError('Native setter wrote outside its declared output objects')
            entry.update(returned=True,native_wave_bytes=length,source_tail_bytes_not_in_native_frames=row['sample_bytes']-length,whole_frames=length//9,loop_state_copied=bool(row['loop_pointer']),all_other_wave_bytes_exact=True,native_writes=q.writes,service_traps=0)
        except BaseException:
            entry.update(exception=traceback.format_exc(),fault_PC=hex(q.pc),registers=[hex(v)for v in q.r]);save();raise
        save()
    report.update(passed=True,native_cases=129,frame_alignment_changed_rows=sum(x['source_tail_bytes_not_in_native_frames']!=0 for x in report['rows']),source_ROM_unchanged=hashlib.sha256(a.rom.read_bytes()).hexdigest()==digest)
    if not report['source_ROM_unchanged']:raise ValueError('Read-only source ROM changed')
    save();print(json.dumps({k:report[k]for k in('passed','native_cases','frame_alignment_changed_rows','source_ROM_unchanged')}),flush=True)


if __name__=='__main__':main()
