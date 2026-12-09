"""Actual284 DK capture: seven native pairs and explicit source-reference surfaces.

Only actual post-GC native poses are rendered. Evaluated source58 surfaces are
a separate transport reference under each observed body-root prefix; they never
replace the native owner or victim pose and are not a capture counterfactual.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import traceback

import numpy as np

ROOT=Path(__file__).absolute().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman import owned_grab_step58_compiled_v1 as SUBJECT
from scripts.bomberman import owned_grab_step58_contract_v1 as OWN
from scripts.bomberman import render_owned_grab46_DK_pair_v2 as VIEW
from scripts.bomberman import render_owned_grab_step58_preview_v1 as SOURCE
from scripts.bomberman import analyze_capture_helmet_surfaces_v1 as SURFACE

CONTROL_SHA='7a7517836ae90b50a741621be94077eecd7cc61b3102f435160aa53df632417b'
ACTOR_SHA='5f40a2a72e24368ce6f887e3dbffea9f25874ecf678f472864a848dbb63414bb'
READER_SHA='9bd7d1f365748b4dae90c24608c3addd2aaa308680b49b83b95d7f381c4ded9c'
VIEW_SHA='4e63050c6a41f1c65153b6dbe9331a04ab424aa61066c7fb5adf188d62446e5c'
SOURCE_SHA='39fbf5c20d0f27779ed98800992cd9c68d2c3b9bfeeb29b7152b0d3841993a49'
SURFACE_SHA='dcd94211969e944fceccb830e5819163125bfa8f066e1ce68bc06e31aa5688b5'
TICKS=(0,5,6,7,17,18,20)
VIEWS={'WORLD0':0.,'WORLD90':math.pi/2,'WORLD45':math.pi/4}


def sha(raw):return hashlib.sha256(raw).hexdigest()


def snapshot(path,limit):return {n:sha(b)for n,b in OWN.SAFE.snapshot(path,limit).items()}


def triangle_owner(model,pose,owner):
    triangles=[]
    for primitive in model.primitives:
        if primitive.variant is not None:continue
        points=np.einsum('nij,nj->ni',pose[0][primitive.owners],np.c_[primitive.points,np.ones(len(primitive.points))])[:,:3]
        for face in primitive.triangles:
            if set(int(i)for i in primitive.owners[face])=={owner}:triangles.append(points[face])
    return np.array(triangles)


def source_mesh(row,name,prefix):
    mesh=row['meshes'][name]
    points=np.c_[mesh['vertices'],np.ones(len(mesh['vertices']))]@prefix.T
    return points[np.array(mesh['triangles']),:3]


def source_role(actor):
    clock=struct.unpack('>f',struct.pack('>I',actor['clock_word']))[0]
    if actor['status']==0xA6:slot='GRAB_STEP_RESEARCH_V1'
    elif actor['status']==0xA7:slot='GRAB_PULL_STEP_RESEARCH_V1'
    elif actor['status']==0xA8:
        OWN.need(actor['motion']==0xFFFFFFFE,'Actual A8 must retain descriptorless Pull')
        slot,clock='GRAB_PULL_STEP_RESEARCH_V1',12.
    else:raise ValueError('Native owner is outside the declared Grab/Pull/hold domain')
    OWN.need(math.isfinite(clock)and clock.is_integer(),'Measured integer source clock required')
    return slot,int(clock)


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in('capture','native-control','source-study','output'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--expected-rom-sha256',required=True);p.add_argument('--expected-symbols-sha256',required=True)
    a=p.parse_args();OWN.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing sole coordinator lease required')
    cap,control_path,study,out=(OWN.chain(v,missing=i==3)for i,v in enumerate((a.capture,a.native_control,a.source_study,a.output)))
    OWN.need(not out.exists()and out.is_relative_to(ROOT/'artifacts/bomberman'),'Fresh artifact output required')
    for x in(cap,control_path.parent,study,ROOT/'extra_characters/Bomberman'):
        OWN.need(not(out==x or out.is_relative_to(x)or x.is_relative_to(out)),'Preview output overlaps input')
    actor_path=control_path.parent/'actor.json';author_path=study/'source-step58-study.json'
    control_raw,actor_raw,author_raw=(x.read_bytes()for x in(control_path,actor_path,author_path))
    OWN.need(sha(control_raw)==CONTROL_SHA and sha(actor_raw)==ACTOR_SHA and sha(author_raw)==OWN.AUTHOR_SHA,
        'Exact complete real DK capture and saved58 source authority required')
    control,actor,author=(json.loads(x)for x in(control_raw,actor_raw,author_raw))
    OWN.need(control['passed']is True and control['status']=='POSITIVE_NATIVE_R30_CAPTURE_HOLD_ABORT'
        and control['schema']=='bomberman-private-owned58-R30-native-control-v1'and actor['passed']is True
        and author['passed']is True and author['source_saved']is True and author['final_protection']['all_exact']is True,
        'Actual successful native capture/source58 required')
    subject=SUBJECT.read_subject(cap,expected_rom_sha256=a.expected_rom_sha256,expected_symbols_sha256=a.expected_symbols_sha256)
    OWN.need(OWN.encode(control['subject'])==OWN.encode(dict(subject.report))
        and sha(subject.source_files[OWN.SCENE])==author['candidate_sha256']==OWN.SCENE_SHA,
        'Actual native capture and owned source58 subject differ')
    expected={Path(SUBJECT.__file__):READER_SHA,Path(VIEW.__file__):VIEW_SHA,Path(SOURCE.__file__):SOURCE_SHA,Path(SURFACE.__file__):SURFACE_SHA}
    OWN.need(all(sha(x.read_bytes())==h for x,h in expected.items()),'Frozen graph/source/surface functions changed')
    rows=control['paired_pose_snapshots'];OWN.need(tuple(x['tick']for x in rows)==TICKS,'Exact seven passive native snapshots required')
    source_rows={(x['slot'],x['tick']):x for x in author['quarter_rows']}
    OWN.need(len(source_rows)==162,'All actual162 saved-source quarter rows required')
    watched={str(x):sha(x.read_bytes())for x in(control_path,actor_path,author_path,Path(__file__),
        *expected,VIEW.GRAPH.BASE,VIEW.GRAPH.PRIMARY,Path(VIEW.GRAPH.__file__),Path(VIEW.R.__file__),Path(VIEW.R.MF.__file__),Path(VIEW.R.PV.__file__),Path(VIEW.EX.__file__))}
    build=json.loads((cap/'build.json').read_bytes())
    watched.update({str(OWN.chain(ROOT/n)):h for n,h in build['helpers'].items()})
    watched[str(subject.rom_path)]=a.expected_rom_sha256;watched[str(subject.symbols_path)]=a.expected_symbols_sha256
    protected={str(cap/n):snapshot(cap/n,12000 if n=='generated-src' else 2048)for n in('inputs','parent-inputs','package','generated-src')}
    out.mkdir();report=dict(schema='bomberman-owned58-actual-native-DK-pair-and-source-reference-surfaces-v1',passed=False,
        native_capture_passed=True,pose_or_target_or_facing_or_cache_modified=False,
        derived_CPU_not_native_draw_or_GPU=True,source_reference_not_a_counterfactual_capture=True,
        source_or_native_contact_visual_or_adoption_accepted=False,frames=[],surface_rows=[],model_metadata={})
    try:
        graph,graph_info=VIEW.observed_graph();first=rows[0]['actors']
        OWN.need(first['owner']['kind']==77 and first['target']['kind']==2,'This first surface study is Bom/DK only')
        models={role:VIEW.decode_actor(subject,first[role],out,role)for role in('owner','target')}
        counts,domains=VIEW.model_domains(models,rows);graph.__dict__['_owned_descriptor_counts']=counts
        report['model_metadata']={r:m[3]for r,m in models.items()};report['graph_domain']=dict(graph=graph_info,models=domains)
        identities={role:tuple(first[role][n]for n in('gobj','FP','kind','playernum','TopN'))for role in models}
        prepared=[]
        for row in rows:
            OWN.need(row['completed_native_GC_update']is True and row['native_RAM_or_result_modified']is False
                and row['native_call_added']is False,'Coherent passive post-GC snapshots only')
            data={};info={}
            for role,(model,sprites,fighter,metadata)in models.items():
                current=row['actors'][role]
                OWN.need(tuple(current[n]for n in('gobj','FP','kind','playernum','TopN'))==identities[role]
                    and current['model_file_id']==metadata['model_id'],'Actual actor generation/model changed')
                pose,worlds,details=graph.graph_pose(current,fighter)
                data[role]=dict(pose=pose,worlds=worlds,solid=model.geometry(pose,0,{}))
                info[role]=dict(details,status=current['status'],motion=current['motion'],clock_word=current['clock_word'])
            owner,dk=data['owner'],data['target'];model,sprites,_f,_meta=models['owner']
            helmet=triangle_owner(model,owner['pose'],8);target=np.array([t[0]for t in dk['solid']])
            OWN.need(helmet.shape==(88,3,3),'Actual native Hero helmet88 domain changed')
            slot,clock=source_role(row['actors']['owner']);source=source_rows[slot,clock]
            # Derive the association from this actual body-root, not an assumed
            # scale1.12 or one earlier hand-cache fit. No pose is changed.
            source_world=np.array(source['world']);root=owner['pose'][0][0]
            prefix=root@np.linalg.inv(source_world[0])
            source_helmet=np.concatenate([source_mesh(source,n,prefix)for n in('hi_j08_piece001','hi_j08_piece002')])
            source_glove=source_mesh(source,'hi_j12_piece006',prefix)
            knob_name=next(n for n,m in source['meshes'].items()if m.get('source_sprite')and set(m['rigid_source_owner_indices'])=={8})
            source_knob=source_mesh(source,knob_name,prefix)
            OWN.need(source_helmet.shape==(88,3,3)and source_glove.shape==source_knob.shape==(2,3,3),'Exact evaluated source surface domains changed')
            camera={}
            for view,yaw in VIEWS.items():
                glyphs=sprites.geometry(owner['pose'],yaw);at=0;metrics={}
                for joint,_center,pieces in sprites.parts:
                    selected=glyphs[at:at+len(pieces)];at+=len(pieces)
                    if joint in(8,12):
                        triangles=np.array([t[0]for t in selected]);name='knob'if joint==8 else'glove'
                        metrics[name+'_vs_actual_DK']=SURFACE.surfaces(triangles,target)
                        metrics[name+'_vs_own_helmet']=SURFACE.surfaces(triangles,helmet)
                camera[view]=metrics
            heavy=graph.marker(owner['worlds'],row['actors']['owner'],28,np.zeros(3))
            hand=graph.marker(owner['worlds'],row['actors']['owner'],16,np.array([3.,2.,1.]))
            source_heavy=(prefix@np.r_[source_world[24][:3,3],1.])[:3]
            report['surface_rows'].append(dict(tick=row['tick'],phase=row['phase'],source_slot=slot,measured_source_clock=clock,
                actual_native_helmet88_vs_actual_native_DK=SURFACE.surfaces(helmet,target),
                source_reference_helmet88_vs_actual_native_DK=SURFACE.surfaces(source_helmet,target),
                source_reference_rigid_glove_vs_actual_native_DK=SURFACE.surfaces(source_glove,target),
                source_reference_rigid_knob_vs_actual_native_DK=SURFACE.surfaces(source_knob,target),
                source_reference_helmet_vs_own_rigid_glove=SURFACE.surfaces(source_helmet,source_glove),
                camera_facing_native_resource_diagnostic_surfaces=camera,
                actual_postGC_hand_point=hand.tolist(),actual_postGC_capture_anchor=heavy.tolist(),
                source_reference_to_native_heavy_max_component_error=float(np.max(np.abs(source_heavy-heavy))),
                source_root_to_native_root_prefix=prefix.tolist(),source_prefix_linear_operator_norm=float(np.linalg.norm(prefix[:3,:3],2)),
                accepted_geometry_occurs_before_this_postGC_capture_response=row['tick']==6))
            prepared.append((row,data,info,hand,heavy))
        bounds={}
        for view,yaw in VIEWS.items():
            all_geometry=[];markers=[]
            for row,data,info,hand,heavy in prepared:
                geometry=data['owner']['solid']+models['owner'][1].geometry(data['owner']['pose'],yaw)+data['target']['solid']
                all_geometry.append(geometry);markers.extend((hand,heavy))
            boxes=[VIEW.R.PV.bounds_of(g,yaw,0.)for g in all_geometry]
            marker_points=np.array(markers)@VIEW.R.PV.rotation(yaw,0.).T
            lo=np.minimum(np.min([b[0]for b in boxes],axis=0),marker_points.min(0))
            hi=np.maximum(np.max([b[1]for b in boxes],axis=0),marker_points.max(0))
            bounds[view]=VIEW.R.square_bounds(lo,hi);images=[]
            for index,((row,data,info,hand,heavy),geometry)in enumerate(zip(prepared,all_geometry)):
                image=VIEW.R.PV.render(geometry,yaw,640,bounds[view])
                title=f't{row["tick"]} {row["phase"]} {view} ACTUAL native284/R30'
                plate=graph.annotate(image,[('postGC hand',hand,(80,220,255)),('postGC anchor',heavy,(255,200,40))],yaw,bounds[view],640,title)
                name=f't{row["tick"]:02d}-{view}.png';plate.save(out/name);images.append(plate)
                if view==next(iter(VIEWS)):report['frames'].append(dict(tick=row['tick'],phase=row['phase'],actors=info,views={}))
                report['frames'][index]['views'][view]=name
            VIEW.R.board(images,columns=4,width=448).save(out/f'all-seven-{view}.png')
        report.update(passed=True,snapshots=7,plates=21,boards=3,fixed_view_bounds={k:[v.tolist()for v in b]for k,b in bounds.items()},
            native_control_sha256=CONTROL_SHA,native_actor_sha256=ACTOR_SHA,source_evaluation_receipt_sha256=OWN.AUTHOR_SHA,
            rom_sha256=a.expected_rom_sha256,symbols_sha256=a.expected_symbols_sha256,
            limits=['Only actual post-GC native TRS/default-DL poses are rendered; no source pose, target response or yaw is substituted.',
                'Source58 evaluated helmet/glove/knob geometry is a separate reference transported through the measured native body-root prefix once.',
                'Actual accepted geometry occurred before the tick6 post-GC capture response; postGC surface distances do not replace that native collision test.',
                'These are triangle-surface distances/crossings, not closed-volume inside tests, native RSP publication, hardware billboard orientation or GPU appearance.',
                'Neutral C0/default material rendering does not reproduce native material-animation events. No forced cache update or extra native call occurs.',
                'The explicit sealed source evaluation witness is an analysis input, not a routine owned284 export prerequisite.'])
    except BaseException:
        report['exception']=traceback.format_exc();raise
    finally:
        checks={n:sha(Path(n).read_bytes())==h for n,h in watched.items()}
        checks.update({n:snapshot(Path(n),12000 if Path(n).name=='generated-src' else 2048)==h for n,h in protected.items()})
        report['final_protection']=dict(checks=checks,all_exact=all(checks.values()));report['passed']=report['passed']and all(checks.values())
        (out/'native-DK-paired-surfaces.json').write_bytes(OWN.encode(report))
        OWN.need(all(checks.values()),'Native/source/helper read set changed')
    print(json.dumps(dict(passed=report['passed'],snapshots=7,plates=21,boards=3,contact_visual_or_adoption_accepted=False)))


if __name__=='__main__':main()
