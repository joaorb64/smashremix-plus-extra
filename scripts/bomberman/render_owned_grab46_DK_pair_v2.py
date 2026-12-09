"""Actual seven settled Bom/DK negative snapshots, plus explicit point-only overlay.

Coordinator lease only. No CPU, pose, facing, cache or native result is changed.
Both actual compiled model pairs are decoded separately; DK gets no Bom face or sprite service.
"""
import argparse
import ast
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import traceback
import types

import numpy as np
from PIL import Image

ROOT=Path(__file__).absolute().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import export_model as EX
from scripts.bomberman import render_preview as R
from scripts.bomberman import render_native_capture_pair_v3 as GRAPH
from scripts.bomberman import owned_grab_envelope_compiled_v1 as SUBJECT
from scripts.bomberman import owned_captured_source56_v1 as OWN

SCHEMA='bomberman-owned46-negative-actual-Bom-DK-paired-CPU-preview-v2'
BASE=ROOT/'scripts/bomberman/render_owned_grab46_DK_pair_v1.py'
BASE_SHA='09f50e337fd987577ecaf61193e2cd2674cd95e929aab2470c5dc6918cb63d0b'
RESEARCH_SHA='38f3621fa6736c4d818c9f2dbd52222734e903ee7ec5ce141a39bc107d80f5af'
CONTROL_SHA='0237fbfd05173b1f5cebd00897023a7405a3ef7888e731331b241237efc0e8c8'
ACTOR_SHA='aed44f04015142f15c0e1449bfa2d681ce71d89dec6d5b6f92422c9c66a364f1'
PROJECTION_SHA='9782c8194c23022d64fadf5477dd11fb98f5eb768f01228dfeb74bf3c7d0525d'
READER_SHA='3690b33dfa245f51567ec654d52b8d3a221a0df22a4f62f7b0f4c2f33680634e'
GRAPH_SHA='fe148906a10e53d69b2919d6bf791e81d266a4673702178fd341a4e4d7a2210a'
TICKS=(0,5,6,7,17,18,20)
VIEWS={'WORLD0':0.,'WORLD90':math.pi/2,'WORLD45':math.pi/4}
HELPERS=(__file__,BASE,R.__file__,GRAPH.__file__,GRAPH.BASE,GRAPH.PRIMARY,SUBJECT.__file__,
    EX.__file__,R.MF.__file__,R.PV.__file__,ROOT/'scripts/bomberman/analyze_owned_grab30_step_feasibility_v1.py')


def sha(raw):return hashlib.sha256(raw).hexdigest()


def snapshot(folder,limit):return {k:sha(v)for k,v in OWN.SAFE.snapshot(folder,limit).items()}


class NativeRigidModel(R.AnimatedModel):
    """Same existing rigid skin/material math, with generic native default images.

    The character-specific eight-expression guard is deliberately not applied to DK.
    This class never supplies Bom face textures or attached sprites to the target.
    """
    def __init__(self,package,decode,fighter):
        self.model=R.PV.Model(str(decode));self.costume=0;self.fighter=fighter
        for field,name in (('main','main.bin'),('char','character.bin')):
            OWN.need((decode/self.model.man['fighter_files'][field]).read_bytes()==(package/name).read_bytes(),
                'Fresh generic decode payload differs')
        joints=fighter.details['hi']['joints'];bind=np.array([j.world for j in joints]);inverse=np.linalg.inv(bind)
        self.primitives=[];self.expressions={};self.face_materials=set()
        for mesh in self.model.gl['meshes']:
            info=self.model.man['objects'][mesh['name']]
            if info.get('detail')!='hi':continue
            for primitive in mesh['primitives']:
                a=primitive['attributes'];points=self.model.acc(a['POSITION']).astype(float)
                normals=self.model.acc(a['NORMAL']).astype(float);owners=self.model.acc(a['JOINTS_0'])[:,0].astype(int)
                weights=self.model.acc(a['WEIGHTS_0'])
                OWN.need(np.allclose(weights[:,0],1)and np.all(weights[:,1:]==0)and np.all(owners<len(joints)),
                    'Actual generic decoder must retain rigid in-range native ownership')
                local=np.einsum('nij,nj->ni',inverse[owners],np.c_[points,np.ones(len(points))])[:,:3]
                normal=np.einsum('nji,nj->ni',bind[owners,:3,:3],normals)
                uv=self.model.acc(a['TEXCOORD_0']).astype(float)
                if self.model.man.get('tex_flip_v'):uv=np.column_stack((uv[:,0],1-uv[:,1]))
                colors=self.model.acc(a['COLOR_0']).astype(float);material=self.model.mats[primitive['material']]
                state=self.model.man['materials'][material].get('state')or[]
                cull=next((int(b,16)&0x600 for a,b in state if a.startswith('D9')),0x400)
                zmode=next((int(b,16)&0x30 for a,b in state if a=='E200001C'),0x30)
                self.primitives.append(R.Primitive(mesh['name'],info['joint'],info.get('model_part'),local,normal,
                    owners,uv,colors,self.model.acc(primitive['indices']).reshape(-1,3),material,
                    self.model.texture(material,0),cull,zmode))


def decode_actor(subject,actor,folder,role):
    static=bytes.fromhex(actor['FTData_RAW']);main_id=int.from_bytes(static[:4],'big')
    model_id=int.from_bytes(static[12:16],'big');kind=actor['kind']
    OWN.need(subject.rom.word(0x80116E10+kind*4)==actor['FTData']
        and subject.rom.fighter_id(actor['FTData'])==kind
        and subject.rom.block(actor['FTData'],0x20)==static[:0x20],
        'Actual native FTData identity/static File fields differ from compiled subject')
    OWN.need(model_id==actor['model_file_id']and 0<=main_id<len(subject.table)and 0<=model_id<len(subject.table),
        'Actual two-model File selection differs')
    main_entry,entry=subject.table[main_id],subject.table[model_id]
    main_raw,base_raw=(bytes(e.extract('data'))for e in(main_entry,entry))
    links={}if entry.res is None else R.MF.chain(base_raw,entry.res)
    ids=[v[0]for v in struct.iter_unpack('>H',entry.idx)]
    OWN.need(len(ids)==len(links)and all(0<=i<len(subject.table)for i in ids),
        'Exact external model relocation/ID count required before existing ROM decoder')
    for(field,target),fid in zip(links.items(),ids):
        OWN.need(0<=target<len(subject.table[fid].extract('data')),
            'Native external image target outside actual dependency')
    model_raw,external=EX.rom_external_data(subject.table,entry)
    package=folder/(role+'-native-pair');package.mkdir()
    (package/'main.bin').write_bytes(main_raw);(package/'character.bin').write_bytes(model_raw)
    head=lambda value:0x3FFFC if value is None else value
    fighter=R.MF.load(package/'main.bin',package/'character.bin',head(main_entry.tbl),head(main_entry.res),head(entry.tbl),external)
    decode=folder/(role+'-model-decode');EX.Exporter(fighter,str(decode),1).run()
    model=(R.AnimatedModel(package,decode,fighter,0)if role=='owner'else NativeRigidModel(package,decode,fighter))
    # Owner uses only the actual current compiled attached-sprite resource.
    sprites=None
    if role=='owner':
        sid=subject.report['actual_File_aliases']['BOMBERMAN_FILE_SPRITES']
        (package/'sprites.bin').write_bytes(bytes(subject.table[sid].extract('data')))
        sprites=R.AttachedSprites(package,fighter)
    metadata=dict(kind=kind,Main_id=main_id,model_id=model_id,Main_sha256=sha(main_raw),
        base_model_sha256=sha(base_raw),decode_expanded_model_sha256=sha(model_raw),
        dependency_IDs=ids,external_pointer_map=external,joints=len(fighter.details['hi']['joints']),
        compiled_native_default_textures=True,body_specific_expression_substitution=role=='owner')
    return model,sprites,fighter,metadata


def observed_graph():
    tree,primary=GRAPH.adapted_tree(GRAPH.BASE.read_bytes(),GRAPH.PRIMARY.read_bytes())
    old=ast.parse('len(joints) == 25',mode='eval').body
    replacement='len(joints) == _owned_descriptor_counts[actor["model_file_id"]]'
    dump=lambda value:ast.dump(value,include_attributes=False)
    edits=[]
    class Domain(ast.NodeTransformer):
        def visit_Compare(self,node):
            if dump(node)==dump(old):
                edits.append(node.lineno)
                return ast.copy_location(ast.parse(replacement,mode='eval').body,node)
            return self.generic_visit(node)
    changed=ast.fix_missing_locations(Domain().visit(tree))
    OWN.need(len(edits)==1,'Exactly one original descriptor-count predicate required')
    original=ast.parse(replacement,mode='eval').body
    class Undo(ast.NodeTransformer):
        def visit_Compare(self,node):
            if dump(node)==dump(original):return ast.copy_location(ast.parse('len(joints) == 25',mode='eval').body,node)
            return self.generic_visit(node)
    reversed_=Undo().visit(ast.parse(ast.unparse(changed)))
    fresh,_=GRAPH.adapted_tree(GRAPH.BASE.read_bytes(),GRAPH.PRIMARY.read_bytes())
    OWN.need(dump(reversed_)==dump(fresh),'Unexpected graph change beyond descriptor count')
    graph=types.ModuleType('_owned46_primary_graph_v2');graph.__file__=str(GRAPH.BASE)
    exec(compile(changed,str(GRAPH.BASE),'exec'),graph.__dict__)
    return graph,dict(primary=primary,count_predicate_lines=edits,entire_graph_AST_exact_after_reversing_one_predicate=True)


def model_domains(models,rows):
    counts={};proof={}
    for role,(model,sprites,fighter,metadata)in models.items():
        joints=fighter.details['hi']['joints'];expected=25 if role=='owner'else 26
        OWN.need(len(joints)==expected,'Exact compiled Bom25/DK26 descriptor domains required')
        used={int(i)for primitive in model.primitives for i in primitive.owners}
        if sprites:used.update(j for j,_c,_p in sprites.parts)
        if role=='target':
            unused=joints[25]
            OWN.need(unused.index==25 and unused.parent==0 and unused.dl is None and 25 not in used
                and all(row['actors'][role]['joint_slots32'][29]==0 for row in rows),
                'DK descriptor25 must be unbound, geometry-free and absent in all seven actual snapshots')
            proof[role]=dict(descriptor_count=26,native_body_slots=25,unused_descriptor=25,native_absent_game_slot=29,
                parent=unused.parent,default_DL=unused.dl,all_primitive_owner_indices=sorted(used),
                no_native_node_or_used_geometry_synthesized=True)
        else:proof[role]=dict(descriptor_count=25)
        counts[metadata['model_id']]=expected
    return counts,proof


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in('capture','research','projection','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--expected-rom-sha256',required=True);p.add_argument('--expected-symbols-sha256',required=True)
    args=p.parse_args();OWN.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing sole coordinator lease required')
    cap=OWN.chain(args.capture);research_path=OWN.chain(args.research);projection_path=OWN.chain(args.projection)
    out=OWN.chain(args.output,missing=True)
    OWN.need(not out.exists()and out.is_relative_to(ROOT/'artifacts/bomberman'),'Fresh own artifact output required')
    for source in(cap,research_path.parent,projection_path.parent,ROOT/'extra_characters/Bomberman'):
        OWN.need(not(out==source or out.is_relative_to(source)or source.is_relative_to(out)),'Output overlaps preserved inputs')
    paths={'research':research_path,'control':research_path.parent/'lower-grab-control.json',
        'actor':research_path.parent/'actor.json','projection':projection_path}
    raw={k:v.read_bytes()for k,v in paths.items()};data={k:json.loads(v)for k,v in raw.items()}
    OWN.need({k:sha(v)for k,v in raw.items()}==dict(research=RESEARCH_SHA,control=CONTROL_SHA,actor=ACTOR_SHA,projection=PROJECTION_SHA),
        'Exact completed negative native snapshots and point-math receipt required')
    control,actor,research=data['control'],data['actor'],data['research']
    OWN.need(control['schema']=='bomberman-owned280-parent-private-R46-native-control-v4'
        and control['passed']is False and actor['passed']is False and research['passed']is False
        and len(actor['frames'])==45 and len([e for e in actor['events']if e['kind']=='geometry'])==15
        and not actor['pending']and all(e['returned']for e in actor['events'])
        and len(control['paired_pose_snapshots'])==7,'Completed negative is required; partial trials are refused')
    OWN.need(sha(Path(SUBJECT.__file__).read_bytes())==READER_SHA and sha(Path(GRAPH.__file__).read_bytes())==GRAPH_SHA,
        'Frozen typed reader/primary graph adapter changed')
    subject=SUBJECT.read_subject(cap,expected_rom_sha256=args.expected_rom_sha256,expected_symbols_sha256=args.expected_symbols_sha256)
    OWN.need(OWN.encode(control['subject'])==OWN.encode(dict(subject.report))and research['actor_sha256']==sha(raw['actor']),
        'Actual snapshot and compiled subject differ')
    rows=control['paired_pose_snapshots'];OWN.need(tuple(r['tick']for r in rows)==TICKS,'Exact seven native snapshots required')
    OWN.need(sha(BASE.read_bytes())==BASE_SHA,'Frozen V1 renderer changed')
    graph,graph_correction=observed_graph()
    watched={str(v):sha(raw[k])for k,v in paths.items()}
    build=json.loads((cap/'build.json').read_bytes());helpers={OWN.chain(ROOT/n)for n in(*build['helpers'],*HELPERS)}
    watched.update({str(v):sha(v.read_bytes())for v in helpers})
    watched.update({str(subject.rom_path):args.expected_rom_sha256,str(subject.symbols_path):args.expected_symbols_sha256})
    protected={str(cap/name):snapshot(cap/name,12000 if name=='generated-src'else 2048)for name in('inputs','parent-inputs','package','generated-src')}
    out.mkdir();report=dict(schema=SCHEMA,passed=False,native_capture_passed=False,source_or_pose_modified=False,
        actual_GPU_or_native_draw_or_gameplay_accepted=False,frames=[],model_metadata={},point_overlay_is_math_only=True)
    try:
        first=rows[0]['actors'];models={role:decode_actor(subject,first[role],out,role)for role in('owner','target')}
        report['model_metadata']={role:value[3]for role,value in models.items()}
        domains,domain_proof=model_domains(models,rows)
        graph.__dict__['_owned_descriptor_counts']=domains
        report['descriptor_domain_correction']=dict(base_renderer_sha256=BASE_SHA,**graph_correction,models=domain_proof)
        identities={role:[first[role][k]for k in('gobj','FP','kind','playernum','TopN')]for role in models}
        OWN.need(first['owner']['kind']==subject.report['fighter_id']and first['target']['kind']==2,'Exact Bom/DK opportunity required')
        prepared=[];origin=None
        for row in rows:
            OWN.need(row['completed_native_GC_update']is True and row['native_RAM_or_result_modified']is False
                and row['native_call_added']is False,'Only coherent passive post-GC snapshots supported')
            mesh={};pose_data={};infos={}
            for role,(model,sprites,fighter,metadata)in models.items():
                current=row['actors'][role]
                OWN.need([current[k]for k in('gobj','FP','kind','playernum','TopN')]==identities[role]
                    and current['model_file_id']==metadata['model_id'],'Participant generation/model changed')
                pose,worlds,info=graph.graph_pose(current,fighter)
                used={int(i)for primitive in model.primitives if primitive.variant is None for i in primitive.owners}
                if sprites:used.update(j for j,_c,_p in sprites.parts)
                OWN.need(not used.intersection(info['absent_unused_descriptor_indices']),'Mesh depends on absent native node')
                if origin is None:origin=worlds[current['TopN']][:3,3].copy()
                mesh[role]=model.geometry(pose,0,{})
                pose_data[role]=(pose,worlds)
                infos[role]=dict(info,status=current['status'],motion=current['motion'],clock_word=current['clock_word'])
            prepared.append((row,mesh,pose_data,infos))
        images_by_view={};bounds={}
        first_projection=next(v for v in data['projection']['all15_R30_point_projections']if v['event_id']==13)
        actual_point=np.array(first_projection['R30_closest']['world_point'])-np.array(first_projection['R30_closest']['world_delta'])
        desired_point=np.array(first_projection['R30_closest']['world_point'])
        for view,yaw in VIEWS.items():
            triangles=[]
            for row,mesh,poses,infos in prepared:
                tris=[]
                for role,(model,sprites,_f,_m)in models.items():
                    tris+=mesh[role]
                    if sprites:tris+=sprites.geometry(poses[role][0],yaw)
                triangles.append(graph.shifted(tris,origin))
            boxes=[R.PV.bounds_of(tris,yaw,0.)for tris in triangles]
            overlay_points=np.array([actual_point-origin,desired_point-origin])@R.PV.rotation(yaw,0.).T
            low=np.minimum(np.min([b[0]for b in boxes],axis=0),overlay_points[:,:2].min(0))
            high=np.maximum(np.max([b[1]for b in boxes],axis=0),overlay_points[:,:2].max(0))
            bounds[view]=R.square_bounds(low,high);images=[]
            for index,((row,mesh,poses,infos),tris)in enumerate(zip(prepared,triangles)):
                points=[]
                if row['tick']==6:
                    points=[('ACTUAL point',actual_point-origin,(255,80,80)),('R30 math boundary',desired_point-origin,(255,210,40))]
                image=R.PV.render(tris,yaw,640,bounds[view]);image=graph.annotate(image,points,yaw,bounds[view],640,
                    f't{row["tick"]} {view} actual native miss / point overlay is NOT authored pose')
                name=f't{row["tick"]:02d}-{view}.png';image.save(out/name);images.append(image)
                if view==next(iter(VIEWS)):
                    report['frames'].append(dict(tick=row['tick'],phase=row['phase'],actors=infos,
                        actual_body_triangles={role:len(t)for role,t in mesh.items()},views={}))
                report['frames'][index]['views'][view]=name
            R.board(images,columns=4,width=448).save(out/f'all-seven-{view}.png');images_by_view[view]=len(images)
        report.update(passed=True,actual_snapshots=7,plates=21,boards=3,fixed_origin_world=origin.tolist(),
            fixed_view_bounds={name:[v.tolist()for v in value]for name,value in bounds.items()},
            native_research_sha256=RESEARCH_SHA,native_actor_sha256=ACTOR_SHA,projection_sha256=PROJECTION_SHA,
            rom_sha256=args.expected_rom_sha256,symbols_sha256=args.expected_symbols_sha256,
            limits=['Both models use their actual compiled File data/default DObjs, neutral C0 textures and observed TopN scale once.',
                'DK external texture relocation uses existing rom_external_data after exact ID/link-count and target bounds checks.',
                'CPU T*Rz*Ry*Rx*S of saved local channels; not native RSP publication or dirty-cache update.',
                'Bom billboards face the diagnostic camera; native sprite GObj orientation is not captured.',
                'Yellow marker is closest R30 box-point counterfactual with frozen DK operands at clock8; no body or glove is moved.',
                'The negative receipt remains false; this preview cannot create capture/hold/GPU acceptance.'])
    except BaseException:
        report['exception']=traceback.format_exc();raise
    finally:
        checks={name:sha(Path(name).read_bytes())==h for name,h in watched.items()}
        checks.update({name:snapshot(Path(name),12000 if Path(name).name=='generated-src'else 2048)==before for name,before in protected.items()})
        report['final_protection']=dict(checks=checks,all_exact=all(checks.values()))
        report['passed']=report['passed']and all(checks.values())
        (out/'paired-preview.json').write_bytes(OWN.encode(report))
        OWN.need(all(checks.values()),'Native/source/helper input changed during diagnostic preview')
    print(json.dumps(dict(passed=report['passed'],snapshots=7,plates=21,boards=3,output=str(out))))


if __name__=='__main__':main()
