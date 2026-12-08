"""Two native DBE0/DD68 entry chains under a declared staged-SetStatus service.

Actual compiled resources/callbacks/events/entry physics and native callback
stores/dispatch execute. GObj/FP/DObjs/250 AObjs are supplied fixture banks;
earlier/later SetStatus bookkeeping, GC/File loading, terrain, full scheduler,
native actor construction, physical8Mi capacity and graphics remain unproved.
"""
import argparse
import math
import os
from pathlib import Path
import struct
import sys
import traceback
from types import SimpleNamespace

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.subzero import entry_low_ready_private_contract_v1 as Q
from scripts.subzero.compiled_entry_low_ready_private_v1 import CapturedEntryLowReady102
from scripts.subzero import probe_run_continuous_parser_v1 as I
from scripts.rodman import kit_native_fixture as N
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.blitz_humanoid.profile import chain,target
from tests.blitz_mips import signed,word_float
C=Q.C
PARAM=I.DESC+0x1000
ROW=I.DESC+0x1100
MOTION=I.DESC+0xF000
READER_SHA='de4b47e07e1c3f134769336e8562523fa785f962c2434d132ac8c57c1964741a'
ALLOCATION_SHA='e57b20ef3846f71d56564fc66c244584d346e817b0741565b9f8083f24624e34'
ENTRY_NAMES={0x8013DBE0:'common_initializer',0x8013DD68:'own_no_car_tail',
    0x8013DF7C:'start_update',0x8013DA94:'end_update',0x8013E008:'native_end_setter'}
FORBIDDEN={0x8013DD14:'Captain_car_arm',0x8010356C:'Captain_car_factory',
    0x800FF590:'dust_factory',0x800092D0:'hidden_DObj_create',0x800D7604:'hidden_FTParts_allocate'}


def need(value,message):
    if not value:raise ValueError(message)


class EntryCpu(I.RunCpu):
    def __init__(self,rom,capacity):
        self.capacity=capacity
        super().__init__(rom,capacity)
        self.watched.update({PARAM:12,ROW:20})
        self.chain_entries={name:0 for name in ENTRY_NAMES.values()}
        self.forbidden_calls=[];self.sound_calls=[];self.last_chain_fetch=None

    def map(self,address,data):
        if address==I.SCRIPT:
            need(len(data)<=self.capacity,'Staged File bytes exceed declared supplied bank')
            data=bytes(data)+bytes(self.capacity-len(data))
        return super().map(address,data)

    def read(self,address,size=4,*,instruction=False):
        value=super().read(address,size,instruction=instruction)
        if instruction:
            if address!=self.last_chain_fetch:
                if address in ENTRY_NAMES:self.chain_entries[ENTRY_NAMES[address]]+=1
                if address in FORBIDDEN:
                    self.forbidden_calls.append(dict(pc=address,kind=FORBIDDEN[address],RA=self.r[31]))
                    raise ValueError('No-car/ordinary entry reached forbidden '+FORBIDDEN[address])
            self.last_chain_fetch=address
        return value

    def run(self,*args,**kwargs):
        self.last_chain_fetch=None
        return super().run(*args,**kwargs)


def bindings(view):
    return {**{r['action']:r for r in view.entry_rows},0xA:view.idle_binding}


def install_motion(cpu,view):
    file=view.rom.word(view.struct+4);entry=view.table[file];raw=bytes(entry.extract('data'))
    internal=chain(raw,entry.tbl);external=chain(raw,entry.res)
    data=bytearray(raw)
    for field in internal:
        destination=target(raw,field)
        need(0<=destination<len(raw),'Actual motion internal pointer escapes its File')
        struct.pack_into('>I',data,field,MOTION+destination)
    changed={i for field in internal for i in range(field,field+4)}
    need(all(data[i]==raw[i]for i in range(len(raw))if i not in changed)
         and all(data[f:f+4]==raw[f:f+4]for f in external),'Motion external/nonpointer bytes changed')
    cpu.map(MOTION,bytes(data))
    return dict(file=file,raw_sha256=C.digest(raw),internal_fields=internal,external_fields=external,
        all_nonpointer_and_external_bytes_exact=True,mapped_sha256=C.digest(data)),bytes(data)


def set_status_service(cpu,view,action_rows,requests):
    """Existing fragment ABI; no host body/link/clock/flag repair on transitions."""
    actor,action=cpu.r[4],cpu.r[5]
    frame,rate=word_float(cpu.r[6]),word_float(cpu.r[7])
    preserve=cpu.read(cpu.r[29]+0x10)
    need(actor==I.O and action in action_rows and frame==0. and rate==1. and preserve==0,
         'Unexpected staged SetStatus request/ABI')
    row=action_rows[action];raw=row['binary'];previous=cpu.read(I.FP+0x24)
    pointers,_=I.FT.pointer_array(raw,I.FT.first_pointer_head(raw))
    need(row['flags']==1 and len(pointers)==26 and all(p is not None for p in pointers[:25]),
         'Exact ordinary body25/compatibility pointer role required')
    saved=(cpu.r.copy(),cpu.f.copy(),cpu.hi,cpu.lo,cpu.condition)
    request=dict(previous=previous,action=action,actual_caller=cpu.r[31],start=frame,rate=rate,
        preserve=preserve,file=row['file'],flags=row['flags'],native_array_indices_read=[])
    requests.append(request)
    original_read=cpu.read;array_reads=set()
    def observed_read(address,*args,**kwargs):
        value=original_read(address,*args,**kwargs)
        if I.ARRAY<=address<I.ARRAY+104 and not kwargs.get('instruction',False):
            array_reads.add((address-I.ARRAY)//4)
        return value
    try:
        cpu.map(I.SCRIPT,raw)
        cpu.map(I.ARRAY,b''.join(struct.pack('>I',0 if p is None else I.SCRIPT+p)for p in pointers))
        cpu.map(PARAM,struct.pack('>3I',row['file'],row['command'],row['flags']))
        cpu.write(I.FP+0x9CC,I.ARRAY);cpu.write(I.FP+0x28,row['index'])
        cpu.r[29]-=0x180;cpu.r[17]=I.FP;cpu.r[11]=action
        need(view.rom.word(0x800E6F9C)==0xAE2B0024,'Actual native status store changed')
        cpu.ordinary(0x800E6F9C)
        cpu.r[17],cpu.r[16]=I.FP,preserve
        cpu.run(0x800E7110,stop_at=0x800E714C,limit=300000)
        cpu.r[24],cpu.r[1]=cpu.read(I.FP+0x191,1),0
        cpu.run(0x800E7240,stop_at=0x800E72C8,limit=300000)
        cpu.r[17]=I.FP;cpu.run(0x800E7178,stop_at=0x800E719C,limit=300000)
        cpu.write(cpu.r[29]+0x24,PARAM)
        cpu.run(0x800E75A8,stop_at=0x800E766C,limit=300000)
        cpu.write(cpu.r[29]+0x84,I.ATTR);cpu.write(cpu.r[29]+0x90,I.O)
        cpu.float_at(cpu.r[29]+0x98,frame);cpu.float_at(cpu.r[29]+0x9C,rate)
        cpu.read=observed_read
        cpu.run(0x800E766C,stop_at=0x800E78A8,limit=500000)
        cpu.read=original_read
        need(array_reads==set(range(25)),'Native ordinary loader must consume exactly25 array entries')
        request['native_array_indices_read']=sorted(array_reads)
        command=row['command']
        cursor=0 if command==0x80000000 else command if command&0x80000000 else MOTION+command
        cpu.write(I.FP+0x86C,cursor);cpu.float_at(I.FP+0x868,rate)
        cpu.run(0x800E0830,a0=I.O,limit=500000)
        # Actual callback stores and actual existing per-character hook call;
        # no callback-result injection or hook-table overwrite.
        cpu.map(ROW,struct.pack('>5I',*row['descriptor_words']))
        cpu.r[17],cpu.r[16]=I.FP,ROW
        need([view.rom.word(pc)for pc in (0x800E7A3C,0x800E7A44,0x800E7A4C,0x800E7A80)]
             ==[0xAE3809D4,0xAE2D09DC,0xAE3909E0,0xAE2909E4],'Native callback store ABI changed')
        cpu.run(0x800E7A30,stop_at=0x800E7AA4,limit=200000)
        request['native_callbacks_before_hook']=[cpu.read(I.FP+off)for off in (0x9D4,0x9DC,0x9E0,0x9E4)]
        need(request['native_callbacks_before_hook']==row['descriptor_words'][1:],'Native callback stores differ')
        cpu.write(cpu.r[29]+0x94,action);cpu.write(cpu.r[29]+0x50,previous)
        cpu.run(0x800E7AA4,stop_at=0x800E7AAC,limit=200000)
        request['native_callbacks_after_hook']=[cpu.read(I.FP+off)for off in (0x9D4,0x9DC,0x9E0,0x9E4)]
        need(request['native_callbacks_after_hook']==row['descriptor_words'][1:],'Existing own hook unexpectedly changed entry/Wait callbacks')
        request['actual_loaded_clock']=cpu.float_at(I.O+0x78)
        need(request['actual_loaded_clock']==0.,'Actual SetStatus resource service did not load native0')
    except BaseException:
        N.remember_fault(cpu,'ordinary entry staged SetStatus before register restore')
        raise
    finally:
        cpu.read=original_read
        cpu.r[:],cpu.f[:],cpu.hi,cpu.lo,cpu.condition=saved


def observe_pose(cpu,profile,tracks,tick,anchor):
    actual=I.body_pose(cpu)
    expected=[unpack_pose(tracks[i].sample(tick))for i in range(25)]
    error=max(abs(a-b)for aa,bb in zip(actual,expected)for a,b in zip(aa,bb))
    need(error<=1e-4 and all(math.isfinite(x)for pose in actual for x in pose),'Body localTRS bound/nonfinite failure')
    accounting=I.graph_and_aobjs(cpu,profile)
    need(cpu.read(I.FP+0x8EC)==0,'No-car ordinary route must not create a TransN')
    I.check_guards(cpu)
    top=[cpu.float_at(I.TOP+off)for off in I.TRS]
    entry=[cpu.float_at(I.FP+0x854+4*i)for i in range(3)]
    need(all(math.isfinite(v)for v in top+entry)and entry==list(anchor),
         'Finite native TopN/saved-entry position required')
    return dict(native_clock=cpu.float_at(I.O+0x78),body_TRS_error=error,
        actual_TopN_TRS=top,actual_entry_position=entry,actual_kinetics=cpu.read(I.FP+0x14C),
        actual_saved_facing=signed(cpu.read(I.FP+0xB1C)),actual_facing=signed(cpu.read(I.FP+0x44)),
        actual_visibility_bytes=[cpu.read(I.FP+0x18C+i,1)for i in range(8)],
        linked_AObjs=sum(r['linked']for r in accounting),active_AObjs=sum(r['active']for r in accounting))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('capture','baseline-capture','compiled-reader','allocation','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args();capture,out=args.capture.resolve(),args.output.resolve()
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1'and not out.exists()
         and out.is_relative_to(capture.parent)and not out.is_relative_to(capture),
         'Sole coordinator lease and fresh sibling report required')
    result=dict(schema='subzero-private102-native-common-no-vehicle-entry-chains-v1',passed=False,chains=[],
        full_SetStatus_GC_File_actor_terrain_scheduler_8Mi_RSP_GPU_or_install_accepted=False)
    view=None;cpu=None;failure=None;protected={}
    try:
        view=CapturedEntryLowReady102(capture,args.baseline_capture)
        need(C.sha(args.compiled_reader)==READER_SHA,'Actual typed102 readback required')
        need(C.sha(args.allocation)==ALLOCATION_SHA,'Actual current102 native request-sizing receipt required')
        allocation=C.read(args.allocation)
        need(allocation['schema']=='subzero-private102-entry-native-FT-size-allocation-requests-v1'
             and allocation['passed']is True and allocation['rom_sha256']==view.build['rom_sha256']
             and allocation['symbols_sha256']==view.build['symbols_sha256']
             and allocation['compiled_reader_sha256']==READER_SHA
             and allocation['all_allocation_guards_intact']is True and allocation['inputs_unchanged']is True,
             'Actual current request-sizing/guards required; no8Mi interpretation')
        protected={str(p.resolve()):C.sha(p)for p in (Path(__file__),Path(Q.__file__),Path(I.__file__),
            Path(I.K.__file__),Path(N.__file__),ROOT/'tests/blitz_mips.py',
            Path(sys.modules[CapturedEntryLowReady102.__module__].__file__),args.compiled_reader,
            args.allocation,capture/'build.json',view.rom_path,view.symbol_path)}
        rom=I.RunRom(view.rom_path);action_rows=bindings(view)
        capacity=max(len(r['binary'])for r in action_rows.values())
        need(capacity<=allocation['motion_heap_bytes'],'Current native request must fit each supplied resource')
        at=rom.word(view.struct+0x60);profile=view.profile
        attrs=view.main[at:at+profile['engine']['attribute_size']]
        descriptor=view.model[profile['descriptor']['high_offset']:profile['descriptor']['high_offset']+25*44]
        player=SimpleNamespace(rom=rom,profile=profile,descriptor=descriptor,labels=view.labels)
        source_tracks={a:decode_tracks(row['binary'],26)for a,row in action_rows.items()}
        need(rom.word(0x8013DBE0)==0x27BDFFC0 and view.no_car_tables['entry_script']==0x8013DD68,
             'Real callable DBE0 and own internal DD68 arm required')
        for facing in (-1,1):
            cpu=EntryCpu(rom,capacity);cpu.map(I.O,bytes(0xF000));cpu.map(I.ATTR,attrs)
            for address,value in ((I.O,0x3E8),(I.O+0x84,I.FP),(I.O+0x74,I.TOP),
                    (I.FP+4,I.O),(I.FP+8,view.fighter_id),(I.FP+0x9C8,I.ATTR),
                    (I.FP+0x44,facing&0xFFFFFFFF),(I.FP+0x78,I.TOP+0x1C),(I.TOP+0x84,0x8100E000)):
                cpu.write(address,value)
            for off in (0x40,0x44,0x48):cpu.float_at(I.TOP+off,struct.unpack_from('>f',attrs)[0])
            cache=[];requests=[];services=[]
            cpu.traps[0x800EB648]=lambda c:cache.append(dict(caller=c.r[31],node=c.r[4]))
            def sound(c):
                c.sound_calls.append(dict(PC=0x800269C0,RA=c.r[31],id=c.r[4]))
                raise ValueError('Quiet no-vehicle entry requested an audio device')
            cpu.traps[0x800269C0]=sound
            def display(c):
                need(c.r[4]==I.O and c.r[5]in(1,9),'Unknown display-link queue service')
                services.append(dict(service='display-link queue IO',caller=c.r[31],link=c.r[5]))
            cpu.traps[0x8000A0D0]=display
            I.K.load_actual_body(player,cpu,view.idle_binding,0,facing)
            motion_record,motion_bytes=install_motion(cpu,view)
            cpu.map(PARAM,bytes(12));cpu.map(ROW,bytes(20))
            command=view.no_car_tables['quiet_command_pointer']
            cpu.map(command,rom.block(command,12))
            cpu.traps[0x800E6F24]=lambda c:set_status_service(c,view,action_rows,requests)
            # Declared pre-initializer inputs only. No host body/physics/flags/
            # clocks/kinetics writes during the continuous chain below.
            anchor=(900.,135.,0.)
            for i,value in enumerate(anchor):cpu.float_at(I.TOP+0x1C+4*i,value)
            cpu.write(I.FP+0xEC,73);cpu.write(I.FP+0x16,9,1)
            chain_result=dict(initial_facing=facing,requests=requests,rows=[],transitions=[],services=services)
            result['active_chain']=chain_result
            cpu.run(0x8013DBE0,a0=I.O,limit=700000)
            need(requests and requests[0]['action']==(0xE0 if facing==1 else 0xE1),'Native initializer chose wrong own start role')
            ticks={}
            for update in range(128):
                action=cpu.read(I.FP+0x24)
                if action==0xA:break
                need(action in range(0xE0,0xE4),'Unknown status in native entry chain')
                tick=ticks.get(action,0)
                row=observe_pose(cpu,profile,source_tracks[action],tick,anchor)
                row.update(update=update,action=action,source_tick=tick)
                need(abs(row['native_clock']-tick)<=1e-5,'Entry continuous native clock differs')
                need(row['actual_facing']==0 and row['actual_saved_facing']==facing
                     and abs(row['actual_TopN_TRS'][1])<=1e-6 and row['actual_kinetics']==1,
                     'Native common-entry saved-facing/yaw/aerial protocol differs')
                chain_result['rows'].append(row)
                cpu.run(0x800E0830,a0=I.O,limit=500000)
                before=observe_pose(cpu,profile,source_tracks[action],tick+1,anchor)
                physics=cpu.read(I.FP+0x9E0)
                need(physics==view.no_car_tables['own_physics_pointer'],'Actual native installed physics differs')
                cpu.run(physics,a0=I.O,limit=100000)
                position=[cpu.float_at(I.TOP+0x1C+4*i)for i in range(3)]
                need(position==list(anchor),'Own actual entry physics failed saved-position anchor')
                N.dispatch_callbacks(player,cpu)
                new=cpu.read(I.FP+0x24)
                if new!=action:
                    chain_result['transitions'].append(dict(update_after=update+1,old=action,new=new,
                        actual_terminal_before_native_update=before))
                else:ticks[action]=tick+1
                need(I.raw(cpu,MOTION,len(motion_bytes))==motion_bytes,'Native events changed supplied motion bytes')
            expected=[0xE0,0xE2,0xA]if facing==1 else[0xE1,0xE3,0xA]
            need([r['action']for r in requests]==expected and cpu.read(I.FP+0x24)==0xA,
                 'Exact native start/end/Wait requests required')
            need([(r['old'],r['new'])for r in chain_result['transitions']]==list(zip(expected,expected[1:])),
                 'Exact ordered native transitions required')
            need(cpu.read(I.FP+0x198)==1 and signed(cpu.read(I.FP+0x44))==facing
                 and cpu.read(I.FP+0xEC)==73 and cpu.read(I.FP+0x8EC)==0
                 and cpu.read(I.FP+0x14C)==0
                 and abs(cpu.float_at(I.TOP+0x34)-facing*math.pi/2)<=2e-6,
                 'Natural ordinary Wait did not restore facing/floor/hidden cleanup')
            entry_counts=dict(cpu.chain_entries);suffix=[]
            for tick in range(1,9):
                cpu.run(0x800E0830,a0=I.O,limit=500000)
                N.dispatch_callbacks(player,cpu)
                need(cpu.read(I.FP+0x24)==0xA and len(requests)==3,'Neutral native Wait unexpectedly reentered status')
                suffix.append(observe_pose(cpu,profile,source_tracks[0xA],tick,anchor))
            need(cpu.chain_entries==entry_counts and not cpu.forbidden_calls and not cpu.sound_calls,
                 'Entry callbacks/car/audio repeated after real native Wait callback replacement')
            need(entry_counts['common_initializer']==1 and entry_counts['own_no_car_tail']==1,
                 'Exactly one genuine common initializer/own no-car arm required')
            need(cpu.entry_counts['native_reset_fragment']==1+len(requests),
                 'Expected initial control load plus one native load per actual status request')
            chain_result.update(passed=True,native_entry_counts=entry_counts,neutral_Wait_suffix=suffix,
                native_player_reset_entries=cpu.entry_counts,
                car_or_audio_or_dust_calls=[],exact_motion_relocation=motion_record,
                graphics_cache_service=cache,all_supplied_bank_guards_intact=True,
                actual_callback_fields_after_Wait=[cpu.read(I.FP+off)for off in (0x9D4,0x9DC,0x9E0,0x9E4)])
            result['chains'].append(chain_result)
        result.pop('active_chain',None)
        result.update(passed=True,ROM_sha256=view.build['rom_sha256'],symbols_sha256=view.build['symbols_sha256'],
            source102_manifest_sha256=view.build['source_manifest_sha256'],compiled_reader_sha256=READER_SHA,
            allocation_receipt_sha256=C.sha(args.allocation),actual_two_facing_native_chains=True,
            max_body_TRS_error=max(row['body_TRS_error']for c in result['chains']for row in c['rows']),
            declared_context='Supplied ordinary25 DObjs/250 linked AObjs and Man-like FP;input process omitted/neutral fields',
            SetStatus_boundary='Resource/status service; real status store, flags fragments, selector/reset/load, callback stores and own hook; earlier/later bookkeeping omitted',
            update_order='actual player/events, installed owned physics, native main/interrupt dispatch fragment;not whole GC scheduler',
            native_sizing_boundary='Request-only prior native sizing; mapped supplied banks are not an8Mi reserve',
            no_car_no_B4B5_no_dust_confirmed=True,ordinary25_no_TransN=True)
    except BaseException as error:
        failure=error;result['error']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc())
        if cpu is not None:
            result['first_fault']=getattr(cpu,'actual_fault_context',None)or N.fault_context(cpu,'native no-vehicle chain')
            result['actual_entries_at_failure']=cpu.chain_entries
    finally:
        try:
            result['protected_readset_RAW']=protected
            result['inputs_unchanged']=bool(protected)and all(C.sha(Path(p))==h for p,h in protected.items())
            result['captured_packages_unchanged']=view is not None and(
                Q.guard(view.package)['RAW']==view.build['source_inputs_sha256']
                and C.inventory(view.processed)==view.build['processed_inputs_sha256'])
            need(result['inputs_unchanged']and result['captured_packages_unchanged'],'Native entry probe changed an input')
        except BaseException as error:
            result['passed']=False;result['protection_error']=repr(error)
            if failure is None:failure=error
        out.parent.mkdir(parents=True,exist_ok=True)
        with out.open('xb')as stream:stream.write(C.encode(result))
    if failure is not None:raise failure
    print(C.encode(dict(passed=True,chains=2,max_body_TRS=result['max_body_TRS_error'],actor_GPU_or_install=False)).decode())


if __name__=='__main__':main()
