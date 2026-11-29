"""Independent actual GBI/cache/relocation byte audit of the full male33 study.

Decodes actual command words and VTX memory, not writer command objects. The
continuous descriptor surface is an offline diagnostic, not native LUT/player,
visibility/electric traversal, hardware filtering, heap or GPU acceptance.
"""
import argparse
from collections import Counter
import hashlib
from pathlib import Path
import struct
import sys
import traceback

import numpy as np

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.gyarados import native_model_study_v1 as S
import jointattrs as JAT


def material_words(character,pointers,packet,layout):
    states={}
    for key,row in layout['states'].items():
        p=row['packet'];at=row['offset'];length=p['display_bytes']
        code=bytearray(character[at:at+length]);original=packet[p['display_offset']:p['display_offset']+length]
        S.need(len(code)==len(original) and code[-8:]==S.GW.g(0xDF000000),'Actual state RETURN length changed')
        fields=set()
        for r in p['relocations']:
            f=at+r['field_relative'];fields.add(f);S.need(f in pointers,'Actual FD operand is not internally relocated')
            target=pointers[f];kind=r['kind'];old=p[kind+'_offset'];count=p[kind+'_bytes']
            S.need(character[target:target+count]==packet[old:old+count],'Actual source CI4/TLUT bytes changed')
            struct.pack_into('>I',code,r['field_relative'],r['target_bank_offset'])
        S.need(bytes(code)==original and not any(at<=f<at+length and f not in fields for f in pointers),
            'Actual material nonpointer/native filter/alpha/coverage or relocation fields changed')
        image,indices,palette,words=S.decode_packet(packet,p)
        states[at]=dict(material=p['material'],tile=p['tile'],image=image,words=words)
    S.need(len(states)==32,'Complete actual32 packet states required')
    return states


def decode_contexts(character,pointers,layout,profile,plan,states,passes):
    cache={};decoded=[];counts=Counter();maximum=0;corner_rows=[];active=None
    header=layout['header'];S.need(character[header:header+72]==S.PROLOGUE+S.GW.g(0xDF000000),'Actual native state header changed')
    S.need(not any(header<=f<header+72 for f in pointers),'Unexpected native state-header pointer')
    for event in plan['events']:
        context=event['context'];owner=event['owner'];node=context//2;phase=context%2
        pair=int(layout['pairs'][str(node)]);dl=pointers.get(pair+4*phase)
        expected=event['draw'];cursor=0
        if dl is None:
            S.need(not expected and not event['loads'],'Actual needed context DL missing');continue
        S.need(dl==layout['context_dls'][str(context)] and owner is not None,'Actual parent/current context pointer differs')
        def execute(start,depth):
            nonlocal active,cursor,maximum
            S.need(depth<=1,'Nested material/header calls beyond one native G_DL push')
            pc=start;seen=set()
            while True:
                S.need(pc%8==0 and 0<=pc<=len(character)-8 and pc not in seen,'GBI bounds/alignment/cycle error')
                seen.add(pc);w0,w1=struct.unpack_from('>II',character,pc);op=w0>>24;counts[hex(op)]+=1
                if op==0xDF:
                    S.need(w0==0xDF000000 and w1==0,'Unknown G_ENDDL operands');return
                if op==0xDE:
                    S.need(depth==0 and w0==0xDE000000 and pc+4 in pointers,'Only genuine push/return state calls allowed')
                    target=pointers[pc+4];S.need(target==header or target in states,'G_DL target is not exact state-only program')
                    if target in states:active=states[target]
                    execute(target,depth+1)
                elif op==1:
                    S.need(depth==0 and pc+4 in pointers,'VTX only in native owner context, internally relocated')
                    n=(w0>>12)&255;end=(w0>>1)&127;first=end-n;target=pointers[pc+4]
                    S.need(n>0 and 0<=first<end<=32 and target%8==0 and target+n*16<=len(character),
                        'Actual VTX cache or memory bound exceeded')
                    S.need(w0==(0x01000000|(n<<12)|(end<<1)),'Unexpected VTX command bits')
                    S.need(first>=9 or end<=9,'Actual current-owner scratch overwrote retained slots')
                    for i in range(n):cache[first+i]=(owner,character[target+16*i:target+16*i+16].hex())
                    maximum=max(maximum,end)
                elif op in(5,6):
                    S.need(depth==0 and active is not None,'Actual triangle lacks current material')
                    S.need(op==6 or w1==0,'Unexpected TRI1 operand')
                    encoded=[w0&0xFFFFFF]+([w1]if op==6 else[])
                    for value in encoded:
                        raw=[(value>>shift)&255 for shift in(16,8,0)]
                        S.need(all(v%2==0 and v<64 for v in raw),'Actual triangle cache index invalid')
                        ids=[v//2 for v in raw];S.need(all(v in cache for v in ids),'Actual triangle reads uninitialized cache')
                        corners=[cache[v]for v in ids];S.need(cursor<len(expected),'Unexpected extra source triangle')
                        row=expected[cursor];source=passes[row['pass_id']]
                        S.need(corners==list(map(tuple,source['corners'])) and
                            (active['material'],active['tile'])==(source['material'],source['tile']),
                            'Actual decoded triangle changed source owner/complete16B/ST/normal/material/order')
                        decoded.append(source['pass_id']);corner_rows.append((source,corners));cursor+=1
                else:
                    S.need(op in S.STATE_OPS or op==0xDB and depth==1 and start==header,
                        'Unknown geometry/matrix/segment/state command in actual study')
                    if depth:
                        S.need(op not in(1,5,6,0xDE),'State call modifies cache/matrix/control program')
                    else:
                        S.need((w0,w1)in{(0xE7000000,0),(0xD9FFFBFF,0),
                            (0xE2001E01,0),(0xE2001300,0),(0xE3001001,0),(0xD9FFFFFF,0x400)},
                            'Unexpected top-level native state or alpha reset word')
                    if pc+4 in pointers:S.need(op==0xFD and depth==1 and start in states,'Unexpected relocated state operand')
                pc+=8
        execute(dl,0);S.need(cursor==len(expected),'Actual context omitted source triangles')
    S.need(Counter(decoded)==Counter(range(6943)),'Actual complete6943 source passes must decode once each')
    return corner_rows,dict(actual_decoded_passes=len(decoded),actual_distinct_source_faces=len({s['face']for s,c in corner_rows}),
        actual_ordered_source_corners=3*len(decoded),maximum_cache_slot_exclusive=maximum,command_counts=dict(counts),
        all_owner_ST_normal_complete16B_identities_exact=True,state_call_depth_maximum=1)


def main():
    S.lease();p=argparse.ArgumentParser(description=__doc__)
    for k in('model','fit','fit-review','textures','periodic','material-review','source-binding','output'):
        p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(schema='gyarados-actual-full5598-GBI-cache-byte-audit-v1',pass_byte_cache_audit=False,
        actual_native_point_or_constructor_or_runtime_visibility_or_GPU_accepted=False)
    try:
        emitted=S.pinned(a.model/'native-model.json',S.EMISSION_POSITIVE,'actual completed model emission')
        S.need(emitted['pass_budget'] and emitted['pass_emission'] and emitted['mode']=='emit','Actual complete emitted pairs required')
        _,geometry,inputs=S.fit_inputs(a.fit,a.fit_review)
        _,program,packet,st,more=S.texture_inputs(a.textures,a.periodic,a.material_review);inputs.update(more)
        bridge=S.pinned(a.source_binding,S.SOURCE_BRIDGE_POSITIVE,'actual source binding')
        profile=S.read(a.model/'profile.json');plan=S.read(a.model/'cache-plan.json')
        S.need(S.sha(a.model/'profile.json')==emitted['profile_sha256'] and S.sha(a.model/'cache-plan.json')==emitted['cache_plan_sha256'] and
            plan['static_plan_fits'] and profile==S.json_state(S.dfs_profile(geometry)),'Actual complete source/profile/plan bytes changed')
        profile_live=S.dfs_profile(geometry)
        passes,quant=S.packed_passes(geometry,bridge,program,st,profile_live,S.sha(a.fit/'source-geometry.json'))
        S.need(plan==S.json_state(S.cache_plan(passes,profile_live)),'Actual typed cache plan differs from full source')
        rows={};clouds={}
        for costume,pair in emitted['pairs'].items():
            paths=pair['paths'];main=Path(paths['main']).read_bytes();character=Path(paths['character']).read_bytes()
            S.need(S.sha(paths['main'])==pair['Main_sha256'] and S.sha(paths['character'])==pair['character_sha256'] and
                len(character)==pair['ledger']['total_character_bytes']<=S.CAP and len(main)==pair['Main_bytes']<=S.CAP,
                'Actual complete pair File bytes/cap changed')
            pointers=S.exact_chain(character,4)
            S.need(all(t<len(character)for t in pointers.values()),'Character internal target escapes actual resource')
            native=S.MF.load(paths['main'],paths['character'],pair['Main_internal_head'],pair['Main_external_head'],4)
            requests=Path(paths['requests']).read_text(encoding='utf-8').splitlines()
            S.need(requests==pair['Main_requests']+['END OF FILE'] and len(native.main_ext)==len(pair['Main_requests'])==157,
                'Complete ordered dependencies/request list changed')
            for (field,target),request in zip(native.main_ext.items(),pair['Main_requests']):
                if request=='${CHARACTER}':S.need(target<len(character),'Actual own external body target escapes resource')
            S.need(JAT.joint_attrs(native)==pair['routes']['actual_joint_attributes'],'Actual own33 control/attributes differ from matched profile plan')
            for detail in('hi','lo'):
                joints=native.details[detail]['joints'];S.need(len(joints)==33 and not any(native.details[detail]['mobjs'].values()),
                    'Complete own33 details and legitimate empty material arrays required')
                S.need(native.details[detail]['dobjdesc']==pair['layout']['descriptor'],'LOD still selects unselected donor model')
                for j,expected in zip(joints,profile['joints']):
                    values=expected['bind_local_values'];want=np.asarray([values[k]for k in('tx','ty','tz','rx','ry','rz','sx','sy','sz')],dtype='>f4')
                    actual=np.r_[j.t,j.r,j.s].astype('>f4')
                    S.need(actual.tobytes()==want.tobytes() and j.parent==expected['parent'],'Actual Float32 descriptor/frame ancestry changed')
            for table in native.skeletons.values():
                S.need(set(table)==set(range(33)) and all(row['flags']==1 and main[row['field']+4:row['field']+8]==bytes((1,0,0,0)) and
                    row['dl']==int(pair['layout']['pairs'][str(i)])for i,row in table.items()),'Actual u8 electric flags/table/pairs changed')
            S.need(set(native.skeletons)=={1,2,3},'All electric selectors must use own art')
            head=next(j['index']for j in profile['joints']if j['name']=='Head')
            S.need(set(native.modelparts)=={head} and len(native.modelparts[head])==2 and all(part['dl']==pair['layout']['pairs'][str(head)] and
                part['flags']==1 for parts in native.modelparts[head]for part in parts),'Actual expression variant still selects donor geometry')
            states=material_words(character,pointers,packet,pair['layout'])
            corners,stats=decode_contexts(character,pointers,pair['layout'],profile,plan,states,passes)
            world=[];source=[];normals=[];st_rows=[];materials=[];face_ids=[];maximum=0.
            bind=native.details['hi']['joints'];by_dae={r['DAE_face']:r for r in bridge['faces']}
            for row,actual in corners:
                b=by_dae[row['face']];ids=geometry['tris'][b['Blender_face']][1];p=[];n=[];s=[];q=[]
                for k,(owner,data)in enumerate(actual):
                    raw=bytes.fromhex(data);local=np.asarray(struct.unpack_from('>3h',raw));point=(bind[owner].world@np.r_[local,1.])[:3]
                    original=np.asarray(geometry['pos'][ids[b['DAE_to_Blender_corners'][k]]]);maximum=max(maximum,float(np.linalg.norm(point-original)))
                    normal=bind[owner].world[:3,:3]@np.asarray(struct.unpack_from('>3b',raw,12));normal/=np.linalg.norm(normal)
                    p.append(point*2.5);q.append(original*2.5);n.append(normal);s.append(np.asarray(struct.unpack_from('>2h',raw,8))/32.)
                world.append(p);source.append(q);normals.append(n);st_rows.append(s);materials.append((row['material'],str(row['tile'])));face_ids.append(row['face'])
            S.need(maximum<=2,'Actual descriptor Float32+int16 model-unit2 surface failed; world/native gates remain separate')
            npz=out/(costume+'-actual-decoded-clouds.npz');np.savez_compressed(npz,
                world=np.asarray(world),source=np.asarray(source),normal=np.asarray(normals),st=np.asarray(st_rows),
                material=np.asarray(materials),face=np.asarray(face_ids),pass_id=np.asarray([r['pass_id']for r,c in corners]))
            rows[costume]=dict(**stats,continuous_descriptor_error_model_units=maximum,
                continuous_descriptor_error_world_units_at_Size2_5=maximum*2.5,
                clouds=str(npz.resolve()),clouds_sha256=S.sha(npz),world2_or_native_LUT_accepted=False)
            for path in paths.values():inputs[str(Path(path).resolve())]=S.sha(path)
        S.need(all(S.sha(q)==h for q,h in inputs.items()),'Read-only actual inputs changed')
        result.update(pass_byte_cache_audit=True,helper_sha256=S.sha(__file__),actual_emission_sha256=S.EMISSION_POSITIVE,
            pairs=rows,actual_input_RAW_sha256=inputs,source5598_2940_33_roles_exact=True,
            ordinary_default_CPU_cache_only=True,pending=['Actual constructor/hidden and high-low player/NULL graph',
                'Full fractional original-vs-rigid motion at native world2','Runtime preloads under HIDDEN/NOTEXTURE/NULL/electric variants',
                'Own source-role slope/item/hurtboxes/Size/callback/physic contracts and all resource/heap/boot','Native costume selection and hardware filter/alpha/coverage/GPU'])
        S.write(out/'byte-cache-audit.json',result)
    except BaseException:
        result['exception']=traceback.format_exc();S.write(out/'byte-cache-audit.json',result);raise


if __name__=='__main__':main()
