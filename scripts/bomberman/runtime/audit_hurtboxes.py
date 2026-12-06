"""Read captured native hurtboxes and compare them with actual body parts.

Uses actual FTData/Main/Character bytes and captured OBJ/profile ownership.
The producer's hurtbox constants and authoring fit formulas are not imported.
This is bounded data/geometry evidence, not native collision execution.
"""
from __future__ import annotations
import argparse
from collections import Counter,defaultdict
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile
import numpy as np

ROOT=Path(__file__).resolve().parents[3]
sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts/ssb64_model')]
from blitz_mips import CompiledRom,symbols
from SSB import N64,SSBtbl
import model_files as MF

PARTS={2:'torso',8:'head',4:'right upper arm',5:'right forearm',
       10:'left upper arm',11:'left forearm',15:'right thigh',16:'right shin',
       20:'left thigh',21:'left shin'}
SPRITES={'Shape_IndexedFaceSet.006','Shape_IndexedFaceSet.009','Shape_IndexedFaceSet.016'}


def sha(raw):return hashlib.sha256(raw).hexdigest()


def safe(values):return [float(v)if np.isfinite(v)else str(float(v))for v in values]


def audit(capture):
    capture=Path(capture).resolve();rom=CompiledRom(capture/'ssb64asm_extra.z64')
    labels=symbols(capture/'symbols.log');build=json.loads((capture/'build.json').read_text())
    rom_sha,sym_sha=sha(rom.data),sha((capture/'symbols.log').read_bytes())
    if rom_sha!=build['rom_sha256']or sym_sha!=build['symbols_sha256']:
        raise ValueError('Captured ROM/symbol identity mismatch')
    manifest_raw=(capture/'source-inputs.json').read_bytes()
    if sha(manifest_raw)!=build['source_inputs_sha256']:raise ValueError('Captured source manifest mismatch')
    manifest=json.loads(manifest_raw);source='source/Bomberman (Hero 64)/Bomberman (T-Pose).obj'
    for name in ('profile.json',source):
        if sha((capture/'inputs'/name).read_bytes())!=manifest[name]:raise ValueError('Captured expected source changed:'+name)
    profile=json.loads((capture/'inputs/profile.json').read_text())
    if profile['schema']!='bomberman-mario-25-v1':raise ValueError('Unreviewed native joint contract')
    # Original OBJ anatomy supplies independent source part ownership/counts.
    # Actual native corners below are already in the corresponding FP joint's
    # local frame; no authored source-to-joint fitting formula is repeated.
    source_counts=Counter();objects=defaultdict(list);obj=None
    for line in (capture/'inputs'/source).read_text().splitlines():
        fields=line.split()
        if not fields:continue
        if fields[0]=='o':obj=fields[1]
        elif fields[0]=='f'and obj not in SPRITES:
            if len(fields)!=4:raise ValueError('Source OBJ is no longer triangulated')
            joint=profile['object_joint_suffixes'][obj.removeprefix('Shape_IndexedFaceSet')]
            source_counts[joint]+=1
            if obj not in objects[joint]:objects[joint].append(obj)
    if not set(PARTS)<=set(source_counts):raise ValueError('Source core anatomy is incomplete')
    table=SSBtbl.fromROM(N64(rom.data));ftdata=labels['Character.BOMBERMAN_character_struct']
    mid,cid=rom.word(ftdata),rom.word(ftdata+12);attr=rom.word(ftdata+0x60)
    main_entry,char_entry=table[mid],table[cid]
    if char_entry.res is not None or char_entry.idx:raise ValueError('Body is not a self-contained owned resource')
    main,char=bytes(main_entry.extract('data')),bytes(char_entry.extract('data'))
    if not 0<=attr<=len(main)-0x290:raise ValueError('Actual FTData attribute range does not contain the native hurtbox array')
    external=list(MF.chain(main,main_entry.res));deps=[x[0]for x in struct.iter_unpack('>H',main_entry.idx)]
    if len(external)!=len(deps)or not external or MF.u16(main,external[-1])!=0xFFFF:
        raise ValueError('Main dependency field chain is not closed')
    exceptions={0,4,8,attr+0x2D8}|{attr+0x2DC+4*i for i in range(8)}
    if any(dep!=cid for field,dep in zip(external,deps)if field not in exceptions):
        raise ValueError('Generic body reader would misinterpret a foreign model resource')
    with tempfile.TemporaryDirectory(prefix='bomberman-hurtbox-audit-')as temp:
        temp=Path(temp);mp,cp=temp/'main.bin',temp/'character.bin';mp.write_bytes(main);cp.write_bytes(char)
        f=MF.load(mp,cp,main_entry.tbl,main_entry.res,char_entry.tbl)
    if f.attr!=attr:raise ValueError('Actual FTData and generic native body reader disagree on attributes')
    joints=f.details['hi']['joints']
    if len(joints)!=25 or len(profile['joints'])!=25:raise ValueError('Native25 joint contract changed')
    for j,row in zip(joints,profile['joints']):
        if j.index!=row['index']or j.parent!=row['parent']or np.max(np.abs(j.world-np.array(row['world'])))>1e-4:
            raise ValueError('Captured source profile and actual native joint frame disagree')
    geo,_=MF.decode_model(f,joints,f.details['hi']['mobjs'],[(j.index,j.dl)for j in joints if j.dl is not None])
    triangles=Counter(t.joint for t in geo.tris)
    if triangles!=source_counts:raise ValueError('Actual native body/source per-joint triangle counts disagree')
    all_world=np.array([(joints[c[0]].world@np.r_[c[1],1])[:3]for t in geo.tris for c in t.corners])
    body_low,body_high=all_world.min(axis=0),all_world.max(axis=0)
    size_limit=2*float(np.linalg.norm(body_high-body_low));fail=[];rows=[];active={}
    for index in range(11):
        off=attr+0x104+36*index;game,placement,grabbable,*values=struct.unpack_from('>iii6f',main,off)
        offset=np.array(values[:3]);size=np.array(values[3:]);joint=game-4 if game!=-1 else None
        row=dict(index=index,main_offset=hex(off),game_joint=game,descriptor_joint=joint,
                 placement=placement,is_grabbable=grabbable,offset=safe(offset),full_size=safe(size),active=game!=-1)
        rows.append(row)
        if game==-1:continue
        if joint not in PARTS:fail.append('unexpected active joint:'+str(game))
        if joint in active:fail.append('duplicate active joint:'+str(game))
        active[joint]=(row,offset,size)
        valid=np.isfinite(values).all()and np.all(size>0)and np.all(size<=size_limit)
        if not valid:fail.append('invalid finite positive hurtbox bounds:'+str(index))
        if placement not in (0,1,2)or grabbable!=1:fail.append('invalid placement/grabbability:'+str(index))
    if len(active)!=10 or set(active)!=set(PARTS):fail.append('native hurtbox array needs exactly 10 distinct core-body joints')
    if not active:fail.append('all 11 native hurtbox descriptors are disabled')
    coverage=[]
    for joint,part in PARTS.items():
        points=np.array(sorted({tuple(c[1])for t in geo.tris if t.joint==joint for c in t.corners if c[0]==joint}),dtype=float)
        if not len(points):raise ValueError('Actual core part has no rigid native vertices')
        low,high=points.min(axis=0),points.max(axis=0);mean=points.mean(axis=0)
        item=dict(part=part,descriptor_joint=joint,game_joint=joint+4,source_objects=objects[joint],
                  source_triangles=source_counts[joint],native_vertices=len(points),
                  local_vertex_min=low.tolist(),local_vertex_max=high.tolist(),local_vertex_mean=mean.tolist())
        if joint not in active:
            item.update(passed=False,reason='missing active native hurtbox');fail.append('missing body-part coverage:'+part)
        else:
            _,offset,size=active[joint];bmin,bmax=offset-size/2,offset+size/2
            inside=np.all((points>=bmin-1.)&(points<=bmax+1.),axis=1)
            fraction=float(np.mean(inside));mean_inside=bool(np.all((mean>=bmin-1.)&(mean<=bmax+1.)))
            overlap=np.minimum(high,bmax)-np.maximum(low,bmin)
            passed=bool(np.isfinite(offset).all()and np.isfinite(size).all()and mean_inside and fraction>=.5 and np.all(overlap>0))
            item.update(passed=passed,box_min=safe(bmin),box_max=safe(bmax),
                        vertex_fraction_inside_with_1unit_quantization_slack=fraction,
                        vertex_mean_inside=mean_inside,axis_overlap=safe(overlap),
                        maximum_vertex_protrusion=float(np.max(np.maximum(bmin-points,points-bmax))))
            if not passed:fail.append('insufficient body-part coverage:'+part)
        coverage.append(item)
    return dict(schema='bomberman-captured-hurtbox-audit-v1',capture=str(capture),passed=not fail,failures=fail,
                rom_sha256=rom_sha,symbols_sha256=sym_sha,source_inputs_sha256=sha(manifest_raw),
                fixture_sha256=sha(Path(__file__).read_bytes()),fighter_id=hex(rom.fighter_id(ftdata)),
                main_file_id=hex(mid),character_file_id=hex(cid),actual_attributes_offset=hex(attr),
                main_sha256=sha(main),character_sha256=sha(char),
                native_hurtbox_block_sha256=sha(main[attr+0x104:attr+0x290]),
                native_hurtbox_slots=11,active_hurtboxes=len(active),expected_game_joints=sorted(j+4 for j in PARTS),
                native_hurtboxes=rows,bodypart_coverage=coverage,static_triangles=len(geo.tris),
                body_bounds=dict(min=body_low.tolist(),max=body_high.tolist()),
                coverage_rule='each core part needs its own box, positive axis overlap, vertex mean inside and >=50% unique vertices inside (1 model-unit quantization slack)',
                live_gameplay=False,limits=['native descriptors and generic CPU mesh decode; collision/reset MIPS not executed',
                                           'core-part coverage does not require every silhouette/decorative vertex to be hittable',
                                           'billboard hands/knob and boot appendages are not separate hurtbox requirements',
                                           'runtime invulnerability events, hit registration, balance and gameplay remain unverified'])


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--capture',type=Path,required=True);ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args();report=audit(args.capture);args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:report[k]for k in ('passed','fighter_id','actual_attributes_offset','active_hurtboxes','failures')}))
    raise SystemExit(0 if report['passed']else 1)
