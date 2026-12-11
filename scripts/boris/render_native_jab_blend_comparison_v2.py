"""V2 direct rigid-source display with double arithmetic/F32 storage proof.

Uses the selected saved scene and inverse of the existing Humanoid exporter.
No native CPU is instantiated and no native FP/pose/clock is written. A real
whole smoke and Root's render authorization must be pinned before any image.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import stat
import struct
import sys
import traceback

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT)) # Never prepend workspace .venv to Blender Python.
import bpy
import bmesh
import numpy as np
from mathutils import Matrix,Vector
from scripts.boris.source_snapshot import snapshot,compare
from scripts.boris.melee import load_melee
from scripts.boris.weapons import load_weapons
from scripts.boris.up_special import load_up_special
from scripts.humanoid.rig import RIG_NAME,runtime_world_matrices,expected_bone_matrices
from scripts.humanoid.export_model import collect_triangles

BASELINE='2ad2f991d4353381eb292c575a0c7d2ed35b5906556631eea970b99908681f31'
SOURCE='b9962a7657db18da99c8ee1a82a1bfe88ea1a2aee4095432129e53bf32801286'
PROFILE='1ab900b6d35774f0093397f865258220f903fddede22909da2ad7e89d2a690af'
VIEWS={'front':(0,-6,1.55),'right':(6,-.35,1.55)}


def need(ok,message):
    if not ok:raise ValueError(message)


def safe(path):
    p=Path(path).absolute()
    for part in(*reversed(p.parents),p):
        if part.exists():
            s=part.lstat()
            need(not stat.S_ISLNK(s.st_mode) and not getattr(s,'st_file_attributes',0)&0x400,
                 'Reparse source/output refused: '+str(part))
    return p


def sha(path):return hashlib.sha256(safe(path).read_bytes()).hexdigest()
def load(path):return json.loads(safe(path).read_bytes())
def inventory(path):
    base=safe(path);result={}
    for p in sorted(base.rglob('*')):
        safe(p)
        if p.is_file():result[p.relative_to(base).as_posix()]=sha(p)
        else:need(p.is_dir(),'Nonregular protected input')
    return result


def joins(context):
    rows=[]
    for before,after in((0xBE,0xBF),(0xBF,0xDC)):
        found=[e for e in context['events'] if e['kind']=='SetStatus' and e['returned'] is True
               and e['before']['status']==before and e['after']['status']==after]
        need(len(found)==1,'One actual returned handoff per target required')
        rows.append(found[0])
    return rows


def select_frames(baseline,private):
    old,new=joins(baseline),joins(private)
    need([r['iteration'] for r in old]==[r['iteration'] for r in new],
         'Native handoff iterations differ; no visual time realignment')
    need([r['before']['clock'] for r in old]==[10.,12.]==[r['before']['clock'] for r in new],
         'This first comparison is the actual early10/12 case only')
    key=lambda c:[(r['iteration'],r['held'],r['tap'],r['release'],r['raw']) for r in c['controller_inputs']]
    need(key(baseline)==key(private),'Actual raw controller sequences differ')
    first,last=old[0]['iteration']-1,old[1]['iteration']+6
    subjects={}
    for role,c in(('baseline129',baseline),('private131',private)):
        frames={r['iteration']:r for r in c['frames']}
        need(len(frames)==len(c['frames']),'Duplicate actual completed-GC frame')
        subjects[role]=[frames[i] for i in range(first,last+1)]
    for a,b in zip(subjects['baseline129'],subjects['private131']):
        need(all(a[k]==b[k] for k in('iteration','status','motion','clock','LR')) and
             a['status'] in(0xBE,0xBF,0xDC),'Window must retain matching actual jab clocks; Wait/guns excluded')
    return subjects,dict(first=first,last=last,states_per_role=last-first+1,
        real_handoff_iterations=[r['iteration'] for r in old],nominal_seconds=(last-first+1)/60.)


U64=2.**-53
G4=float(np.nextafter(4*U64/(1-4*U64),np.inf))
G64=float(np.nextafter(64*U64/(1-64*U64),np.inf))


def outward(radius):
    # The positive radius calculation has fewer than64 operations/component.
    return np.nextafter(np.asarray(radius,dtype=np.float64)/(1-G64),np.inf)


def mm(a,ra,b,rb):
    return a@b,outward(np.abs(a)@rb+ra@np.abs(b)+ra@rb+G4*(np.abs(a)@np.abs(b)))


def mv(a,ra,b,rb):
    return a@b,outward(np.abs(a)@rb+ra@np.abs(b)+ra@rb+G4*(np.abs(a)@np.abs(b)))


def inverse_reference(matrix):
    inverse=np.linalg.inv(matrix)
    residual=outward(np.abs(np.eye(4)-matrix@inverse)+G4*(np.abs(matrix)@np.abs(inverse)))
    eta=float(np.max(np.sum(residual,axis=1)))
    need(eta<1,'Conversion inverse lacks a finite residual bound')
    # Neumann-series norm bound ||A^-1-X||inf <= ||X||inf eta/(1-eta).
    radius=float(np.nextafter(float(np.linalg.norm(inverse,ord=np.inf))*eta/(1-eta)/(1-G64),np.inf))
    return inverse,np.full((4,4),radius),dict(residual_inf=eta,inverse_entry_radius=radius,
        condition_inf=float(np.linalg.cond(matrix,p=np.inf)))


def identity_world(obj):
    matrix=[[float(obj.matrix_world[r][c]) for c in range(4)] for r in range(4)]
    need(all(matrix[r][c]==float(r==c) for r in range(4) for c in range(4)),
         'Display requires exact proved object/rig world identity: '+obj.name+' '+repr(matrix))
    return matrix


def topology(obj):
    value=dict(faces=[(list(p.vertices),p.material_index,p.use_smooth) for p in obj.data.polygons],
        UVs={uv.name:[list(x.uv) for x in uv.data] for uv in obj.data.uv_layers},
        weights=[[(obj.vertex_groups[g.group].name,g.weight) for g in v.groups] for v in obj.data.vertices],
        materials=[m.name for m in obj.data.materials])
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def source_vertex_rows(objects,profile,bind_inverse,conversion,authenticated):
    names={j['name']:j['index'] for j in profile['joints']};rows=[]
    for obj in objects:
        identity_world(obj);points=[]
        for index in sorted({i for p in obj.data.polygons for i in p.vertices}):
            vertex=obj.data.vertices[index]
            owners=[(names.get(obj.vertex_groups[g.group].name),g.weight) for g in vertex.groups if g.weight>1e-6]
            need(len(owners)==1 and owners[0][0] in range(25) and abs(owners[0][1]-1)<1e-6,
                 'Rendered vertex needs one recorded body owner; no hidden-node defaults')
            owner=owners[0][0];point=bind_inverse[owner]@conversion@vertex.co
            need((owner,struct.pack('>3f',*point)) in authenticated,
                 'Visible source point absent from actual exporter-authenticated triangles')
            points.append((index,owner,np.array((*point,1.),dtype=np.float64)))
        rows.append((obj,points,topology(obj)))
    return rows


def reference_worlds(frame,profile):
    rows=frame['body']
    need([r['source_joint'] for r in rows]==list(range(25)) and len({r['DObj'] for r in rows})==25
         and all(r['DObj'] for r in rows),'Exact actual25 body domain required')
    worlds=[];radii=[]
    for i,row in enumerate(rows):
        v=row['TRS'];need(len(v)==9 and all(type(x) in(int,float) and math.isfinite(x) for x in v),
                         'Finite complete native localTRS required')
        x,y,z=v[:3];cx,sx,cy,sy,cz,sz=math.cos(x),math.sin(x),math.cos(y),math.sin(y),math.cos(z),math.sin(z)
        rx=np.array([[1,0,0,0],[0,cx,-sx,0],[0,sx,cx,0],[0,0,0,1]],dtype=np.float64)
        ry=np.array([[cy,0,sy,0],[0,1,0,0],[-sy,0,cy,0],[0,0,0,1]],dtype=np.float64)
        rz=np.array([[cz,-sz,0,0],[sz,cz,0,0],[0,0,1,0],[0,0,0,1]],dtype=np.float64)
        trans=np.eye(4);trans[:3,3]=v[3:6];scale=np.diag((*v[6:9],1.))
        local=np.eye(4);radius=np.zeros((4,4))
        for factor in(trans,rz,ry,rx,scale):local,radius=mm(local,radius,factor,np.zeros((4,4)))
        parent=profile['joints'][i]['parent']
        if parent is not None:local,radius=mm(worlds[parent],radii[parent],local,radius)
        worlds.append(local);radii.append(radius)
    return worlds,radii


def quantization(value):
    q=np.asarray(value,dtype=np.float32);need(np.all(np.isfinite(q)),'Display coordinates overflow F32')
    down=np.nextafter(q,np.float32(-np.inf),dtype=np.float32).astype(np.float64)
    up=np.nextafter(q,np.float32(np.inf),dtype=np.float32).astype(np.float64);center=q.astype(np.float64)
    radius=outward(np.maximum(up-center,center-down)/2)
    need(np.all(np.abs(center-value)<=radius),'F32 conversion violates analytic half-neighbor-ULP bound')
    return center,radius


def apply_recorded(frame,profile,conversion,inverse,inverse_radius,vertex_rows):
    worlds,radii=reference_worlds(frame,profile);saved=[];max_quant=max_forward=max_bound=0.;components=0
    for obj,points,signature in vertex_rows:
        identity_world(obj);need(topology(obj)==signature,'Display changed original topology/UV/material/owner data')
        need(all(not m.show_render and not m.show_viewport for m in obj.modifiers),'Display copy received second armature deformation')
        checks=[]
        for index,owner,point in points:
            native,nr=mv(worlds[owner],radii[owner],point,np.zeros(4))
            source,sr=mv(inverse,inverse_radius,native,nr)
            need(abs(source[3]-1)<=sr[3],'Unexpected projective display transform')
            q,qr=quantization(source[:3]);obj.data.vertices[index].co=tuple(float(x) for x in q)
            checks.append((index,q,qr,source,sr,native,nr))
        obj.data.update();saved.append((obj,checks))
    bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get()
    for obj,checks in saved:
        identity_world(obj);evaluated=obj.evaluated_get(deps);mesh=evaluated.to_mesh()
        try:
            need(len(mesh.vertices)==len(obj.data.vertices),'Display changed vertex topology')
            for index,q,qr,source,sr,native,nr in checks:
                actual=np.array((*mesh.vertices[index].co,1.),dtype=np.float64)
                need(struct.pack('>3f',*actual[:3])==struct.pack('>3f',*q),
                     'Visible vertex is not bit-exact rounded direct reference')
                forward,fr=mv(conversion,np.zeros((4,4)),actual,np.r_[outward(sr[:3]+qr),sr[3]])
                budget=outward(fr+nr);error=np.abs(forward-native)
                need(np.all(error<=budget),'Display error exceeds operand-derived double+F32 budget: '+
                     repr(dict(mesh=obj.name,vertex=index,error=error.tolist(),budget=budget.tolist())))
                max_quant=max(max_quant,float(np.max(np.abs(actual[:3]-source[:3]))))
                max_forward=max(max_forward,float(np.max(error[:3])));max_bound=max(max_bound,float(np.max(budget[:3])))
                components+=3
        finally:evaluated.to_mesh_clear()
    return dict(source_vertex_components=components,all_stored_F32_coordinates_bit_exact=True,
        maximum_source_F32_rounding_error=max_quant,maximum_forward_native_unit_error=max_forward,
        maximum_analytic_forward_radius=max_bound,
        budget='gamma4 for each binary64 dot; propagated operand/inverse residual radii plus exact F32 half-neighbor grid. No observed-error fitting.',
        reference='Common-model binary64 hierarchy from actual25 F32 TRS and library-rounded sin/cos; not native RSP/CPU matrices or packed vertices')


def emission_copy(material):
    mat=material.copy();nodes=mat.node_tree.nodes
    tex=next((n for n in nodes if n.type=='TEX_IMAGE'),None)
    output=next((n for n in nodes if n.type=='OUTPUT_MATERIAL'),None)
    need(output is not None,'Original material output missing')
    emission=nodes.new('ShaderNodeEmission')
    if tex:
        need(tex.image and tex.image.packed_file,'Only authenticated packed source textures may render')
        alpha=any(link.from_socket==tex.outputs['Alpha'] for link in mat.node_tree.links)
        mat.node_tree.links.new(tex.outputs['Color'],emission.inputs['Color'])
        if alpha:
            transparent=nodes.new('ShaderNodeBsdfTransparent');mix=nodes.new('ShaderNodeMixShader')
            mat.node_tree.links.new(tex.outputs['Alpha'],mix.inputs[0])
            mat.node_tree.links.new(transparent.outputs[0],mix.inputs[1])
            mat.node_tree.links.new(emission.outputs[0],mix.inputs[2])
            mat.node_tree.links.new(mix.outputs[0],output.inputs['Surface'])
        else:mat.node_tree.links.new(emission.outputs[0],output.inputs['Surface'])
    else:
        bsdf=next(n for n in nodes if n.type=='BSDF_PRINCIPLED');rgba=bsdf.inputs['Base Color'].default_value
        emission.inputs['Color'].default_value=(*(v/12.92 if v<=.04045 else((v+.055)/1.055)**2.4 for v in rgba[:3]),1)
        mat.node_tree.links.new(emission.outputs[0],output.inputs['Surface'])
    return mat


def main():
    ap=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in('source129','stage131','baseline-native','private-native','baseline-preview','readiness','output'):
        ap.add_argument('--'+name,type=Path,required=True)
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root sole heavy lease required')
    ready=load(a.readiness)
    need(ready['schema']=='boris-private131-recorded-pose-render-readiness-v2' and
         ready['Root_render_authorized'] is True,'DISABLED: Root render review pending')
    need(type(ready['private_whole_smoke_sha256']) is str and len(ready['private_whole_smoke_sha256'])==64,
         'DISABLED: actual complete private smoke pending')
    source,stage,out=map(safe,(a.source129,a.stage131,a.output))
    need(not out.exists() and out.is_relative_to(ROOT/'artifacts/boris') and
         not out.is_relative_to(source) and not out.is_relative_to(stage),'Fresh separate render output required')
    protected={str(safe(a.readiness)):sha(a.readiness)}
    for p,h in ready['consumed_RAW'].items():need(sha(ROOT/p)==h,'Prepared render input differs: '+p);protected[str(ROOT/p)]=h
    for p in(a.baseline_native,a.private_native,a.baseline_preview):
        need(not out.is_relative_to(safe(p).parent),'Output may not mutate a consumed receipt tree')
        protected[str(safe(p))]=sha(p)
    need(sha(a.baseline_native)==BASELINE and sha(a.private_native)==ready['private_whole_smoke_sha256'] and
         sha(a.baseline_preview)==ready['baseline_preview_sha256'],'Exact actual render subject pins required')
    old,new=load(a.baseline_native),load(a.private_native);preview=load(a.baseline_preview)
    need(old['passed'] is True and new['passed'] is True and new['mode']=='smoke' and
         new['schema']=='boris-private131-real-controller-runtime-blend-v3' and
         old['protections']['all_inputs_unchanged'] is True and new['protections']['all_inputs_unchanged'] is True and
         new['ROM_sha256']==ready['private_ROM_sha256'] and preview['passed'] is True and
         preview['all_inputs_unchanged'] is True,
         'Whole actual original/private native receipts required')
    before129,before131=inventory(source),inventory(stage)
    need(len(before129)==129 and len(before131)==131 and old['source129_RAW']==before129 and
         new['source131_RAW']==before131 and preview['complete129_RAW']==before129,
         'Exact saved source129/staged131/native role identities required')
    need(set(before131)==set(before129)|{'BorisJabBlend.asm','jab_blend_data.asm'} and
         all(before131[n]==h for n,h in before129.items() if n not in('main.asm','BorisMelee.asm')) and
         before129['boris.blend']==SOURCE and before129['profile.json']==PROFILE and
         old['actual_Main_model']==new['actual_Main_model'],'Unchanged selected scene/profile/Main/model required')
    need(Path(bpy.data.filepath).absolute()==source/'boris.blend','Load the explicit original scene; no canonical fallback')
    candidates=[c for c in old['contexts'] if c['facing']==1 and c['scenario']=='chain']
    need(len(candidates)==1 and len(new['contexts'])==1 and new['contexts'][0]['facing']==1 and
         new['contexts'][0]['scenario']=='early_chain','Only the earned +1 early-chain comparison is selected')
    private=new['contexts'][0]
    need(private['passed'] is True and not private['rate_or_missed_clock_branch_witnesses'] and
         private['actual_fallback_conditional_decisions'] and
         all(r['taken'] is False for r in private['actual_fallback_conditional_decisions']),
         'Actual branch-corrected normal-rate smoke required')
    subjects,window=select_frames(candidates[0],private)
    profile=load(source/'profile.json');melee=load_melee(source/'melee.json')
    moves={m['slot']:m for m in melee['moves']}
    need(all(moves[s]['size']==2 for s in('JAB1','JAB2','JAB3')) and melee['hand_scales']['normal']==1.25,
         'Declared melee class2/actual1.25x geometry required')
    rig=bpy.data.objects.get(RIG_NAME);need(rig and rig.type=='ARMATURE','Actual source rig missing')
    need([j['index'] for j in profile['joints'] if j['setup']]==list(range(25)),
         'Exact recorded25 plus inactive heavy source descriptor required')
    need(not any(b.constraints for b in rig.pose.bones),'Live constraints cannot substitute for recorded transforms')
    original=snapshot();need(original==preview['source_snapshot'],'Actual source asset fingerprints differ from reviewed baseline')
    triangles=collect_triangles(profile,rig,load_weapons(source/'weapons.json'),[load_up_special(source/'up_special.json')['prop']])
    need(not any(t['joint']==25 for t in triangles),'Inactive heavy owns geometry: no missing-pose default allowed')
    bind=runtime_world_matrices(profile);conversion=Matrix(profile['authoring_to_runtime']).to_4x4()
    rest=[rig.data.bones[j['name']].matrix_local.copy() for j in profile['joints']]
    expected=expected_bone_matrices(profile)
    need(all(max(abs(a[r][c]-b[r][c]) for r in range(4) for c in range(4))<=2e-5 for a,b in zip(rest,expected)),
         'Actual selected rig rest/bind contract differs')
    mesh_backups={};records=[];failure=None
    report=dict(schema='boris-recorded-native-pose-source-status-render-v2',passed=False,
        baseline_native_sha256=sha(a.baseline_native),private_native_sha256=sha(a.private_native),
        source_scene_sha256=SOURCE,source_profile_sha256=PROFILE,window=window,records=records,
        all25_recorded_source_owners=True,inactive_heavy_not_invented=True,melee_class=2,melee_linear_scale=1.25,
        source_snapshot=original,consumed_RAW=protected,source_status_reconstruction_only=True,
        native_CPU_or_FP_or_clock_writes=False,native_display_or_GPU_or_public_acceptance=False,
        visible_polish_accepted=False,nominal_rate=60,source_vertices_are_unrounded=True)
    out.mkdir(parents=True) # Input gates passed; retain any later failed reconstruction before pixels.
    try:
        report['rig_world_matrix']=identity_world(rig)
        report['source_object_world_matrices']={o.name:identity_world(o) for o in bpy.context.scene.objects if o.type=='MESH'}
        need(not Path(np.__file__).absolute().is_relative_to(ROOT/'.venv'),'Workspace NumPy shadows Blender NumPy')
        report['numpy_module']=dict(version=np.__version__,path=str(np.__file__))
        c64=np.array(conversion,dtype=np.float64);inv64,inv_radius,proof=inverse_reference(c64)
        report['conversion_inverse_proof']=proof
        report['arithmetic_model']=dict(binary64_unit_roundoff=U64,gamma4=G4,bound_calculation_gamma64=G64,
            source_points='Exact collect_triangles F32 point bytes; unrounded source vertices',
            hidden_rest_fills=False,rig_pose_setter_used=False,native_thresholds_changed=False)
        visible=[];materials={}
        for obj in list(bpy.context.scene.objects):
            if obj.type!='MESH':continue
            mesh_backups[obj.name]=(obj.data,obj.hide_render,[(m,m.show_viewport,m.show_render) for m in obj.modifiers]);obj.data=obj.data.copy()
            role=obj.get('boris_role')
            obj.hide_render=role in('weapon','weapon_flash','special_prop') or role=='hand_variant' and obj.get('boris_hand_size')!=2
            if obj.hide_render:continue
            for modifier in obj.modifiers:modifier.show_viewport=False;modifier.show_render=False
            if role is None:
                groups={g.index for g in obj.vertex_groups if g.name in('hand.L','hand.R')}
                owners={v.index for v in obj.data.vertices if any(g.group in groups and g.weight>.5 for g in v.groups)}
                bm=bmesh.new();bm.from_mesh(obj.data);bm.verts.ensure_lookup_table()
                bmesh.ops.delete(bm,geom=[f for f in bm.faces if all(v.index in owners for v in f.verts)],context='FACES')
                bm.to_mesh(obj.data);bm.free()
            for i,mat in enumerate(obj.data.materials):
                if mat.name not in materials:materials[mat.name]=emission_copy(mat)
                obj.data.materials[i]=materials[mat.name]
            visible.append(obj)
        authenticated={(t['joint'],struct.pack('>3f',*v)) for t in triangles for v in t['vertices']
            if ('role' not in t and t['joint'] not in(6,12)) or t.get('hand_variant_id') in('slapper_2x_l','slapper_2x_r')}
        rows=source_vertex_rows(visible,profile,[m.inverted() for m in bind],conversion,authenticated)
        hand_objects=[o for o in visible if o.get('boris_role')=='hand_variant']
        need({o.get('boris_hand_side') for o in hand_objects}=={'L','R'} and len(hand_objects)==2
             and all(o.get('boris_hand_scale')==1.25 for o in hand_objects),
             'Both actual normal1.25x hand meshes must be present without pose rescaling')
        report['visible_meshes']=[o.name for o in visible]
        report['mesh_visibility_roles']=[dict(name=o.name,role=o.get('boris_role'),hidden=o.hide_render,
             hand_class=o.get('boris_hand_size'),hand_scale=o.get('boris_hand_scale'))
             for o in bpy.context.scene.objects if o.type=='MESH']
        scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4
        scene.render.resolution_x=384;scene.render.resolution_y=384;scene.render.resolution_percentage=100
        scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='Standard';scene.render.film_transparent=False
        bpy.ops.object.camera_add();camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=2.5;scene.camera=camera
        # Validate the complete actual matrix/mesh reconstruction before the first pixel.
        audits={}
        for role,frames in subjects.items():
            audits[role]=[apply_recorded(frame,profile,c64,inv64,inv_radius,rows) for frame in frames]
        report['all_pose_roundtrip_audits']=audits
        for role,frames in subjects.items():
            for frame in frames:
                check=apply_recorded(frame,profile,c64,inv64,inv_radius,rows)
                for view,position in VIEWS.items():
                    camera.location=position;camera.rotation_euler=(Vector((0,0,1.))-camera.location).to_track_quat('-Z','Y').to_euler()
                    path=out/f'{role}-GC{frame["iteration"]:03d}-{view}.png';scene.render.filepath=str(path)
                    bpy.ops.render.render(write_still=True)
                    records.append(dict(role=role,GC_iteration=frame['iteration'],status=frame['status'],
                        actual_native_clock=frame['clock'],facing=frame['LR'],view=view,path=str(path),sha256=sha(path),roundtrip=check))
        need(len(records)==window['states_per_role']*4,'Complete original/private front/right image domain required')
        report['passed']=True
    except BaseException as e:
        failure=e;report.update(error=repr(e),traceback=traceback.format_exc())
    finally:
        for name,(data,hidden,modifiers) in mesh_backups.items():
            bpy.data.objects[name].data=data;bpy.data.objects[name].hide_render=hidden
            for modifier,viewport,render in modifiers:modifier.show_viewport=viewport;modifier.show_render=render
        original_blocks_unchanged=True
        try:compare(original,snapshot())
        except BaseException as e:
            original_blocks_unchanged=False;report['in_memory_restore_error']=repr(e)
            if failure is None:failure=e
        checks=dict(source129_unchanged=inventory(source)==before129,stage131_unchanged=inventory(stage)==before131,
            original_authored_blocks_restored=original_blocks_unchanged,
            code_receipt_readset_unchanged=all(sha(p)==h for p,h in protected.items()))
        report.update(protections=checks,passed=report['passed'] and all(checks.values()),source_saved=False)
        if out.exists():
            with(out/'render.json').open('xb') as f:f.write((json.dumps(report,indent=2)+'\n').encode())
    if failure:raise failure
    need(report['passed'],'Read-only render inputs changed')
    print(json.dumps(dict(output=str(out),sha256=sha(out/'render.json'),images=len(records),passed=True)))


if __name__=='__main__':main()
