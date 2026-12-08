"""Owned-Hero native typed interaction, HP decrement and hurt request paths."""
import argparse,hashlib,json,os,struct,sys,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from tests.blitz_mips import STACK,word_float
from scripts.bomberman.probe_hero_native_jump_request_v1 import HeroRom,TraceCpu
from scripts.bomberman.extract_hero_explosion_audio_v1 import ROM_SHA

class HurtCpu(TraceCpu):
    def __init__(self,rom):super().__init__(rom);self.write_trace=[]
    def write(self,at,value,size=4):
        super().write(at,value,size);self.write_trace.append(dict(PC=hex(self.pc),address=hex(at),size=size,value=hex(value&((1<<(size*8))-1))))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in('rom','primary','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();raw=a.rom.read_bytes()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1'or a.output.exists()or hashlib.sha256(raw).hexdigest()!=ROM_SHA:raise ValueError('Pinned owned ROM, sole lease and fresh output required')
    tree={x['path']:x['sha']for x in json.loads((a.primary/'tree.json').read_bytes())['tree']if x['type']=='blob'}
    for name in('src/boot/21E10.c','include/obj.h','tools/symbol_addrs.txt'):
        data=(a.primary/name.replace('/','__')).read_bytes()
        if hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()!=tree[name]:raise ValueError('Pinned primary changed '+name)
    a.output.mkdir(parents=True);rom=HeroRom(raw)
    if(rom.word(0x800239FC),rom.word(0x80023A5C),rom.word(0x80023CF4))!=(0xAC207648,0xAC2A7648,0x8D087648):raise ValueError('Native damage latch is a32-bit word, not a byte')
    report=dict(schema='Hero-native-HP-hurt-request-v1',passed=False,ROM_SHA256=ROM_SHA,cases=[],boundary='Typed interaction index/type2 and actor/global state; actual239E4 HP/latch producer then858D8 hurt dispatcher/initializers. Explicit no-hazard, presentation and sound-request boundaries; no native collision, allocated actor, heard voice, KO attribution or Smash installation.')
    def save():(a.output/'native-hurt.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    cases=[('angle0-nonlethal',4,1,1,0.,True,3,61,27),('angle180-nonlethal',4,1,1,180.,True,3,61,28),('invincible-producer-negative',4,-1,1,0.,False,4,65535,None),('no-interaction-producer-negative',4,1,-1,0.,False,4,1,None),('HP1-lethal-discovery',1,1,1,0.,True,0,0,27)]
    for name,hp,damage,index,angle,dispatch,wanted_hp,wanted_damage,wanted_state in cases:
        q=HurtCpu(rom);q.map(0x80130000,bytes(0x50000));fp=0x80154150;q.write(0x8017753C,fp);q.write(fp+0xA4,1,2);q.write(fp+0x108,damage,2);q.write(fp+0x104,index,2);q.write(fp+0x10A,2,1);q.float_at(fp+0x128,angle);q.float_at(fp+0x1C,0.);q.write(0x80165244,hp,1)
        services=[];sounds=[]
        def service(label):
            def f(c):services.append(dict(name=label,PC=hex(c.pc),args=[hex(v)for v in c.r[4:8]]));c.r[2]=0
            return f
        # Output is explicitly the predeclared no-hazard state0; no hidden stores.
        q.traps[0x80086AD0]=service('typed_no_stage_hazard')
        row=dict(name=name,initial_HP=hp,initial_damageState=damage,typed_interaction_index=index,typed_interaction_type=2,provided_angle_field_0x128=angle,producer_entry='0x800239E4',controller_executed=dispatch);report['cases'].append(row)
        try:
            q.writes=[];q.write_trace=[];q.run(0x800239E4,limit=50000)
            afterHP=q.read(0x80165244,1);afterDamage=q.read(fp+0x108,2);event=q.read(0x8016E088,1);latch=q.read(0x80177648)
            row.update(observed_HP=afterHP,observed_damageState=afterDamage,observed_event_latch=event,observed_damage_latch=latch,observed_producer_writes=q.write_trace[:])
            if(afterHP,afterDamage)!=(wanted_hp,wanted_damage)or(event,latch)!=((1,1)if dispatch else(0,0)):raise ValueError('Actual HP/latch/accepted-state producer differs')
            row.update(producer_passed=True,HP_after=afterHP,damageState_after=afterDamage,event_latch=event,damage_latch=latch,native_producer_writes=q.write_trace[:])
            if dispatch:
                for at,label in[(0x8001A928,'presentation'),(0x8001C0EC,'animation_select'),(0x8001B754,'animation_finalize'),(0x8001ABF4,'presentation'),(0x8001FB3C,'presentation_feedback')]:q.traps[at]=service(label)
                def sound(c):sounds.append(dict(return_PC=hex(c.r[31]),args=[hex(v)for v in c.r[4:8]],arg4=c.read(c.r[29]+16)))
                q.traps[0x800178D4]=sound;q.write_trace=[];q.run(0x802858D8,limit=50000)
                if q.read(fp+0xA4,2)!=wanted_state or [int(x['args'][2],16)for x in sounds]!=[114,0]:raise ValueError('Actual native hurt branch/sound request differs')
                clips=[s for s in services if s['name']=='animation_select'];wanted_clip=43 if wanted_state==27 else 44
                if len(clips)!=1 or clips[0]['args']!=['0x0','0x0',hex(wanted_clip),'0x1']or any(x['args'][0:2]!=['0x0','0x0']or x['args'][3]!='0xffffffff'or x['arg4']!=0 for x in sounds):raise ValueError('Hurt animation/sound full ABI differs')
                angles=[x for x in q.write_trace if x['PC']=='0x80285a84'and x['address']==hex(STACK-4)]
                if len(angles)!=1 or word_float(int(angles[0]['value'],16))!=angle:raise ValueError('Actual native angle normalization differs')
                row.update(final_state=wanted_state,selected_clip=wanted_clip,native_normalized_angle=angle,sounds=sounds,native_dispatch_writes=q.write_trace[:],lethal_case_is_discovery_only=hp==1)
            row.update(passed=True,services=services,executed_instruction_PCs=[hex(v)for v in q.executed])
        except BaseException:
            row.update(exception=traceback.format_exc(),fault_PC=hex(q.pc),registers=[hex(v)for v in q.r]);save();raise
        save()
    report.update(passed=True,native_cases=5,source_ROM_unchanged=hashlib.sha256(a.rom.read_bytes()).hexdigest()==ROM_SHA,voice_or_KO_or_gameplay_or_install_accepted=False)
    if not report['source_ROM_unchanged']:raise ValueError('Source ROM changed')
    save();print(json.dumps(dict(passed=True,native_cases=5,heard_voice_or_KO_or_install=False)))

if __name__=='__main__':main()
