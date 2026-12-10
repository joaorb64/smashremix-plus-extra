"""Private94 source study: preserve current92 and append two spear join takes.

Normal native26 exporter only. Source active9..25 remains exact. The new
explicit active geometry criterion is separate from the preserved V1 raw-word
negative; actual native flags0 justify continuous per-Action Euler charts.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
import bpy
from mathutils import Vector

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz import owned_movement_source_v1 as O
from scripts.blitz import author_movement_polish_v3 as H
from scripts.blitz.bindings import load_bindings
from scripts.blitz_humanoid.profile import load_profile

SCHEMA='blitz-private-owned92-plus-two-tackle-join-Actions-study-v4'
SLOTS=('DSP_GROUND','DSP_AIR')
PREFIX='BLITZ_TACKLE_JOIN_V4_'


def read_native(path,expected_sha=None):
    raw=path.read_bytes()
    if expected_sha:O.need(O.sha(raw)==expected_sha,'Actual native receipt SHA differs')
    d=json.loads(raw)
    O.need(d['passed'] is True and d['all_events_returned'] and d['no_pending_native_calls'],
           'Completed actual native lifecycle required')
    roots={x['id'] for x in d['events'] if x['kind'] in ('DSP_initial_ground_','DSP_initial_air_','WaitOrFall')}
    resets=[x for x in d['events'] if x['kind']=='SetStatus' and roots.intersection(x['ancestry'])]
    O.need(len(resets)==2 and all(x['native_SetStatus_preserve_flags']==0 for x in resets),
           'Actual spear entry/return reset policy must remain flags0')
    return d,O.sha(raw)


def hurt_points(state):
    by_game={r['game']:r for r in state['joints']};raw=bytes.fromhex(state['hurt_collision_RAW']);result=[]
    for i in range(11):
        status,game,node,placement,grabbable=struct.unpack_from('>5I',raw,i*44)
        if not status:continue
        O.need(game in by_game and by_game[game]['DObj']==node,'Actual hurt/node mapping differs')
        off=Vector(struct.unpack_from('>3f',raw,i*44+20));size=Vector(struct.unpack_from('>3f',raw,i*44+32))
        for x in (-1,1):
            for y in (-1,1):
                for z in (-1,1):result.append((by_game[game]['index'],off+Vector((x*size.x,y*size.y,z*size.z))))
    O.need(len(result)==88,'Actual11 hurt definitions required');return result


def two_samples(profile,rig,bindings,package,triangles):
    result={};boots={j['index'] for j in profile['joints'] if j['name'] in ('ankle.L','foot.L','ankle.R','foot.R')}
    for slot in SLOTS:
        action=bpy.data.actions[bindings[slot]['action']]
        tracks=H.decode_tracks((package/f'animations/{slot}.bin').read_bytes(),26);duration=tracks[0].duration
        H.assign(rig,action);rows=[]
        for n in range(duration*4+1):
            t=n/4;bpy.context.scene.frame_set(math.floor(t),subframe=t%1);bpy.context.view_layer.update()
            sw=H.worlds(profile,rig);dw=H.decoded_worlds(profile,tracks,t);error=packed=0.;sb=[];db=[]
            for tr in triangles:
                if tr.get('role'):continue
                j=tr['joint']
                for p in tr['vertices']:
                    s=sw[j]@Vector(p);d=dw[j]@Vector(p);q=dw[j]@Vector(tuple(round(x) for x in p))
                    error=max(error,(s-d).length);packed=max(packed,(s-q).length)
                    if j in boots:sb.append(s.y);db.append(q.y)
            rows.append(dict(tick=t,source_worlds=[[list(r) for r in m] for m in sw],
                decoded_worlds=[[list(r) for r in m] for m in dw],
                source_to_decoded_vertex_transport_error=error,source_to_decoded_packed_vertex_error=packed,
                lowest_boot_source=min(sb),lowest_boot_decoded=min(db)))
        result[slot]=dict(action=action.name,duration=duration,loop=tracks[0].loop,rows=rows)
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('source-package','stage-package','donor-dir','ground-lifecycle','air-lifecycle','output'):
        p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--air-sha256',required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);source=O.chain(a.source_package);stage=O.chain(a.stage_package)
    parent=O.guard(source);O.need(len(parent['inventory'])==122,'Exact current owned122 required')
    O.need(O.sha((ROOT/'scripts/blitz/author_movement_polish_v3.py').read_bytes())==
           '5670ac57363b93062d5b36f2e7341bf94d9108b77226de7a04605774d282e71c','Frozen record/export primitives required')
    O.need(not a.output.exists() and not (stage/'blitz.blend').exists(),'Fresh private scene/output required')
    ground,gsha=read_native(a.ground_lifecycle,'71e42f32369cc9113b6455eee84e76c976dfab947223d2797cb786f96d5c2bda')
    air,asha=read_native(a.air_lifecycle,a.air_sha256)
    O.need(air['schema']=='blitz-natural-CU-air-spear-native-lifecycle-v1'
           and air['actual_air_entry_and_lifecycle_accepted'] is True
           and air['air_opportunity']['actual_jump_and_airborne'] is True,'Actual natural air opportunity required')
    before_air=air['initializer']['before'];entry_map={0x16:'JUMP',0x17:'JUMP_BACK'}
    O.need(before_air['ga']==1 and before_air['status'] in entry_map,'Actual air source must be the observed native ground jump')
    wait_ids={r['id'] for r in air['events'] if r['kind']=='WaitOrFall'}
    returns=[r for r in air['events'] if r['kind']=='SetStatus' and wait_ids.intersection(r['ancestry'])]
    O.need(len(returns)==1 and returns[0]['args'][1] in (0xA,0x1A),'Actual unambiguous Wait/Fall return target required')
    air_entry=entry_map[before_air['status']];air_clock=before_air['clock'];air_end='IDLE' if returns[0]['args'][1]==0xA else 'FALL'
    a.output.mkdir(parents=True)
    report=dict(schema=SCHEMA,passed=False,source_saved=False,native_new_candidate_accepted=False,
        parent_owned_profile_sha256=parent['profile_sha256'],parent_source_RAW=parent['inventory'],
        ground_lifecycle_sha256=gsha,air_lifecycle_sha256=asha,
        air_entry_source=dict(slot=air_entry,tick=air_clock),air_return_source=dict(slot=air_end,tick=0),
        source_active_raw_policy='Unchanged65 source quarters; decoded body/hurt deltas<=2 derived world units under measured native scale.',
        old_V1_raw_word_gate_remains_negative=True,
        limits=['Private94 source only; not accepted by the owned92 guard and not installed.',
            'Per-Action continuous Euler charts can end at equivalent2pi under proven native reset flags0.',
            'New actual native playback, other airborne entry phases and manual gameplay remain unproved.'])
    try:
        O.need(Path(bpy.data.filepath).absolute()==(source/'blitz.blend').absolute(),'Open exact current92 source required')
        profile=load_profile(source/'profile.json');bindings=load_bindings(source/'animation_sources.json')
        rig=bpy.data.objects['HumanoidRig'];rig.animation_data_create();control=H.context(rig)
        old={x.name:H.action_record(x) for x in bpy.data.actions};O.need(len(old)==92,'Actual current92 Action census differs')
        O.need(O.sha(H.canonical(H.assets(rig)))==O.ASSETS_SHA,'Current full asset contract differs')
        baseline=H.export(source/'profile.json',a.donor_dir,a.output/'baseline-export');H.restore(rig,control)
        O.need({n:r['sha256'] for n,r in baseline['files'].items()}==parent['profile']['generated83_RAW_sha256'],
               'Fresh same-source current83 predecessor differs')
        cache={}
        def at(slot,t):
            k=(slot,t)
            if k not in cache:cache[k]=H.sample(rig,bpy.data.actions[bindings[slot]['action']],t)
            return cache[k]
        for slot in SLOTS:
            for t in range(47):at(slot,t)
        idle=at('IDLE',0);entry=at(air_entry,air_clock);target=at(air_end,0)
        active={s:[H.sample(rig,bpy.data.actions[bindings[s]['action']],n/4) for n in range(36,101)] for s in SLOTS}
        newbindings=json.loads(json.dumps(bindings));endpoint_goals={};quarter_checks={}
        for slot in SLOTS:
            original=bpy.data.actions[bindings[slot]['action']];new=original.copy();new.name=PREFIX+slot;new.use_fake_user=True
            new['owned_tackle_join_layer']=SCHEMA;new['preserved_parent_action']=original.name
            newbindings[slot]['action']=new.name;start=idle if slot=='DSP_GROUND' else entry;end=idle if slot=='DSP_GROUND' else target
            desired={t:H.mix(start,at(slot,9),H.smooth(t/9)) for t in range(9)}
            desired.update({t:H.mix(at(slot,25),end,H.smooth((t-25)/20)) for t in range(26,47)})
            charts={}
            # Anchor new source Euler charts at the unchanged active endpoints.
            # This avoids a hidden2pi source spin in44..45, without touching any
            # existing writer or manually splicing a native packet interval.
            for j in profile['joints']:
                if j['index'] in profile['authoring']['immutable_joints']:continue
                name=j['name'];hint=at(slot,9)[name][1].copy()
                for t in range(8,-1,-1):
                    hint=desired[t][name][1].to_quaternion().to_euler('XYZ',hint);charts[t,name]=hint.copy()
                hint=at(slot,25)[name][1].copy()
                for t in range(26,47):
                    hint=desired[t][name][1].to_quaternion().to_euler('XYZ',hint);charts[t,name]=hint.copy()
            H.assign(rig,new)
            for t,v in sorted(desired.items()):
                bpy.context.scene.frame_set(t)
                for j in profile['joints']:
                    if j['index'] in profile['authoring']['immutable_joints']:continue
                    b=rig.pose.bones[j['name']];b.rotation_euler=charts[t,b.name]
                    b.keyframe_insert('rotation_euler',frame=t,group=b.name)
                    if j['index'] in profile['authoring']['translation_joints']:
                        b.location=v[b.name][0];b.keyframe_insert('location',frame=t,group=b.name)
                for curve in H._curves(new):
                    for k in curve.keyframe_points:
                        if not 9<=k.co.x<=25:k.interpolation='LINEAR'
            H.validate_rig(profile,rig,new)
            after=[H.sample(rig,new,n/4) for n in range(36,101)]
            error=max(abs(float(a_)-float(b_)) for x,y in zip(active[slot],after) for n in x
                for av,bv in zip(x[n],y[n]) for a_,b_ in zip(av,bv))
            O.need(error==0,'An active source fractional channel changed')
            quarter_checks[slot]=dict(source_quarters=65,maximum_channel_error=error)
            endpoint_goals[slot]=dict(entry_slot='IDLE' if slot=='DSP_GROUND' else air_entry,
                entry_tick=0 if slot=='DSP_GROUND' else air_clock,terminal_slot='IDLE' if slot=='DSP_GROUND' else air_end,
                terminal_tick=0,terminal_first_frame=45,hold_through46=True)
        O.need(H.canonical({n:H.action_record(bpy.data.actions[n]) for n in old})==H.canonical(old)
               and len(bpy.data.actions)==94,'Original92 Action history changed')
        H.restore(rig,control);O.need(O.sha(H.canonical(H.assets(rig)))==O.ASSETS_SHA,'Source assets/control changed')
        (stage/'animation_sources.json').write_text(json.dumps(newbindings,indent=2)+'\n',encoding='utf-8')
        bpy.ops.wm.save_as_mainfile(filepath=str(stage/'blitz.blend'),check_existing=False,relative_remap=False)
        report['source_saved']=True
        bpy.ops.wm.open_mainfile(filepath=str(stage/'blitz.blend'),load_ui=False)
        rig=bpy.data.objects['HumanoidRig'];control=H.context(rig)
        O.need(len(bpy.data.actions)==94 and H.canonical({n:H.action_record(bpy.data.actions[n]) for n in old})==H.canonical(old),
               'Saved94 lost/changed original92 records')
        O.need(O.sha(H.canonical(H.assets(rig)))==O.ASSETS_SHA,'Saved94 assets/control differ')
        source_reload_checks={}
        for slot in SLOTS:
            action=bpy.data.actions[newbindings[slot]['action']]
            now=[H.sample(rig,action,n/4) for n in range(36,101)]
            error=max(abs(float(a_)-float(b_)) for x,y in zip(active[slot],now) for n in x
                for av,bv in zip(x[n],y[n]) for a_,b_ in zip(av,bv))
            O.need(error==0,'Saved94 active source fractional channels changed')
            source_reload_checks[slot]=dict(source_quarters=65,maximum_channel_error=error)
        H.restore(rig,control)
        candidate=H.export(stage/'profile.json',a.donor_dir,a.output/'candidate-export');H.restore(rig,control)
        expected={f'animations/{s}.bin' for s in SLOTS}
        changed={n for n in baseline['files'] if (a.output/'baseline-export'/n).read_bytes()!=(a.output/'candidate-export'/n).read_bytes()}
        O.need(changed==expected,'Fresh94 changed a protected current83 output')
        triangles=H.collect_triangles(profile,rig);active_geometry={};endpoints={}
        for slot in SLOTS:
            recipe=endpoint_goals[slot];action=bpy.data.actions[newbindings[slot]['action']];rows=[]
            for tick,target_slot,target_tick in ((0,recipe['entry_slot'],recipe['entry_tick']),
                                                (45,recipe['terminal_slot'],0),(46,recipe['terminal_slot'],0)):
                H.sample(rig,bpy.data.actions[bindings[target_slot]['action']],target_tick);want=H.worlds(profile,rig)
                H.sample(rig,action,tick);got=H.worlds(profile,rig);error=0.
                for tr in triangles:
                    if tr.get('role'):continue
                    for p_ in tr['vertices']:
                        v=Vector(p_);j=tr['joint'];error=max(error,(want[j]@v-got[j]@v).length)
                O.need(error<=.01,'Source endpoint no longer matches its declared physical pose')
                rows.append(dict(tick=tick,target_slot=target_slot,target_tick=target_tick,maximum_source_vertex_error=error))
            poses={t:H.sample(rig,action,t) for t in range(47)}
            largest=max(abs(float(a_)-float(b_)) for t in [*range(9),*range(25,46)] for n in poses[t]
                for a_,b_ in zip(poses[t][n][1],poses[t+1][n][1]))
            O.need(largest<=math.pi+1e-5,'New source prefix/suffix contains an Euler chart spin')
            endpoints[slot]=dict(physical_pose_rows=rows,maximum_outside_active_Euler_tick_step=largest,
                endpoint_source_geometry_budget_model_units=.01)
        H.restore(rig,control)
        for slot,state in (('DSP_GROUND',ground['frames'][ground['native_exit_tick']]['before']),
                           ('DSP_AIR',air['initializer']['after'])):
            before=H.decode_tracks((a.output/'baseline-export'/f'animations/{slot}.bin').read_bytes(),26)
            after=H.decode_tracks((a.output/'candidate-export'/f'animations/{slot}.bin').read_bytes(),26)
            hurts=hurt_points(state);rows=[]
            scales=[struct.unpack('>f',struct.pack('>I',w))[0] for w in state['TopN_TRS_words'][6:9]]
            O.need(scales[0]>0 and scales==[scales[0]]*3,'Actual native carrier must have its measured uniform scale')
            factor=scales[0]
            for n in range(36,101):
                t=n/4;w=H.decoded_worlds(profile,before,t);x=H.decoded_worlds(profile,after,t);body=coll=0.
                for tr in triangles:
                    if tr.get('role'):continue
                    j=tr['joint']
                    for p_ in tr['vertices']:
                        p_=Vector(tuple(round(c) for c in p_));body=max(body,(w[j]@p_-x[j]@p_).length)
                for j,p_ in hurts:coll=max(coll,(w[j]@p_-x[j]@p_).length)
                rows.append(dict(tick=t,body=body,hurt=coll,derived_world_body=body*factor,derived_world_hurt=coll*factor))
            O.need(max(r['derived_world_body'] for r in rows)<=2 and max(r['derived_world_hurt'] for r in rows)<=2,
                   'Active decoded body/hurt fidelity exceeds the explicit2-unit study budget')
            active_geometry[slot]=dict(rows=rows,maximum_body=max(r['body'] for r in rows),maximum_hurt=max(r['hurt'] for r in rows),
                native_uniform_scale=factor,maximum_derived_world_body=max(r['derived_world_body'] for r in rows),
                maximum_derived_world_hurt=max(r['derived_world_hurt'] for r in rows),new_native_playback_qualified=False)
        geometry=[];textures={}
        for tr in triangles:
            tr=dict(tr);tr['native_vertices']=[[round(x) for x in p_] for p_ in tr['vertices']]
            if 'texture' in tr:
                tx=dict(tr.pop('texture'));key=O.sha(tx['rgba16']);textures[key]=dict(tx,rgba16=tx['rgba16'].hex());tr['texture_sha256']=key
            geometry.append(tr)
        samples=dict(schema='blitz-source-and-decoded-tackle-join-samples-v4',profile=profile,geometry=geometry,textures=textures,
            baseline=two_samples(profile,rig,bindings,a.output/'baseline-export',triangles),
            candidate=two_samples(profile,rig,newbindings,a.output/'candidate-export',triangles),
            source_scene_sha256=O.sha((stage/'blitz.blend').read_bytes()))
        H.restore(rig,control)
        O.need(H.canonical({n:H.action_record(bpy.data.actions[n]) for n in old})==H.canonical(old)
               and O.sha(H.canonical(H.assets(rig)))==O.ASSETS_SHA,'Sampling changed old92/assets')
        (a.output/'pose-samples.json').write_bytes(H.canonical(samples))
        for n in candidate['files']:
            dest=stage/n;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes((a.output/'candidate-export'/n).read_bytes())
        report.update(passed=True,old_Action_count=92,source_Action_count=94,old92_Action_records=old,
            new_Action_records={newbindings[s]['action']:H.action_record(bpy.data.actions[newbindings[s]['action']]) for s in SLOTS},
            source_assets_sha256=O.ASSETS_SHA,current6_and65other_packets_and_Main_model_uniforms_exact=True,
            active_source=quarter_checks,active_decoded_geometry=active_geometry,endpoint_recipe=endpoint_goals,
            active_source_after_reload=source_reload_checks,source_endpoint_and_chart_checks=endpoints,
            source_scene_sha256=samples['source_scene_sha256'],source_bindings=newbindings,
            generated83_SHA256={n:r['sha256'] for n,r in candidate['files'].items()},
            pose_samples_sha256=O.sha((a.output/'pose-samples.json').read_bytes()))
    except BaseException as e:
        report['error']=dict(type=type(e).__name__,message=str(e));raise
    finally:
        report['parent_source_unchanged']=O.inventory(source)==parent['inventory']
        report['passed']=report['passed'] and report['parent_source_unchanged']
        (a.output/'tackle-study.json').write_bytes(H.canonical(report)+b'\n')
        O.need(report['parent_source_unchanged'],'Current public source changed')


if __name__=='__main__':main()
