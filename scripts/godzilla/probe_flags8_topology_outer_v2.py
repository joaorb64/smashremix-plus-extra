"""Actual topology guard and genuine unsupported outer-display boundary.

The complete proposed wrapper is assembled, but execution stops at its exact
read-only guard-complete label BEFORE attribute/preload/TRS mutation. Full
pairs serve only as inert preload arguments; no preload implementation earns
credit. A separate untrapped800F293C call then measures the actual missing
outer context. This is not a draw, lighting, cache or geometry positive.
"""
import argparse,copy,hashlib,json,os,struct,subprocess,sys,time,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.godzilla import probe_actual_visibility_guard_v2 as G
from scripts.godzilla import render_visibility_flags8_v2 as V
from scripts.godzilla.constructor_fixture_v3 import O,FP,CHARACTER
from scripts.rodman.kit_native_fixture import fault_context,remember_fault

CODE=0x81600000
OUTER_WORDS={0x800F293C:0x27BDFEB8,0x800F2968:0x8C9E0084,
    0x800F296C:0x08147C18,0x800F2974:0x8FCE09C8,0x800F297C:0xA26F0000,
    0x800F2980:0x3C018013,0x800F2984:0xA02012F1,
    0x8051F060:0x3C0E8052,0x8051F064:0x8DCEF05C,0x8051F068:0x11C0001D,
    0x8051F0E0:0x3C138013,0x8051F0E4:0x0803CA5D,0x8051F0E8:0x267312F0}

sha,read,need=G.sha,G.read,G.need


def controls(graph,parents,targets):
    """The same nine saved-record corruptions; no CPU or native credit."""
    rows=[]
    def reject(name,g,t=targets):
        try:V.validate_saved_graph(g,parents,t)
        except (ValueError,KeyError) as e:rows.append(dict(name=name,rejected=True,error=str(e)));return
        raise ValueError('Required data corruption accepted: '+name)
    x=copy.deepcopy(graph);del x['nodes']['6'];reject('missing_required_game6',x)
    x=copy.deepcopy(graph);x['nodes']['9']=copy.deepcopy(x['nodes']['10']);reject('invented_optional_game9',x)
    x=copy.deepcopy(graph);x['nodes']['33']['parent']=4;reject('alias33_reparented_to4',x)
    x=copy.deepcopy(graph);x['nodes']['32']['prev']=None;reject('alias32_lost_real_previous_sibling',x)
    x=copy.deepcopy(graph);x['nodes']['33']['AObjs']=[{'fake':True}];reject('NULL_alias_has_AObj',x)
    x=copy.deepcopy(graph);x['motion_flags']=0x40000008;reject('unmeasured_TransN_flag_class',x)
    x=copy.deepcopy(graph);x['nodes']['09']=copy.deepcopy(x['nodes']['10']);reject('noncanonical_game09',x)
    reject('absent_helper_contains_DL',graph,{9:(1234,None),31:(None,None)})
    reject('relative_target_zero_is_not_NULL',graph,{9:(0,None),31:(None,None)})
    return rows


def assemble(raw,out):
    include=Path(os.path.relpath(ROOT/'smashremix/assembler/N64.inc',out)).as_posix()
    header=f'arch n64.cpu\nendian msb\ninclude "{include}"\nscope Character {{\n scope id {{\n  constant GODZILLA(0x35)\n }}\n}}\norigin 0\nbase 0x{CODE:X}\n'
    source=out/'flags8-guard.asm';binary=out/'flags8-guard.bin'
    source.write_bytes(header.encode()+raw+b'\ndw GodzillaVisibility.display_\ndw GodzillaVisibility.display_.guards_complete_\n')
    with (out/'bass.stdout.log').open('w') as stdout,(out/'bass.stderr.log').open('w') as stderr:
        run=subprocess.run([str(ROOT/'smashremix/assembler/bass.exe'),'-o',str(binary),str(source)],cwd=ROOT,
            stdout=stdout,stderr=stderr,timeout=30,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    need(run.returncode==0,'Named flags8 assembly failed; retain actual BASS logs')
    data=binary.read_bytes();entry,boundary=struct.unpack_from('>II',data,len(data)-8)
    need(CODE<=entry<boundary<CODE+len(data)-8,'Exact assembled read-only guard boundary')
    return data,entry,boundary


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole heavy lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--readiness',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args()
    ready=read(a.readiness)
    for group in ('helper_sha256','actual_input_RAW_sha256'):
        for name,h in ready[group].items():need(sha(ROOT/name)==h,'Frozen topology/outer input changed '+name)
    out=a.output_dir.resolve();need(not out.exists() and out.is_relative_to(ROOT/'artifacts/godzilla'),'Fresh own output required');out.mkdir(parents=True)
    result=dict(schema='godzilla-flags8-topology-real-outer-boundary-v2',completed=False,cases=[],
        actual_outer_draw_or_lighting_accepted=False,actual_preload_implementation_or_selection_executed=False,
        new_geometry_or_functional_or_GPU_positive=None)
    def save():(out/'topology-outer.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
    c=None;started=time.monotonic()
    try:
        need(sha(G.PAIR)==G.PAIR_SHA,'Preserve exact native world-geometry negative')
        pair=read(G.PAIR);parent=read(ROOT/ready['actual_parent_readiness_path'])
        encoded,fighter,requests,resources,desc,policy=G.P.prerequisites(parent)
        record=encoded['packets']['GROUND'];binary=(ROOT/record['path']).read_bytes()
        rom=G.P.N.NativeRom(ROOT/parent['actual_native_prefix_subjects']['ROM']['path']);G.P.N.verify_native_literals(rom)
        need(all(rom.word(address)==word for address,word in OUTER_WORDS.items()),'Exact captured outer/DKMode prologue words required')
        # LUI8052 + signed F05C =8051F05C, not8052F05C. Read captured
        # normal-mode initialization; never write/reseed it to force a path.
        need(rom.word(0x8051F05C)==0,'Captured DKMode normal initializer changed')
        joints=fighter.details['hi']['joints'];parents=[j.parent for j in joints]
        targets={game:tuple(fighter.char_int.get(joints[game-4].dl+phase*4) for phase in (0,1)) for game in (9,31)}
        need(targets=={9:(None,None),31:(None,None)},'Actual absent helper pair pointers must be genuinely NULL/NULL')
        result['saved_data_controls']=controls(pair['cases'][0]['state_before_points']['graph'],parents,targets)
        for case in pair['cases']:V.validate_saved_graph(case['state_before_points']['graph'],parents,targets)
        full=[CHARACTER+j.dl for j in joints]
        hook=rom.word(0x800F24B0);need(hook>>26==3 and rom.word(0x800F24B4)==0,'Actual Skeleton.asm mode-hook ABI words')
        target=(0x800F24B4&0xF0000000)|((hook&0x3FFFFFF)<<2)
        data,entry,boundary=assemble(V.assembly(parents,full,full,target,pair_targets=targets),out)
        result['assembled_guard_sha256']=hashlib.sha256(data).hexdigest();save()
        for detail in (1,2):
            c,pools,anims,info=G.P.N.install(rom,fighter,desc,fighter.char,detail,binary,record['internal_head'],8,policy=policy,requests=requests,resources=resources)
            ps=G.F.pointers(c,pools);need(set(ps)==set(V.topology(parents)),'Actual exact flags8 pointer ownership changed')
            c.map(CODE,data);before=G.raw_actor(c,pools)
            try:c.run(entry,a0=O,stop_at=boundary,limit=1000000)
            except BaseException:remember_fault(c,'Flags8 complete guard before caller restore');raise
            need(c.pc==boundary and c.read(c.r[29]+0x30)==0,'All guards must pass before the first mutation marker')
            need(G.raw_actor(c,pools)==before,'All node/parts/attributes/callback bytes must remain exact at guard boundary')
            guard_sp=c.r[29]
            need(all(c.read(guard_sp+V.NODE+i*4)==0 for i in V.ABSENT),'Only absent helper bookkeeping is zero')
            need(all(c.read(guard_sp+V.NODE+(g-4)*4)==ps[g] for g in ps if g>=4),'Every real body-node slot must retain actual allocated address')
            need(0x800F293C not in c.traps,'Outer display may not be trapped or substituted')
            need(c.region(0x801312F0,2) is None,'Do not invent scene light/fog BSS in partial constructor fixture')
            row=dict(detail=detail,actual_guard_complete=True,actual_present_games=sorted(ps),
                actual_absent_empty_leaves=[9,31],actor_bytes_before_after_exact=True,guard_boundary=hex(boundary),
                actual_preload_or_alias_mutation_executed=False,constructor=info,
                outer_service_traps=[hex(v) for v in sorted(c.traps)])
            result['cases'].append(row);save()
            # Balance only our stopped wrapper's synthetic call frame. No
            # actor data/cache/head/pose/flags or native result is restored.
            # The outer is then a genuine independent ABI call on that actor.
            c.r[29]=guard_sp+V.FRAME
            try:
                c.run(0x800F293C,a0=O,limit=300000)
            except AssertionError as e:
                remember_fault(c,'Genuine native outer before unsupported context and any cleanup')
                row['first_outer_fault_before_restore']=getattr(c,'actual_fault_context',fault_context(c,'native outer'))
                row['actual_outer_fault']=dict(pc=hex(c.pc),message=str(e),operation='unmapped write')
                need(c.pc==0x800F297C and str(e)=='Write outside fixture memory at 0x801312f0',
                    'Unexpected genuine outer dependency; retain first fault for exact diagnosis')
                row['measured_unsupported_boundary']='Native sky-fog alpha byte store requires real scene-owned801312F0/F1 BSS and full scene/camera/light initialization.'
                row['actual_outer_returned']=False
            else:raise ValueError('Partial actor unexpectedly completed real outer; investigate rather than credit draw')
            save()
        result.update(completed=True,seconds=time.monotonic()-started,
            old_runtime_sha256=sha(G.V.__file__),new_runtime_sha256=sha(V.__file__),helper_sha256=sha(__file__),
            actual_native_geometry_negative_sha256=G.PAIR_SHA,
            accepted_scope='Exact flags8 read-only topology guard and measured real outer context boundary only; no preload, draw or geometry acceptance.')
        save()
    except BaseException as error:
        result['exception']=traceback.format_exc();failed=getattr(error,'actual_constructor_cpu',c)
        if failed is not None:result['first_fault_before_restore']=getattr(failed,'actual_fault_context',fault_context(failed,'topology/outer probe'))
        save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8');raise
if __name__=='__main__':main()
