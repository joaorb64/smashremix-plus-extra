"""V3 compiled pointer guards plus actual status callback installation controls.

This assembles only the private module and runs its actual MIPS guards. It
constructs no fighter, executes no native scene and proves no attack behavior.
Root must run it through the existing sole lease; there is no nested wrapper.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import traceback

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.boris.stage_jab_blend_private_v2 import inventory,safe,need,sha,load,encode
from scripts.humanoid.animation import decode_tracks,unpack_pose
from tests.blitz_mips import Mips,symbols,STACK,STOP

ACTOR,FP,TOP,NODES,PROCESS=0x80200000,0x80201000,0x80202000,0x80203000,0x80207000
BASE=0x80400000
TRS=(0x30,0x34,0x38,0x1C,0x20,0x24,0x40,0x44,0x48)


class FlatRom:
    def __init__(self,raw):self.data=raw
    def block(self,at,n):
        if not BASE<=at<=BASE+len(self.data)-n:raise ValueError('Unmapped guard-unit input: '+hex(at))
        return self.data[at-BASE:at-BASE+n]
    def word(self,at):return int.from_bytes(self.block(at,4),'big')


def put(q,at,values):
    for i,v in enumerate(values):q.write(at+4*i,v)


def fixture(raw,labels,package,state=0,status=0xBF):
    q=Mips(FlatRom(raw));q.map(BASE,raw);q.map(ACTOR,bytes(0x10000));q.map(0x80046A60,PROCESS.to_bytes(4,'big'))
    profile=load(package/'profile.json');joints=profile['joints'];nodes=[NODES+0x100*i for i in range(25)]
    q.write(ACTOR+0x84,FP);q.write(ACTOR+0x74,TOP);q.write(ACTOR+0x78,0x40000000)
    q.write(FP+4,ACTOR);q.write(FP+8,80);q.write(FP+0xD,0,1);q.write(FP+0x24,status);q.write(FP+0x198,1)
    q.write(FP+0x9C8,0x80208000);q.write(PROCESS+0x18,ACTOR);q.write(TOP+0x10,nodes[0]);q.write(TOP+0x78,0x3F800000)
    put(q,FP+0x8F8,nodes+[0])
    children={None:[0]}
    for i in range(25):children.setdefault(i,[])
    for i in range(1,25):children[joints[i]['parent']].append(i)
    tracks=decode_tracks((package/'animations/JAB2.bin').read_bytes(),26)
    pose=[]
    for i,node in enumerate(nodes):
        siblings=children[joints[i]['parent']];k=siblings.index(i)
        q.write(node+4,ACTOR);q.write(node+0x14,TOP if joints[i]['parent']is None else nodes[joints[i]['parent']])
        q.write(node+0x10,nodes[children[i][0]]if children[i]else 0)
        q.write(node+8,nodes[siblings[k+1]]if k+1<len(siblings)else 0)
        q.write(node+0xC,nodes[siblings[k-1]]if k else 0)
        q.write(node+0x78,0x3F800000);q.write(node+0x7C,0x40000000);q.write(node+0x74,0x40000000)
        values=[int.from_bytes(struct.pack('>f',x),'big')for x in unpack_pose(tracks[i].sample(0))];pose+=values
        for off,v in zip(TRS,values):q.write(node+off,v)
    record=labels['BorisJabBlend.records'];owner=STACK+0x80;tag=17
    put(q,record,[state,ACTOR,FP,0,0xBE,0xBF,0x40000000,9,PROCESS,owner,0,tag,TOP,0x80208000,0,1])
    put(q,record+0x40,nodes);put(q,record+0xA4,pose);put(q,owner+0x20,[tag,ACTOR])
    q.writes=[];q.reads=[]
    return q,record,nodes


def memory(q,at,n):
    data,off=q.region(at,n);return bytes(data[off:off+n])


def one(raw,labels,package,name,entry,mutation,expected=0,state=0,mode=0,argument=None):
    q,record,nodes=fixture(raw,labels,package,state)
    mutation(q,record,nodes)
    before_record=memory(q,record,0x430);before_pose=[memory(q,n+off,4)for n in nodes for off in TRS]
    before_clock=q.read(ACTOR+0x78);q.writes=[];q.reads=[]
    q.r[4:8]=[ACTOR,FP,record,mode]
    if entry=='record_':q.r[4]=FP
    if entry=='on_status_':q.r[4:7]=[FP,0xBF,0xBE]
    if entry=='invoke_':q.r[4:7]=[ACTOR,labels['BorisGuard.baseline_'],0xBF]
    if argument is not None:q.r[4]=argument
    q.run(labels['BorisJabBlend.'+entry],limit=120000)
    need(q.pc==STOP,'Actual compiled predicate did not return')
    if expected is not None:need(q.r[2]==expected,'Compiled predicate result differs: '+name)
    need([memory(q,n+off,4)for n in nodes for off in TRS]==before_pose
         and q.read(ACTOR+0x78)==before_clock,'Guard test altered visible fixture pose or clock')
    if name.startswith(('ARMED_','foreign_','stale_','unknown_')):
        need(memory(q,record,0x430)==before_record,'Non-owned/busy row was modified: '+name)
    if '_capture_'in name:
        need(memory(q,record,0x430)==before_record,'Rejected capture partially changed its snapshot: '+name)
    if name.startswith('unknown_'):
        need(q.read(FP+0xA0C)==labels['BorisGuard.unknown_']and q.read(labels['BorisGuard.counter'])==1,
             'Unknown callback/baseline return was not preserved')
    return dict(case=name,entry=entry,returned=True,result=q.r[2],pose_clock_unchanged=True,
        record_unchanged=memory(q,record,0x430)==before_record,data_reads=len(q.reads),native_writes=len(q.writes))



def callback_install(raw,labels,package,name,status,previous):
    q,record,nodes=fixture(raw,labels,package,state=0,status=status)
    initial_update,initial_interrupt=0x80001000,0x80002000
    q.write(FP+0x9D4,initial_update);q.write(FP+0x9DC,initial_interrupt)
    before_FP=memory(q,FP,0xB40);before_record=memory(q,record,0x430)
    before_pose=[memory(q,n+off,4) for n in nodes for off in TRS]
    clock=q.read(ACTOR+0x78);q.writes=[];q.reads=[]
    expected_update={0xBE:'jab1_update_',0xBF:'jab2_update_',0xDC:'jab3_update_'}
    expected_interrupt={0xBE:'jab1_interrupt_',0xBF:'jab2_interrupt_'}
    update=labels['BorisJabBlend.'+expected_update[status]] if status in expected_update else initial_update
    interrupt=labels['BorisJabBlend.'+expected_interrupt[status]] if status in expected_interrupt else initial_interrupt
    q.r[4:7]=[FP,status,previous];sp=q.r[29]
    q.run(labels['BorisJabBlend.on_status_'],limit=120000)
    actual=[q.read(FP+off) for off in(0x9D4,0x9DC)]
    need(q.pc==STOP and q.r[29]==sp,'Compiled on_status callback installation did not return')
    need(actual==[update,interrupt],'Compiled update/interrupt callback fields differ: '+name)
    expected=bytearray(before_FP)
    struct.pack_into('>I',expected,0x9D4,update);struct.pack_into('>I',expected,0x9DC,interrupt)
    need(memory(q,FP,len(expected))==expected,'Callback selection modified another FP field: '+name)
    need(memory(q,record,0x430)==before_record and
         [memory(q,n+off,4) for n in nodes for off in TRS]==before_pose and q.read(ACTOR+0x78)==clock,
         'Callback selection altered record/body/clock: '+name)
    for at,n in q.writes:
        need(STACK-0x1000<=at and at+n<=STACK+0x100 or n==4 and at in(FP+0x9D4,FP+0x9DC),
             'Callback selection wrote outside declared stack/callback outputs: '+name)
    return dict(case=name,entry='on_status_',status=status,previous_status=previous,returned=True,
        actual_update=actual[0],expected_update=update,actual_interrupt=actual[1],expected_interrupt=interrupt,
        complete_FP_except_declared_callbacks_unchanged=True,record_unchanged=True,pose_clock_unchanged=True,
        synthetic_inputs_only=True,native_writes=len(q.writes),data_reads=len(q.reads))


def main():
    ap=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in('stage','output','previous-negative','prior-guards'):ap.add_argument('--'+name,type=Path,required=True)
    a=ap.parse_args();need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root sole lease required')
    stage,out=safe(a.stage),safe(a.output);proof=load(stage/'stage.json');package=stage/'package'
    need(sha(a.previous_negative)=='1b99d41c7db3dc6aa77d99b1e718a521de189fd35c7031e4d9441c212c5fd859', 'Exact retained V1 include refusal required')
    need(sha(a.prior_guards)=='e30febced7bfe318080211e84d651373a253ff7cdceee817c899971199362ab3',
         'Exact retained stage5 Micro48 pass required; its scope is synthetic only')
    prior=load(a.prior_guards)
    need(prior['passed'] is True and prior['cases_count']==48 and prior['synthetic_controls_only'] is True,
         'Whole original Micro48 receipt required')
    need(proof['passed']is True and inventory(package)==proof['private131_RAW'],'Exact private stage131 required')
    need(not out.exists()and out.is_relative_to(ROOT/'artifacts/boris')and not out.is_relative_to(stage),
         'Fresh separate guard-unit output required')
    protected=dict(proof['consumed_inputs_RAW']);protected.update({str(stage/'stage.json'):sha(stage/'stage.json'),
        str(Path(__file__)):sha(Path(__file__)),str(ROOT/'tests/blitz_mips.py'):sha(ROOT/'tests/blitz_mips.py'),
        str(a.previous_negative):sha(a.previous_negative),str(a.prior_guards):sha(a.prior_guards),
        str(ROOT/'smashremix/assembler/N64.inc'):sha(ROOT/'smashremix/assembler/N64.inc'),
        str(ROOT/'smashremix/assembler/bass.exe'):sha(ROOT/'smashremix/assembler/bass.exe')})
    need(all(sha(p)==h for p,h in protected.items()),'Current consumed source differs from stage')
    out.mkdir(parents=True);failure=None
    report=dict(schema='boris-compiled-private-synthetic-guard-and-callback-inputs-v3',passed=False,cases=[],
        declared_synthetic_memory_inputs=True,native_fighter_scene_attack_or_gameplay_accepted=False,
        consumed_RAW=protected,stage_sha256=sha(stage/'stage.json'),
        prior_stage5_micro48_sha256=sha(a.prior_guards),expected_cases=52)
    try:
        include=lambda p:Path(os.path.relpath(p,out)).as_posix()
        source='\n'.join(['arch n64.cpu','endian msb','include "'+include(ROOT/'smashremix/assembler/N64.inc')+'"',
            'origin 0','base 0x80400000','scope Character {',' scope id {','  constant BORIS(80)',' }','}',
            'scope BorisMelee {',' constant jab2_main_(0x8014E824)',' constant jab3_main_(0x8014E8B4)','}',
            'include "'+include(package/'jab_blend_data.asm')+'"',
            'include "'+include(package/'BorisJabBlend.asm')+'"',
            'scope BorisGuard {',' baseline_:','  li t0, counter','  lw t1, 0(t0)','  addiu t1, t1, 1',
            '  sw t1, 0(t0)','  li v0, 0x12345678','  jr ra','  nop',' unknown_:','  jr ra','  nop',
            ' align(4)',' counter:',' dw 0','}',''])
        (out/'guard.asm').write_text(source,newline='')
        argv=[str(ROOT/'smashremix/assembler/bass.exe'),'-o',str(out/'guard.bin'),str(out/'guard.asm'),'-sym',str(out/'symbols.log')]
        with(out/'assemble.stdout.log').open('wb')as so,(out/'assemble.stderr.log').open('wb')as se:
            result=subprocess.run(argv,cwd=ROOT,stdout=so,stderr=se,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        need(result.returncode==0,'Standalone predicate assembly failed; retain logs')
        raw=(out/'guard.bin').read_bytes();labels=symbols(out/'symbols.log')
        add=lambda *v,**kw:report['cases'].append(one(raw,labels,package,*v,**kw))
        add('valid_tree','validate_',lambda q,r,n:None,1)
        add('valid_saved_nodes','validate_',lambda q,r,n:None,1,2,1)
        for label,bad in(('NULL',0),('unaligned',NODES+2),('outside',0x80800000)):
            def actual(q,r,n,bad=bad):q.write(FP+0x8F8,bad);q.write(TOP+0x10,bad)
            def top(q,r,n,bad=bad):q.write(ACTOR+0x74,bad)
            def cached(q,r,n,bad=bad):q.write(r+0x40,bad)
            def cachedtop(q,r,n,bad=bad):q.write(r+0x30,bad)
            for name,entry,mut,state,mode in(('current_node','validate_',actual,0,0),('current_node_prime','prime_',actual,0,0),
                    ('current_node_capture','capture_',actual,1,0),('current_top','validate_',top,0,0),
                    ('current_top_prime','prime_',top,0,0),('current_top_capture','capture_',top,1,0),
                    ('cached_node','validate_',cached,2,1)):
                add(name+'_'+label,entry,mut,0 if entry=='validate_'else None,state,mode)
            add('cached_top_'+label,'on_status_',cachedtop,None,2)
            add('cached_node_consumption_'+label,'on_status_',cached,None,2)
            for entry in('actor_','record_','capture_','prime_','on_status_'):
                add('bad_argument_'+entry+label,entry,lambda q,r,n:None,
                    0 if entry in('actor_','record_')else None,argument=bad)
        add('ARMED_row_retained','on_status_',lambda q,r,n:None,None,1)
        add('foreign_actor_row_retained','on_status_',lambda q,r,n:q.write(r+4,ACTOR+0x100),None,2)
        add('stale_cookie_row_retained','on_status_',lambda q,r,n:q.write(r+0x2C,99),None,2)
        def unknown(q,r,n):
            q.write(FP+0x24,0xBE);q.write(FP+0xA0C,labels['BorisGuard.unknown_'])
            for off in range(0,0x430,4):q.write(r+off,0)
        add('unknown_A0C_baseline_preserved','invoke_',unknown,0x12345678)
        for name,status,previous in(('JAB1_update_and_interrupt_installed',0xBE,0xA),
                ('JAB2_update_and_interrupt_installed',0xBF,0xBE),
                ('JAB3_update_installed_interrupt_preserved',0xDC,0xBF),
                ('Wait_callbacks_preserved',0xA,0xDC)):
            report['cases'].append(callback_install(raw,labels,package,name,status,previous))
        need(len(report['cases'])==52,'Exact original48 plus4 compiled callback cases required')
        report.update(passed=True,compiled_guard_sha256=sha(out/'guard.bin'),cases_count=len(report['cases']),
            synthetic_controls_only=True,full_private_build_or_real_actor_qualified=False)
    except BaseException as e:failure=e;report.update(error=repr(e),traceback=traceback.format_exc())
    finally:
        protections=dict(stage_unchanged=inventory(package)==proof['private131_RAW'],
            consumed_inputs_unchanged=all(sha(p)==h for p,h in protected.items()))
        report.update(protections=protections,passed=report['passed']and all(protections.values()))
        with(out/'guards.json').open('xb')as f:f.write(encode(report))
    print(json.dumps(dict(output=str(out/'guards.json'),SHA=sha(out/'guards.json'),passed=report['passed'])))
    if failure:raise failure
    need(report['passed'],'Compiled predicate unit controls refused')


if __name__=='__main__':main()
