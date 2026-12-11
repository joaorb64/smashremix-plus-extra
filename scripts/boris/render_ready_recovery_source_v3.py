"""V3 candidate union of complete integer clips and all changed recovery quarters.

Each invocation renders one subject, representation and view. Transition
setters/loaded0 are untimed diagnostic plates, never extra paced game ticks.
No native CPU, actor state, runtime blend or canonical mutation is involved.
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

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
import bpy
import bmesh
import numpy as np
from mathutils import Matrix,Vector
from scripts.boris import render_native_jab_blend_comparison_v2 as D
from scripts.boris.create_melee_actions import sample,apply
from scripts.boris.source_snapshot import snapshot,compare
from scripts.boris.weapons import load_weapons
from scripts.boris.up_special import load_up_special
from scripts.humanoid.animation import decode_tracks,unpack_pose
from scripts.humanoid.bindings import load_bindings
from scripts.humanoid.export_model import collect_triangles
from scripts.humanoid.rig import runtime_world_matrices


def need(ok,message):
    if not ok:raise ValueError(message)


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def inventory(p):return {x.relative_to(p).as_posix():sha(x)for x in sorted(p.rglob('*'))if x.is_file()}


def cases_for(scope,transition,accepted,recipes,moves,envelope):
    rows=[]
    def add(group,slot,tick,phase,movie_tick=None):
        rows.append(dict(group=group,slot=slot,packet_sample_tick=float(tick),phase=phase,nominal_movie_tick=movie_tick))
    if scope=='complete_with_changed_quarters':
        for slot in accepted:
            recipe=recipes[slot];off,end=recipe['off'],recipe['end']
            ticks=sorted(set(float(t)for t in range(end+1))|
                         {step/4 for step in range(4*off+1,4*end+1)})
            for tick in ticks:
                changed=off<tick<=end
                phase='endpoint_plate'if tick==end else('changed_recovery_quarter_diagnostic'if changed else'integer_prefix_context')
                add(slot,slot,tick,phase,int(tick)if tick.is_integer()and tick<end else None)
                rows[-1]['changed_recovery_quarter']=changed
    elif scope in('complete','contact'):
        for slot in accepted:
            r=recipes[slot];on=moves[slot]['markers']['HIT_1_ON']
            times=range(r['end']+1) if scope=='complete' else sorted({0.,float(max(1,on-2)),float(on),
                float(r['off']),r['off']+.25,(r['off']+r['ready'])/2,float(r['ready']),float(r['end'])})
            for tick in times:
                add(slot,slot,tick,'endpoint_plate'if tick==r['end']else scope,
                    tick if scope=='complete'and tick<r['end']else None)
        if scope=='contact':
            for receiver in dict.fromkeys('JAB2'if s=='JAB1'else'JAB3'for s in accepted):
                on=moves[receiver]['markers']['HIT_1_ON']
                for tick in(0,max(1,on-2),on):
                    if not any(r['slot']==receiver and r['packet_sample_tick']==tick for r in rows):
                        add('receiver-'+receiver,receiver,tick,'unchanged_receiver_windup_contact')
    else:
        need(transition is not None,'One explicit transition case required')
        if transition.startswith('WAIT-'):
            incoming='IDLE';tick=int(transition[5:]);receiver='JAB2'
            need(tick in envelope['moves']['JAB2']['after_Jab1_Wait_followup_pose_domain'],
                 'Wait followup outside exact original legal domain')
            add(transition,incoming,tick,'incoming_Wait_source_illustration',0)
            add(transition,receiver,0,'loaded0_untimed_API_instant')
            first=1
        else:
            incoming,value=transition.rsplit('-',1);tick=int(value)
            need(incoming in('JAB1','JAB2'),'Unknown predecessor')
            receiver='JAB2'if incoming=='JAB1'else'JAB3'
            need(tick in envelope['moves'][receiver]['in_status_legal_pose_clocks'],'Incoming outside exact native legal envelope')
            add(transition,incoming,tick-2,'previous_completed_GC_source_proxy',0)
            add(transition,incoming,tick-1,'last_completed_GC_source_proxy',1)
            add(transition,incoming,tick,'incoming_SetStatus_untimed_API_instant')
            add(transition,receiver,0,'loaded0_untimed_API_instant')
            first=2
        on=moves[receiver]['markers']['HIT_1_ON']
        for t in range(1,on+3):add(transition,receiver,t,'completed_receiver_GC_source_proxy',first+t-1)
    need(rows,'Empty accepted-take preview domain')
    return rows


def decoded_worlds(tracks,profile,tick):
    """Explicit packet TRS; no fake DObj identities or native clock claim."""
    worlds=[];radii=[]
    need(set(tracks)==set(range(26)),'Full original26-track packet required')
    for i in range(25):
        v=unpack_pose(tracks[i].sample(tick))
        need(len(v)==9 and all(x is not None and math.isfinite(x)for x in v),'Missing/nonfinite explicit packet channels')
        x,y,z=v[:3];cx,sx,cy,sy,cz,sz=math.cos(x),math.sin(x),math.cos(y),math.sin(y),math.cos(z),math.sin(z)
        rx=np.array([[1,0,0,0],[0,cx,-sx,0],[0,sx,cx,0],[0,0,0,1]],dtype=np.float64)
        ry=np.array([[cy,0,sy,0],[0,1,0,0],[-sy,0,cy,0],[0,0,0,1]],dtype=np.float64)
        rz=np.array([[cz,-sz,0,0],[sz,cz,0,0],[0,0,1,0],[0,0,0,1]],dtype=np.float64)
        trans=np.eye(4);trans[:3,3]=v[3:6];scale=np.diag((*v[6:9],1.))
        local=np.eye(4);radius=np.zeros((4,4))
        for factor in(trans,rz,ry,rx,scale):local,radius=D.mm(local,radius,factor,np.zeros((4,4)))
        parent=profile['joints'][i]['parent']
        if parent is not None:local,radius=D.mm(worlds[parent],radii[parent],local,radius)
        worlds.append(local);radii.append(radius)
    return worlds,radii


def apply_decoded(worlds,radii,conversion,inverse,inverse_radius,vertex_rows):
    """Same frozen display arithmetic, explicit offline packet world inputs."""
    saved=[];max_quant=max_forward=max_bound=0.;components=0
    for obj,points,signature in vertex_rows:
        D.identity_world(obj);need(D.topology(obj)==signature,'Topology/UV/material/owner data changed')
        need(all(not m.show_render and not m.show_viewport for m in obj.modifiers),'Decoded geometry received a second armature deformation')
        checks=[]
        for index,owner,point in points:
            native,nr=D.mv(worlds[owner],radii[owner],point,np.zeros(4))
            source,sr=D.mv(inverse,inverse_radius,native,nr)
            need(abs(source[3]-1)<=sr[3],'Unexpected projective display transform')
            q,qr=D.quantization(source[:3]);obj.data.vertices[index].co=tuple(float(x)for x in q)
            checks.append((index,q,qr,source,sr,native,nr))
        obj.data.update();saved.append((obj,checks))
    bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get()
    for obj,checks in saved:
        D.identity_world(obj);evaluated=obj.evaluated_get(deps);mesh=evaluated.to_mesh()
        try:
            need(len(mesh.vertices)==len(obj.data.vertices),'Decoded display changed vertex topology')
            for index,q,qr,source,sr,native,nr in checks:
                actual=np.array((*mesh.vertices[index].co,1.),dtype=np.float64)
                need(struct.pack('>3f',*actual[:3])==struct.pack('>3f',*q),'Display vertex differs from rounded direct reference')
                forward,fr=D.mv(conversion,np.zeros((4,4)),actual,np.r_[D.outward(sr[:3]+qr),sr[3]])
                budget=D.outward(fr+nr);error=np.abs(forward-native)
                need(bool(np.all(error<=budget)),'Decoded DISPLAY arithmetic exceeds operand-derived bounds')
                max_quant=max(max_quant,float(np.max(np.abs(actual[:3]-source[:3]))))
                max_forward=max(max_forward,float(np.max(error[:3])));max_bound=max(max_bound,float(np.max(budget[:3])))
                components+=3
        finally:evaluated.to_mesh_clear()
    return dict(components=components,all_F32_coordinates_bit_exact=True,maximum_source_rounding_error=max_quant,
        maximum_forward_native_unit_error=max_forward,maximum_analytic_radius=max_bound,
        reference='Ideal explicit native16 LIN packet samples, common-model unrounded source vertices; not actual CPU/RSP/packed-vertex/GPU output')


def main():
    ap=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in('package','candidate','authoring','readiness','output'):ap.add_argument('--'+name,type=Path,required=True)
    ap.add_argument('--subject',choices=('candidate',),required=True)
    ap.add_argument('--representation',choices=('source','decoded'),required=True)
    ap.add_argument('--view',choices=('front','right'),required=True)
    ap.add_argument('--scope',choices=('complete_with_changed_quarters',),required=True)
    ap.add_argument('--transition')
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing Root sole lease required')
    ready=json.loads(a.readiness.read_bytes())
    need(ready['schema']=='boris-binding-ready-recovery-preview-readiness-v1' and ready['Root_render_authorized']is True,
         'DISABLED: Root saved-take render review pending')
    need(isinstance(ready['actual_authoring_SHA256'],str)and len(ready['actual_authoring_SHA256'])==64,
         'DISABLED: actual complete saved source receipt pending')
    package,candidate,out=map(D.safe,(a.package,a.candidate,a.output))
    need(not out.exists()and out.is_relative_to(ROOT/'artifacts/boris')and
         not out.is_relative_to(package)and not out.is_relative_to(candidate),'Fresh disjoint preview output required')
    need(a.authoring.resolve()==candidate/'authoring.json'and sha(a.authoring)==ready['actual_authoring_SHA256'],
         'Actual source-study receipt differs')
    author=json.loads(a.authoring.read_bytes())
    need(author['schema']in('boris-private-direct-ready-recovery-source-study-v1','boris-private-direct-ready-recovery-source-study-v2',
         'boris-private-direct-ready-recovery-source-study-v3','boris-private-direct-ready-recovery-source-study-v5') and
         author['passed']is True and author['source_saved']is True and author['complete129_unchanged']is True and
         author['consumed_source_helpers_unchanged']is True and author['readiness_unchanged']is True and
         author['full_selected82_RAW_repeat_exact']is True and author['full_original82_RAW_history_exact']is True and
         author['original80_actions_assets_rig_exact']is True,'Complete protected saved study/readback required')
    before129,before_candidate=inventory(package),inventory(candidate)
    need(before129==ready['package129_RAW']==author['package129_RAW']and len(before129)==129,'Current129 identity differs')
    accepted=author['accepted_source_takes']
    need(accepted and set(accepted).issubset({'JAB1','JAB2'})and len(set(accepted))==len(accepted)and
         accepted==ready['accepted_takes']and author['source_Action_count']==80+len(accepted)==ready['source_Action_count'],
         'Actual81/82 source/take census differs; held take is not invented')
    scene_path=D.safe(Path(author['saved_source']))
    need(scene_path==candidate/'boris-ready-recovery.blend'and sha(scene_path)==author['saved_source_SHA256']==ready['saved_scene_SHA256']and
         Path(bpy.data.filepath).resolve()==scene_path,'Load exact saved candidate scene; no canonical fallback')
    protected={str(a.readiness.resolve()):sha(a.readiness),str(a.authoring.resolve()):sha(a.authoring)}
    for p,h in ready['code_and_evidence_RAW'].items():need(sha(ROOT/p)==h,'Prepared preview input differs: '+p);protected[str(ROOT/p)]=h
    original=snapshot();need(original==author['saved_source_snapshot']and len(original['actions'])==80+len(accepted),
         'Actual source assets/Action census differs from saved readback')
    compare(author['original_snapshot'],original)
    old=load_bindings(package/'animation_sources.json');selected=load_bindings(candidate/'selected-bindings.json')
    need(set(old)==set(selected)and len(old)==82,'Exact82 active bindings required')
    for slot in old:
        expected=dict(old[slot])
        if slot in accepted:expected['action']=author['recipes'][slot]['action']
        need(selected[slot]==expected,'Undeclared binding or timing change: '+slot)
        p=candidate/'selected-motions'/f'{slot}.bin'
        need(sha(p)==author['saved_repeat82_exports'][slot]['sha256'],'Saved selected packet differs: '+slot)
        if slot not in accepted:need(p.read_bytes()==(package/'animations'/f'{slot}.bin').read_bytes(),'Unchanged packet differs')
    need({p.name for p in(candidate/'selected-motions').iterdir()}=={s+'.bin'for s in selected},'Selected packet directory has an undeclared resource')
    profile=json.loads((package/'profile.json').read_bytes());melee=json.loads((package/'melee.json').read_bytes())
    moves={m['slot']:m for m in melee['moves']};envelope=json.loads((ROOT/ready['legal_envelope_relative']).read_bytes())
    need(profile['engine']['common_start']==4 and [j['index']for j in profile['joints']if j['setup']]==list(range(25))and
         melee['hand_scales']['normal']==1.25 and all(moves[s]['size']==2 for s in('JAB1','JAB2','JAB3')),
         'Original25 enabled+inactive heavy/normal hand class contract differs')
    cases=cases_for(a.scope,a.transition,accepted,author['recipes'],moves,envelope)
    need(accepted==['JAB1','JAB2']and len(cases)==119 and
         sum(c.get('changed_recovery_quarter',False)for c in cases)==100,
         'V3 requires actual saved two-take82 source and complete119/100 union')
    bindings=old if a.subject=='baseline'else selected
    packets={slot:decode_tracks(((package/'animations')if a.subject=='baseline'else(candidate/'selected-motions')).joinpath(slot+'.bin').read_bytes(),26)
             for slot in {c['slot']for c in cases}}
    exports=author['fresh_original82_before']if a.subject=='baseline'else author['saved_repeat82_exports']
    rig=bpy.data.objects['HumanoidRig'];D.identity_world(rig)
    need(not any(b.constraints for b in rig.pose.bones),'No live pose constraints/rest defaults allowed')
    conversion=Matrix(profile['authoring_to_runtime']).to_4x4();bind=runtime_world_matrices(profile)
    triangles=collect_triangles(profile,rig,load_weapons(package/'weapons.json'),[load_up_special(package/'up_special.json')['prop']])
    need(not any(t['joint']==25 for t in triangles),'Inactive heavy owns geometry')
    saved_action=rig.animation_data.action;saved_slot=rig.animation_data.action_slot
    scene=bpy.context.scene;saved_frame=(scene.frame_current,scene.frame_subframe);saved_basis={b.name:b.matrix_basis.copy()for b in rig.pose.bones}
    saved_camera=scene.camera;backups={};source_coordinates={};materials={};records=[];failure=None;camera=None
    report=dict(schema='boris-binding-aware-ready-recovery-render-v3',passed=False,subject=a.subject,
        representation=a.representation,view=a.view,scope=a.scope,transition=a.transition,cases=cases,records=records,
        actual_authoring_SHA256=sha(a.authoring),saved_source_SHA256=sha(scene_path),source_Action_count=80+len(accepted),
        accepted_takes=accepted,source_saved=False,no_native_CPU_or_FP_or_clock_writes=True,
        native_display_RSP_GPU_gameplay_or_public_accepted=False,visible_acting_accepted=False,
        timing='Nominal60Hz for paced states only. Setter incoming/loaded0 are separate untimed plates. Finite endpoints separate; any GIF looping must be disclosed.')
    report['numeric_authority_scope']={s:author['takes'][s]['audit'].get('qualification_scope',
        'Original V1/V2 expanded diagnostic; only actual passed/saved take may render')for s in accepted}
    report['inherited_prefix_quarter_debt_retained']={s:author['takes'][s]['audit'].get(
        'inherited_prefix_global_mesh_bound_passed',True)is False for s in accepted}
    report['visual_coverage']=dict(unique_poses=len(cases),
        integer_clip_states=sum(float(c['packet_sample_tick']).is_integer()for c in cases),
        changed_recovery_quarters=sum(c.get('changed_recovery_quarter',False)for c in cases),
        added_fractional_states=sum(not float(c['packet_sample_tick']).is_integer()for c in cases),
        inherited_prefix_fractions_rendered=False,
        fractional_states_diagnostic_only=True,finite_endpoints_excluded_from_nominal_movie=True)
    out.mkdir()
    try:
        report['object_worlds']={o.name:D.identity_world(o)for o in scene.objects if o.type=='MESH'}
        need(not Path(np.__file__).resolve().is_relative_to(ROOT/'.venv'),'Workspace NumPy shadows Blender NumPy')
        report['numpy']=dict(version=np.__version__,module=np.__file__)
        c64=np.asarray(conversion,dtype=np.float64);inverse,ir,inverse_proof=D.inverse_reference(c64)
        report['inverse_proof']=inverse_proof
        visible=[]
        for obj in list(scene.objects):
            if obj.type!='MESH':continue
            backups[obj.name]=(obj.data,obj.hide_render,[(m,m.show_viewport,m.show_render)for m in obj.modifiers])
            obj.data=obj.data.copy();role=obj.get('boris_role')
            obj.hide_render=role in('weapon','weapon_flash','special_prop')or role=='hand_variant'and obj.get('boris_hand_size')!=2
            if obj.hide_render:continue
            if role is None:
                groups={g.index for g in obj.vertex_groups if g.name in('hand.L','hand.R')}
                owners={v.index for v in obj.data.vertices if any(g.group in groups and g.weight>.5 for g in v.groups)}
                bm=bmesh.new();bm.from_mesh(obj.data);bm.verts.ensure_lookup_table()
                bmesh.ops.delete(bm,geom=[f for f in bm.faces if all(v.index in owners for v in f.verts)],context='FACES')
                bm.to_mesh(obj.data);bm.free()
            for i,mat in enumerate(obj.data.materials):
                if mat.name not in materials:materials[mat.name]=D.emission_copy(mat)
                obj.data.materials[i]=materials[mat.name]
            source_coordinates[obj.name]=[v.co.copy()for v in obj.data.vertices];visible.append(obj)
        authenticated={(t['joint'],struct.pack('>3f',*v))for t in triangles for v in t['vertices']
            if('role'not in t and t['joint']not in(6,12))or t.get('hand_variant_id')in('slapper_2x_l','slapper_2x_r')}
        vertex_rows=D.source_vertex_rows(visible,profile,[m.inverted()for m in bind],conversion,authenticated)
        hands=[o for o in visible if o.get('boris_role')=='hand_variant']
        need(len(hands)==2 and {o.get('boris_hand_side')for o in hands}=={'L','R'}and
             all(o.get('boris_hand_scale')==1.25 for o in hands),'Exact two original normal hand meshes required')
        report['visible_meshes']=[o.name for o in visible]
        def pose(case):
            slot,tick=case['slot'],case['packet_sample_tick'];ex=exports[slot]
            need(0<=tick<=ex['duration_ticks'],'Explicit sample is outside the finite original resource')
            if a.representation=='source':
                for obj in visible:
                    for v,co in zip(obj.data.vertices,source_coordinates[obj.name]):v.co=co
                    obj.data.update()
                    for m,vp,re in backups[obj.name][2]:m.show_viewport=vp;m.show_render=re
                frame=(ex['source_start']+(ex['source_end']-ex['source_start'])*tick/ex['duration_ticks']if ex['retimed']
                       else ex['source_start']+tick*ex['source_fps']/60)
                sample(rig,bpy.data.actions[bindings[slot]['action']],frame)
                return dict(source_action=bindings[slot]['action'],source_frame=frame,actual_saved_source_evaluated=True)
            for obj in visible:
                for m in obj.modifiers:m.show_viewport=False;m.show_render=False
            worlds,radii=decoded_worlds(packets[slot],profile,tick)
            return apply_decoded(worlds,radii,c64,inverse,ir,vertex_rows)
        report['all_pose_audits_before_pixels']=[pose(c)for c in cases]
        scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4
        scene.render.resolution_x=384;scene.render.resolution_y=384;scene.render.resolution_percentage=100
        scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='Standard';scene.render.film_transparent=False
        bpy.ops.object.camera_add();camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=2.5;scene.camera=camera
        camera.location=D.VIEWS[a.view];camera.rotation_euler=(Vector((0,0,1.))-camera.location).to_track_quat('-Z','Y').to_euler()
        for index,case in enumerate(cases):
            audit=pose(case);path=out/f'{index:03d}-{case["group"]}-{case["slot"]}-t{case["packet_sample_tick"]:06.2f}.png'
            scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
            records.append(dict(**case,path=str(path),SHA256=sha(path),pose_audit=audit,
                source_action=bindings[case['slot']]['action'],representation=a.representation,view=a.view))
        need(len(records)==len(cases),'Incomplete requested render domain');report['passed']=True
    except BaseException as e:
        failure=e;report.update(error=repr(e),traceback=traceback.format_exc())
    finally:
        for name,(data,hidden,modifiers)in backups.items():
            obj=bpy.data.objects[name];obj.data=data;obj.hide_render=hidden
            for m,vp,re in modifiers:m.show_viewport=vp;m.show_render=re
        rig.animation_data.action=saved_action
        if saved_action:rig.animation_data.action_slot=saved_slot
        scene.frame_set(saved_frame[0],subframe=saved_frame[1]);apply(rig,saved_basis)
        scene.camera=saved_camera
        if camera:bpy.data.objects.remove(camera,do_unlink=True)
        restored=True
        try:compare(original,snapshot())
        except BaseException as e:
            restored=False;report['in_memory_restore_error']=repr(e)
            if failure is None:failure=e
        checks=dict(canonical129_unchanged=inventory(package)==before129,candidate_source_exports_unchanged=inventory(candidate)==before_candidate,
            original_authored_blocks_restored=restored,code_evidence_readiness_unchanged=all(sha(Path(p))==h for p,h in protected.items()))
        report.update(protections=checks,passed=report['passed']and all(checks.values()))
        with(out/'render.json').open('xb')as f:f.write((json.dumps(report,indent=2)+'\n').encode())
    print(json.dumps(dict(output=str(out/'render.json'),SHA256=sha(out/'render.json'),passed=report['passed'],images=len(records))))
    if failure:raise failure
    need(report['passed'],'Read-only recovery preview refused')


if __name__=='__main__':main()
