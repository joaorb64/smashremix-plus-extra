"""Prospective scalar-only own inherited down-tilt repeat/finish ABI probe.

Unlaunched draft. Actual main/interrupt/finite predicate/CrouchWait and the
RunningTilts direction hook execute. Status resource construction, item
interrupt availability and extra animation/event playback are explicit service
boundaries. No whole-body, new tilt, physics or live acceptance is implied.
"""
import argparse,hashlib,json,os,struct,sys,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from tests.blitz_mips import CompiledRom,Mips,symbols,float_word,word_float

O,FP,ATTR,TOP=0x81000000,0x81001000,0x81008000,0x81007000
ROM='ec838133c74cefe22d3e506517b4ada46933cc03c7c101d9578dbe06416e03a0'
SYMBOLS='ce95dbfe0e476dbd435558a536177124fa50698d399663b810ae6417b953b064'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--inventory',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args();out=a.output_dir.resolve()
    if out.exists():raise FileExistsError('Fresh bounded native preflight output required')
    out.mkdir(parents=True);result=dict(pass_all=False,prospective_inherited_contract_only=True,main_rows=[],interrupt_rows=[],direction_rows=[]);cpu=None
    def save():(out/'tilt-finish.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        inv=json.loads(a.inventory.read_text(encoding='utf-8'));package=ROOT/'extra_characters/Zangief';baseline=inv['physical_files']
        if sha(a.inventory)!='a414aee92a646c988d0ccea8b63bce8ec85d9ec6f8be3bcc9d40e1410578086c'or any(sha(package/n)!=v['sha256']for n,v in baseline.items()):raise ValueError('Exact selected33-file own scout required')
        build=json.loads((a.capture/'build.json').read_text(encoding='utf-8-sig'));rom_path=Path(build['rom']);sym_path=Path(build['symbols'])
        if sha(rom_path)!=ROM or sha(sym_path)!=SYMBOLS:raise ValueError('Exact current own refined capture required')
        rom=CompiledRom(rom_path);labels=symbols(sym_path);own=rom.fighter_id(labels['Character.ZANGIEF_character_struct'])
        profile=json.loads((package/'profile.json').read_text(encoding='utf-8'));main=(package/'main.bin').read_bytes();offset=profile['engine']['attribute_offset'];attributes=main[offset:offset+0x348]
        attribute100=struct.unpack_from('>I',attributes,0x100)[0]
        repeat_blocked=bool(attribute100&0x04000000)
        # Independent exact native branch/call witnesses, not inferred from a
        # finite animation header. D9480 chooses supplied CrouchWait callback.
        wanted={0x8014FC00:0x8C4E0180,0x8014FC0C:0x8C4F0B18,0x8014FC18:0x0C053F45,0x8014FC28:0x0C036520,0x8014FC2C:0x24A5329C,0x8014FC6C:0x944E01BE,0x8014FC70:0x944F01B4,0x8014FC84:0x8C790100,0x8014FC98:0x240B0001,0x8014FCA4:0x0C053F45,0x8014FD3C:0x240500C9,0x801432B0:0x2405001D,0x801432BC:0x0C039BC9}
        if any(rom.word(pc)!=word for pc,word in wanted.items()):raise ValueError('Measured inherited Dtilt contract instructions changed')
        toggle=labels['Toggles.entry_RunningTilts']
        jump=rom.word(0x8014FD34);target=((0x8014FD38)&0xF0000000)|((jump&0x3FFFFFF)<<2)
        if jump>>26!=2 or target!=labels['RunBrake.directional_down_tilt']:raise ValueError('Actual directional-Dtilt hook differs')
        def fixture(facing,clock,flag=0,buffer=0,fresh=0,held=0,button=0x8000):
            nonlocal cpu
            c=Mips(rom);cpu=c;c.map(O,bytes(0x10000));c.map(ATTR,attributes);c.map(toggle,rom.block(toggle,8))
            c.write(O+0x84,FP);c.write(O+0x74,TOP);c.write(FP+4,O);c.write(FP+8,own);c.write(FP+0x24,0xC9);c.write(FP+0x9C8,ATTR);c.write(FP+0x44,facing&0xFFFFFFFF)
            c.write(FP+0x180,flag);c.write(FP+0xB18,buffer);c.write(FP+0x1B4,button,2);c.write(FP+0x1BE,fresh,2);c.write(FP+0x1BC,held,2);c.float_at(O+0x78,clock)
            c.status_requests=[];c.item_requests=[];c.extra_playback=[]
            def status(s):
                if s.r[4]!=O or s.read(O+0x84)!=FP or s.read(FP+4)!=O:raise AssertionError('Native Dtilt status ownership/ABI differs')
                args=(s.r[5],word_float(s.r[6]),word_float(s.r[7]),s.read(s.r[29]+0x10))
                if args not in((0xC9,0.,1.,0),(0x1D,0.,1.,0)):raise AssertionError('Actual inherited status arguments changed: '+str(args))
                c.status_requests.append(dict(action=args[0],frame=args[1],rate=args[2],preserve=args[3],native_RA=hex(s.r[31]),cleanup_pointer_before_resource_boundary=hex(s.read(FP+0xA0C))))
                s.write(FP+0x24,args[0]);s.float_at(O+0x78,args[1])
            def item(s):
                if s.r[4]!=O:raise AssertionError('Independent item interrupt ABI differs')
                c.item_requests.append(tuple(s.r[4:6]));s.r[2]=0
            def playback(s):
                if s.r[4]!=O:raise AssertionError('Extra native body/event player ABI differs')
                c.extra_playback.append(dict(args=tuple(s.r[4:6]),native_RA=hex(s.r[31])))
            c.traps[0x800E6F24]=status;c.traps[0x80146064]=item;c.traps[0x800E0830]=playback
            return c
        for facing in(-1,1):
            for clock,flag,buffer,wanted_action in((1.,0,0,None),(0.,0,0,0x1D),(-1.,0,0,0x1D),(1.,1,0,None),(1.,0,1,None),(1.,1,1,0xC9),(0.,1,1,0xC9)):
                c=fixture(facing,clock,flag,buffer);c.run(0x8014FBF0,a0=O,limit=120000)
                actions=[r['action']for r in c.status_requests]
                if actions!=([]if wanted_action is None else[wanted_action]):raise AssertionError('Actual repeat/finite status differs: '+str((facing,clock,flag,buffer,actions)))
                if wanted_action==0x1D and c.read(FP+0x174)!=0x78:raise AssertionError('Actual CrouchWait native status field differs')
                result['main_rows'].append(dict(facing=facing,clock=clock,FP180=flag,FPB18=buffer,actual_status=c.status_requests,extra_player_boundary=c.extra_playback))
            for capability in('actual_own_attribute_word','supplied_repeat_enabled_control'):
                for case,flag,fresh,held,button,expected_buffer,expected_action in(('fresh_before_repeat_window',0,0x8000,0,0x8000,1,None),('fresh_repeat_window',1,0x8000,0,0x8000,0,0xC9),('held_only',1,0,0x8000,0x8000,0,None),('wrong_mask',1,0x4000,0,0x8000,0,None),('remapped_A',0,0x4000,0,0x4000,1,None)):
                    c=fixture(facing,1.,flag,0,fresh,held,button)
                    if capability=='supplied_repeat_enabled_control':c.write(ATTR+0x100,attribute100&~0x04000000)
                    elif repeat_blocked:expected_buffer,expected_action=0,None
                    c.run(0x8014FC40,a0=O,limit=120000);actions=[r['action']for r in c.status_requests]
                    if actions!=([]if expected_action is None else[expected_action]):raise AssertionError('Actual fresh input/repeat route differs: '+str((capability,case,actions)))
                    if expected_action is None and c.read(FP+0xB18)!=expected_buffer:raise AssertionError('Native buffered-input write differs')
                    result['interrupt_rows'].append(dict(facing=facing,capability=capability,case=case,actual_supplied_attribute100=hex(c.read(ATTR+0x100)),FPB18=c.read(FP+0xB18),actual_status=c.status_requests))
            for mode in(0,1):
                for stick in(-80,0,80):
                    c=fixture(facing,1.,1,1);c.write(toggle+4,mode);c.write(FP+0x1C2,stick&255,1);c.run(0x8014FD14,a0=O,limit=120000)
                    wanted_lr=(-1 if stick<= -6 else 1 if stick>=6 else facing) if mode else facing
                    if c.read(FP+0x44)!=(wanted_lr&0xFFFFFFFF)or[r['action']for r in c.status_requests]!=[0xC9]:raise AssertionError('Native optional directional repeat differs')
                    result['direction_rows'].append(dict(facing=facing,toggle=mode,stick_x=stick,actual_LR=c.read(FP+0x44),actual_status=c.status_requests))
        if any(sha(package/n)!=v['sha256']for n,v in baseline.items()):raise ValueError('Bounded native preflight changed selected package')
        result.update(pass_all=True,helper_sha256=sha(__file__),rom_sha256=ROM,symbols_sha256=SYMBOLS,fighter_id=hex(own),actual_own_attribute100=hex(attribute100),actual_own_repeat_blocked_by_bit26=repeat_blocked,actual_instruction_witnesses={hex(k):hex(v)for k,v in wanted.items()},all33_RAW_unchanged=True,live_gameplay_verified=False,boundaries=['Inherited scalar callbacks only; no new source body, source/native pose, contact, physics, actual full initializer or gameplay claim','Native SetStatus resource/body/cleanup construction supplied; native CrouchWait field writes remain executed','Independent item interrupt declared unavailable at exact80146064; no item interaction claim','Actual own attribute100 is kept in baseline controls; separate explicitly supplied clear-bit26 controls demonstrate the branch, not an owned repeat capability','Extra800E0830 animation/event player boundary logged, not executed; no native loaded-body or post-playback clock claim','Existing optional RunningTilts direction hook executes with explicit captured/off/on toggle state; no shared toggle edits'])
        save();print(json.dumps(dict(pass_all=True,main=len(result['main_rows']),interrupt=len(result['interrupt_rows']),direction=len(result['direction_rows']))))
    except BaseException:
        result.update(exception=traceback.format_exc(),error_context=None if cpu is None else dict(pc=hex(cpu.pc),RA=hex(cpu.r[31]),all_GPR_words=[hex(x)for x in cpu.r],last_calls=cpu.calls[-64:]));save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise

if __name__=='__main__':main()
