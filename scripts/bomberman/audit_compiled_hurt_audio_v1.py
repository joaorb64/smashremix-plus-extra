"""Read both actual compiled audio chains and execute their native VOICE timers."""
import argparse,hashlib,json,os,re,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from tests.blitz_mips import symbols
from scripts.bomberman.probe_native_suit_materials_v9 import LocalCpu,LocalRom
from scripts.bomberman import hurt_audio_contract_v1 as C


def sha(b):return hashlib.sha256(b).hexdigest()


def custom2(raw):
    if len(raw)!=2 or not raw[0]&0x80:raise ValueError('Exact stock two-byte custom integer required')
    return((raw[0]&0x7F)<<8)|raw[1]


def role(rom,cap,name,path,frames):
    word=lambda at:struct.unpack_from('>I',rom.data,at)[0]
    ram=rom.block
    fgm_map,sfx_map,ctl,rawbase,music=[word(at)for at in(0x3D798,0x3D790,0x3D750,0x3D754,0x3D768)]
    midi_count=struct.unpack_from('>H',rom.data,music+2)[0];delta=(((midi_count+1)*8+15)&0xFFF0)-0x35C0
    fgm_pc,sfx_pc,ctl_pc=0x80076D50+delta,0x80073F80+delta,0x8004D9F0
    matches=re.findall(r'constant '+name+r'\((0x[0-9A-Fa-f]+)\)',(cap/'package/main.asm').read_text(encoding='utf-8'))
    if len(matches)!=1:raise ValueError('Unique actual generated role alias required: '+name)
    fgm=int(matches[0],16)
    if not 0<fgm<word(fgm_map):raise ValueError('Actual global FGM outside compiled table')
    script_at=fgm_pc+word(fgm_map+4*(fgm+1));script=ram(script_at,17)
    if script[:3]!=bytes.fromhex('DE00D1')or script[5:14]!=bytes.fromhex('D2FFD3D4D224D5FF6F')or script[-1]!=0xD0:raise ValueError('Exact stock VOICE program required')
    sfx,duration=custom2(script[3:5]),custom2(script[14:16]);asset=path.read_bytes();form=int.from_bytes(asset[4:8],'big')
    if int.from_bytes(asset[0x16:0x1A],'big')!=frames or form!=frames*2+46 or duration!=form//177 or sfx>=word(sfx_map):raise ValueError('Actual source frames/legacy FORM/native automatic duration differ')
    sfx_at=sfx_pc+word(sfx_map+4*(sfx+1));art=ram(sfx_at,13)
    if art[0]!=0x60 or art[3:]!=bytes.fromhex('20FB503000089F407F70'):raise ValueError('Exact stock16k/no-reverb articulation required')
    sample=custom2(art[1:3])
    if sample>=struct.unpack_from('>H',rom.data,ctl+0x26)[0]:raise ValueError('Actual sample outside compiled bank')
    params_at=ctl_pc+word(ctl+0x28+sample*4);params=struct.unpack('>4I',ram(params_at,16));descriptor=ctl_pc+params[2]
    offset,length,flags,loop,book,last=struct.unpack('>6I',ram(descriptor,24));book_at=ctl_pc+book;native_book=ram(book_at,136)
    payload_at=rawbase+offset
    if length!=len(asset)-0x100 or not 0<=payload_at<=len(rom.data)-length or flags!=0x570 or loop!=0:raise ValueError('Actual compiled wave length/type/loop/bounds differ')
    payload=rom.data[payload_at:payload_at+length]
    if payload!=asset[0x100:]or native_book!=struct.pack('>II',2,4)+asset[0x70:0xF0]:raise ValueError('Compiled source payload/book identity differs')
    if any(h>>4>12 or h&15>=4 for h in payload[::9])or length//9*16!=frames or length%9:raise ValueError('Compiled complete native ADPCM frame domain differs')
    q=LocalCpu(rom);q.map(0x80000000,bytes(0x800000));q.map(0x80000400,rom.data[0x1000:0x81000]);q.map(0x81000000,bytes(0x10000))
    voice,leaf,code=0x81001000,0x81002000,0x81003000
    for i,value in enumerate(script):q.write(code+i,value,1)
    q.write(voice+8,code);q.write(voice+0x10,1,2);births=[];states=[];stop=None
    def spawn(c):births.append(dict(index=c.r[4],call=len(states)));c.r[2]=leaf
    q.traps[0x80026B40]=spawn
    for tick in range(duration+3):
        q.run(0x80026B90,a0=voice,limit=100000);row=dict(call=tick,timer=q.read(voice+0x10,2),gate=q.read(voice+0x21,1),stop_state=q.read(leaf+0x2A,1));states.append(row)
        if row['stop_state']==2 and stop is None:stop=tick
    if births!=[dict(index=sfx,call=0)]or stop!=duration or states[-1]['timer']!=0xFFFF or any(x['gate']for x in states):raise ValueError('Actual native VOICE allocation request/timer stop differs')
    return dict(name=name,generated_FGM_id=hex(fgm),script_PC=hex(script_at),script=script.hex(),sfx_index=sfx,articulation_PC=hex(sfx_at),articulation=art.hex(),sample_index=sample,
      parameter_PC=hex(params_at),descriptor_PC=hex(descriptor),descriptor_last_word=hex(last),payload_ROM=hex(payload_at),ADPCM_bytes=length,ADPCM_sha256=sha(payload),book_sha256=sha(native_book),
      frames=frames,source_legacy_FORM=form,native_compiled_duration=duration,native_stop_call=stop,native_timer_states=states,nominal_output_rate=32000,manager_interval_us=5750,
      allows_full_nominal_sample=stop*5750>=frames*1000000/16000,native_allocation_leaf_is_declared_boundary=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in('capture','baseline-capture','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1'or a.output.exists():raise ValueError('Existing sole lease and fresh audio readback required')
    C.validate_candidate(a.capture/'inputs');build=json.loads((a.capture/'build.json').read_bytes());rom=LocalRom(a.capture/'ssb64asm_extra.z64');labels=symbols(a.capture/'symbols.log')
    if sha(rom.data)!=build['rom_sha256']or sha((a.capture/'symbols.log').read_bytes())!=build['symbols_sha256']:raise ValueError('Actual candidate ROM/symbols identity differs')
    explosion=role(rom,a.capture,'HERO_NORMAL_EXPLOSION_29',a.capture/'inputs/audio_source/hero-normal29-playback-16k.aifc',10944)
    hurt=role(rom,a.capture,'HERO_HURT_0',a.capture/'inputs'/C.MAPPED,3680)
    for key in('generated_FGM_id','sfx_index','sample_index','parameter_PC','descriptor_PC','payload_ROM'):
        if explosion[key]==hurt[key]:raise ValueError('Distinct qualified roles unexpectedly alias '+key)
    base=LocalRom(a.baseline_capture/'ssb64asm_extra.z64');old=role(base,a.baseline_capture,'HERO_NORMAL_EXPLOSION_29',a.baseline_capture/'inputs/audio_source/hero-normal29-playback-16k.aifc',10944)
    # Adding the alphabetically earlier hurt asset legitimately reallocates
    # the owned global FGM/SFX/sample indices. Compare the complete role's
    # semantics, and separately require its actual symbolic caller below.
    for key in('ADPCM_sha256','book_sha256','frames','source_legacy_FORM','native_compiled_duration','native_stop_call'):
        if old[key]!=explosion[key]:raise ValueError('Protected explosion role differs: '+key)
    for at in(0x3D798,0x3D790):
        oldroot=struct.unpack_from('>I',base.data,at)[0];newroot=struct.unpack_from('>I',rom.data,at)[0]
        if struct.unpack_from('>I',rom.data,newroot)[0]!=struct.unpack_from('>I',base.data,oldroot)[0]+1:raise ValueError('Expected exactly one new compiled audio role')
    allocation_transition={k:dict(before=old[k],after=explosion[k])for k in('generated_FGM_id','sfx_index','sample_index','parameter_PC','descriptor_PC','payload_ROM')}
    start=labels['Bomberman.BombermanBomb.explode_'];end=labels['Bomberman.BombermanBomb.blast_main_'];calls=[at for at in range(start,end,4)if rom.word(at)==0x0C009A70]
    if len(calls)!=1 or rom.word(calls[0]+4)!=0x34040000|int(explosion['generated_FGM_id'],16):raise ValueError('Actual one-shot explosion caller no longer requests its exact role')
    # Preserve the qualified native manager-unit witness instead of treating
    # these timer calls as video frames or claiming an emulated audio thread.
    words=[rom.word(at)for at in range(0x80026204,0x800264A4,4)]
    if not any(w>>26==15 and w&65535==184000000>>16 for w in words)or not any(w>>26==13 and w&65535==184000000&65535 for w in words):raise ValueError('Native timer numerator producer changed')
    report=dict(schema='bomberman-two-compiled-Hero-roles-and-native-timers-v1',passed=True,ROM_sha256=build['rom_sha256'],symbols_sha256=build['symbols_sha256'],explosion=explosion,hurt=hurt,
      source_fidelity=True,compiled_allocation=True,native_hurt_request=False,old_explosion_audio_semantics_unchanged=True,actual_owned_allocation_transition=allocation_transition,one_shot_explosion_caller_PC=hex(calls[0]),
      audio_thread_RSP_mix_audible_GPU_or_install_accepted=False,boundaries=['Actual compiled table/pointer/payload/book readback','Native VOICE interpreter with allocation leaf device service'])
    if not all(x['allows_full_nominal_sample']for x in(explosion,hurt)):raise ValueError('Native timer truncates a nominal source clip')
    a.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(passed=True,explosion=explosion['generated_FGM_id'],hurt=hurt['generated_FGM_id'],durations=[explosion['native_compiled_duration'],hurt['native_compiled_duration']])),flush=True)


if __name__=='__main__':main()
