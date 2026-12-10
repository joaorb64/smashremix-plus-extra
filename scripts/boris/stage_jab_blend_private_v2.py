"""V2 callback-store correction; private stage only, no assembler/native execution.

Canonical source129 and all scene/model/82 animation bytes stay exact.
The two overlays only include the new module and extend the existing late hook.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import struct
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.boris.captured_jab_subject_v2 import inventory,safe,need,sha,load
from scripts.humanoid.animation import decode_tracks,unpack_pose

PRIME='d914df0a9680cf01168209925016be5add82168d244933bd50ea16a1cf5dbcba'
BASE='2ad2f991d4353381eb292c575a0c7d2ed35b5906556631eea970b99908681f31'
OVERLAYS={'main.asm','BorisMelee.asm'}
ADDITIONS={'BorisJabBlend.asm','jab_blend_data.asm'}


def encode(value):return (json.dumps(value,indent=2)+'\n').encode()


def word(x):return struct.unpack('>I',struct.pack('>f',x))[0]


def data_source(package):
    profile=load(package/'profile.json');joints=profile['joints']
    need(len(joints)==26 and [i for i,j in enumerate(joints)if j['setup']]==list(range(25)),
         'Exact selected25+inactive-heavy source rig required')
    children={None:[0]}
    for i in range(25):children.setdefault(i,[])
    for i in range(1,25):children[joints[i]['parent']].append(i)
    offset=lambda i:0 if i is None else 0x8F8+4*i
    lines=['// Generated only from unchanged current Boris profile/packets.',
        'scope BorisJabBlendData {','    align(4)','    LINK_OFFSETS:',
        '    dw 0x10, 0x8, 0xC','    TRS_OFFSETS:',
        '    dw 0x30, 0x34, 0x38, 0x1C, 0x20, 0x24, 0x40, 0x44, 0x48',
        '    TREE:']
    tree=[]
    for i in range(25):
        parent=joints[i]['parent'];siblings=children[parent];k=siblings.index(i)
        row=[offset(parent),offset(children[i][0]if children[i]else None),
             offset(siblings[k+1]if k+1<len(siblings)else None),offset(siblings[k-1]if k else None)]
        tree.append(row);lines.append('    dw '+', '.join(hex(v)for v in row))
    receipts={}
    for slot,tick in(('JAB2',4),('JAB3',5)):
        raw=(package/'animations'/f'{slot}.bin').read_bytes();tracks=decode_tracks(raw,26)
        target=[unpack_pose(tracks[i].sample(tick))for i in range(25)]
        payload=b''.join(struct.pack('>II9f',joints[i]['kind_depth'],0,*v[3:6],*v[:3],*v[6:9])for i,v in enumerate(target))
        need(len(payload)==1100 and all(v[6:]==(1.,1.,1.)for v in target),'Complete locked-unit target descriptors required')
        lines+=['    constant '+slot+'_BYTES('+str(len(raw))+')','    align(4)','    '+slot+'_TARGET:']
        for at in range(0,len(payload),44):
            words=struct.unpack('>11I',payload[at:at+44])
            lines.append('    dw '+', '.join('0x%08X'%v for v in words))
        lines+=['    '+slot+'_TARGET_END:','    if '+slot+'_TARGET_END - '+slot+'_TARGET != 1100 {',
                '        error "Private Boris target descriptor domain differs"','    }']
        receipts[slot]=dict(clock=tick,packet_bytes=len(raw),packet_sha256=hashlib.sha256(raw).hexdigest(),
            descriptor_bytes=len(payload),descriptor_sha256=hashlib.sha256(payload).hexdigest())
    lines+=['}','']
    return '\n'.join(lines).encode(),dict(tree=tree,targets=receipts)


def overlays(package):
    out={}
    raw=(package/'main.asm').read_bytes();nl=b'\r\n'if b'\r\n'in raw else b'\n'
    marker=b'include "./BorisMelee.asm"'+nl
    need(raw.count(marker)==1,'Exact original owned module include required')
    out['main.asm']=raw.replace(marker,b'include "./jab_blend_data.asm"'+nl+b'include "./BorisJabBlend.asm"'+nl+marker)
    raw=(package/'BorisMelee.asm').read_bytes();nl=b'\r\n'if b'\r\n'in raw else b'\n'
    marker=nl.join([b'        _end:',b'        lw      ra, 0x14(sp)',b'        jr      ra',b'        addiu   sp, sp, 0x20'])
    need(raw.count(marker)==1,'Exact original on_action_changed epilogue required')
    inserted=nl.join([b'        _end:',b'        lw      a0, 0x18(sp)',b'        lw      a1, 0x1C(sp)',
        b'        lw      a2, 0x10(sp)',b'        jal     BorisJabBlend.on_status_',b'        nop',
        b'        lw      ra, 0x14(sp)',b'        jr      ra',b'        addiu   sp, sp, 0x20'])
    out['BorisMelee.asm']=raw.replace(marker,inserted)
    return out


def static_controls(runtime):
    need('OS.patch_start'not in runtime and 'gcAddGObjProcess'not in runtime,
         'Trial may not introduce a shared patch or process')
    instructions=[]
    for number,line in enumerate(runtime.splitlines(),1):
        text=line.split('//')[0].strip()
        if text and not text.endswith(':')and not text.startswith(('scope','constant','if','error','}')):
            instructions.append((number,text))
    branches={'b','beq','bne','bnez','beqz','bgtz','bgez','bltz','blez','j','jr','jal','jalr','bc1t','bc1f'}
    reject={'_no','_fail','_end','_cancel','_callbacks','_call','_return'}
    rejecting=0
    for (a,x),(b,y)in zip(instructions,instructions[1:]):
        if x.split()[0]in branches:
            need(y.split()[0]not in branches|{'li'},'Unsafe control/pseudo instruction in delay slot: '+str((a,b)))
            target=x.split(',')[-1].split()[-1]
            if target in reject and x.split()[0]not in('jal','jalr','jr'):
                rejecting+=1
                need(y=='nop','Rejecting branch may execute only NOP in delay slot: '+str((a,b)))
    need('scope capture_'in runtime and 'scope handoff_'in runtime and 'scope clear_'in runtime,
         'Complete declared lifetime functions required')
    need('scope _rate_fallback'not in runtime and '_rate_fallback:'in runtime and '_missed_fallback:'in runtime,
         'Explicit private rate/missed-clock observation boundaries required')
    need('bne t0, t1, _callbacks\n        nop\n' in runtime[runtime.index('scope on_status_'):],
         'Non-CAPTURED rows must bypass cancellation')
    for jab in (1,2):
        expected=f'li t0, jab{jab}_interrupt_\n        sw t0, 0x9DC(s0)\n        b _end\n        nop'
        need(expected in runtime,'Required interrupt store must execute before the safe branch delay')
    return dict(callback_stores_before_branch=True,no_shared_patches=True,no_added_processes=True,delay_slots_checked=len(instructions),
        rejecting_branches_with_only_NOP_delay=rejecting,
        unknown_callback_branch_present_only=True,assembler_not_executed=True,native_acceptance=False)


def main():
    ap=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in('package','baseline-native','priming','output'):ap.add_argument('--'+name,type=Path,required=True)
    a=ap.parse_args();package=safe(a.package);out=safe(a.output)
    need(not out.exists()and out.is_relative_to(ROOT/'artifacts/boris')
         and not out.is_relative_to(package)and not package.is_relative_to(out),'Fresh disjoint private stage required')
    need(sha(a.baseline_native)==BASE and sha(a.priming)==PRIME,'Exact completed native/priming authority required')
    baseline,priming=load(a.baseline_native),load(a.priming)
    before=inventory(package)
    need(baseline['passed']is True and priming['passed']is True and len(before)==129
         and before==baseline['source129_RAW']==priming['source129_RAW'], 'Actual unchanged canonical129 required')
    template=ROOT/'scripts/boris/jab_blend_trial_v2.asm'
    runtime=template.read_text();controls=static_controls(runtime)
    data,typed=data_source(package);changed=overlays(package)
    protected={str(p):sha(p)for p in(Path(__file__),template,a.baseline_native,a.priming)}
    for module in list(sys.modules.values()):
        name=getattr(module,'__file__',None)
        if not name:continue
        path=Path(name).absolute()
        if path.suffix=='.py'and path.is_relative_to(ROOT)and not path.is_relative_to(ROOT/'.venv'):
            protected[str(path)]=sha(path)
    out.mkdir(parents=True);target=out/'package';target.mkdir()
    report=dict(schema='boris-private-synchronous-jab-blend-stage131-v1',passed=False,
        baseline129_RAW=before,overlays=sorted(OVERLAYS),additions=sorted(ADDITIONS),
        priming_sha256=PRIME,baseline_native_sha256=BASE,consumed_inputs_RAW=protected,
        source_scene_or_model_or_motion_changed=False,compile_or_native_or_public_or_GPU_accepted=False)
    failure=None
    try:
        for name in before:
            source=safe(package/name);dest=target/name;dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(source,dest)
        for name,raw in changed.items():(target/name).write_bytes(raw)
        (target/'BorisJabBlend.asm').write_bytes(template.read_bytes())
        (target/'jab_blend_data.asm').write_bytes(data)
        actual=inventory(target)
        need(set(actual)==set(before)|ADDITIONS and len(actual)==131,'Exact131 physical path domain required')
        delta={n for n in before if actual[n]!=before[n]}
        need(delta==OVERLAYS and all(actual[n]==h for n,h in before.items()if n not in OVERLAYS),
             'Only the two declared source includes/hooks may overlay canonical129')
        report.update(passed=True,private131_RAW=actual,typed_descriptor_controls=typed,static_controls=controls,
            snapshot_transient_RAM_bytes=4288,read_only_target_bytes=2200,
            unsupported_rate_or_skipped_clock_is_public_blocking=True)
    except BaseException as e:failure=e;report['error']=repr(e)
    finally:
        protections=dict(canonical129_unchanged=inventory(package)==before,
            consumed_inputs_unchanged=all(sha(p)==h for p,h in protected.items()))
        report.update(protections=protections,passed=report['passed']and all(protections.values()))
        with(out/'stage.json').open('xb')as f:f.write(encode(report))
    print(json.dumps(dict(stage=str(out),SHA=sha(out/'stage.json'),passed=report['passed'])))
    if failure:raise failure
    need(report['passed'],'Private stage/static/input protection refused')


if __name__=='__main__':main()
