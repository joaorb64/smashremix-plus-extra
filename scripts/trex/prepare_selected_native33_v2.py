"""Create a separate selected-take native33 study, never a fighter package.

All original source objects/43 bones/35 weights/three Actions remain references.
The toe-merge mapping, own unit ratio/Size, Float32/int16 and32-bit packets must
pass the unchanged world2 bound over all866 actual source quarters. Native CPU,
materials/cache/actual GBI model/Main/physics remain separate unaccepted gates.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import traceback

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.trex.native33_selected import *
from scripts.trex.source_return_observer_v1 import SourceReturnObserver


def guide_dimensions(donor):
    manifest=read(donor/'manifest.json');files=manifest['fighter_files']
    need(manifest['source']['name']=='GBOWSER','Actual selected giant guide required; never its body substitute')
    fighter=MF.load(donor/files['main'],donor/files['char'],files['main_int_head'],files['main_ext_head'],files['char_int_head'])
    joints=fighter.details['hi']['joints'];common=fighter.ptr_main(fighter.attr+MF.A_COMMONPARTS)
    need(common is not None and common[0]=='main' and fighter.main[common[1]+12]&15==1,'Actual guide pre/post paired-DL mode required')
    paths=[]
    for joint in joints:
        if joint.dl is None:continue
        for phase in (0,1):
            target=fighter.char_int.get(joint.dl+phase*4)
            if target is not None:
                owner=joint.parent if phase==0 else joint.index;need(owner is not None,'Guide root pre DL has no model owner');paths.append((owner,target))
    geo,unused=MF.decode_model(fighter,joints,fighter.details['hi']['mobjs'],paths,carry_state=True)
    points=np.asarray([(joints[o].world@[*p,1])[:3]for tri in geo.tris for o,p,n,st,c in tri.corners])
    size=MF.f32(fighter.main,fighter.attr)
    return np.ptp(points,axis=0)*size,dict(guide='Actual Giga hi model parent-pre/current-post decoded bounds, no source replacement',
        model_dimensions=np.ptp(points,axis=0).tolist(),actual_default_Size=size,world_dimensions=(np.ptp(points,axis=0)*size).tolist(),
        decoded_triangles=len(geo.tris),main_sha256=sha(donor/files['main']),character_sha256=sha(donor/files['char']))


def preserve_subset(before,after):
    return all(all(key in after[category] and after[category][key]==value for key,value in entries.items())for category,entries in before.items())


def render_neutral(bpy,actors,output):
    from mathutils import Vector
    scene=bpy.context.scene;prior={o.name:o.hide_render for o in scene.objects if o.type=='MESH'}
    for o in scene.objects:
        if o.type=='MESH':o.hide_render=o not in actors
    for o in list(scene.objects):
        if o.type in ('CAMERA','LIGHT'):bpy.data.objects.remove(o,do_unlink=True)
    points=np.asarray([list(o.matrix_world@v.co)for o in actors for v in o.data.vertices]);lo,hi=points.min(0),points.max(0)
    center=Vector((lo+hi)/2);extent=hi-lo
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4;scene.cycles.use_denoising=False
    scene.cycles.max_bounces=2;scene.render.threads_mode='FIXED';scene.render.threads=2
    scene.render.resolution_x=600;scene.render.resolution_y=600;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG'
    scene.view_settings.view_transform='Standard'
    if scene.world is None:scene.world=bpy.data.worlds.new('TrexNativeFitWorld')
    scene.world.color=(.04,.045,.06)
    camera=bpy.data.objects.new('TrexNativeFitCamera',bpy.data.cameras.new('TrexNativeFitCamera'));scene.collection.objects.link(camera);scene.camera=camera
    camera.data.type='ORTHO';camera.data.clip_end=float(max(extent)*40)
    light=bpy.data.objects.new('TrexNativeFitLight',bpy.data.lights.new('TrexNativeFitLight','AREA'));scene.collection.objects.link(light)
    light.location=center+Vector((max(extent),max(extent)*2,max(extent)*2));light.rotation_euler=(center-light.location).to_track_quat('-Z','Y').to_euler()
    light.data.energy=1200*float(max(extent))**2;light.data.shape='DISK';light.data.size=float(max(extent)*2)
    images=[]
    for label,direction,width in [('front',(0,0,1),extent[0]),('side',(1,0,0),extent[2])]:
        camera.location=center+Vector(direction)*float(max(extent)*5);camera.rotation_euler=(center-camera.location).to_track_quat('-Z','Y').to_euler()
        camera.data.ortho_scale=float(max(width,extent[1])*1.12);p=output/(label+'.png');scene.render.filepath=str(p);bpy.ops.render.render(write_still=True)
        images.append(dict(view=label,path=str(p),sha256=sha(p)))
    for name,hidden in prior.items():bpy.data.objects[name].hide_render=hidden
    return images


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator existing sole heavy lease required')
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('source-study','benchmark-dir','motion-dir','audit-dir','source-review','donor-dir','output-dir'):parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--variant',choices=tuple(VARIANTS),required=True)
    parser.add_argument('--readiness',type=Path,required=True)
    a=parser.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output_dir.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(schema='trex-selected-two-take-native33-fit-codec-world-study-v1',measurements_completed=False,pass_selected866_combined_world2=False,
        native_CPU_executed=False,GBI_model_emitted=False,source43_modified=False,installed=False,functional_fighter_qualified=False,
        source_fit_visual_positive=FIT_VISUAL_POSITIVE,native_constructor_positive=ACTUAL_NATIVE33_CPU_POSITIVE,material_cache_positive=MODEL_MATERIAL_CACHE_POSITIVE)
    def save():write(out/'selected-native33-fit.json',result)
    try:
        frozen=read(a.readiness)
        need(all(sha(ROOT/p)==h for p,h in frozen['helper_sha256'].items())and all(sha(p)==h for p,h in frozen['actual_input_RAW_sha256'].items()),'Exact reviewed repair helper/input freeze required')
        need(a.variant=='WORLD100_SIZE025','This repair preserves the actual preferred WORLD100/Size.25 variant')
        failed=read(frozen['reference_failed_preferred_receipt'])
        need(sha(frozen['reference_failed_preferred_receipt'])==frozen['reference_failed_preferred_receipt_sha256'],
             'Actual failed preferred packet/fit reference required')
        import bpy
        from mathutils import Matrix
        proof,bench,ledger,author,audit,review,source_archive,integer_archive=prerequisites(a.source_study,a.benchmark_dir,a.motion_dir,a.audit_dir,a.source_review)
        donor_manifest=read(a.donor_dir/'manifest.json');donor_files=donor_manifest['fighter_files']
        inputs={str(Path(p).resolve()):sha(p)for p in (a.source_study/'source-rig.json',a.benchmark_dir/'native33-feasibility.json',
            Path(bench['original35_owner_and_weight_maps_preserved']),a.motion_dir/'authoring.json',Path(author['candidate']),
            a.audit_dir/'source-motion-audit.json',source_archive,integer_archive,a.source_review,a.donor_dir/'manifest.json',
            a.donor_dir/donor_files['main'],a.donor_dir/donor_files['char'])}
        inputs.update(proof['original_files'])
        bpy.ops.wm.open_mainfile(filepath=author['candidate'],load_ui=False)
        source=SourceScene(proof,bench,ledger);validate_saved_actions(bpy,author)
        before=assets();need(digest(before)==digest(author['preserved_assets']),'All original source assets required')
        need((bpy.context.scene.render.fps,bpy.context.scene.render.fps_base)==(60,1.),'Saved raw60/1 source clock required; no retiming')
        actual_archive=np.load(source_archive);reference=actual_archive['actual_source'];old35=actual_archive['original35_rigid'];old31=actual_archive['proposed31_rigid']
        im=np.load(integer_archive);names=[b.name for b in source.rig.pose.bones];samples=[];actual_sources=[];source_errors=0.;index=0
        for slot,spec in SPECS.items():
            action=bpy.data.actions[spec['action']];source.rig.animation_data.action=action;source.rig.animation_data.action_slot=action.slots[0]
            for quarter in range(spec['duration']*4+1):
                bpy.context.scene.frame_set(quarter//4,subframe=(quarter%4)/4);bpy.context.view_layer.update()
                actual,unused=source.cloud();error=float(np.linalg.norm(actual-reference[index],axis=1).max())*source.scale
                need(error<=.02,'Actual source866 readback differs from immutable full source archive');source_errors=max(source_errors,error)
                actual_sources.append(actual.copy())
                world={n:np.asarray(source.rig.matrix_world@source.rig.pose.bones[n].matrix,float)for n in names}
                if slot=='FIVE_GUN' and quarter%4==0:
                    tick=quarter//4;basis=np.asarray([np.asarray(source.rig.pose.bones[n].matrix_basis,np.float32)for n in names]);raw_world=np.asarray([np.asarray(world[n],np.float32)for n in names])
                    need(np.array_equal(basis,im['original_basis'][tick]) and np.array_equal(raw_world,im['original_world'][tick]),'Original97x43 integer basis/world matrices changed')
                samples.append(world);index+=1
        need(index==866,'All866 actual source quarters required')
        reference=np.asarray(actual_sources)
        guide,guide_proof=guide_dimensions(a.donor_dir);relative,size=VARIANTS[a.variant]
        scale=float(guide[1]*relative/np.ptp(source.bind[:,2])/size);conversion=source_conversion(scale,float(source.bind[:,2].min()))
        reference_conversion=conversion.copy();rows=plan_frames(source,conversion);owners,new_ledger=selected_owners(ledger,rows)
        bind=np.asarray([r['bind_world_native']for r in rows]);points=np.column_stack((source.bind,np.ones(1388)))@conversion.T
        local=np.asarray([(np.linalg.inv(bind[o])@p)[:3]for o,p in zip(owners,points)])
        q=np.round(local);need(np.abs(q).max()<=32767,'Actual selected native vertex exceeds unchanged symmetric int16 range')
        # Align only the derived candidate to the floor. Keep the unshifted
        # source reference separate so this placement error cannot disappear.
        packed_rest=cloud(bind,owners,q,size);lift=max(0.,-float(packed_rest[:,1].min()))/size
        conversion[1,3]+=lift
        for r in rows:r['bind_world_native'][1][3]+=lift
        bind=np.asarray([r['bind_world_native']for r in rows])
        for r in rows:
            w=bind[r['index']]if r['parent']is None else np.linalg.inv(bind[r['parent']])@bind[r['index']]
            r['bind_local_values']=JA.decompose(w)
        rest=np.asarray([[r['bind_local_values'][k]for k in JA.EDITABLE]for r in rows])
        source_return=SourceReturnObserver(rows,conversion,source.rig_world,source.rest)
        packet_dir=out/'animations';packet_dir.mkdir();clips={};all_channels=[];all_decoded=[];maxima=dict(original35_world=0.,old31_world=0.,selected31_unquantized_world=0.,Float32_int16_world=0.,codec_combined_world=0.,codec_only_world=0.,foot_drift_source=0.,muzzle_world=0.,return_matrix=0.)
        measurements=[];cursor=0
        for slot,spec in SPECS.items():
            count=spec['duration']*4+1;source_world=samples[cursor:cursor+count];channels=pose_channels(source,rows,conversion,source_world)
            data,head,packet=encode_clip(channels,rest,spec['loop']);path=packet_dir/(slot+'.bin');path.write_bytes(data)
            need(sha(path)==failed['clips'][slot]['sha256'],'Bind/observer-only repair must preserve both actual encoded programs RAW')
            quarters=spec['duration']*8+5;decoded=decoded_clip(data,head,rest,quarters)
            first_matrix=fk(rows,decoded[0])
            returns=[count-1]if spec['loop']else range(spec['return_tick']*4,quarters)
            return_error=max(float(np.abs(fk(rows,decoded[t])-first_matrix).max())for t in returns)
            maxima['return_matrix']=max(maxima['return_matrix'],return_error)
            typed_return=[source_return.compare(decoded[0],decoded[t])for t in returns]
            typed_max={k:max(r[k]for r in typed_return)for k in ('translation_source_units','rotation_scale_dimensionless')}
            maxima['return_translation_source_units']=max(maxima.get('return_translation_source_units',0.),typed_max['translation_source_units'])
            maxima['return_rotation_scale_dimensionless']=max(maxima.get('return_rotation_scale_dimensionless',0.),typed_max['rotation_scale_dimensionless'])
            first_foot=None
            for t,values in enumerate(decoded):
                source_tick=t%(spec['duration']*4)if spec['loop']else min(t,count-1)
                ref=(np.column_stack((reference[cursor+source_tick],np.ones(1388)))@reference_conversion.T)[:,:3]*size
                packed=cloud(fk(rows,values),owners,q,size)
                codec_error=float(np.linalg.norm(packed-ref,axis=1).max());maxima['codec_combined_world']=max(maxima['codec_combined_world'],codec_error)
                if t>=count:continue
                exact=cloud(fk64(rows,channels[t]),owners,local,size);float_geometry=cloud(fk(rows,channels[t]),owners,local,size);quantized=cloud(fk(rows,channels[t]),owners,q,size)
                old_reference35=(np.column_stack((old35[cursor+t],np.ones(1388)))@reference_conversion.T)[:,:3]*size
                old_reference31=(np.column_stack((old31[cursor+t],np.ones(1388)))@reference_conversion.T)[:,:3]*size
                values=dict(original35_world=float(np.linalg.norm(ref-old_reference35,axis=1).max()),old31_world=float(np.linalg.norm(ref-old_reference31,axis=1).max()),
                    selected31_unquantized_world=float(np.linalg.norm(ref-exact,axis=1).max()),Float32_own33_world=float(np.linalg.norm(ref-float_geometry,axis=1).max()),
                    Float32_contribution_world=float(np.linalg.norm(exact-float_geometry,axis=1).max()),int16_contribution_world=float(np.linalg.norm(quantized-float_geometry,axis=1).max()),
                    selected_mapping_delta_from_old35_world=float(np.linalg.norm(exact-old_reference35,axis=1).max()),Float32_int16_world=float(np.linalg.norm(ref-quantized,axis=1).max()),
                    codec_combined_world=codec_error,codec_only_world=float(np.linalg.norm(packed-quantized,axis=1).max()))
                if first_foot is None:first_foot=packed.copy()
                values['foot_drift_source']=max(float(np.linalg.norm(packed[ids]-first_foot[ids],axis=1).max())/(scale*size)for ids in source.support.values())
                muzzles={}
                for label,selection in source.muzzles.items():
                    ends=[]
                    for end in ('front','back'):
                        ids=[next(i for i,r in enumerate(ledger)if r['object']==name and r['vertex']==v)for name,v in selection[end]]
                        ends.append(np.mean(packed[ids],axis=0));values['muzzle_world']=max(values.get('muzzle_world',0.),float(np.linalg.norm(np.mean(packed[ids],axis=0)-np.mean(ref[ids],axis=0))))
                    muzzles[label]=dict(position=ends[0].tolist(),forward=((ends[0]-ends[1])/np.linalg.norm(ends[0]-ends[1])).tolist())
                for key,value in values.items():maxima[key]=max(maxima.get(key,0.),value)
                measurements.append(dict(slot=slot,tick=t/4,errors=values,physical_native_muzzles=muzzles,minimum_world_floor=float(packed[:,1].min())))
            clips[slot]=dict(packet,internal_head=head,external_head=CAP,path=str(path),sha256=sha(path),independent_two_cycle_or_finite_hold_quarters=quarters,
                closed_loop_or_finite_return_matrix_maximum=return_error,raw_global_native_return_matrix_diagnostic=return_error,
                typed_return_basis=typed_max,typed_return_threshold=2e-5,ordinary_body_program_only_no_move_event_overlay=True)
            all_channels.append(channels);all_decoded.append(decoded[:count]);cursor+=count
        need(len(measurements)==866,'Complete all866 selected source/native/quantized/codec observations required')
        channels=np.concatenate(all_channels);decoded=np.concatenate(all_decoded);archive=out/'source-native33-quarters.npz'
        np.savez_compressed(archive,source_world=reference,native_local_channels=channels,decoded_local_channels=decoded,local_vertices=local,int16_vertices=q.astype(np.int16),owner_indices=owners)
        neutral=cloud(bind,owners,q,size);dims=np.ptp(neutral,axis=0)
        order={r['name']:r['index']for r in rows};feet={}
        for side,outer,thigh,knee,ankle in [('left','TrexNativeHipL','Bone_6','Bone_10','Bone_14'),('right','TrexNativeHipR','Bone_7','Bone_11','Bone_15')]:
            child=channels[:,order[thigh],3:6];lower=[channels[:,order[n],3:6]for n in (knee,ankle)]
            zero=float(np.linalg.norm(child,axis=1).max());off=max(float(np.linalg.norm(v[:,1:],axis=1).max())for v in lower)
            length=float(np.linalg.norm(bind[order[ankle],:3,3]-bind[order[knee],:3,3]))
            feet[side]=dict(proposed_native_thigh_attribute=rows[order[outer]]['engine_id'],source_roles=[outer,thigh,knee,ankle],
                measured_own_shin_length_model=length,measured_own_shin_length_world=length*size,
                duplicate_pivot_maximum_program_translation_model=zero,knee_ankle_maximum_off_positiveX_model=off,
                all866_mathematical_native_leg_local_contract=zero<=2e-5 and off<=2e-5 and all(np.min(v[:,0])>0 for v in lower),
                actual_native_slope_or_floor_function_executed=False)
        profile=dict(schema='trex-own-selected31-plus2hip-native33-profile-v1',variant=a.variant,joints=rows,vertices=1388,source_triangles=2526,
            source43_reference_sha256=CANDIDATE,source35_weights_preserved_in_reference=True,source_three_Actions_retained=True,
            explicit_separate_merges=MERGES_SELECTED,original_31_merge_ledger_unchanged=LEDGER,own_Size=size,model_units_per_source_unit=scale,
            world_units_per_source_unit=scale*size,reference_authoring_to_model=reference_conversion.tolist(),candidate_authoring_to_model=conversion.tolist(),
            derived_floor_lift_model=lift,derived_floor_lift_world=lift*size,actual_world_dimensions=dims.tolist(),actual_guide_world_dimensions=guide.tolist(),
            world_dimension_ratios=(dims/guide).tolist(),preferred_world_height_fraction=relative,
            proposed_animation_flags=8,proposed_setup=[0xFFFFFFFF,0x80000000],proposed_animlock=[0,0],
            proposed_hidden_controls_only=[[2,0,1,3],[1,0,0,3],[3,2,1,0]],no_stock_body_helper_or_callback_assumption=True,
            pending_item_roles=dict(claw_source_role_candidates=['Bone_32','Bone_33'],native_attachment_and_heavy_grip_unqualified=True),
            measured_source_foot_contract=feet,foot_contract_pending_native=True,
            future_five_gun_shot_markers=SHOTS,projectile_damage_input_or_callback_installed=False,
            proposed_hurtbox_units='Own model-local offsets/full sizes, native halving then Size once; actual11-volume design/native verification pending',
            hurtbox_and_physics_extents_not_inherited=True,material_cache_GBI_File_heap_native_constructor_pending=True)
        write(out/'profile.json',profile);write(out/'selected-owner-ledger.json',new_ledger)
        source.rig.animation_data.action=bpy.data.actions[SPECS['IDLE']['action']];bpy.context.scene.frame_set(0);bpy.context.view_layer.update()
        # Append only the derived rig/meshes/Actions; all original references
        # remain in this separate scene with exact original data and bindings.
        parent=bpy.data.objects.new('TrexOwnNativeSizeOnce',None);bpy.context.scene.collection.objects.link(parent);parent.scale=(size,)*3
        data=bpy.data.armatures.new('TrexNative33Data');rig=bpy.data.objects.new('TrexOwnNativeRig33',data);bpy.context.scene.collection.objects.link(rig);rig.parent=parent
        bpy.ops.object.select_all(action='DESELECT')
        bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
        for r in rows:
            bone=data.edit_bones.new(r['name']);bone.length=max(1.,scale*.01);bone.matrix=Matrix(r['bind_world_native'])
            if r['parent']is not None:bone.parent=data.edit_bones[rows[r['parent']]['name']]
        bpy.ops.object.mode_set(mode='OBJECT');actors=[];lookup={(r['object'],r['vertex']):i for i,r in enumerate(ledger)}
        rest_binding_rows=[]
        for row in rows:
            actual=np.asarray(rig.data.bones[row['name']].matrix_local);planned=np.asarray(row['bind_world_native'])
            rotation_scale=float(np.abs(actual[:3,:3]-planned[:3,:3]).max())
            translation_source=float(np.abs(actual[:3,3]-planned[:3,3]).max())/scale
            need(rotation_scale<=2e-5 and translation_source<=2e-5,'Actual Blender bind differs from declared source-frame units; no pose or vertex compensation')
            rest_binding_rows.append(dict(name=row['name'],rotation_scale_dimensionless=rotation_scale,translation_source_units=translation_source))
        for obj in source.actors.values():
            normal_matrix=(Matrix(conversion)@obj.matrix_world).to_3x3().inverted().transposed()
            source_normals=[normal_matrix@n.vector for n in obj.data.corner_normals]
            new=obj.copy();new.data=obj.data.copy();new.name='Native33_'+obj.name;bpy.context.scene.collection.objects.link(new);new.parent=parent;new.matrix_basis=Matrix.Identity(4)
            for mod in list(new.modifiers):new.modifiers.remove(mod)
            new.vertex_groups.clear()
            groups={r['index']:new.vertex_groups.new(name=r['name'])for r in rows}
            for v in new.data.vertices:
                i=lookup[obj.name,v.index];v.co=tuple((bind[owners[i]]@[*q[i],1])[:3]);groups[owners[i]].add([v.index],1.,'REPLACE')
            need(len(source_normals)==len(new.data.loops),'Every actual source corner normal must survive')
            new.data.normals_split_custom_set([tuple(n.normalized())for n in source_normals])
            mod=new.modifiers.new('TrexOwnNative33','ARMATURE');mod.object=rig;actors.append(new)
        raw_rest=[np.asarray(b.matrix_local)for b in rig.data.bones]
        for slot,spec in SPECS.items():
            action=bpy.data.actions.new('TREX_NATIVE33_'+slot);action.use_fake_user=True;rig.animation_data_create();rig.animation_data.action=action
            offset=0 if slot=='IDLE'else SPECS['IDLE']['duration']*4+1
            previous=[None]*33
            for t in range(spec['duration']*4+1):
                world=fk(rows,channels[offset+t])
                for i,r in enumerate(rows):
                    local=world[i]if r['parent']is None else np.linalg.inv(world[r['parent']])@world[i]
                    rest_local=raw_rest[i]if r['parent']is None else np.linalg.inv(raw_rest[r['parent']])@raw_rest[i]
                    values=JA.decompose(np.linalg.inv(rest_local)@local,previous[i]);previous[i]=values;b=rig.pose.bones[r['name']];b.rotation_mode='XYZ'
                    b.location=[values[k]for k in ('tx','ty','tz')];b.rotation_euler=[values[k]for k in ('rx','ry','rz')];b.scale=[values[k]for k in ('sx','sy','sz')]
                    for prop in ('location','rotation_euler','scale'):b.keyframe_insert(prop,frame=t/4)
            for curve in curves(action):
                for key in curve.keyframe_points:key.interpolation='LINEAR'
        need(preserve_subset(before,assets()),'Derived scene changed original source assets')
        original_actions={a.name:action_fingerprint(a)for a in bpy.data.actions if not a.name.startswith('TREX_NATIVE33_')}
        expected=dict(author['retained_original_Actions']);expected[ACTION]=author['source43_actions']['FIVE_GUN']['sha256'];need(original_actions==expected,'Original three source Actions changed')
        rig.animation_data.action=bpy.data.actions['TREX_NATIVE33_IDLE'];bpy.context.scene.frame_set(0);bpy.context.view_layer.update()
        candidate=out/'trex-selected-native33.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),check_existing=False)
        native_action_pins={a.name:action_fingerprint(a)for a in bpy.data.actions if a.name.startswith('TREX_NATIVE33_')}
        geometry=dict(schema='trex-native33-selected-source-model-payload-v1',GBI_model_emitted=False,actual_source_vertices=1388,
            actual_source_triangles=2526,joints=rows,vertices=[dict(source_object=r['object'],source_vertex=r['vertex'],owner=int(o),
                local_int16=list(map(int,p)),original_source_world=r['original_world_point'])for r,o,p in zip(ledger,owners,q)],triangles=[],materials={},images={})
        for obj in source.actors.values():
            obj.data.calc_loop_triangles();normal_matrix=(Matrix(conversion)@obj.matrix_world).to_3x3().inverted().transposed();uv=obj.data.uv_layers.active
            for tri in obj.data.loop_triangles:
                material=obj.data.materials[tri.material_index]
                geometry['triangles'].append(dict(vertices=[lookup[obj.name,i]for i in tri.vertices],material=material.name,
                    uv=[list(uv.data[i].uv)if uv else [0.,0.]for i in tri.loops],
                    normals=[list((normal_matrix@obj.data.corner_normals[i].vector).normalized())for i in tri.loops]))
        need(len(geometry['triangles'])==2526,'No source triangle may disappear during own model preparation')
        texture_dir=out/'source-images';texture_dir.mkdir()
        for i,image in enumerate(bpy.data.images):
            if image.packed_file:
                raw=bytes(image.packed_file.data);image_path=texture_dir/(str(i)+'-'+image.name.replace('/','_').replace('\\','_'))
                image_path.write_bytes(raw);geometry['images'][image.name]=dict(path=str(image_path),sha256=sha(image_path),dimensions=list(image.size),original_packed_bytes_exact=True)
        for material in bpy.data.materials:
            geometry['materials'][material.name]=dict(diffuse=list(material.diffuse_color),images=[n.image.name for n in material.node_tree.nodes if n.type=='TEX_IMAGE'and n.image]if material.node_tree else [])
        geometry['maximum_triangle_owners']=max(len({int(owners[v])for v in tri['vertices']})for tri in geometry['triangles'])
        need(geometry['maximum_triangle_owners']<=3,'Actual triangle exceeds native three-owner study scope')
        write(out/'source-model-geometry.json',geometry)
        # Full saved-scene mesh readback is independent of the Float32 FK path.
        bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False)
        need(preserve_subset(before,assets()),'Saved scene changed original meshes/rig/images/materials')
        need({a.name:action_fingerprint(a)for a in bpy.data.actions if not a.name.startswith('TREX_NATIVE33_')}==expected and
            {a.name:action_fingerprint(a)for a in bpy.data.actions if a.name.startswith('TREX_NATIVE33_')}==native_action_pins,'Saved source/native Action curves changed')
        rig=bpy.data.objects['TrexOwnNativeRig33'];source_rig=bpy.data.objects['TrexAuthoringRig43'];actors=[bpy.data.objects['Native33_'+name]for name in source.actors]
        cursor=0;readback_max=0.;readback_math=0.
        for slot,spec in SPECS.items():
            rig.animation_data.action=bpy.data.actions['TREX_NATIVE33_'+slot]
            source_rig.animation_data.action=bpy.data.actions[spec['action']];source_rig.animation_data.action_slot=source_rig.animation_data.action.slots[0]
            for t in range(spec['duration']*4+1):
                bpy.context.scene.frame_set(t//4,subframe=(t%4)/4);bpy.context.view_layer.update();graph=bpy.context.evaluated_depsgraph_get();points={}
                for obj in actors:
                    evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh()
                    try:points[obj.name]=np.asarray([list(evaluated.matrix_world@v.co)for v in mesh.vertices])
                    finally:evaluated.to_mesh_clear()
                actual=np.asarray([points['Native33_'+r['object']][r['vertex']]for r in ledger])
                ref=(np.column_stack((reference[cursor+t],np.ones(1388)))@reference_conversion.T)[:,:3]*size
                math_cloud=cloud(fk(rows,channels[cursor+t]),owners,q,size)
                readback_max=max(readback_max,float(np.linalg.norm(actual-ref,axis=1).max()));readback_math=max(readback_math,float(np.linalg.norm(actual-math_cloud,axis=1).max()))
                if slot=='FIVE_GUN'and t%4==0:
                    tick=t//4;actual_basis=np.asarray([np.asarray(source_rig.pose.bones[n].matrix_basis,np.float32)for n in names]);actual_world=np.asarray([np.asarray(source_rig.matrix_world@source_rig.pose.bones[n].matrix,np.float32)for n in names])
                    need(np.array_equal(actual_basis,im['original_basis'][tick])and np.array_equal(actual_world,im['original_world'][tick]),'Saved original97x43 matrices changed')
            cursor+=spec['duration']*4+1
        maxima['saved_Blender_native33_world']=readback_max;maxima['saved_Blender_vs_Float32_FK_world']=readback_math
        spin={}
        offset=SPECS['IDLE']['duration']*4+1
        for name,turns in [('TrexRotaryL_Spin',6),('TrexRotaryR_Spin',-4)]:
            index=next(r['index']for r in rows if r['name']==name);angle=spin_integral(decoded[offset:],index,source.axes[name]);spin[name]=angle
            need(abs(angle-2*np.pi*turns)<=.002,'Actual decoded full native32 rotary winding changed')
        rig.animation_data.action=bpy.data.actions['TREX_NATIVE33_IDLE'];bpy.context.scene.frame_set(0);bpy.context.view_layer.update()
        images=render_neutral(bpy,actors,out)
        combined=max(maxima[k]for k in ('selected31_unquantized_world','Float32_own33_world','Float32_int16_world','codec_combined_world','saved_Blender_native33_world'))<=BOUND
        physical=maxima['foot_drift_source']<=2e-5 and maxima['return_translation_source_units']<=2e-5 and maxima['return_rotation_scale_dimensionless']<=2e-5 and min(r['minimum_world_floor']for r in measurements)>=-.02
        need(all(sha(p)==h for p,h in inputs.items()),'Original source/model/benchmark/visual input bytes changed during separate fit study')
        need(all(sha(ROOT/p)==h for p,h in frozen['helper_sha256'].items())and all(sha(p)==h for p,h in frozen['actual_input_RAW_sha256'].items()),
             'Reviewed repair freeze changed during full866 readback')
        result.update(measurements_completed=True,pass_selected866_combined_world2=combined and physical,variant=a.variant,candidate=str(candidate),candidate_sha256=sha(candidate),
            profile_sha256=sha(out/'profile.json'),quarter_archive_sha256=sha(archive),new_owner_ledger_sha256=sha(out/'selected-owner-ledger.json'),
            actual_source_readback_error_model_native=source_errors,original97x43_integer_matrices_bit_exact=True,actual_source_Actions_preserved=3,derived_native_Actions=2,
            clips=clips,maximum=maxima,rows=measurements,neutral_front_side=images,actual_guide=guide_proof,source_author_sha256=AUTHOR,source_audit_sha256=AUDIT,source_visual_sha256=VISUAL,
            source_model_geometry_sha256=sha(out/'source-model-geometry.json'),all866_saved_native_scene_read_back=True,actual_decoded_rotary_winding=spin,
            declared_deltas=['Initialize nonzero EditBone length before assigning native bind matrix','Return observer uses local source-bone basis units at original2e-5; raw global native matrix metric retained'],
            original_source43_physical_guard_sha256=AUDIT,original_source43_guard_unchanged=True,actual_Blender_bind_source_units=rest_binding_rows,
            original_failed_candidate_preserved=True,old_program_encoding_math_and_integer_keys_unchanged=True,
            actual2_packets_RAW_equal_failed_preferred=True,
            actual_native_LUT_periodicity_or_constructor_qualified=False,
            right_rotary_primary_LUT_period_counterexample_still_pending=True,
            actual_input_RAW_sha256=inputs,helper_sha256=sha(__file__),math_helper_sha256=sha(ROOT/'scripts/trex/native33_selected.py'),
            original139_negative_preserved=BENCHMARK,legacy436_Size2p5_old31_world_error=audit['maximum']['proposed31_rigid']*guide_proof['actual_default_Size'],
            codec_format='Existing native32 RATE/SETVAL_RATE encoder; independent16-free32 integer/quarter readers; no native CPU claim',
            pending=['Full source/packed native33 movies','Neutral fit root visual review','Actual native33 constructor/ordinary player all866','Own hidden/item/foot IK/hurtbox/physics contracts','Exact pixels/tile/cache32-MIN9/max3/File cap and actual GBI model','Matched own Main/LOD/forms/callbacks/projectiles/heap/build/GPU/manual acceptance'])
        save();need(combined and physical,'Selected native33 combined world2/physical study failed; preserve all actual variants/results')
    except BaseException:
        result['exception']=traceback.format_exc();save();raise


if __name__=='__main__':main()
