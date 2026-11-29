"""First measured own source61 native ordinary resource prefix; no entry ABI."""
import argparse,json,os,struct,sys,time,traceback,unittest
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.drmundo import arrival_resource_contract_v1 as F
M,D,R=F.M,F.D,F.R


class Case(unittest.TestCase):
    actor_size=M.MundoMotionsCompiledTests.actor_size
    label=M.MundoMotionsCompiledTests.label
    old=M.MundoMotionsCompiledTests.old
    script=M.MundoMotionsCompiledTests.script
    record=M.MundoMotionsCompiledTests.record

    def binding(self,slot):
        record=[self.rom.word(self.record(0xA)+4*i)for i in range(5)];index=record[0]>>22
        array=self.rom.word(self.struct+0x64);file,command,flags=[self.rom.word(array+12*index+4*i)for i in range(3)]
        self.assertEqual((index,file,command,flags),(4,self.files['IDLE'],0x6C,1))
        if slot in F.SLOTS:
            return dict(index=index,flags=1,command=0x80000000,binary=(F.SOURCE/'animations'/(slot+'.bin')).read_bytes(),
                unbound_source_slot=slot,actual_existing_status_context=0xA,actual_compiled_resource=False)
        self.assertEqual(slot,'IDLE');binary=bytes(self.table[file].extract('data'))
        self.assertEqual(binary,(self.package/'animations/IDLE.bin').read_bytes())
        return dict(index=index,file=file,command=command,flags=flags,binary=binary)

    def load(self,c):
        saved=c.r.copy(),c.f.copy(),c.hi,c.lo,c.condition;original_read=c.read;indices=set()
        def observe(address,*args,**kwargs):
            value=original_read(address,*args,**kwargs)
            if M.ARRAY<=address<M.ARRAY+26*4 and not kwargs.get('instruction',False):indices.add((address-M.ARRAY)//4)
            return value
        try:
            c.r[29]-=0x100;c.r[17]=M.FP;c.write(c.r[29]+0x84,M.ATTR);c.write(c.r[29]+0x90,M.O)
            c.write(c.r[29]+0x98,0);c.float_at(c.r[29]+0x9C,.25);c.r[11]=0xA
            c.ordinary(0x800E6F9C);c.read=observe
            c.run(0x800E766C,stop_at=0x800E780C,limit=120000);c.read=original_read
            self.assertEqual(indices,set(range(25)),'Actual ordinary25 consumption; heavy26 remains unconsumed')
            self.assertEqual({c.read(M.AOBJS+(i*10+t)*0x24+5,1)for i in range(25)for t in range(10)},{0},
                'All250 preallocated AObjs must be cleared by actual native loader')
            c.write(M.FP+0x86C,0);c.float_at(M.FP+0x868,.25)
            c.run(0x800E0830,a0=M.O,limit=120000)
            self.last_load=dict(native_array_indices_read=sorted(indices),all250_actual_kinds_cleared=True,
                motion_flags=1,actual_status_context=0xA,start=0.,speed=.25,source26_heavy25_NONNULL_unconsumed=True,
                command_NONE_unbound_parameter_service=True,loader_tail_after_E780C_not_claimed=True)
        except BaseException:
            if self.fault is None:self.fault=F.fault_context(c,'Own arrival resource native fault BEFORE caller register restore')
            raise
        finally:c.read=original_read;c.r[:],c.f[:],c.hi,c.lo,c.condition=saved

    def observe(self,c):
        run=c.run
        def guarded(*args,**kwargs):
            try:return run(*args,**kwargs)
            except BaseException:
                if self.fault is None:self.fault=F.fault_context(c,'Own arrival native sequential fault BEFORE restore')
                raise
        c.run=guarded

    def pose(self,c,slot,quarter,top):
        rows=[];maximum=0.
        self.assertEqual([c.read(M.TOP+o)for o in M.TRS],top)
        self.assertEqual(c.read(M.TOP+0x74),0xFF7FFFFF)
        self.assertEqual([c.read(M.FP+0x8E8+g*4)for g in(1,2,3,29)],[0]*4,'No created TransN/Root2/hidden/heavy node in ordinary resource scope')
        self.assertEqual(c.read(M.FP+0x198),1);self.assertEqual(c.read(M.FP+0x24),0xA)
        self.assertEqual(c.read(M.FP+0x86C),0,'No borrowed inherited entry event stream')
        for i in range(25):
            node=c.read(M.FP+0x8E8+(i+4)*4);self.assertEqual(node,M.NODES+i*0x100)
            expected=F.unpack_pose(self.decoded[slot][i].sample(quarter/4));actual=[c.float_at(node+o)for o in M.TRS]
            error=max(abs(a-b)for a,b in zip(actual,expected));maximum=max(maximum,error)
            self.assertEqual(c.float_at(node+0x7C),quarter/4);self.assertEqual(c.read(node+0x78),0x3E800000)
            rows.append(dict(game=i+4,node=node,actual=actual,expected=list(expected),maximum_scalar_error=error,
                cursor=c.read(node+0x70),wait_word=c.read(node+0x74),frame_word=c.read(node+0x7C),AObj_head=c.read(node+0x6C)))
        self.assertLessEqual(maximum,1e-4,'Unchanged own ordinary native body scalar bound')
        return dict(slot=slot,quarter=quarter,tick=quarter/4,roles=rows,maximum_scalar_error=maximum,
            actual_GObj_clock=c.float_at(M.O+0x78),actual_status_context=0xA,actual_ordinary_flags=1)


def prepare(case):
    build=F.read(F.S.CURRENT/'build.json');rom=Path(build['rom']);labels=Path(build['symbols'])
    F.need(rom.parent.resolve()==F.S.CURRENT.resolve()==labels.parent.resolve()and F.sha(rom)==F.ROM_SHA and
           F.sha(labels)==F.SYMBOL_SHA,'Own immutable265 ROM/labels only')
    M.CONFIG=SimpleNamespace(rom=rom,symbols=labels)
    M.MundoMotionsCompiledTests.setUpClass.__func__(type(case));case.rom=F.ArrivalRom(rom);F.code_guard(case.rom)
    case.assertEqual(case.package.resolve(),(F.S.CURRENT/'source-inputs').resolve())
    case.assertEqual(case.own_id,int(build['fighter_id'],16),'Actual dynamic own captured fighter ID')
    case.tuning={**case.tuning,**{slot:dict(action=0xA)for slot in F.SLOTS}};case.fault=None
    profile=case.profile
    fighter=F.MF.load(case.package/'main.bin',case.package/'character.bin',profile['donor']['main']['table_head'],
        profile['donor']['main']['resource_head'],profile['donor']['character']['table_head'])
    case.assertEqual(F.FT.joint_order(fighter,1),list(range(4,29)))
    case.decoded={}
    for slot in F.SLOTS:
        raw=(F.SOURCE/'animations'/(slot+'.bin')).read_bytes();unused,case.decoded[slot]=F.packet(raw,F.SLOTS[slot]['duration'])
    return dict(actual_fighter_id=case.own_id,actual_rom_sha256=F.ROM_SHA,actual_symbols_sha256=F.SYMBOL_SHA,
        actual_status_context=0xA,actual_ordinary_flags=1,native_order=list(range(4,29)),
        inherited_E0_E3_flags40000008_not_loaded=True,source26_heavy25_NONNULL_not_native_consumed=True,
        retained_Idle_command_6C_is_not_claimed_executed_or_quiet=True,
        direct_Wait_reset_held_for_retained_command_and_lifecycle_dependency_audit=True)


def main():
    F.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole lease only')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--readiness',type=Path,required=True)
    p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args();ready=F.read(a.readiness);F.frozen(ready)
    baseline,author,audit,profile=F.authority()
    F.need(ready['actual_native_resource_prefix']is None,'Fresh unbound prefix only')
    F.need(not a.output_dir.exists()and not any(a.output_dir.resolve()==v.resolve()or v.resolve()in a.output_dir.resolve().parents
        for v in(F.SOURCE,F.S.PACKAGE,F.S.CURRENT)),'Fresh prefix output preserves current/source/capture');a.output_dir.mkdir(parents=True)
    r=dict(schema='drmundo-source61-unbound-ordinary-native-resource-prefix-v1',completed=False,pass_prefix_only=False,
        cases=[],pose_rows=0,selected_rows=[],ordinary_updates=0,cold_seconds=[],ordinary_update_seconds=[],
        actual_full_native_timeout=None,actual_world_hurt_Size_physics_File_GPU_or_entry_lifecycle=None,actual_Wait_reset=None)
    output=a.output_dir/'native-arrival-resource-prefix.json';archive=a.output_dir/'resource-poses.jsonl';case=None;c=None;start=time.perf_counter()
    def save():F.write(output,r)
    try:
        case=Case();case.fault=None;r['mapping_contract']=prepare(case);maximum=0.
        for slot,config in F.SLOTS.items():
            for facing in(-1,1):
                r['active_case']=dict(slot=slot,facing=facing,phase='cold bounded own actor/native reset/load');save()
                t=time.perf_counter();c=M.ordinary(case,slot,facing);case.observe(c);case.load(c);r['cold_seconds'].append(time.perf_counter()-t)
                top=[c.read(M.TOP+off)for off in M.TRS];record=dict(slot=slot,facing=facing,load=case.last_load,poses=0)
                r['cases'].append(record)
                with archive.open('a',encoding='utf-8',newline='\n')as stream:
                    for q in range(config['prefix_quarter']+1):
                        r['active_case'].update(quarter=q,phase='ordinary sequential native player'if q else'first actual loaded pose')
                        if q:
                            t=time.perf_counter();c.run(0x800E07D4,a0=M.O,limit=120000);r['ordinary_update_seconds'].append(time.perf_counter()-t);r['ordinary_updates']+=1
                        row=case.pose(c,slot,q,top);row['facing']=facing
                        maximum=max(maximum,row['maximum_scalar_error']);stream.write(json.dumps(row,allow_nan=False,separators=(',',':'))+'\n')
                        r['pose_rows']+=1;record['poses']+=1
                        if q in config['selected']:r['selected_rows'].append(dict(slot=slot,facing=facing,tick=q/4,maximum_scalar_error=row['maximum_scalar_error']))
                        if q%16==0:save()
                save()
        F.need((len(r['cases']),r['pose_rows'],r['ordinary_updates'],len(r['selected_rows']))==(4,276,272,20),'Complete actual same-helper first prefix counts')
        F.need(F.S.baseline265()==baseline,'Old59/58/current265/captured265 exact');F.frozen(ready)
        r.update(completed=True,pass_prefix_only=True,maximum_scalar_error=maximum,role_observations=6900,
            helper_sha256=F.sha(__file__),contract_sha256=F.sha(F.__file__),readiness_sha256=F.sha(a.readiness),
            source61_author_sha256=F.AUTHOR_SHA,source61_strict482_sha256=F.AUDIT_SHA,pose_archive_sha256=F.sha(archive),seconds=time.perf_counter()-start,
            no_pose_cache_AObj_or_head_restoration_between_updates=True,no_new_source_or_current_or_shared_file_writes=True)
        save()
    except BaseException:
        r['exception']=traceback.format_exc()
        if case is not None:r['pre_restore_native_fault_context']=case.fault
        if c is not None:r['last_native_PC']=hex(c.pc)
        save();raise


if __name__=='__main__':main()
