"""Unbound complete resource scalar cycles plus bounded seam/EOF suffix; no native world proof."""
import argparse,hashlib,json,os,struct,sys,time,traceback
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from scripts.achilles import ground_native_resource_context_v1 as C
from scripts.rodman.kit_native_fixture import KitRom,KitMips,O,FP,TOP,ATTR,NODES,AOBJS,ARRAY,SCRIPT,TRS,body_pose,fault_context,remember_fault
from scripts.rodman.kit_compiled_fixture import load_actual_body
from scripts.blitz_humanoid.animation import unpack_pose

QUIET=0x81600000
PRIMARY=ROOT/'artifacts/scorpion/research/objanim.c'
PRIMARY_SHA='eddedabd7aaffb4090e01fe0edcfac77f4262f42b91a3fe8faeddae2e3356dde'
SPEED_RANGE=(0x8000BAA0,0x8000BB4C)
SPEED_SHA='47f1d798902c317cbc8106b930711b6100397ce74679084c92e9d2a80b29deea'
SPEED_WORDS={0x8000BAA0:0x8C820010,0x8000BACC:0x8C820014,0x8000BB04:0x27BDFFD8,
    0x8000BB14:0x8C900074,0x8000BB18:0x4485A000,0x8000BB24:0xE6140078,
    0x8000BB28:0x0C002EA8,0x8000BB44:0x03E00008,0x8000BB48:0x27BD0028}


class GroundRom(KitRom):
    @staticmethod
    def offset(address):
        if SPEED_RANGE[0]<=address<SPEED_RANGE[1]:return address-0x7FFFF400
        if 0x800D5E80<=address<0x800D5E84:return address-0x80084620
        return KitRom.offset(address)


class GroundMips(KitMips):
    def run(self,*args,**kwargs):
        try:return super().run(*args,**kwargs)
        except BaseException:
            remember_fault(self,'Achilles ground resource prefix before caller register restoration: '+getattr(self,'prefix_phase','unknown'))
            raise


def write(path,value):path.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n',encoding='utf-8')


def main():
    C.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole resource lease required')
    parser=argparse.ArgumentParser();parser.add_argument('--readiness',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();ready=C.read(args.readiness);C.verify_frozen(ready)
    C.need(ready['schema']=='achilles-ground7-full-resource-cycle-ready-v1'and
        ready['actual_full_resource_cycle']is None and ready['operational_timeout_seconds']==3600,
        'Fresh full-resource readiness and explicit operational cap only')
    parent=ROOT/'artifacts/achilles/ground-native-resource-prefix-A1-ABI-ready-v3/readiness.json'
    prefix_path=ROOT/'artifacts/achilles/ground-native-resource-prefix-A1-ABI-v3-result/native-resource-prefix.json'
    prefix_sha='97dbfa27075a051b905e865d4a7b5eabf498bac48930c8e81660711f834777d5'
    C.need(C.sha(parent)=='3a616b44f307add2dfd9f795d0481fcde71b86155a548400800232647b3748af'and C.sha(prefix_path)==prefix_sha,
        'Actual unchanged first prefix and its current104/3852 authority required')
    review_subject=ready['prefix_root_review'];review_sha=review_subject['sha256']
    C.need(isinstance(review_sha,str)and len(review_sha)==64,'Held until actual root prefix review literal')
    review_path=ROOT/review_subject['path'];C.need(C.sha(review_path)==review_sha,'Actual prefix root review changed')
    review=C.read(review_path);prefix=C.read(prefix_path)
    C.need(review['schema']=='achilles-root-ground-resource-prefix-review-v1'and
        review['actual_prefix_sha256']==prefix_sha and review['actual_readiness_sha256']==C.sha(parent)and
        review['actual_probe_sha256']==C.sha(ROOT/'scripts/achilles/probe_ground_native_resource_prefix_v2.py')and
        (review['selected_rows'],review['intermediate_checks'],review['ordinary_updates'])==(60,276,248)and
        review['maximum_scalar_error']==0. and review['all104_helpers3852_input_keys_and_archives_current_exact']and
        review['actual_helper_exit']==0 and review['actual_helper_wall_seconds']==120.2 and
        review['accepted_for_full_resource_scalar_cycles_preparation_only']and
        not review['constructor_world_cache_Size_File_install_GPU_or_gameplay_accepted']and
        prefix['pass_resource_prefix']and (len(prefix['rows']),len(prefix['intermediate_rows']))==(60,276),
        'Actual prefix root authority permits resource-only continuation, never constructor/world credit')
    out=args.output.resolve();C.need(not out.exists()and out!=C.PACKAGE and C.PACKAGE not in out.parents and
        out!=C.EXPORT and C.EXPORT not in out.parents,'Fresh isolated native prefix output required');out.mkdir(parents=True)
    result=dict(schema='achilles-unbound-ground7-full-resource-cycles-v1',pass_full_resource_cycle=False,rows=[],intermediate_rows=[],boundary_rows=[],timings=[],ordinary_update_timings=[],
        actual_full1319_native=False,actual_full1319_resource_scalar_per_facing=False,actual_constructor_or_FTParts_cache_or_primary_world_or_hurt_or_Size_or_global_movement=False,
        actual_finite_END_or_native_Wait=False,new_File_or_bindings_or_install_or_GPU=False)
    cpu=None
    def save():write(out/'native-resource-cycles.json',result)
    try:
        case=C.actual_context();case.rom=GroundRom(C.CAPTURE/'Achilles-charge-shield.z64')
        C.need(C.sha(PRIMARY)==PRIMARY_SHA and all(case.rom.word(pc)==word for pc,word in SPEED_WORDS.items()),
            'Actual primary and own ROM native speed/tree words changed')
        C.need(case.rom.word(0x800D5E80)==0xFF7FFFFF and
             case.rom.data[0x51860:0x51864]==bytes.fromhex('ff7fffff'),
             'Exact captured ovl0 ANIM_NULL literal required, never generic wrong-segment zero')
        lo,hi=SPEED_RANGE;raw=case.rom.data[lo-0x7FFFF400:hi-0x7FFFF400]
        C.need(case.rom.block(lo,hi-lo)==raw and hashlib.sha256(raw).hexdigest()==SPEED_SHA and
             [int.from_bytes(raw[i:i+4],'big')for i in range(0,len(raw),4)if int.from_bytes(raw[i:i+4],'big')>>26==3]==[0x0C002EA8],
             'Only actual resident tree/speed text closure may be mapped')
        result.update(actual_prefix_sha256=prefix_sha,actual_prefix_root_sha256=review_sha,
            estimated_operational_cap_seconds=3600,cap_is_not_a_proven_per_update_or_worst_case_bound=True,
            actual_context=case.proof,processing=case.processing,
            resource_proofs={slot:r['proof']for slot,r in case.resources.items()},
            native_speed_mapping=dict(start=hex(lo),end_exclusive=hex(hi),sha256=SPEED_SHA,primary_sha256=PRIMARY_SHA),
            exact_ANIM_NULL_literal=dict(address='0x800D5E80',ROM_offset='0x51860',word='0xFF7FFFFF'),
            services=['Exact25 DObj/AObj/resource/descriptor construction via unchanged existing loader helper',
                      'Native FTParts/GPU cache invalidation is an explicit no-GPU service',
                      'Unbound local flags1 source resources and private zero-word quiet END; inherited events/callbacks are not executed'],
            pending=['Real constructor/setup/animation-lock tail and native FTParts cache/matrix handling',
                     'Actual primary native world points/geometry/hurt/Size/global movement',
                     'Real finite main-to-Wait/own Idle lifecycle and complete second LOOP cycles',
                     'Input/physics/terrain/native clock speed choice/File/heap/install/repeat/GPU/manual gameplay'])
        def fixture(resource,facing,scope):
            nonlocal cpu
            cpu=GroundMips(case.rom);cpu.prefix_phase=scope+' cold allocation';cpu.map(O,bytes(0x10000));cpu.map(ATTR,case.attributes);cpu.map(QUIET,bytes(4))
            cpu.write(O+0x84,FP);cpu.write(O+0x74,TOP);cpu.write(FP+4,O);cpu.write(FP+8,case.own);cpu.write(FP+0x9C8,ATTR)
            cpu.write(FP+0x44,facing&0xFFFFFFFF);cpu.write(FP+0x8E8,TOP);cpu.write(FP+0x78,TOP+0x1C);cpu.write(TOP+0x84,0x8100E000)
            cpu.traps[0x800EB648]=lambda state:None
            start=time.perf_counter();cpu.prefix_phase=scope+' actual native reset/load/frame0'
            load_actual_body(case,cpu,resource,QUIET,facing)
            result['timings'].append(dict(scope=scope,stage='cold_native_reset_load_player0',seconds=time.perf_counter()-start))
            C.need(not any(pc in cpu.traps for pc in(0x800E07D4,0x800E0830,0x800E766C,0x8000BB04,0x8000BFE8,0x8013E1C8)),
                'No native loader/parser/player/speed/Wait result trap may be supplied')
            return cpu
        def sample(resource,slot,facing,scope,quarter,selected):
            tick=quarter/4;expected=[unpack_pose(resource['tracks'][i].sample(tick))for i in range(25)]
            actual=body_pose(cpu);error=max(abs(a-b)for values,reference in zip(actual,expected)for a,b in zip(values,reference))
            row=dict(scope=scope,slot=slot,facing=facing,quarter=quarter,tick=tick,maximum_25x9_scalar_error=error,
                actual_GObj_clock=cpu.float_at(O+0x78),native_motion_flags=cpu.read(FP+0x198),native_action=cpu.read(FP+0x24),
                actual_DObj_clocks=[cpu.float_at(NODES+i*0x100+0x7C)for i in range(25)],
                actual_DObj_speed_words=[cpu.read(NODES+i*0x100+0x78)for i in range(25)],
                actual_TOP_yaw_word=cpu.read(TOP+0x34),compatibility_pointer_supplied_to_native=cpu.read(ARRAY+25*4),
                actual_event_pointer_after_private_END=cpu.read(FP+0x86C))
            result['intermediate_rows'].append(row)
            if selected:
                result['rows'].append(dict(**row,actual_body25x9=actual,expected_packet25x9=expected))
            if quarter>resource['duration']*4:
                result['boundary_rows'].append(dict(**row,actual_body25x9=actual,expected_packet25x9=expected))
            result['active_row']=row
            # Keep every row in memory; bounded checkpoints avoid quadratic JSON I/O.
            # Any exception/final completion writes the entire retained result.
            if len(result['intermediate_rows'])%64==0:save()
            C.need(error<=1e-4,'Actual ordinary native prefix body scalar error: '+str((slot,facing,scope,tick,error)))
            C.need(cpu.read(FP+0x198)==1 and cpu.read(FP+0x24)==resource['action']and cpu.read(FP+0x28)==resource['index']and
                cpu.read(FP+0x86C)==0 and cpu.read(QUIET)==0 and not any(cpu.read(FP+0x294+i*0xC4)for i in range(4)),
                'Actual local resource/action/index/quiet fixture invariants changed')
            C.need(cpu.read(ARRAY+25*4)==0 and all(cpu.read(FP+0x8E8+i*4)==0 for i in(1,2,3,29)),
                'Native ordinary25 fixture must not create hidden/compatibility DObjs')
            if scope.startswith('sequential'):
                C.need(all(cpu.read(NODES+i*0x100+0x78)==0x3E800000 for i in range(25)),
                    'Actual native tree speed setter must retain all25 quarter speeds')
            # GObj/per-node clocks are recorded without inventing a clock rule
            # for static/unused tracks. Actual scalar parity owns this scope.
        for facing in(1,-1):
            for slot,resource in case.resources.items():
                scope='cold:'+slot+':'+str(facing);fixture(resource,facing,scope);sample(resource,slot,facing,scope,0,True)
                scope='sequential:'+slot+':'+str(facing);fixture(resource,facing,scope)
                cpu.prefix_phase=scope+' actual native gcSetAnimSpeed';start=time.perf_counter()
                cpu.r[5]=0x3E800000  # gcSetAnimSpeed Float32 speed bits in ABI register A1
                cpu.run(0x8000BB04,a0=O,limit=120000)
                result['timings'].append(dict(scope=scope,stage='actual_native_quarter_speed',seconds=time.perf_counter()-start))
                end_quarter=4*resource['duration'];suffix_updates=4 if resource['loop']else 8
                selected=set(range(end_quarter+1))
                sample(resource,slot,facing,scope,0,True);elapsed=0.
                for quarter in range(1,end_quarter+suffix_updates+1):
                    cpu.prefix_phase=scope+' ordinary quarter '+str(quarter);start=time.perf_counter()
                    cpu.run(0x800E07D4,a0=O,limit=160000);seconds=time.perf_counter()-start;elapsed+=seconds
                    result['ordinary_update_timings'].append(dict(slot=slot,facing=facing,quarter=quarter,seconds=seconds))
                    sample(resource,slot,facing,scope,quarter,quarter in selected)
                result['timings'].append(dict(scope=scope,stage='ordinary_sequential_player',updates=end_quarter+suffix_updates,seconds=elapsed))
                save()
        C.need(len(result['rows'])==2652 and len(result['intermediate_rows'])==2732 and
            len(result['boundary_rows'])==80 and len(result['ordinary_update_timings'])==2704 and
            sum(r.get('updates',0)for r in result['timings'])==2704,
            'Full2638 first-cycle+14 cold rows/80 suffix/2732 checks/2704 updates required')
        C.need(sum(4*r['duration']+1 for r in case.resources.values())==1319,
            'All seven original source periods required without shortening')
        C.need(C.inventory(C.PACKAGE)==case.canonical86,'Native prefix changed complete current86')
        C.verify_frozen(ready)
        result.update(pass_full_resource_cycle=True,selected_rows=2652,ordinary_updates=2704,intermediate_checks=2732,
            first_cycle_rows=2638,cold_frame0_rows=14,boundary_rows_count=80,
            actual_full1319_resource_scalar_per_facing=True,actual_complete_second_LOOP_cycle=False,
            local_finite_EOF_hold_not_native_Wait=True,loop_suffix_four_quarters_per_facing=True,
            no_reload_cache_reset_pose_or_program_injection_between_ordinary_updates=True,
            actual_new_full1319_world_budget=None,finite_END_Wait_scope='Only finite resource EOF held for two animation ticks; real main/Wait/own Idle remains unexecuted',
            actual_resource_fixture_parameters_not_public_bindings=True,helper_sha256=C.sha(__file__))
        save()
    except BaseException:
        result['exception']=traceback.format_exc()
        if cpu is not None:result['first_fault_before_restore']=getattr(cpu,'actual_fault_context',fault_context(cpu,'Achilles unbound ground resource prefix'))
        save();raise


if __name__=='__main__':main()
