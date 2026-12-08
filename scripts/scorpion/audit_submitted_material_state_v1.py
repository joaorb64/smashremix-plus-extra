"""Read-only Scorpion V7 submitted-state and HUD-role auditor.

No CPU/native execution, TMEM emulation, RSP fixed arithmetic, renderer or GPU.
SetCombine dependencies report both cycles without selecting an active cycle.
"""
import copy
import hashlib
import json
import struct
from collections import Counter
from pathlib import Path

def need(ok,message):
    if not ok: raise ValueError(message)

def sha(raw): return hashlib.sha256(raw).hexdigest()

def raw(record):
    data=bytes.fromhex(record['raw_hex'])
    need(sha(data)==record['sha256'],'captured bytes/hash mismatch')
    return data

def alpha_mux(w0,w1):
    abd=('COMBINED','TEXEL0','TEXEL1','PRIMITIVE','SHADE','ENVIRONMENT','ONE','ZERO')
    cmul=('LOD_FRACTION','TEXEL0','TEXEL1','PRIMITIVE','SHADE','ENVIRONMENT','PRIM_LOD_FRACTION','ZERO')
    def cycle(a,b,c,d):
        t=(abd[a],abd[b],cmul[c],abd[d])
        dep={t[3]}
        if t[0]!=t[1] and t[2]!='ZERO': dep.update(t[:3])
        return dict(A=t[0],B=t[1],C=t[2],D=t[3],dependencies=sorted(dep-{'ONE','ZERO'}))
    return [cycle((w0>>12)&7,(w1>>12)&7,(w0>>9)&7,(w1>>9)&7),
            cycle((w1>>21)&7,(w1>>3)&7,(w1>>18)&7,w1&7)]

def triangle_states(trace,task_roots):
    mat=trace['native_material_capture']; commands=mat['commands']
    loads=mat['texture_or_TLUT_source_reads']; vps=mat['viewports']
    triangles=trace['triangles']; own={t['pc']:t for t in triangles}
    need(len(own)==len(triangles)==741,'expected741 unique own TRI PCs')
    starts=[r['begin'] for r in task_roots]
    need(starts and len(starts)==len(set(starts)),'ambiguous task roots')
    def fresh():
        return dict(geometry=0,geometry_known=0,H=(0,0),L=(0,0),texture=None,
                    combine=None,primitive=None,environment=None,blend=None,
                    tiles={},sizes={},viewport=None,load_ids=[],writers={})
    def other(old,w0,w1):
        v,k=old; length=(w0&255)+1; shift=32-((w0>>8)&255)-length
        need(1<=length<=32 and 0<=shift<=32-length,'invalid F3DEX2 other-mode word')
        mask=((1<<length)-1)<<shift
        return ((v&~mask)|(w1&mask),k|mask)
    li=vi=ri=0; state=None; seen=set(); out=[]; vertex_raw={}
    for ordinal,cmd in enumerate(commands):
        pc,w0,w1=(cmd[k] for k in ('pc','w0','w1')); op=w0>>24
        if ri<len(starts) and pc==starts[ri]: state=fresh();ri+=1
        else: need(pc not in starts,'unexpected repeated task root')
        need(state is not None,'command before root')
        if op==0xD9:
            keep=w0&0xffffff
            state['geometry']=(state['geometry']&keep)|w1
            state['geometry_known']|=((~keep)&0xffffffff)|w1
            state['writers']['geometry']=ordinal
        elif op in (0xE2,0xE3):
            key='L' if op==0xE2 else 'H'
            state[key]=other(state[key],w0,w1);state['writers'][key]=ordinal
        elif op==0xD7:
            state['texture']=dict(on=(w0>>1)&127,tile=(w0>>8)&7,level=(w0>>11)&7,
                                  scale_s=w1>>16,scale_t=w1&65535)
            state['writers']['texture']=ordinal
        elif op==0xFC:
            state['combine']=[w0,w1];state['writers']['combine']=ordinal
        elif op in (0xFA,0xFB,0xF9):
            key={0xFA:'primitive',0xFB:'environment',0xF9:'blend'}[op]
            state[key]=[w0,w1];state['writers'][key]=ordinal
        elif op==0xF5:
            tile=(w1>>24)&7
            state['tiles'][tile]=dict(words=[w0,w1],fmt=(w0>>21)&7,size=(w0>>19)&3,
                line=(w0>>9)&511,tmem=w0&511,palette=(w1>>20)&15,
                cmt=(w1>>18)&3,maskt=(w1>>14)&15,shiftt=(w1>>10)&15,
                cms=(w1>>8)&3,masks=(w1>>4)&15,shifts=w1&15,ordinal=ordinal)
        elif op==0xF2:
            state['sizes'][(w1>>24)&7]=dict(uls=(w0>>12)&4095,ult=w0&4095,
                lrs=(w1>>12)&4095,lrt=w1&4095,ordinal=ordinal)
        elif op in (0xF0,0xF3):
            need(li<len(loads),'missing captured load')
            load=loads[li]
            need(load['pc']==pc and load['opcode']==op and load['words']==[w0,w1],
                 'load traversal mismatch')
            if 'raw_hex' in load: need(len(raw(load))==load['bytes'],'load size mismatch')
            state['load_ids'].append(li);li+=1
        elif w0==0xDC080008:
            need(vi<len(vps),'missing viewport')
            vp=vps[vi]
            need(vp['pc']==pc and vp['pointer_word']==w1,'viewport traversal mismatch')
            if 'raw_hex' in vp: need(len(raw(vp))==16,'viewport size mismatch')
            state['viewport']=vi;vi+=1
        if pc in own:
            need(op==5 and pc not in seen,'own repeated-PC/TRI2 scope unsupported')
            tri=own[pc]
            need(state['geometry']==tri['geometry'],'geometry replay mismatch')
            need([(w0>>s&255)//2 for s in (16,8,0)]==tri['cache_indices'],'TRI/cache mismatch')
            alphas=[]
            for load_id,local_id in tri['corners']:
                if load_id not in vertex_raw: vertex_raw[load_id]=raw(trace['vertex_loads'][load_id])
                data=vertex_raw[load_id];v=trace['vertex_loads'][load_id]
                need(len(data)==v['count']*16 and 0<=local_id<v['count'],'invalid corner reference')
                alphas.append(data[local_id*16+15])
            out.append(dict(joint=tri['joint'],pc=pc,ordinal=ordinal,vertex_alpha=alphas,state=copy.deepcopy(state)))
            seen.add(pc)
    need(ri==len(starts) and li==len(loads) and vi==len(vps),'unconsumed traversal events')
    need(len(out)==741,'incomplete own-triangle coverage')
    return out

def summarize(trace,states):
    mat=trace['native_material_capture']; loads=mat['texture_or_TLUT_source_reads']
    targets=('pelvis','spine','head','shin.L','shin.R','foot.L','foot.R')
    def uniques(values):
        return [json.loads(x) for x in sorted(set(json.dumps(v,sort_keys=True,separators=(',',':')) for v in values))]
    result={}
    for joint in targets:
        rows=[r for r in states if r['joint']==joint];need(rows,'missing target '+joint)
        combos=uniques(r['state']['combine'] for r in rows)
        candidates=[]
        for r in rows:
            s=r['state'];tex=s['texture'];tile=s['tiles'].get(tex['tile']) if tex else None
            if tile is None: candidates.append({'known_render_tile':False});continue
            found=None
            for index in reversed(s['load_ids']):
                load=loads[index];lt=load['tile']
                if load['opcode']==0xF3 and lt is not None and (lt['w0']&511)==tile['tmem']:
                    found=(index,load);break
            if found is None: candidates.append({'candidate_load':None});continue
            index,load=found
            c=dict(load_record=index,render_fmt=tile['fmt'],render_size=tile['size'],
                   image_fmt=load['image']['fmt'],image_size=load['image']['size'],
                   bytes=load.get('bytes'),sha256=load.get('sha256'),
                   same_TMEM_origin_candidate_only=True)
            if 'raw_hex' in load and tile['fmt']==0 and tile['size']==2 and load['image']['fmt']==0 and load['image']['size']==2:
                data=raw(load);need(len(data)%2==0,'odd RGBA16 load')
                aa=[word&1 for word in struct.unpack('>'+str(len(data)//2)+'H',data)]
                c.update(RGBA16_source_alpha_unique=sorted(set(aa)),
                         source_words=len(aa),source_zero_alpha_words=aa.count(0))
            candidates.append(c)
        result[joint]=dict(
            triangles=len(rows),
            geometry=uniques([hex(r['state']['geometry']),hex(r['state']['geometry_known'])] for r in rows),
            other_modes=uniques([hex(v) for key in ('H','L') for v in r['state'][key]] for r in rows),
            EnvAlpha=uniques(None if r['state']['environment'] is None else r['state']['environment'][1]&255 for r in rows),
            PrimAlpha=uniques(None if r['state']['primitive'] is None else r['state']['primitive'][1]&255 for r in rows),
            VertexAlpha=sorted({a for r in rows for a in r['vertex_alpha']}),
            combine_words=[None if c is None else [hex(w) for w in c] for c in combos],
            both_alpha_cycles=[None if c is None else alpha_mux(*c) for c in combos],
            texture=uniques(r['state']['texture'] for r in rows),
            render_tile=uniques(None if r['state']['texture'] is None else {
                k:v for k,v in r['state']['tiles'].get(r['state']['texture']['tile'],{}).items() if k!='ordinal'} for r in rows),
            tile_size=uniques(None if r['state']['texture'] is None else {
                k:v for k,v in r['state']['sizes'].get(r['state']['texture']['tile'],{}).items() if k!='ordinal'} for r in rows),
            candidate_loads=uniques(candidates))
    return result

def infer_model_base(source,profile,rows):
    from scripts.blitz_humanoid.profile import target
    answers=[]
    for row in rows:
        native={n['joint']:n for n in row['nodes']}
        choices=[]
        for detail in ('high','low'):
            differences=[]
            for j in profile['joints']:
                dl=target(source,profile['descriptor'][detail+'_offset']+j['index']*44+4)
                if dl:
                    actual=native[j['name']]['dl']
                    need(type(actual) is int and actual!=0,'missing native DL')
                    differences.append(actual-dl)
            if differences and len(set(differences))==1:
                choices.append((detail,differences[0],len(differences)))
        need(choices and len({x[1] for x in choices})==1,'no unique consistent model base')
        answers.append(dict(case=[row['selected'],row['context']],choices=choices))
    bases={c[1] for r in answers for c in r['choices']}
    need(len(bases)==1,'model base differs between captures')
    return next(iter(bases)),answers

def dl_bytes(data,start):
    commands=[];vertices=[];active=set()
    def walk(begin):
        need(begin not in active,'recursive source DL');active.add(begin)
        try:
            for at in range(begin,len(data)-7,8):
                a,b=struct.unpack_from('>II',data,at);op=a>>24
                commands.append((at,a,b))
                if op==1:
                    count=(a>>12)&255;offset=(b&65535)*4
                    need(0<count<=30 and offset+count*16<=len(data),'source VTX bounds')
                    vertices.append((offset,count,data[offset:offset+count*16]))
                elif op==0xDE:
                    walk((b&65535)*4)
                    if (a>>16)&255:return
                elif op==0xDF:return
                elif op in (0xDA,0xD8):raise ValueError('nonrigid source DL')
            raise ValueError('unterminated source DL')
        finally:active.remove(begin)
    walk(start)
    return commands,vertices

def hud_check(source,processed,profile,rows,traces):
    from scripts.blitz_humanoid.profile import target
    from scripts.scorpion.source_contract import display_triangles
    need(len(source)==198352 and len(processed)==198632,'unexpected model lengths')
    changed={i for i,(a,b) in enumerate(zip(source,processed)) if a!=b}
    added=set(range(len(source),len(processed)));write_set=changed|added
    details={}
    for detail in ('high','low'):
        total=0;items={}
        for j in profile['joints']:
            field=profile['descriptor'][detail+'_offset']+j['index']*44+4
            before,after=target(source,field),target(processed,field)
            need(before==after,'HUD changed body DL target')
            if not before:continue
            a=display_triangles(source,before);b=display_triangles(processed,after)
            ca,va=dl_bytes(source,before);cb,vb=dl_bytes(processed,after)
            command_offsets={o for at,_,_ in ca for o in range(at,at+8)}
            vertex_offsets={o for at,n,_ in va for o in range(at,at+n*16)}
            items[j['name']]=dict(triangles=len(a),full_corner_tuples_equal=a==b,
                raw_DL_commands_equal=ca==cb,raw_VTX_loads_equal=va==vb,
                changed_command_bytes=sorted(command_offsets&write_set),
                changed_VTX_bytes=sorted(vertex_offsets&write_set))
            total+=len(a)
        details[detail]=dict(triangles=total,parts=items)
    base,base_evidence=infer_model_base(source,profile,rows)
    load_results=[]
    for row,trace in zip(rows,traces):
        own={pc for pcs in trace['native_material_capture']['own_inline_command_pcs'].values() for pc in pcs}
        joint_by_pc={pc:joint for joint,pcs in trace['native_material_capture']['own_inline_command_pcs'].items() for pc in pcs}
        for index,load in enumerate(trace['native_material_capture']['texture_or_TLUT_source_reads']):
            if load['pc'] not in own:continue
            need('raw_hex' in load,'owned load unavailable')
            data=raw(load);offset=load['address']-base
            inside=0<=offset and offset+len(data)<=len(processed)
            overlap=sorted(write_set.intersection(range(offset,offset+len(data)))) if inside else []
            load_results.append(dict(case=[row['selected'],row['context']],joint=joint_by_pc[load['pc']],
                load_record=index,model_offset=offset if inside else None,bytes=len(data),
                HUD_changed_byte_overlap=overlap,
                captured_bytes_equal_processed_slice=(data==processed[offset:offset+len(data)]) if inside else None))
    return dict(source_sha256=sha(source),processed_sha256=sha(processed),
        changed_prefix_bytes=len(changed),added_bytes=len(added),model_base=hex(base),
        base_evidence=base_evidence,details=details,owned_loads=load_results,
        scope=dict(native_or_RSP_or_GPU_executed=False,TMEM_or_pixel_alpha_evaluated=False))
