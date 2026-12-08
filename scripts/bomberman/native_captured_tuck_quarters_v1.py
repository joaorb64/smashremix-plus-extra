"""Native16 tree-API fractional consumer on the actual live281 Man target.

No GC, physics, source edit, script magnifier or host animation-field write.
"""
import json
import math
from pathlib import Path
import struct

import numpy as np
from scripts.bomberman import study_captured_cubic16_feasibility_v2 as CODEC
from scripts.bomberman import render_captured_torso_tuck_v2 as POSE
from scripts.bomberman import render_preview as R

SET_STATUS=0x800E6F24
TREE=0x800ECCA4
DOMAIN=[2,*range(4,28)]
CLOCKS=[i/4 for i in range(13)]+[4,5,8]


def need(value,text):
    if not value:raise ValueError(text)


def run_quarters(q,subject,source_rows,call_status,output):
    from scripts.bomberman.captured_tuck_matched_contract_v2 import chain
    out=chain(output,True);need(not out.exists(),'Fresh native fractional evidence required')
    root=Path(__file__).absolute().parents[2]
    need(out.is_relative_to(root/'artifacts/bomberman')and not out.is_relative_to(subject.capture)
        and not subject.capture.is_relative_to(out),'Native fractional output must be a disjoint own artifact')
    need([r['clock']for r in source_rows]==CLOCKS,'All genuine saved56 thirteen+held observations required')
    fp=q.capture['target_FP'];gobj=q.read(fp+4);epoch=q.read(fp+0x18)
    need(q.read(gobj+0x84)==fp and all(q.read(p+o)==0 for p in(fp,q.capture['owner_FP'])for o in(0x840,0x844)),
         'Live genuine released target, not a freed/captured-link injection, required')
    need(not q.native_pending and not q.alignment_pending,'Prior native tokens must be closed')
    for pc in(SET_STATUS,TREE,0x800EC238,0x800CDDD8):
        need(pc not in q.traps and q.read(pc,instruction=True)==q.rom.word(pc),'Actual native animation API is trapped/mismapped')
    returns=[pc for pc in range(TREE,TREE+0x200,4)if q.rom.word(pc)==0x03E00008]
    need(returns,'Bounded actual native tree API return unavailable');end=returns[0]+8
    calls=[0x80000000|((q.rom.word(pc)&0x3FFFFFF)<<2)for pc in range(TREE,end,4)if q.rom.word(pc)>>26==3]
    need(0x800EC238 in calls and len(calls)>=2 and all(pc not in q.traps and q.read(pc,instruction=True)==q.rom.word(pc)for pc in calls),
         'Actual16-bit tree traversal/play callees differ or are trapped')
    package=subject.capture/'package';f=R.native_fighter(package);joints=f.details['hi']['joints']
    geo,_=R.MF.decode_model(f,joints,f.details['hi']['mobjs'],[(j.index,j.dl)for j in joints if j.dl is not None])
    points=np.asarray([c[1]for t in geo.tris for c in t.corners],dtype=float)
    owners=np.asarray([c[0]for t in geo.tris for c in t.corners],dtype=int)
    need(len(geo.tris)==286 and len(points)==858 and np.all(owners<24),'Actual complete286-body geometry with no hidden28 owner required')
    sprites=R.AttachedSprites(package,f)
    raw=subject.source_files['animations/ZZ_CAPTURE_TORSO_TUCK_V1.bin']
    typed,_typed_proof,decoded=CODEC.decode_quarters(f,raw,0x80000001)
    latest=q.paired_pose_snapshots[-1]['actors']['target']
    need(latest['FP']==fp and latest['gobj']==gobj and isinstance(latest['model_base'],int),'Actual live model publication identity missing')
    model_base=latest['model_base']
    report=dict(schema='bomberman-actual281-native16-quarter-tree-API-v1',passed=False,
        subject_ROM_sha256=subject.report['rom_sha256'],source56_scene_sha256=subject.report['source56_scene_sha256'],
        FP=fp,GObj=gobj,player_num=epoch,native_tree_entry=TREE,native_tree_call_targets=calls,
        rows=[],events=[],source_to_native_maximum=0.,typed_to_native_maximum=0.,
        no_GC_or_capture_physics=True,host_pose_or_clock_or_speed_field_write=False,
        ordinary_gameplay_or_fractional_paired_contact_or_GPU_qualified=False,
        source_inverse01_policy_changed=False)
    fresh=type(q.tuck_consumer)(q,subject);pending=[];events=report['events']
    old_consumer=q.tuck_consumer;old_facing=getattr(q,'target_facing_observer',None)
    old_observer=q.native_entry_observer;old_pending=q.native_pending
    def observe(pc):
        fresh.observe(pc)
        while pending and pc==pending[-1]['return_pc']and q.r[29]==pending[-1]['SP']:
            e=pending.pop();e.update(returned=True,result=q.r[2])
        kind={SET_STATUS:'SetStatus',TREE:'native16-tree',0x800CDDD8:'FileLoad'}.get(pc)
        if kind is None:return
        if kind!='FileLoad'and q.r[4]!=gobj:return
        if kind=='FileLoad'and not pending:return
        e=dict(id=len(events),kind=kind,args=list(q.r[4:8]),PC=pc,SP=q.r[29],return_pc=q.r[31],
            returned=False,ancestry=[r['id']for r in pending])
        if kind=='SetStatus':
            need(e['args']==[gobj,171,0,0x3E800000]and q.read(q.r[29]+0x10)==0,'Actual171/.25 API register/stack inputs differ')
        events.append(e);pending.append(e)
    def matrix(node):
        vector=lambda o:struct.unpack('>3f',bytes(q.read(node+o+i,1)for i in range(12)))
        t,r,s=vector(0x1C),vector(0x30),vector(0x40)
        m=np.eye(4);m[:3,:3]=R.MF.rot_zyx(*r)*np.asarray(s);m[:3,3]=t
        need(np.isfinite(m).all(),'Nonfinite native local matrix');return m,dict(zip(CODEC.B.JA.EDITABLE,[*r,*t,*s]))
    def sample(step):
        need(q.read(gobj+0x84)==fp and q.read(fp+0x18)==epoch and q.read(fp+0x24)==171 and q.read(fp+0x28)==205,
             'Native API consumer actor/epoch/status/motion changed')
        slots=[q.read(fp+0x8E8+i*4)for i in range(32)]
        need(slots[0]==q.read(gobj+0x74)and slots[2]not in(0,1)and slots[28]==0,'Actual selected25/common-root/hidden28 domain differs')
        top,_=matrix(slots[0]);local=dict(TransN=np.eye(4),XRotN=np.eye(4),YRotN=np.eye(4))
        observations=[];values={}
        for game in DOMAIN:
            node=slots[game];need(node not in(0,1)and q.read(node+4)==gobj,'Selected native DObj missing/foreign')
            m,v=matrix(node);name='XRotN'if game==2 else f'joint_{game-4:02d}'
            local[name]=m;values[name]=v
            parent=slots[0]if game==2 else(slots[2]if joints[game-4].parent is None else slots[joints[game-4].parent+4])
            need(q.read(node+0x14)==parent,'Native selected parent chain changed')
            if game!=2:
                joint=joints[game-4];expected=0 if joint.dl is None else model_base+joint.dl
                need(q.read(node+0x50)==expected and q.read(node+0x54,1)==0,'Native current defaultDL/visibility differs')
            observations.append(dict(game=game,DObj=node,parent14=parent,anim_joint=q.read(node+0x70),
                anim_wait_word=q.read(node+0x74),anim_speed_word=q.read(node+0x78),anim_frame_word=q.read(node+0x7C),
                local_TRS_words={k:struct.pack('>f',n).hex()for k,n in v.items()}))
        # The unbound helper has no body/sprite geometry. It is not supplied to a native script.
        local['joint_24']=CODEC.B.matrix(CODEC.B.JA.rest_values(joints[24]))
        nominal=step/4
        if step<12:
            need(all(o['anim_speed_word']==0x3E800000 and struct.unpack('>f',struct.pack('>I',o['anim_frame_word']))[0]==nominal for o in observations),
                 'Measured native pre-END advancement differs from declared quarter API time')
        else:
            need(all(q.read(o['anim_joint'],2)==0 for o in observations),'Native finite scripts have not reached actual END')
        return local,top,observations,values
    def difference(a,b):
        aa=np.einsum('nij,nj->ni',a[0][owners],np.c_[points,np.ones(len(points))])[:,:3]
        bb=np.einsum('nij,nj->ni',b[0][owners],np.c_[points,np.ones(len(points))])[:,:3]
        body=float(np.linalg.norm(aa-bb,axis=1).max());sprite=0.
        for yaw in(0.,math.pi/2,math.pi/4):
            x=np.asarray([t[0]for t in sprites.geometry(a,yaw)]).reshape(-1,3)
            y=np.asarray([t[0]for t in sprites.geometry(b,yaw)]).reshape(-1,3)
            need(x.shape==y.shape==(18,3),'Exact three-sprite/six-triangle geometry domain required')
            sprite=max(sprite,float(np.linalg.norm(x-y,axis=1).max()))
        return dict(maximum_native_game_unit_distance=max(body,sprite),body=body,sprites=sprite)
    out.mkdir(parents=True,exist_ok=False)
    try:
        object.__setattr__(q,'tuck_consumer',fresh);object.__setattr__(q,'target_facing_observer',None)
        object.__setattr__(q,'native_pending',pending);object.__setattr__(q,'native_entry_observer',observe)
        call_status(gobj,171,0,0x3E800000,0)
        if q.pc==0x8FFFFFFC:observe(q.pc)
        selected_steps={round(t*4):i for i,t in enumerate(CLOCKS)};held=None
        for step in range(33):
            if step:
                q.run(TREE,a0=gobj,limit=12000000)
                if q.pc==0x8FFFFFFC:observe(q.pc)
            if step not in selected_steps:continue
            i=selected_steps[step];local,top,native,values=sample(step)
            scale=float(np.linalg.norm(top[:3,0]));pose=POSE.source_pose(local,f,top,scale)
            authored=POSE.source_pose(source_rows[i]['source_local'],f,top,scale)
            emitted=POSE.source_pose(typed[i],f,top,scale)
            source_error,codec_error=difference(authored,pose),difference(emitted,pose)
            report['source_to_native_maximum']=max(report['source_to_native_maximum'],source_error['maximum_native_game_unit_distance'])
            report['typed_to_native_maximum']=max(report['typed_to_native_maximum'],codec_error['maximum_native_game_unit_distance'])
            need(source_error['maximum_native_game_unit_distance']<=2.,'Actual native fractional full geometry exceeds the unchanged2-unit bound')
            if step in(0,4,8,12,16,20,32):
                at=min(step//4,3)
                for name,v in values.items():
                    rest=CODEC.B.rest_for(f,name)
                    for k,actual in v.items():
                        expected=decoded['values'].get(name,{}).get(k,[rest[k]]*4)[at]
                        need(struct.pack('>f',actual)==struct.pack('>f',expected),'Actual native endpoint/held scalar word differs: '+name+'.'+k)
            if step==12:held=native
            if step>12:
                need([n['local_TRS_words']for n in native]==[n['local_TRS_words']for n in held],'Native held endpoint moved after END')
            report['rows'].append(dict(declared_animation_time=CLOCKS[i],native_tree_updates=step,
                native_joints=native,source_to_native=source_error,typed_to_native=codec_error,
                native_TopN=top.tolist(),actual_native_local={k:v.tolist()for k,v in local.items()}))
        need(not pending and not fresh.pending and all(e['returned']for e in events),'Native fractional return ledger incomplete')
        loads=[e for e in events if e['kind']=='FileLoad'];need(loads and all(e['args'][0]==5658 for e in loads),'Native quarter API loaded a different File')
        need(any(a['kind']==3 for e in fresh.events if e['kind']=='parser16'and e.get('DObj_after')for a in e['DObj_after']['aobjs']),
             'Actual native quarter API produced no CUBIC AObj state')
        report.update(passed=True,all13_native_quarters_and_held4_5_8=True,
            native_endpoint_and_held_words_exact=True,native_CUBIC_kind_observed=True,selected_File_id=5658,
            actual_native_consumer=fresh.report())
    except BaseException as e:
        report.update(exception=repr(e),fault_PC=q.pc,pending=pending,actual_native_consumer=fresh.report());raise
    finally:
        object.__setattr__(q,'tuck_consumer',old_consumer);object.__setattr__(q,'target_facing_observer',old_facing)
        object.__setattr__(q,'native_entry_observer',old_observer);object.__setattr__(q,'native_pending',old_pending)
        (out/'native-quarters.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    return report,fresh
