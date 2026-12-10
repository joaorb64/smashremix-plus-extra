"""Blender-only private eight-Action movement study and complete matched export.

No canonical writes, physics changes, or native/gameplay acceptance.  The
coordinator runs this through the existing shared resource lease.
"""
from __future__ import annotations

import argparse
from array import array
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Euler, Matrix, Vector

ROOT = Path(__file__).absolute().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.blitz_humanoid.export_animation import _curves, validate_rig
from scripts.blitz_humanoid.export_model import collect_triangles
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose
from scripts.blitz.bindings import load_bindings, output_files
from scripts.blitz import export_package

SCHEMA = 'blitz-private-eight-action-movement-polish-v1'
SLOTS = ('DASH', 'RUN_BRAKE', 'FALL', 'FALL_SPECIAL', 'LANDING',
         'LANDING_SPECIAL', 'DSP_GROUND', 'DSP_AIR')
PREFIX = 'BLITZ_MOVEMENT_POLISH_V1_'


def canonical(v):
    return json.dumps(v, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def sha(v):
    return hashlib.sha256(v).hexdigest()


def need(v, message):
    if not v:
        raise ValueError(message)


def action_record(a):
    return dict(name=a.name, fake=a.use_fake_user,
        properties={k: a[k] for k in a.keys()},
        slots=[(s.identifier, s.target_id_type) for s in a.slots],
        markers=[(m.name, m.frame) for m in a.pose_markers],
        curves=[dict(path=c.data_path, index=c.array_index,
            extrapolation=c.extrapolation, keys=[dict(co=list(k.co),
                left=list(k.handle_left), right=list(k.handle_right),
                interpolation=k.interpolation, left_type=k.handle_left_type,
                right_type=k.handle_right_type, easing=k.easing)
                for k in c.keyframe_points]) for c in _curves(a)])


def assets(rig):
    """Editable source geometry/rig, image and material payloads; no pose cache."""
    def props(id_):
        return {k: id_[k].to_dict() if hasattr(id_[k], 'to_dict') else
                id_[k].to_list() if hasattr(id_[k], 'to_list') else id_[k]
                for k in id_.keys()}
    meshes = []
    for o in sorted((o for o in bpy.context.scene.objects if o.type == 'MESH'), key=lambda o:o.name):
        meshes.append(dict(name=o.name, matrix=[list(r) for r in o.matrix_world],
            parent=None if o.parent is None else o.parent.name,
            properties=props(o), data_properties=props(o.data),
            hidden=[o.hide_get(), o.hide_viewport, o.hide_render],
            vertices=[(list(v.co), [(g.group, g.weight) for g in v.groups]) for v in o.data.vertices],
            faces=[(list(p.vertices), p.material_index, p.use_smooth) for p in o.data.polygons],
            uv=[(uv.name, [list(x.uv) for x in uv.data]) for uv in o.data.uv_layers],
            groups=[g.name for g in o.vertex_groups],
            materials=[None if m is None else m.name for m in o.data.materials],
            modifiers=[(m.name,m.type,m.show_viewport,m.show_render,
                m.object.name if m.type=='ARMATURE' and m.object else None) for m in o.modifiers]))
    materials=[]
    for m in sorted(bpy.data.materials, key=lambda m:m.name):
        nodes=[]; links=[]
        if m.node_tree:
            for n in m.node_tree.nodes:
                values=[]
                for socket in n.inputs:
                    if not hasattr(socket,'default_value'):
                        continue
                    value=socket.default_value
                    if not isinstance(value,(str,int,float,bool)):
                        try:value=list(value)
                        except TypeError:continue
                    values.append((socket.name,value))
                nodes.append((n.name,n.type,n.mute,values,
                    n.image.name if n.type=='TEX_IMAGE' and n.image else None,
                    (n.extension,n.interpolation,n.projection) if n.type=='TEX_IMAGE' else None))
            links=[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in m.node_tree.links]
        materials.append((m.name,m.use_fake_user,props(m),nodes,links))
    images=[]
    for im in sorted(bpy.data.images,key=lambda i:i.name):
        pixels=array('f',[0.0])*(len(im.pixels))
        im.pixels.foreach_get(pixels)
        images.append((im.name,im.source,list(im.size),im.channels,im.alpha_mode,
            im.colorspace_settings.name,im.filepath_raw,im.use_fake_user,
            sha(pixels.tobytes()),None if im.packed_file is None else sha(bytes(im.packed_file.data))))
    return dict(meshes=meshes,materials=materials,images=images,
        rig=dict(name=rig.name,matrix=[list(r) for r in rig.matrix_world],properties=props(rig),
            bones=[dict(name=b.name,parent=b.parent.name if b.parent else None,
                rest=[list(r) for r in b.matrix_local],deform=b.use_deform,
                inherit_scale=b.inherit_scale,local_location=b.use_local_location,
                props=props(b)) for b in rig.data.bones]),
        uniform_sets=bpy.context.scene.get('blitz_uniform_sets'))


def context(rig):
    d=rig.animation_data; s=bpy.context.scene
    return dict(action=d.action if d else None,slot=d.action_slot if d else None,
        frame=s.frame_current,subframe=s.frame_subframe,
        channels={b.name:(b.rotation_mode,list(b.location),list(b.rotation_euler),
            list(b.rotation_quaternion),list(b.rotation_axis_angle),list(b.scale)) for b in rig.pose.bones})


def restore(rig, c):
    rig.animation_data.action=c['action']
    if c['action'] is not None:rig.animation_data.action_slot=c['slot']
    bpy.context.scene.frame_set(c['frame'], subframe=c['subframe'])
    for name,(mode,t,e,q,a,s) in c['channels'].items():
        b=rig.pose.bones[name];b.rotation_mode=mode;b.location=t;b.rotation_euler=e
        b.rotation_quaternion=q;b.rotation_axis_angle=a;b.scale=s
    bpy.context.view_layer.update()


def assign(rig, action):
    rig.animation_data.action=None
    for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
    rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]


def sample(rig, action, t):
    assign(rig,action)
    bpy.context.scene.frame_set(math.floor(t),subframe=t%1)
    bpy.context.view_layer.update()
    return {b.name:(b.location.copy(),b.rotation_euler.copy(),b.scale.copy()) for b in rig.pose.bones}


def smooth(t):
    t=max(0.,min(1.,t));return t*t*(3-2*t)


def mix(a,b,w):
    if w<=0:return a
    if w>=1:return b
    return {n:(a[n][0].lerp(b[n][0],w),a[n][1].to_quaternion().slerp(
        b[n][1].to_quaternion(),w).to_euler('XYZ',a[n][1]),a[n][2].lerp(b[n][2],w)) for n in a}


def export(profile, donor, output):
    prior=sys.argv
    try:
        sys.argv=[str(Path(export_package.__file__)),'--','--profile',str(profile),
            '--donor-dir',str(donor),'--output-dir',str(output)]
        export_package.main()
    finally:sys.argv=prior
    return json.loads((output/'report.json').read_bytes())


def worlds(profile,rig):
    c=Matrix(profile['authoring_to_runtime']).to_4x4();ci=c.inverted()
    bind=runtime_world_matrices(profile)
    ev=rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return [c @ ev.pose.bones[j['name']].matrix @ rig.data.bones[j['name']].matrix_local.inverted()
            @ ci @ bind[j['index']] for j in profile['joints']]


def decoded_worlds(profile,tracks,t):
    out=[]
    for j in profile['joints']:
        v=unpack_pose(tracks[j['index']].sample(t))
        m=Matrix.LocRotScale(Vector(v[3:6]),Euler(v[:3],'XYZ').to_quaternion(),Vector(v[6:]))
        out.append(m if j['parent'] is None else out[j['parent']]@m)
    return out


def record_samples(profile,rig,bindings,package,triangles):
    result={}
    boots={j['index'] for j in profile['joints'] if j['name'] in
           ('ankle.L','foot.L','ankle.R','foot.R')}
    for slot in SLOTS:
        action=bpy.data.actions[bindings[slot]['action']]
        raw=(package/f'animations/{slot}.bin').read_bytes();tracks=decode_tracks(raw,26)
        duration=tracks[0].duration;rows=[]
        assign(rig,action)
        for q in range(duration*4+1):
            t=q/4;bpy.context.scene.frame_set(math.floor(t),subframe=t%1)
            bpy.context.view_layer.update();sw=worlds(profile,rig);dw=decoded_worlds(profile,tracks,t)
            maxerr=0.;fullerr=0.;sb=[];db=[]
            for tr in triangles:
                if tr.get('role'):continue
                j=tr['joint']
                for p in tr['vertices']:
                    v=Vector(p);sp=sw[j]@v;dp=dw[j]@v
                    native=dw[j]@Vector(tuple(round(x) for x in p))
                    maxerr=max(maxerr,(sp-dp).length)
                    fullerr=max(fullerr,(sp-native).length)
                    if j in boots:sb.append(sp.y);db.append(native.y)
            rows.append(dict(tick=t,source_worlds=[[list(r) for r in m] for m in sw],
                decoded_worlds=[[list(r) for r in m] for m in dw],
                source_to_decoded_vertex_transport_error=maxerr,
                source_to_decoded_packed_vertex_error=fullerr,
                lowest_boot_source=min(sb),lowest_boot_decoded=min(db),
                root_source=[list(r) for r in sw[0]],root_decoded=[list(r) for r in dw[0]]))
        result[slot]=dict(action=action.name,duration=duration,loop=tracks[0].loop,rows=rows)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--source-package',type=Path,required=True)
    p.add_argument('--stage-package',type=Path,required=True)
    p.add_argument('--donor-dir',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);a.output.mkdir(exist_ok=False)
    report=dict(schema=SCHEMA,passed=False,source_saved=False,canonical_installed=False,
        native_or_gameplay_or_GPU_acceptance=False,changes=list(SLOTS),limits=[
        'Model-local authored joins; exact native entry clocks and actor/root travel remain separate.',
        'Sustained Jump-end Fall is a private acting proposal, not an accepted hover/floor contract.',
        'Boot vertices are rigid visible soles; no hurtbox/native floor/collision result is simulated.'])
    try:
        need(Path(bpy.data.filepath).absolute()==(a.source_package/'blitz.blend').absolute(),'Exact supplied source must be open')
        profile=load_profile(a.source_package/'profile.json');bindings=load_bindings(a.source_package/'animation_sources.json')
        rig=bpy.data.objects['HumanoidRig'];rig.animation_data_create();control=context(rig)
        need(len(bpy.data.actions)==86,'Expected actual old86 Actions; census: '+repr(sorted(bpy.data.actions.keys())))
        old={x.name:action_record(x) for x in bpy.data.actions};report['old_Action_records']=old
        asset_before=sha(canonical(assets(rig)));report['original_assets_sha256']=asset_before
        need(all(b.rotation_mode=='XYZ' for b in rig.pose.bones),'Existing source rotation modes must be XYZ')
        for b in bindings.values():validate_rig(profile,rig,bpy.data.actions[b['action']])
        baseline=export(a.source_package/'profile.json',a.donor_dir,a.output/'baseline-export')
        restore(rig,control)
        differences=[n for n,r in baseline['files'].items() if
            (a.output/'baseline-export'/n).read_bytes()!=(a.source_package/n).read_bytes()]
        report['fresh_baseline_differences']=differences
        need(not differences,'Fresh baseline differs from installed matched package')
        cache={}
        def at(slot,t):
            key=(slot,t)
            if key not in cache:cache[key]=sample(rig,bpy.data.actions[bindings[slot]['action']],t)
            return cache[key]
        idle=at('IDLE',0);run=at('RUN',0);air=at('JUMP',35)
        old_durations={s:round(bpy.data.actions[bindings[s]['action']].frame_range[1]) for s in SLOTS}
        need(old_durations==dict(DASH=24,RUN_BRAKE=20,FALL=16,FALL_SPECIAL=20,
            LANDING=12,LANDING_SPECIAL=12,DSP_GROUND=46,DSP_AIR=46),'Unexpected authored timing')
        # Pre-sample every old pose before creating any Action or changing a binding.
        for s in SLOTS:
            for t in range(old_durations[s]+1):at(s,t)
        active_before={s:[sample(rig,bpy.data.actions[bindings[s]['action']],q/4)
            for q in range(36,101)] for s in ('DSP_GROUND','DSP_AIR')}
        newbindings=json.loads(json.dumps(bindings))
        for slot in SLOTS:
            original=bpy.data.actions[bindings[slot]['action']];new=original.copy()
            new.name=PREFIX+slot;new.use_fake_user=True
            new['movement_polish_layer']=SCHEMA;new['preserved_parent_action']=original.name
            newbindings[slot]['action']=new.name
            assign(rig,new)
            previous={}
            for t in range(old_durations[slot]+1):
                if slot.startswith('DSP_') and 9<=t<=25:continue
                if slot=='DASH':
                    v=mix(idle,at(slot,t),smooth(t/6)) if t<6 else mix(at(slot,t),run,smooth((t-20)/4))
                elif slot=='RUN_BRAKE':v=mix(run,idle,smooth(t/20))
                elif slot in ('FALL','FALL_SPECIAL'):v=air
                elif slot in ('LANDING','LANDING_SPECIAL'):
                    v=mix(air,at('LANDING',t),smooth(t/3)) if t<3 else at('LANDING',t)
                elif t<9:v=mix(idle if slot=='DSP_GROUND' else air,at(slot,9),smooth(t/9))
                else:v=mix(at(slot,25),idle if slot=='DSP_GROUND' else air,smooth((t-25)/21))
                bpy.context.scene.frame_set(t)
                for j in profile['joints']:
                    b=rig.pose.bones[j['name']]
                    if j['index'] in profile['authoring']['immutable_joints']:continue
                    loc,ang,scale=v[b.name]
                    if slot.startswith('DSP_'):
                        # Use original endpoint-compatible Euler branch. Never rewrite9..25.
                        angles=ang
                    else:angles=ang.to_quaternion().to_euler('XYZ',previous.get(b.name,ang))
                    b.rotation_euler=angles;previous[b.name]=angles.copy()
                    b.keyframe_insert('rotation_euler',frame=t,group=b.name)
                    if j['index'] in profile['authoring']['translation_joints']:
                        b.location=loc;b.keyframe_insert('location',frame=t,group=b.name)
                for curve in _curves(new):
                    for k in curve.keyframe_points:
                        if not (slot.startswith('DSP_') and 9<=k.co.x<=25):k.interpolation='LINEAR'
            validate_rig(profile,rig,new)
        active_checks={}
        for s in ('DSP_GROUND','DSP_AIR'):
            new=bpy.data.actions[newbindings[s]['action']]
            after=[sample(rig,new,q/4) for q in range(36,101)]
            err=max(abs(float(a)-float(b)) for x,y in zip(active_before[s],after)
                for n in x for av,bv in zip(x[n],y[n]) for a,b in zip(av,bv))
            active_checks[s]=dict(quarter_poses=65,maximum_source_channel_error=err)
            need(err==0,'Tackle active fractional source channels changed')
            before=[c for c in old[bindings[s]['action']]['curves']]
            def activecurves(record):
                # Adjacent AUTO handles can be recomputed by Blender when an
                # outside key moves. LINEAR key values/interpolation and every
                # actual interior-quarter channel must remain exactly equal.
                return [(c['path'],c['index'],[(k['co'],k['interpolation'])
                    for k in c['keys'] if 9<=k['co'][0]<=25]) for c in record]
            need(canonical(activecurves(before))==canonical(activecurves(action_record(new)['curves'])),
                'Tackle active curve values/interpolation changed')
        report['active_tackle_source']=active_checks
        need({n:action_record(bpy.data.actions[n]) for n in old}==old,'Original86 Action records changed')
        need(len(bpy.data.actions)==94,'Expected86+8 Actions')
        restore(rig,control)
        need(sha(canonical(assets(rig)))==asset_before,'Source assets changed')
        (a.stage_package/'animation_sources.json').write_text(json.dumps(newbindings,indent=2)+'\n')
        bpy.ops.wm.save_as_mainfile(filepath=str(a.stage_package/'blitz.blend'),
            check_existing=False,relative_remap=False)
        report['source_saved']=True
        bpy.ops.wm.open_mainfile(filepath=str(a.stage_package/'blitz.blend'),load_ui=False)
        rig=bpy.data.objects['HumanoidRig'];control=context(rig)
        need({n:action_record(bpy.data.actions[n]) for n in old}==old,'Reload changed old86 records')
        need(len(bpy.data.actions)==94,'Reload did not retain94 Actions')
        need(sha(canonical(assets(rig)))==asset_before,'Reload changed full source assets')
        candidate=export(a.stage_package/'profile.json',a.donor_dir,a.output/'candidate-export')
        allowed={f'animations/{s}.bin' for s in SLOTS}
        changed=[n for n in baseline['files'] if (a.output/'baseline-export'/n).read_bytes()!=
            (a.output/'candidate-export'/n).read_bytes()]
        report['fresh_candidate_differences']=changed
        need(set(changed)==allowed,'Only the declared8 packets may change in complete export')
        for s in ('DSP_GROUND','DSP_AIR'):
            before=decode_tracks((a.output/'baseline-export'/f'animations/{s}.bin').read_bytes(),26)
            after=decode_tracks((a.output/'candidate-export'/f'animations/{s}.bin').read_bytes(),26)
            need(all(before[i].sample(q/4)==after[i].sample(q/4)
                for i in range(26) for q in range(36,101)),'Active native tackle quarter values changed')
        for n in output_files(newbindings):
            p=a.stage_package/n;p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes((a.output/'candidate-export'/n).read_bytes())
        restore(rig,control)
        triangles=collect_triangles(profile,rig)
        # Texture bytes are stored once by content hash for a subsequent CPU preview.
        textures={};geometry=[]
        for tr in triangles:
            tr=dict(tr)
            tr['native_vertices']=[[round(x) for x in p] for p in tr['vertices']]
            if 'texture' in tr:
                tx=dict(tr.pop('texture'));key=sha(tx['rgba16'])
                textures[key]=dict(tx,rgba16=tx['rgba16'].hex());tr['texture_sha256']=key
            geometry.append(tr)
        baseline_samples=record_samples(profile,rig,bindings,a.output/'baseline-export',triangles)
        candidate_samples=record_samples(profile,rig,newbindings,a.output/'candidate-export',triangles)
        restore(rig,control)
        need({n:action_record(bpy.data.actions[n]) for n in old}==old,'Sampling changed original86 Actions')
        need(sha(canonical(assets(rig)))==asset_before,'Sampling changed source assets')
        samples=dict(schema='blitz-source-and-decoded-movement-samples-v1',profile=profile,
            geometry=geometry,textures=textures,baseline=baseline_samples,candidate=candidate_samples,
            source_scene_sha256=sha((a.stage_package/'blitz.blend').read_bytes()),
            space='Native model units; engine TopN/actor movement/hurtbox/floor absent')
        (a.output/'pose-samples.json').write_bytes(canonical(samples))
        report['source_decoded_observations']={domain:{s:dict(
            quarter_rows=len(clip['rows']),
            maximum_vertex_transport_error=max(r['source_to_decoded_vertex_transport_error'] for r in clip['rows']),
            maximum_packed_vertex_error=max(r['source_to_decoded_packed_vertex_error'] for r in clip['rows']),
            lowest_boot_source=[min(r['lowest_boot_source'] for r in clip['rows']),
                                max(r['lowest_boot_source'] for r in clip['rows'])],
            lowest_boot_decoded=[min(r['lowest_boot_decoded'] for r in clip['rows']),
                                 max(r['lowest_boot_decoded'] for r in clip['rows'])])
            for s,clip in clips.items()} for domain,clips in
            (('baseline',baseline_samples),('candidate',candidate_samples))}
        report.update(passed=True,source_Action_count=94,old_Action_count=86,
            complete_export_outputs=len(candidate['files']),unaffected_packet_count=65,
            model_Main_uniforms_moves_RAW_exact=True,old86_records_exact=True,
            source_assets_exact=True,source_scene_sha256=samples['source_scene_sha256'],
            pose_samples_sha256=sha((a.output/'pose-samples.json').read_bytes()),
            baseline_report_sha256=sha((a.output/'baseline-export/report.json').read_bytes()),
            candidate_report_sha256=sha((a.output/'candidate-export/report.json').read_bytes()))
    except BaseException as e:
        report['error']=dict(type=type(e).__name__,message=str(e))
        raise
    finally:
        (a.output/'study.json').write_bytes(canonical(report))


if __name__=='__main__':main()
