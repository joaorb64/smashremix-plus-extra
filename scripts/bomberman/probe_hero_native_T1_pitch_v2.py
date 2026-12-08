"""Owned-Hero native T1 lookup and dry nominal pitch request for two anchors."""
import argparse,hashlib,json,os,struct,sys,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from tests.blitz_mips import Mips,STACK,float_word
from scripts.bomberman.probe_hero_native_wave_length_v1 import HeroBoot
from scripts.bomberman.extract_hero_explosion_audio_v1 import ROM_SHA

class TraceCpu(Mips):
    def __init__(self,rom):super().__init__(rom);self.write_trace=[]
    def write(self,at,value,size=4):
        super().write(at,value,size);self.write_trace.append(dict(PC=hex(self.pc),address=hex(at),size=size,value=hex(value&((1<<(size*8))-1))))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in('rom','inventory','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();raw=a.rom.read_bytes();inv=json.loads(a.inventory.read_bytes())
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1'or a.output.exists()or hashlib.sha256(raw).hexdigest()!=ROM_SHA or not inv['all_graphs_valid']:raise ValueError('Pinned source ROM/inventory, sole lease and fresh output required')
    a.output.mkdir(parents=True);rom=HeroBoot(raw);mapping=raw[0x229650:0x229A60];control=raw[0x229A60:0x230D50]
    report=dict(schema='Hero-native-T1-nominal-pitch-v2',passed=False,ROM_SHA256=ROM_SHA,inventory_SHA256=hashlib.sha256(a.inventory.read_bytes()).hexdigest(),cases=[],boundary='Typed source T1 and bank/instrument/sound runtime pointers, output-rate32000 and explicit zero-cents/scale1/live sound-id0 channel inputs. Native069D0/06EE8 then07890/realzero-cents conversion; SetSound/SetPitch request boundaries. No fullAC1C allocation, envelope, mix, device or heard voice.')
    def save():(a.output/'native-pitch.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    for index,word in[(0,1056964608),(4,0x3F000000),(0x29,0x3E800000)]:
        row=inv['rows'][index];q=TraceCpu(rom);M,C,O,H,P=0x81000000,0x81010000,0x81020040,0x81030040,0x81040040
        fixture=bytearray(control);offsets={4+row['bank_id']*4,row['bank']+12+row['program']*4,row['instrument']+16+row['sound_index']*4}
        for off in offsets:struct.pack_into('>I',fixture,off,C+int.from_bytes(control[off:off+4],'big'))
        q.map(M,mapping);q.map(C,fixture);q.map(O-0x40,bytes([0xA5])*0x100);q.map(H-0x40,bytes([0xA5])*0x100);q.map(P-0x40,bytes([0xA5])*0x100)
        for at in(0x80052D58,0x80052D50,0x8004A2D8,0x80052D5C,0x80052D54):q.map(at,bytes(4))
        q.write(0x80052D58,M);q.write(0x80052D50,C);q.write(0x8004A2D8,32000);q.r[5]=O;q.writes=[];q.write_trace=[]
        case=dict(source_row=index,source_mapping_hex=row['mapping_entry_hex'],typed_runtime_pointer_offsets=sorted(offsets),declared_output_rate=32000,resolver_entry='0x800069D0',pitch_entry='0x80007890');report['cases'].append(case)
        try:
            q.run(0x800069D0,a0=index,limit=20000)
            if q.read(O)!=C+row['sound']or q.read(O+4)!=word or q.r[2]!=M+4+8*index or q.read(O+0x13,1)!=row['mapping_flags']:raise ValueError('Actual T1 lookup/ratio/priority differs')
            if any(not(O<=at and at+size<=O+0x18 or STACK-0x1000<=at and at+size<=STACK+0x100)for at,size in q.writes):raise ValueError('Native resolver wrote outside output/stack')
            lookup_writes=q.write_trace[:];actual_ratio=q.read(O+4)
            if bytes(q.read(M+i,1)for i in range(len(mapping)))!=mapping or bytes(q.read(C+i,1)for i in range(len(fixture)))!=fixture:raise ValueError('Native lookup changed its source graph')
            # Declared caller defaults: no AC1C execution is implied.
            for i in range(0x2C):q.write(H+i,0,1)
            q.write(H+4,actual_ratio);q.write(H+8,1);q.write(H+0x16,0,2);q.write(H+0x18,0,2);q.write(H+0x1A,0,2);q.write(H+0x1C,float_word(1.));q.write(H+0x26,row['mapping_flags']>>4,1)
            q.write(0x80052D5C,H);q.write(0x80052D54,P);requests=[]
            def set_sound(c):requests.append(dict(kind='SetSound',args=[hex(v)for v in c.r[4:6]],return_PC=hex(c.r[31])))
            def set_pitch(c):requests.append(dict(kind='SetPitch',player=hex(c.r[4]),float_argument_word=hex(c.r[5]),return_PC=hex(c.r[31])))
            q.traps[0x80035310]=set_sound;q.traps[0x800353A0]=set_pitch;q.writes=[];q.write_trace=[];q.run(0x80007890,a0=0,limit=20000)
            if len(requests)!=2 or requests[0]['kind']!='SetSound'or requests[0]['args']!=[hex(P),'0x0']or requests[1]['kind']!='SetPitch'or requests[1]['player']!=hex(P)or requests[1]['float_argument_word']!=hex(word):raise ValueError('Actual compiled nominal pitch request ABI differs')
            if any(not(H+8<=at and at+size<=H+12 or STACK-0x1000<=at and at+size<=STACK+0x100)for at,size in q.writes)or q.read(H+8)!=0:raise ValueError('Native pitch update changed unexpected channel fields')
            for obj,size in[(O,0x18),(H,0x2C),(P,0)]:
                if bytes(q.read(obj-0x40+i,1)for i in range(0x40))!=bytes([0xA5])*0x40 or bytes(q.read(obj+size+i,1)for i in range(0x40))!=bytes([0xA5])*0x40:raise ValueError('Native output/channel/player canary changed')
            case.update(passed=True,resolved_sound_pointer=hex(C+row['sound']),native_ratio_word=hex(actual_ratio),lookup_writes=lookup_writes,pitch_writes=q.write_trace,requests=requests,real_zero_cents_conversion=True,source_graph_unchanged=True)
        except BaseException:
            case.update(exception=traceback.format_exc(),fault_PC=hex(q.pc),registers=[hex(v)for v in q.r]);save();raise
        save()
    report.update(passed=True,native_cases=3,source_ROM_unchanged=hashlib.sha256(a.rom.read_bytes()).hexdigest()==ROM_SHA,voice_or_gameplay_or_install_accepted=False)
    if not report['source_ROM_unchanged']:raise ValueError('Source ROM changed')
    save();print(json.dumps(dict(passed=True,native_cases=3,voice_or_gameplay=False)))

if __name__=='__main__':main()
