"""Bounded owned-Hero native input/contact/jump request and impulse observations."""
import argparse,hashlib,json,os,re,struct,sys,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from tests.blitz_mips import Mips,STACK,float_word,word_float
from scripts.bomberman.extract_hero_explosion_audio_v1 import ROM_SHA

class HeroRom:
    def __init__(self,data):self.data=data
    def block(self,address,length):
        for start,end,offset in[(0x80000400,0x8004D3F0,0x1000),(0x80280000,0x8028B720,0x128D20)]:
            if start<=address and address+length<=end:return self.data[offset+address-start:offset+address-start+length]
        raise ValueError('Outside pinned native boot/overlay0 mapping '+hex(address))
    def word(self,address):return int.from_bytes(self.block(address,4),'big')

class TraceCpu(Mips):
    def __init__(self,rom):super().__init__(rom);self.executed=[]
    def read(self,address,size=4,*,instruction=False):
        if instruction:self.executed.append(address)
        return super().read(address,size,instruction=instruction)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in('rom','primary','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();raw=a.rom.read_bytes()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1'or a.output.exists()or hashlib.sha256(raw).hexdigest()!=ROM_SHA:raise ValueError('Pinned owned ROM, sole outer lease and fresh output required')
    tree={x['path']:x['sha']for x in json.loads((a.primary/'tree.json').read_bytes())['tree']if x['type']=='blob'}
    for name in('tools/symbol_addrs.txt','src/boot/17930.c','src/code/76640.c','include/obj.h','splat.yaml'):
        data=(a.primary/name.replace('/','__')).read_bytes()
        if hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()!=tree[name]:raise ValueError('Pinned primary changed '+name)
    sym={n:int(v,16)for n,v in re.findall(r'^(\w+)\s*=\s*0x([0-9A-Fa-f]+)',(a.primary/'tools__symbol_addrs.txt').read_text(),re.M)}
    if(sym['gActiveContPressed'],sym['gActiveContButton'],sym['UpdateActiveController'])!=(0x8016E384,0x8016E37E,0x8001DEDC):raise ValueError('Actual source symbol identities required')
    rom=HeroRom(raw);a.output.mkdir(parents=True);report=dict(schema='Hero-native-grounded-jump-request-v1',passed=False,ROM_SHA256=ROM_SHA,cases=[],boundary='Typed controller arrays/object/stage results; real input producers/contact mask/control/initializer/impulse code; presentation and sound request capture are explicit service boundaries. No original gameplay, mixer, heard voice or Smash adoption.')
    def save():(a.output/'native-jump.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    cases=[('ground-new-slow',True,0,0x8000,12.,1,0,0x80286AAC,4,5),('ground-new-fast',True,0,0x8000,12.25,1,0,0x80286AAC,4,8),('ground-none',True,0,0,12.,1,0,0x80286AAC,None,1),('ground-held',True,0x8000,0x8000,12.,1,0,0x80286AAC,None,1),('air-new',False,0,0x8000,12.,1,0,0x80286AAC,None,6),('prior5-suppressed',True,0,0x8000,12.,5,0,0x802828C0,None,5),('prior8-suppressed',True,0,0x8000,12.25,8,0,0x802828C0,None,8),('gate-early-return',True,0,0x8000,12.,1,1,0x80286AAC,None,1)]
    for name,ground,last,current,speed,state,gate,entry,wanted_sound,wanted_state in cases:
        q=TraceCpu(rom);q.map(0x80150000,bytes(0x30000));fp=0x80154150;sounds=[];services=[];floor_queries=[]
        def write_symbol(n,v,size=2):q.write(sym[n],v,size)
        q.write(0x8017753C,fp);q.write(fp+0xA4,state,2);q.float_at(fp+0x44,speed);q.float_at(fp+4,0.);q.float_at(0x801651D8+12,0.)
        write_symbol('gContRawPlugged',1,1);write_symbol('gContRawLastButton',last);write_symbol('gContRawCurrButton',current)
        q.run(sym['UpdateControllers'],limit=30000);q.run(sym['UpdateActiveController'],a0=0,limit=10000)
        edge=(current^last)&current
        if q.read(sym['gActiveContPressed'],2)!=edge or q.read(sym['gActiveContButton'],2)!=current:raise ValueError('Real native input producer/active-port copy differs')
        def query(c):
            floor_queries.append(dict(x=word_float(c.f[12]),y=word_float(c.f[14]),z=word_float(c.r[6])))
            c.write(0x801776E0,0,1);c.float_at(0x80177760,0. if ground else -100.)
        q.traps[0x800843CC]=query;q.run(0x8028109C,limit=10000);contact=q.read(0x8016E258)
        if bool(contact&2)!=ground:raise ValueError('Actual native contact producer differs')
        def service(label,retval=0):
            def f(c):services.append(dict(name=label,PC=hex(c.pc),args=[hex(v)for v in c.r[4:8]]));c.r[2]=retval;c.f[0]=float_word(0.)
            return f
        for at,label in[(0x80085D54,'eligibility_gate'),(0x80285F4C,'unrelated_gate'),(0x8028517C,'other_action_gate'),(0x80285EB4,'other_action_gate'),(0x802869FC,'other_action_gate'),(0x802867FC,'other_action_gate'),(0x8028236C,'ordinary_locomotion'),(0x8001A928,'presentation'),(0x8001B62C,'animation_frame_query'),(0x8001C0EC,'animation_select'),(0x8001ABF4,'presentation'),(0x8001B6BC,'animation_seek'),(0x8001B754,'animation_finalize')]:q.traps[at]=service(label)
        q.traps[0x802858D8]=service('damage_or_action_gate',gate)
        def sound(c):sounds.append(dict(return_PC=hex(c.r[31]),args=[hex(v)for v in c.r[4:8]],arg4=c.read(c.r[29]+16)))
        q.traps[0x800178D4]=sound
        out=dict(name=name,entry=hex(entry),initial_state=state,speed=speed,raw_last=last,raw_current=current,native_pressed=edge,native_contact=contact,stage_query_boundary=floor_queries)
        report['cases'].append(out)
        try:
            q.run(entry,limit=50000);actual=q.read(fp+0xA4,2)
            if actual!=wanted_state or [int(s['args'][2],16)for s in sounds]!=([wanted_sound]if wanted_sound is not None else[]):raise ValueError('Actual native transition/sound request differs')
            if sounds and any(s['args']!=['0x0','0x0','0x4','0xffffffff']or s['arg4']!=0 or s['return_PC']!='0x80282a54'for s in sounds):raise ValueError('Sound request full ABI/delay-slot arg differs')
            out.update(passed=True,final_state=actual,sounds=sounds,services=services,executed_instruction_PCs=[hex(v)for v in q.executed],native_action_flags=hex(q.read(0x801651A4)))
            if wanted_sound is not None:
                before=len(sounds);q.traps[0x8001B62C]=lambda c:setattr(c,'f',[float_word(4.)]+c.f[1:]);q.traps[0x80281E50]=service('unrelated_direction_update')
                q.run(0x802891C0,limit=10000);impulse=q.float_at(fp+0x28)
                if not impulse>0 or len(sounds)!=before:raise ValueError('Actual frame4 callback failed independent upward impulse anchor')
                out['actual_frame4_upward_velocity']=impulse;out['frame4_callback_boundary']='Typed animation-frame API returns4; compiled callback and real rodata store execute; not animation-clock lifecycle'
        except BaseException:
            out.update(exception=traceback.format_exc(),fault_PC=hex(q.pc));save();raise
        save()
    report.update(passed=True,native_cases=len(cases),source_ROM_unchanged=hashlib.sha256(a.rom.read_bytes()).hexdigest()==ROM_SHA,voice_audition_or_gameplay_accepted=False,canonical_install=False)
    if not report['source_ROM_unchanged']:raise ValueError('Read-only source ROM changed')
    save();print(json.dumps(dict(passed=True,native_cases=len(cases),voice_audition_or_gameplay=False)))

if __name__=='__main__':main()
