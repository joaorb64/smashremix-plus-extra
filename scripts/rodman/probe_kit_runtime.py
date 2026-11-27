"""Prospective owned kit: actual body/parser/callback-order and queue seams.

This does not qualify a new compiled character. Native resource selection and
DObj allocation are supplied services. Real ordinary25 reset/load/play, script
parsing, post-SetStatus callback stores/hook dispatch and main-before-interrupt
execute on the immutable own baseline ROM. All fixture boundaries are recorded.
"""
import argparse, hashlib, json, math, os, re, shutil, struct, subprocess, sys, traceback
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
import numpy as np
from tests import test_rodman_signatures as R
from tests.blitz_mips import float_word, word_float, STOP
from scripts.rodman.kit_data import KIT
from scripts.rodman.kit_moves import move_data
from scripts.rodman.kit_runtime import runtime_source
from scripts.rodman.kit_native_fixture import KitRom, KitMips, O, FP, TOP, ATTR, NODES, CODE, TRS, install_body, post_status_hook, dispatch_callbacks, body_pose, map_contact_reset_arrays, actor_size, fault_context
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose

ACTIONS={0xBE:'JAB_1',0xBF:'JAB_2',0xDC:'JAB_3',0xE6:'BOXOUT_GROUND',0xE9:'BOXOUT_AIR'}


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text(encoding='utf-8'))


def assemble(case,folder,author,audit):
    events,spheres=move_data(author,audit);runtime=runtime_source()
    for name,data in(('RodmanKit.asm',runtime),('kit_data.asm',events)):(folder/name).write_bytes(data)
    original=(ROOT/'src/Moveset.asm').read_text(encoding='utf-8');macros=[]
    for name in('WAIT','HITBOX','END_HITBOXES','END'):
        match=re.search(r'^    macro '+name+r'\([^\n]*\) \{\n.*?^    \}',original,re.M|re.S)
        if not match:raise ValueError('Exact primary native moveset macro not found: '+name)
        macros.append(match.group())
    include=Path(os.path.relpath(ROOT/'smashremix/assembler/N64.inc',folder)).as_posix()
    prelude=f'arch n64.cpu\nendian msb\ninclude "{include}"\nscope Character {{\n scope id {{\n constant RODMAN({case.own_id})\n }}\n constant RODMAN_file_4_ptr({case.model_slot})\n}}\n'
    prelude+='scope RodmanBasketball {\n'+''.join(f' constant {n}({case.label(n)})\n'for n in('display_','initial_script_','physics_','pass_land_'))+'}\n'
    prelude+=f'scope RodmanMovesData {{\n constant HELD_BALL_DISPLAY({case.manifest["basketball"]["held_display"]})\n}}\n'
    exports=('on_action_changed_','main_','queue_interrupt_','box_ground_','box_air_','initial_','box_depart_','box_land_','box_physics_','box_collision_','finish_','inactive_main_','display_','initial_script_')
    source=folder/'kit-fixture.asm';source.write_text(prelude+'origin 0\nbase '+str(CODE)+'\n'+runtime.decode('ascii')+'\nscope Moveset {\n'+'\n'.join(macros)+'\n}\n'+events.decode('ascii')+'\ndw '+','.join('RodmanKit.'+n for n in exports)+','+','.join('RodmanKitData.'+s.lower()for s in KIT)+'\n',encoding='utf-8',newline='\n')
    output=folder/'kit-fixture.bin'
    with (folder/'bass.stdout.log').open('w',encoding='utf-8')as stdout,(folder/'bass.stderr.log').open('w',encoding='utf-8')as stderr:
        result=subprocess.run([str(ROOT/'smashremix/assembler/bass.exe'),'-o',str(output),str(source)],cwd=ROOT,stdout=stdout,stderr=stderr,timeout=30,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if result.returncode:raise RuntimeError('Prospective kit BASS failed; preserve actual generated source/logs')
    binary=output.read_bytes();names=(*exports,*KIT);values=struct.unpack('>'+str(len(names))+'I',binary[-4*len(names):])
    return binary,dict(zip(names,values)),spheres


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--audit',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args();out=a.output_dir.resolve()
    if out.exists():raise FileExistsError('Fresh native kit probe attempt required')
    out.mkdir(parents=True);result=dict(pass_all=False,prospective_only=True,constructor_rows=[],body_rows=[],queue_boundary_rows=[],input_pattern_rows=[],sequence_rows=[],jump_rows=[],ownership_rows=[],display_rows=[]);cpu=None;active=None
    def save():(out/'native-kit-probe.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        author=read(a.study_dir/'authoring.json');audit=read(a.audit);reference=read(ROOT/'artifacts/rodman/kit-20261127/reference-v1/reference.json');baseline=author['canonical54_RAW']
        if author['candidate_sha256']!='57644d540770baeef2e344279303fab8d02614cd3e2918ed11531d992677c981' or sha(author['candidate'])!=author['candidate_sha256'] or sha(a.audit)!='218b4d2b3aebb02ad59962fefaba13a44e282e6e03b3794a5a5a54d7179e6321' or not audit['pass_all']:raise ValueError('Exact accepted source/strict637 proof required')
        if any(sha(ROOT/'extra_characters/Rodman'/n)!=h for n,h in baseline.items()):raise ValueError('Own54 canonical baseline changed')
        R.CONFIG=SimpleNamespace(rom=a.capture/'Rodman-pass-dunk.z64',symbols=a.capture/'symbols.log');R.RodmanCompiledTests.setUpClass();case=R.RodmanCompiledTests();case.rom=KitRom(R.CONFIG.rom)
        if sha(R.CONFIG.rom)!=reference['rom_sha256'] or sha(R.CONFIG.symbols)!=reference['symbols_sha256']:raise ValueError('Exact immutable own capture required')
        case.profile=read(ROOT/'extra_characters/Rodman/profile.json');case.size=struct.unpack_from('>f',case.attributes)[0]
        model=(ROOT/'extra_characters/Rodman/character.bin').read_bytes();start=case.profile['descriptor']['high_offset'];case.descriptor=model[start:start+27*44]
        payload,labels,spheres=assemble(case,out,author,audit)
        binaries={slot:(a.study_dir/'animations'/(slot+'.bin')).read_bytes()for slot in KIT};binaries['IDLE']=(ROOT/'extra_characters/Rodman/animations/IDLE.bin').read_bytes()
        tracks={s:decode_tracks(data,26)for s,data in binaries.items()}
        originals={r['action']:tuple(r['callbacks'])for r in reference['rows']};originals[0xA]=(0,0,0,0)
        def fixture(action=0xBE,facing=1,factor=1.,air=False):
            nonlocal cpu
            c=case.fixture();c.__class__=KitMips;c.rom=case.rom;c.map(CODE,payload);c.map(0x81010000,bytes(0x10000));map_contact_reset_arrays(case,c)
            cpu=c # retain the actual fixture even if its initializer raises
            c.write(FP+0x44,facing&0xFFFFFFFF);c.write(FP+0x14C,int(air));c.write(FP+0x1B4,0x8000,2);c.write(TOP+4,O);c.write(TOP+0x14,1)
            c.status_requests=[];c.finishes=[];c.callbacks=[];c.current_slot=ACTIONS.get(action,'IDLE');c.steps_in_status=0;c.motion_frame=0.
            c.traps[0x800EB648]=lambda state:None # FTParts/GPU transform cache refresh only
            # Exact declared empty external-item list, same primary state as
            # the retained56-control inherited-ABI proof. Real scanner runs.
            c.map(0x80046700,bytes(4));c.map(0x800466FC,(0xA55AC33C).to_bytes(4,'big'));c.map(0x80046704,(0x6D7E8192).to_bytes(4,'big'))
            c.traps[0x800EA54C]=lambda state:state.r.__setitem__(2,state.r[5]) # stale damage selection service
            c.traps[0x80149E24]=lambda state:state.r.__setitem__(2,0) # independent Jab1 interrupt unavailable
            for pc in(0x800269C0,0x800E8C70,0x800EABDC,0x801655C8):
                c.traps[pc]=lambda state,pc=pc:(_ for _ in()).throw(AssertionError('Quiet finite kit reached unapproved voice/effect/projectile service '+hex(pc)))
            actor_size(case,c,factor)
            def set_status(state):
                args=tuple(state.r[4:8]);preserve=state.read(state.r[29]+0x10)
                if args[0]!=O or args[2]!=0 or args[3]!=float_word(1.) or preserve!=0:raise ValueError('Owned native SetStatus request ABI differs')
                status=args[1];previous=state.read(FP+0x24)
                if status not in ACTIONS and status!=0xA:raise ValueError('Unexpected status from bounded owned kit: '+hex(status))
                c.status_requests.append(dict(previous=previous,action=status,source_clock_before=c.float_at(O+0x78),source_pose_before=body_pose(c)))
                slot=ACTIONS.get(status,'IDLE');c.current_slot=slot;c.steps_in_status=0;c.motion_frame=0.
                install_body(case,c,binaries[slot],status,0 if status==0xA else 0xA4,labels[slot] if status in ACTIONS else 0,facing)
                post_status_hook(case,c,status,previous,originals.get(status,(0,0,0,0)),labels['on_action_changed_'])
            c.traps[0x800E6F24]=set_status
            def wait(state):
                c.finishes.append(dict(target='Wait',clock=c.float_at(O+0x78),native_RA=hex(state.r[31])))
                state.r[5]=0xA;state.r[6]=0;state.r[7]=float_word(1.);state.write(state.r[29]+0x10,0);set_status(state)
            def fall(state):
                c.finishes.append(dict(target='Fall',clock=c.float_at(O+0x78),native_RA=hex(state.r[31])));state.write(FP+0x24,0x1A)
            c.traps[0x8013E1C8]=wait;c.traps[0x8013F9E0]=fall
            c.r[4]=O;c.r[5]=action;c.r[6]=0;c.r[7]=float_word(1.);c.write(c.r[29]+0x10,0);set_status(c);c.status_requests.clear()
            return c
        def advance(c,tap=0,hold=0):
            old=c.current_slot;c.write(FP+0x1BE,tap,2);c.write(FP+0x1BC,hold,2)
            expected_frame=min(c.motion_frame+c.float_at(TOP+0x78),KIT[old]['duration'])
            c.run(0x800E07D4,a0=O,limit=160000);c.run(0x800E02A8,a0=O,limit=160000);c.steps_in_status+=1
            c.motion_frame=expected_frame
            error=max(abs(x-v)for row,i in zip(body_pose(c),range(25))for x,v in zip(row,unpack_pose(tracks[old][i].sample(expected_frame))))
            if error>1e-4:raise ValueError('Real native25 body pose differs before callback: '+str((old,c.steps_in_status,error)))
            active=KIT[old]['markers']['HIT_ON']<=expected_frame<KIT[old]['markers']['HIT_OFF']
            boxes=spheres[old]
            for index in range(4):
                hit=FP+0x294+index*0xC4
                if bool(c.read(hit))!=(active and index<len(boxes)):
                    raise ValueError('Real quiet parser contact window/count differs: '+str((old,expected_frame,index)))
                if active and index<len(boxes):
                    box=boxes[index]
                    if c.read(hit+0x14)!=c.read(FP+0x8E8+box['engine_joint']*4):raise ValueError('Native hit joint does not match the actual source contact cloud')
                    if abs(c.float_at(hit+0x24)-box['radius_native'])>1e-5:raise ValueError('Default native radius was scaled twice or not scaled by the reviewed script')
            dispatch_callbacks(case,c);return error
        for facing in(-1,1):
            active=dict(group='actual_native_Jab1_constructor',facing=facing);cpu=fixture(0xBE,facing)
            if [case.rom.word(pc)for pc in(0x8014EA7C,0x8014EA84,0x8014EA8C)]!=[0x240500BE,0x0C039BC9,0x0C03820C]:raise ValueError('Actual Jab1 constructor/status/extra frame-one call differs')
            cpu.run(0x8014EA44,a0=O,limit=160000)
            if [r['action']for r in cpu.status_requests]!=[0xBE]or cpu.read(FP+0x9D4)!=labels['main_']or cpu.read(FP+0x9DC)!=labels['queue_interrupt_']or cpu.read(FP+0x17C)or cpu.read(FP+0x184):raise ValueError('Actual original constructor overwrote owned queue callbacks/private state')
            error=max(abs(x-v)for i,row in enumerate(body_pose(cpu))for x,v in zip(row,unpack_pose(tracks['JAB_1'][i].sample(1))))
            if error>1e-4 or cpu.float_at(O+0x78)!=1.:raise ValueError('Actual native Jab1 extra initial playback differs')
            if [cpu.read(x)for x in(0x800466FC,0x80046700,0x80046704)]!=[0xA55AC33C,0,0x6D7E8192]:raise ValueError('Native constructor changed declared empty item world/neighbor sentinels')
            result['constructor_rows'].append(dict(facing=facing,entry='0x8014EA44',actual_Jab1_native_clock=1.,actual25_TRS_error=error,own_callbacks_survive_constructor_tail=True,actual_item_scanner_executed_empty_external_world=True))
        # Real end-to-end body/player/parser/main-before-interrupt traces.
        for facing in(-1,1):
            active=dict(group='full_queued_chain',facing=facing);cpu=fixture(facing=facing)
            initial_error=max(abs(x-v)for i,row in enumerate(body_pose(cpu))for x,v in zip(row,unpack_pose(tracks['JAB_1'][i].sample(0))))
            if initial_error>1e-4:raise ValueError('Initial native Jab1 pose differs')
            result['body_rows'].append(dict(facing=facing,slot_before='JAB_1',local_tick=0,native25_TRS_error=initial_error))
            seen=[]
            for update in range(1,71):
                before=cpu.current_slot;tick=cpu.steps_in_status+1
                tap=0x8000 if (before=='JAB_1'and tick==9)or(before=='JAB_2'and tick==11)else 0
                error=advance(cpu,tap,tap);after=cpu.current_slot
                result['body_rows'].append(dict(facing=facing,update=update,slot_before=before,local_tick=tick,slot_after=after,native_clock=cpu.float_at(O+0x78),native25_TRS_error=error,queued=cpu.read(FP+0x17C),terminal_ready=cpu.read(FP+0x180)))
                if after!=before:
                    seen.append((before,after,tick));request=cpu.status_requests[-1];pose_before=np.asarray(request['source_pose_before']);next_pose=np.asarray(body_pose(cpu))
                    if before in('JAB_1','JAB_2')and float(np.abs(pose_before-next_pose).max())>1e-5:raise ValueError('Actual composed neutral25-channel handoff is discontinuous')
                    result['sequence_rows'].append(dict(facing=facing,old=before,new=after,tick=tick,maximum_local_TRS_endpoint_delta=float(np.abs(pose_before-next_pose).max())))
                    if after in('JAB_2','JAB_3'):result['body_rows'].append(dict(facing=facing,slot_before=after,local_tick=0,native25_TRS_error=float(np.abs(pose_before-next_pose).max())))
                    if after=='IDLE':break
            if seen!=[('JAB_1','JAB_2',18),('JAB_2','JAB_3',22),('JAB_3','IDLE',30)]:raise ValueError('Real queued three-jab finite sequence differs: '+str(seen))
        for facing in(-1,1):
            for action in(0xE6,0xE9):
                active=dict(group='full_box_body',action=action,facing=facing);slot=ACTIONS[action];cpu=fixture(action,facing,air=action==0xE9)
                initial_error=max(abs(x-v)for i,row in enumerate(body_pose(cpu))for x,v in zip(row,unpack_pose(tracks[slot][i].sample(0))))
                if initial_error>1e-4:raise ValueError('Initial native box-out pose differs')
                result['body_rows'].append(dict(facing=facing,slot_before=slot,local_tick=0,native25_TRS_error=initial_error))
                for tick in range(1,45):
                    error=advance(cpu)
                    result['body_rows'].append(dict(facing=facing,slot_before=slot,local_tick=tick,native25_TRS_error=error))
                want=0x1A if action==0xE9 else 0xA
                if cpu.read(FP+0x24)!=want or len(cpu.finishes)!=1:raise ValueError('Ordinary ground/air box-out finite finish differs')
        # Exact queue edges, never substitute scalar clock for composed proof.
        for facing in(-1,1):
            for action,edge_ticks in((0xBE,(8,9,17,18)),(0xBF,(10,11,21,22))):
                slot=ACTIONS[action];duration=KIT[slot]['duration'];on=KIT[slot]['markers']['CHAIN_OPEN'];off=KIT[slot]['markers']['CHAIN_CLOSE']
                for press_at in edge_ticks:
                    active=dict(group='queue_edges',action=action,facing=facing,press_at=press_at);cpu=fixture(action,facing)
                    for tick in range(1,duration+1):advance(cpu,0x8000 if tick==press_at else 0)
                    expected=0xBF if action==0xBE else 0xDC;want=on<=press_at<=off
                    actual=cpu.status_requests[-1]['action']if cpu.status_requests else None
                    if actual!=(expected if want else 0xA):raise ValueError('Actual boundary press entered wrong finite state: '+str((active,actual,want)))
                    result['queue_boundary_rows'].append(dict(**active,followup_requested=want,actual_next_action=actual,transition_at_neutral_endpoint=True))
        for facing in(-1,1):
            for action in(0xBE,0xBF):
                slot=ACTIONS[action];duration=KIT[slot]['duration'];on=KIT[slot]['markers']['CHAIN_OPEN'];off=KIT[slot]['markers']['CHAIN_CLOSE']
                for pattern in('held_only','released_after_queue','mash','outside_only','native_speed2_skip'):
                    active=dict(group='input_pattern',action=action,facing=facing,pattern=pattern);cpu=fixture(action,facing)
                    speed=2. if pattern=='native_speed2_skip'else 1.;cpu.float_at(TOP+0x78,speed)
                    for i in range(25):cpu.float_at(NODES+i*0x100+0x78,speed)
                    saw_queue=False
                    for update in range(math.ceil(duration/speed)):
                        next_frame=cpu.motion_frame+speed
                        tap=(pattern=='released_after_queue'and next_frame==on)or(pattern=='mash')or(pattern=='outside_only'and next_frame==on-1)or(pattern=='native_speed2_skip'and on<=next_frame<=off)
                        advance(cpu,0x8000 if tap else 0,0x8000 if pattern=='held_only'else 0)
                        saw_queue|=bool(cpu.read(FP+0x17C))
                    want=pattern in('released_after_queue','mash','native_speed2_skip')
                    actual=cpu.status_requests[-1]['action']if cpu.status_requests else None
                    expected=(0xBF if action==0xBE else 0xDC)if want else 0xA
                    if actual!=expected:raise ValueError('Held/release/mash/actual-speed skip behavior differs: '+str((active,actual,expected)))
                    result['input_pattern_rows'].append(dict(**active,actual_native_playback_speed=speed,actual_next_action=actual,queue_requires_fresh_A=True,no_early_Status=True))
                active=dict(group='negative_clock',action=action,facing=facing);cpu=fixture(action,facing);cpu.float_at(O+0x78,-1.);cpu.write(FP+0x17C,1)
                dispatch_callbacks(case,cpu)
                if not cpu.status_requests or cpu.status_requests[-1]['action']!=0xA:raise ValueError('Negative clock must finish without consuming a queued chain')
                result['input_pattern_rows'].append(dict(**active,actual_next_action=0xA,poisoned_queue_did_not_chain=True))
        # Actual SetAir0/1/max behavior and exact neighboring jump bytes.
        for facing in(-1,1):
            for action in(0xE6,0xE9):
                for used in(0,1,case.max_jumps):
                    active=dict(group='box_floor_loss',action=action,facing=facing,used=used);cpu=fixture(action,facing,air=action==0xE9)
                    for off,value in((0x148,used),(0x149,0xA5),(0x14A,0x5A),(0x14B,0xD3)):cpu.write(FP+off,value,1)
                    cpu.run(labels['box_air_'if action==0xE9 else'box_ground_'],a0=O,limit=120000)
                    if cpu.read(FP+0x148,1)!=used:raise ValueError('Own constructor changed/refunded a used jump')
                    cpu.run(labels['box_depart_'],a0=O,limit=120000)
                    if cpu.read(FP+0x148,1)!=max(1,used)or cpu.read(FP+0x14C)!=1 or [cpu.read(FP+off,1)for off in(0x149,0x14A,0x14B)]!=[0xA5,0x5A,0xD3]:raise ValueError('Box floor loss/refund/neighbor-byte guard failed')
                    cpu.run(labels['box_land_'],a0=O,limit=120000)
                    if cpu.read(FP+0x148,1)!=0 or cpu.read(FP+0x14C)!=0:raise ValueError('Genuine native landing did not clear ordinary jump count')
                    result['jump_rows'].append(dict(**active,actual_SetAir_used=max(1,used),genuine_landing_cleared=True,neighbor_bytes_exact=True))
        for action in ACTIONS:
            for mutation in('new_damage_status','foreign_kind','FP_backlink_replaced','GObj_FP_replaced'):
                active=dict(group='stale_ownership',action=action,mutation=mutation);cpu=fixture(action);cpu.write(FP+0x17C,1);cpu.write(FP+0x180,1);cpu.write(FP+0x184,1)
                if mutation=='new_damage_status':cpu.write(FP+0x24,0x28)
                elif mutation=='foreign_kind':cpu.write(FP+8,case.own_id^1)
                elif mutation=='FP_backlink_replaced':cpu.write(FP+4,O+0x400)
                else:cpu.write(O+0x84,FP+0x800)
                before=bytes(cpu.read(FP+i,1)for i in range(0xC00));requests=len(cpu.status_requests)
                for name in('main_','queue_interrupt_','box_depart_','box_land_','box_physics_','box_collision_'):
                    cpu.run(labels[name],a0=O,limit=120000)
                if before!=bytes(cpu.read(FP+i,1)for i in range(0xC00))or len(cpu.status_requests)!=requests:raise ValueError('Stale callback wrote into a foreign/new status')
                result['ownership_rows'].append(dict(**active,all_own_callbacks_leave_oldFP_and_Status_exact=True))
        # Real delegate bytes execute; native renderer is an explicit GPU sink.
        for action in(0xE6,0xE9,0xE4,0xEB,0x28):
            for tick in(0,2,11,12,19,20,29,30,44):
                active=dict(group='held_draw',action=action,tick=tick);cpu=fixture(0xE6);cpu.write(FP+0x24,action);cpu.float_at(O+0x78,tick)
                hand=cpu.read(FP+0x928);original=0x81410000;base=0x81400000;held=base+case.manifest['basketball']['held_display']
                cpu.write(hand+0x50,original);cpu.map(case.model_slot,struct.pack('>I',base));seen=[]
                cpu.traps[0x800F293C]=lambda state:seen.append(state.read(hand+0x50))
                cpu.run(labels['display_'],a0=O,limit=120000)
                release=30 if action in(0xE6,0xE9) else 12 if action==0xE4 else 20 if action==0xEB else 0
                if seen!=[held if 2<=tick<release else original]or cpu.read(hand+0x50)!=original:raise ValueError('New held phase/old pass-dunk delegation/restore differs')
                result['display_rows'].append(dict(**active,actual_native_draw_DL=seen[0],old_hand_DL_restored_synchronously=True))
        for mutation in('FP_backlink','GObj_FP','hand_pointer','hand_DL'):
            active=dict(group='draw_post_service_owner',mutation=mutation);cpu=fixture(0xE6);cpu.float_at(O+0x78,5.)
            hand=cpu.read(FP+0x928);cpu.write(hand+0x50,0x81410000);cpu.map(case.model_slot,struct.pack('>I',0x81400000));after=[]
            def change_owner(state):
                if mutation=='FP_backlink':state.write(FP+4,O+0x400)
                elif mutation=='GObj_FP':state.write(O+0x84,FP+0x800)
                elif mutation=='hand_pointer':state.write(FP+0x928,hand+0x100)
                else:state.write(hand+0x50,0x81420000)
                after.append(len(state.writes))
            cpu.traps[0x800F293C]=change_owner;cpu.run(labels['display_'],a0=O,limit=120000)
            if any(address==hand+0x50 for address,*_ in cpu.writes[after[0]:]):raise ValueError('Draw restoration wrote through a changed owner/hand/DL')
            result['display_rows'].append(dict(**active,no_stale_hand_write_after_actual_delegate_boundary=True))
        if any(sha(ROOT/'extra_characters/Rodman'/n)!=h for n,h in baseline.items())or sha(author['candidate'])!=author['candidate_sha256']:raise ValueError('Prospective native probe changed protected source/package inputs')
        if len(result['body_rows'])!=326:raise ValueError('Every finite source integer at both facings must be observed')
        result.update(pass_all=True,source_sha256=author['candidate_sha256'],strict_audit_sha256=sha(a.audit),runtime_sha256=sha(ROOT/'scripts/rodman/kit_runtime.py'),move_helper_sha256=sha(ROOT/'scripts/rodman/kit_moves.py'),fixture_sha256=sha(ROOT/'scripts/rodman/kit_native_fixture.py'),assembled_sha256=sha(out/'kit-fixture.bin'),rom_sha256=sha(R.CONFIG.rom),symbols_sha256=sha(R.CONFIG.symbols),fighter_id=hex(case.own_id),spheres=spheres,actual_post_SetStatus_callback_stores_before_hook=True,actual_main9D4_before_interrupt9DC=True,accessory9D8_not_repurposed=True,
            boundaries=['Prospective resource selection/DObj-AObj construction and SetStatus/Wait/Idle binding are supplied services, not new compiled File or whole initializer acceptance','Actual ordinary25 reset/load/play/parser, terminal flag event, native callback stores/post-hook dispatch and main-before-interrupt wrapper execute','Independent Jab1 interrupt provider80149E24 is declared unavailable, not contact/input acceptance for that other subsystem','FTParts/GPU cache refresh and stale damage selection are declared services; no visual/collision/GPU/gameplay acceptance','Fresh compiled all-five tables/resources/full contact/optionalSize/ownership/display/reset/heap/boot/portable gates remain required'],live_gameplay_verified=False)
        save();print(json.dumps(dict(pass_all=True,body_rows=len(result['body_rows']),boundary_rows=len(result['queue_boundary_rows']),seams=len(result['sequence_rows']),jump_rows=len(result['jump_rows']))))
    except BaseException:
        result.update(exception=traceback.format_exc(),active_case=active,error_context=None if cpu is None else getattr(cpu,'actual_fault_context',None)or fault_context(cpu,'probe assertion/non-restoring native call'));save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
