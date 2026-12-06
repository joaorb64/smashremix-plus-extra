"""Named BASS-invocation correction to the preserved old-guard witness.

Runs the existing guard to its real outer-display call boundary, then stops
before display. No missing helper, mode, TRS, flag, light or native result is
supplied. This proves a guard incompatibility, never a drawing positive.
"""
import argparse,hashlib,json,os,struct,subprocess,sys,time,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.godzilla import probe_atomic_float32_native_pair_v1 as P
from scripts.godzilla import render_visibility_runtime as V
from scripts.godzilla import constructor_loader_fixture as F
from scripts.godzilla.constructor_fixture_v3 import O,FP,CHARACTER
from scripts.rodman.kit_native_fixture import fault_context,remember_fault

NATIVE_DISPLAY=0x800F293C
CODE=0x81600000
PAIR=ROOT/'artifacts/godzilla/coherent-breath-Float32-native-pair-v1/native-flags8-pair.json'
PAIR_SHA='d588884d3ff0b41642e7e7beccf7aa9762cac855fb851a0cf828c81df50c1320'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def need(ok,msg):
    if not ok:raise ValueError(msg)
def raw_actor(c,pools):
    return dict(attributes=c.read(FP+0x9C8),callback=c.read(O+0x2C),nodes={g:dict(node=bytes(c.read(p+i,1)for i in range(0x88)).hex(),parts=bytes(c.read(c.read(p+0x84)+i,1)for i in range(0xE0)).hex())for g,p in F.pointers(c,pools).items()})
def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing root sole heavy lease required')
    p=argparse.ArgumentParser();p.add_argument('--readiness',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args();ready=read(a.readiness)
    for group in ('helper_sha256','actual_input_RAW_sha256'):
        for name,h in ready[group].items():need(sha(ROOT/name)==h,'Current guard-witness input changed '+name)
    need(sha(PAIR)==PAIR_SHA,'Exact actual native negative retained')
    out=a.output_dir.resolve();need(not out.exists()and out.is_relative_to(ROOT/'artifacts/godzilla'),'Fresh own guard-witness output required');out.mkdir(parents=True)
    result=dict(schema='godzilla-actual-flags8-old-visibility-guard-witness-v2',completed=False,cases=[],new_render_or_geometry_or_functional_positive=None,no_native_display_result_supplied=True)
    def save():(out/'guard-witness.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
    c=None;started=time.monotonic()
    try:
        parent=read(ROOT/ready['actual_parent_readiness_path']);encoded,fighter,requests,resources,desc,policy=P.prerequisites(parent)
        record=encoded['packets']['GROUND'];binary=(ROOT/record['path']).read_bytes();rom=P.N.NativeRom(ROOT/parent['actual_native_prefix_subjects']['ROM']['path']);P.N.verify_native_literals(rom)
        need(sha(ROOT/parent['actual_native_prefix_subjects']['ROM']['path'])==parent['actual_native_prefix_subjects']['ROM']['sha256'],'Exact own prototype engine ROM')
        full_pairs=[CHARACTER+j.dl for j in fighter.details['hi']['joints']];parents=[j.parent for j in fighter.details['hi']['joints']]
        hook=rom.word(0x800F24B0);need(hook>>26==3 and rom.word(0x800F24B4)==0,'Actual Skeleton.asm DrawAll hook words')
        hook_address=((0x800F24B4)&0xF0000000)|((hook&0x3FFFFFF)<<2)
        # Preload addresses are unreachable in this guard-only negative. Use
        # genuine pair addresses as inert non-dereferenced arguments, and fail
        # if any actor mutation/selected-table path occurs. No preload result
        # or companion model is supplied or accepted by this witness.
        raw=V.assembly(parents,full_pairs,full_pairs,hook_address)
        include=Path(os.path.relpath(ROOT/'smashremix/assembler/N64.inc',out)).as_posix()
        asm=(f'arch n64.cpu\nendian msb\ninclude "{include}"\nscope Character {{\n scope id {{\n  constant GODZILLA(0x35)\n }}\n}}\norigin 0\nbase 0x{CODE:X}\n').encode()+raw+b'\ndw GodzillaVisibility.display_\n'
        path=out/'old-guard.asm';path.write_bytes(asm);binpath=out/'old-guard.bin'
        with (out/'bass.stdout.log').open('w')as stdout,(out/'bass.stderr.log').open('w')as stderr:
            done=subprocess.run([str(ROOT/'smashremix/assembler/bass.exe'),'-o',str(binpath),str(path)],cwd=ROOT,stdout=stdout,stderr=stderr,timeout=30,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        need(done.returncode==0,'Old guard assembly failed; retain logs');data=binpath.read_bytes();entry=struct.unpack_from('>I',data,len(data)-4)[0]
        for detail in (1,2):
            result['active_detail']=detail;save();c,pools,anims,info=P.N.install(rom,fighter,desc,fighter.char,detail,binary,record['internal_head'],8,policy=policy,requests=requests,resources=resources)
            ps=F.pointers(c,pools);need(9 not in ps and 31 not in ps and all(g in ps for g in range(4,36)if g not in(9,31)),'Real flags8 helper domain changed')
            c.map(CODE,data);before=raw_actor(c,pools);reads=[];original_read=c.read;armed=False
            def observe(address,*args,**kwargs):
                value=original_read(address,*args,**kwargs)
                if armed and not kwargs.get('instruction',False)and address in(FP+0x90C,FP+0x964):reads.append(dict(address=hex(address),word=value,pc=hex(c.pc)))
                return value
            c.read=observe;need(NATIVE_DISPLAY not in c.traps,'Actual display boundary must not be a result trap')
            armed=True
            try:c.run(entry,a0=O,stop_at=NATIVE_DISPLAY,limit=1000000)
            except BaseException:remember_fault(c,'Old visibility guard before any caller cleanup');raise
            finally:armed=False
            after=raw_actor(c,pools)
            need(c.pc==NATIVE_DISPLAY and c.r[4]==O,'Actual guard must reach original native display ABI boundary')
            need(any(r['address']=='0x8100190c'and r['word']==0 for r in reads),'Actual first absent game9 pointer was not read')
            need(before==after,'Guard must fall back before any actor TRS/DL/flag/attribute/cache mutation')
            result['cases'].append(dict(detail=detail,actual_present_games=sorted(ps),actual_missing_helpers=[9,31],actual_guard_pointer_reads=reads,actual_stop_pc=hex(c.pc),actual_display_argument=hex(c.r[4]),actual_return_address=hex(c.r[31]),actor_and_original_callback_bytes_unchanged=True,preload_or_companion_not_used=True,actual_native_constructor_loader_first_player_executed=True,actual_outer_display_draw_lighting_or_RSP_executed=False,actual_program_NULL_semantics_unchanged=True,constructor_observation=info))
            save()
        result.update(completed=True,actual_negative_pair_sha256=PAIR_SHA,old_runtime_sha256=sha(V.__file__),old_guard_assembled_sha256=sha(binpath),helper_sha256=sha(__file__),seconds=time.monotonic()-started,accepted_scope='Old full32 visibility guard rejects both actual allocated flags8 graphs. No source/native geometry, draw, lighting or functional acceptance.')
        save()
    except BaseException:
        result['exception']=traceback.format_exc()
        if c is not None:result['first_fault_before_restore']=getattr(c,'actual_fault_context',fault_context(c,'visibility guard witness'))
        save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8');raise
if __name__=='__main__':main()
