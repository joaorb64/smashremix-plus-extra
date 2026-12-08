"""Follow the compiled Hero FGM chain and run its real native voice timer."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from tests.blitz_mips import symbols
from scripts.bomberman.probe_native_suit_materials_v9 import LocalCpu,LocalRom


def sha(data):return hashlib.sha256(data).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--capture',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--expected-length',type=int,required=True)
    a=p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1' or a.output.exists():raise ValueError('Existing lease and fresh audit required')
    cap=a.capture;rom=LocalRom(cap/'ssb64asm_extra.z64');labels=symbols(cap/'symbols.log')
    build=json.loads((cap/'build.json').read_bytes())
    if sha(rom.data)!=build['rom_sha256']:raise ValueError('Captured ROM identity differs')
    def word(at):return struct.unpack_from('>I',rom.data,at)[0]
    def ram(at,length):return rom.block(at,length)
    def vword(at):return struct.unpack('>I',ram(at,4))[0]
    alias=re.findall(r'constant HERO_NORMAL_EXPLOSION_29\((0x[0-9A-Fa-f]+)\)',(cap/'package/main.asm').read_text())
    if len(alias)!=1:raise ValueError('Exactly one generated scoped audio alias required')
    fgm=int(alias[0],16)
    if not 0<fgm<65536:raise ValueError('Sound alias does not fit lli')
    # Native header publishes the actual ROM table roots. Compiled relative
    # table entries use the resident PC roots emitted by the stock FGM macros.
    fgm_map=word(0x3D798);sfx_map=word(0x3D790);ctl=word(0x3D750);raw_base=word(0x3D754)
    # Sound tables have distinct resident PC roots. Their relocation follows
    # the actual MIDI table count, not distances between separated ROM banks.
    music=word(0x3D768)
    midi_count=struct.unpack_from('>H',rom.data,music+2)[0]
    difference=(((midi_count+1)*8+15)&0xFFF0)-0x35C0
    ctl_pc=0x8004D9F0
    fgm_pc=0x80076D50+difference;sfx_pc=0x80073F80+difference
    if fgm>=word(fgm_map):raise ValueError('Alias outside compiled FGM count')
    script_at=fgm_pc+word(fgm_map+4*(fgm+1));script=ram(script_at,17)
    if script[:3]!=bytes.fromhex('DE00D1') or script[5:14]!=bytes.fromhex('D2FFD3D4D224D5FF6F') or script[-1]!=0xD0:
        raise ValueError('Exact stock17-byte VOICE program required')
    def varint(data):
        if len(data)!=2 or not data[0]&0x80:raise ValueError('Expected exact two-byte stock varint')
        return ((data[0]&0x7F)<<8)|data[1]
    sfx=varint(script[3:5]);duration=varint(script[14:16])
    if duration!=a.expected_length or sfx>=word(sfx_map):raise ValueError('Compiled script index/duration differs')
    sfx_at=sfx_pc+word(sfx_map+4*(sfx+1));art=ram(sfx_at,13)
    if art[0]!=0x60 or art[3:]!=bytes.fromhex('20FB503000089F407F70'):
        raise ValueError('Exact16k/no-reverb stock articulation required')
    sample=varint(art[1:3])
    if sample>=struct.unpack_from('>H',rom.data,ctl+0x26)[0]:raise ValueError('Sample outside native bank')
    # BANK_MAP is the sound-pointer array at the actual CTL header+28.
    params_at=ctl_pc+word(ctl+0x28+sample*4)
    params=struct.unpack('>4I',ram(params_at,16))
    descriptor_at=ctl_pc+params[2]
    raw_offset,length,flags,loop,book,_=struct.unpack('>6I',ram(descriptor_at,24))
    if length!=6156 or loop or flags!=0x570:raise ValueError('Native sample length/type/loop differs')
    book_at=ctl_pc+book
    native_book=ram(book_at,136)
    if native_book[:8]!=struct.pack('>II',2,4):raise ValueError('Native ADPCM book dimensions differ')
    aifc=(cap/'inputs/audio_source/hero-normal29-playback-16k.aifc').read_bytes()
    payload=rom.data[raw_base+raw_offset:raw_base+raw_offset+length]
    if payload!=aifc[0x100:] or native_book[8:]!=aifc[0x70:0xF0]:raise ValueError('Compiled sample/book identity differs')
    # Require the exact emitted argument instruction at the one explosion call.
    explode=labels['Bomberman.BombermanBomb.explode_'];end=labels['Bomberman.BombermanBomb.blast_main_']
    calls=[]
    for at in range(explode,end,4):
        if rom.word(at)==0x0C009A70:
            calls.append(dict(pc=hex(at),delay=hex(rom.word(at+4))))
    if len(calls)!=1 or rom.word(int(calls[0]['pc'],16)+4)!=(0x34040000|fgm):raise ValueError('One-shot call does not load this resolved alias')
    q=LocalCpu(rom);q.map(0x80000000,bytes(0x800000));q.map(0x80000400,rom.data[0x1000:0x81000])
    q.map(0x81000000,bytes(0x10000));voice=0x81001000;leaf=0x81002000;code=0x81003000
    for i,value in enumerate(script):q.write(code+i,value,1)
    q.write(voice+8,code);q.write(voice+0x10,1,2)
    births=[]
    def spawn(c):
        births.append(dict(index=c.r[4],call=len(states)));c.r[2]=leaf
    q.traps[0x80026B40]=spawn
    states=[];stop=None
    for tick in range(duration+3):
        q.run(0x80026B90,a0=voice,limit=100000)
        row=dict(call=tick,timer=q.read(voice+0x10,2),gate=q.read(voice+0x21,1),linked=q.read(voice+0x28),stop_state=q.read(leaf+0x2A,1))
        states.append(row)
        if row['stop_state']==2 and stop is None:stop=tick
    # The later D2 24 clears the gate that D2 FF set. This exact stock program
    # stops at D0 after123 intervals, rather than the optional gated early stop.
    if births!=[dict(index=sfx,call=0)] or stop!=duration or states[-1]['timer']!=0xFFFF or any(row['gate'] for row in states):
        a.output.write_text(json.dumps(dict(passed=False,births=births,stop=stop,duration=duration,states=states),indent=2)+'\n',encoding='utf-8')
        raise ValueError('Actual native voice timer/stop behavior differs')
    # Manager interval is184000000/outputRate microseconds. Check its exact
    # integer producer rather than deriving an audio clock from video frames.
    words=[rom.word(at) for at in range(0x80026204,0x800264A4,4)]
    if 0x0AF79E00!=184000000:raise AssertionError('Bad interval literal')
    # A native instruction witness is recorded below; the pinned source provides
    # the full handler/callback unit contract, not an emulated audio thread.
    high=184000000>>16;low=184000000&65535
    if not any((w>>26)==15 and (w&65535)==high for w in words) or not any((w>>26)==13 and (w&65535)==low for w in words):raise ValueError('Native manager interval numerator producer changed')
    interval_us=184000000//32000;sample_us=10944*1000000/16000
    report=dict(schema='bomberman-compiled-Hero-audio-chain-and-native-timer-v1',passed=True,
        ROM_sha256=build['rom_sha256'],symbols_sha256=sha((cap/'symbols.log').read_bytes()),
        generated_FGM_id=hex(fgm),FGM_map_ROM=hex(fgm_map),script_PC=hex(script_at),script=script.hex(),
        articulation_index=sfx,articulation_PC=hex(sfx_at),articulation=art.hex(),sample_index=sample,
        parameter_PC=hex(params_at),sample_descriptor_PC=hex(descriptor_at),payload_ROM=hex(raw_base+raw_offset),
        ADPCM_bytes=length,ADPCM_sha256=sha(payload),book_coefficients_sha256=sha(native_book[8:]),
        rate_byte='0x20',pitch_cents=-1200,loop=False,requested_config_length=-1,
        original_PCM_FORM_size=struct.unpack_from('>I',aifc,4)[0],stock_automatic_length=struct.unpack_from('>I',aifc,4)[0]//177,
        MIDI_table_count=midi_count,MIDI_sound_pointer_delta=difference,
        compiled_duration=duration,native_timer_states=states,native_stop_call=stop,
        nominal_output_rate=32000,manager_interval_us=interval_us,sample_duration_us=sample_us,
        nominal_stop_after_us=stop*interval_us,allows_full_nominal_sample=stop*interval_us>=sample_us,
        one_shot_call=calls,source_commit='2a299c082d09df5f01d2f7fbb1bcca53fcfa1f50',
        source_blob='5077933e64f435b9cdacda8d6ad26d9850df209a',
        boundaries=['isolated native voice interpreter API, initialized descriptor input','voice allocation leaf; no RSP/audio-thread/mixed playback'],
        audition_or_native_RSP_playback_accepted=False)
    a.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps({k:report[k] for k in ('passed','generated_FGM_id','compiled_duration','nominal_stop_after_us','allows_full_nominal_sample')}),flush=True)


if __name__=='__main__':main()
