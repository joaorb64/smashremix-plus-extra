"""Recover the own female DAE/62-node soft skin and separate rigid-role study.

Source visual frames and all weights/UVP/normals/pixels survive. The source DAE
inverse-bind decimal rounding is retained in the contract and independently
measured against evaluated Blender skin, including own body/jaw/whisker poses.
No male source mesh/UV/texture candidate, motion or native package is consumed.
"""
import argparse
from collections import Counter,defaultdict
import json
import math
import os
from pathlib import Path
import sys
import traceback
import numpy as np

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.gyarados.female_source_data import load,sha,digest,need,analytic_skin


def mesh_record(obj):
    m=obj.data
    return dict(vertices=[list(v.co)for v in m.vertices],faces=[(list(p.vertices),p.material_index,p.use_smooth)for p in m.polygons],UVs={u.name:[list(v.uv)for v in u.data]for u in m.uv_layers},UVP_P=[x.value for x in m.attributes['female_source_UVP_P'].data],normals=[list(x.vector)for x in m.corner_normals],weights=[[(obj.vertex_groups[g.group].name,g.weight)for g in v.groups]for v in m.vertices],material_names=[m.name for m in m.materials],world=[list(r)for r in obj.matrix_world])


def bone_record(rig):return {b.name:dict(parent=b.parent.name if b.parent else None,matrix=[list(r)for r in b.matrix_local],deform=b.use_deform)for b in rig.data.bones}


def points(obj):
    import bpy
    e=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh()
    try:
        need(len(m.vertices)==len(obj.data.vertices)and len(m.polygons)==len(obj.data.polygons),'Female evaluated topology changed')
        return np.asarray([list(e.matrix_world@v.co)for v in m.vertices])
    finally:e.to_mesh_clear()


def pose(source,rigid,contract,label):
    import bpy
    from mathutils import Matrix,Vector
    for rig in(source,rigid):
        for b in rig.pose.bones:b.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update()
    def turn(name,axis,angle):
        b=source.pose.bones[name];p=b.matrix.translation.copy();b.matrix=Matrix.Translation(p)@Matrix.Rotation(angle,4,Vector(axis))@Matrix.Translation(-p)@b.matrix;bpy.context.view_layer.update()
    if label=='body_sway':
        for i in range(1,10):turn('Tail'+str(i),(0,0,1),.06*math.sin(i*.7))
        for i in range(1,6):turn('Spine'+str(i),(0,0,1),-.035*math.sin(i*.6))
    elif label=='open_jaw':
        for name,angle in(('LowerBeak',.35),('Tongue1',.08),('Tongue2',.06)):turn(name,(1,0,0),angle)
    elif label=='whisker_sway':
        for side,sign in(('L',1),('R',-1)):
            for i in range(1,7):turn(side+'FeelerA'+str(i),(0,0,1),sign*.055*math.sin(i*.8))
    elif label!='rest':raise ValueError('Unknown own female source-study pose')
    for row in contract['proposed_joints']:
        rigid.pose.bones['joint_'+str(row['index']).zfill(2)].matrix=source.pose.bones[row['name']].matrix.copy();bpy.context.view_layer.update()


def create_rig(name,rows,worlds,meter):
    import bpy
    from mathutils import Matrix,Vector
    data=bpy.data.armatures.new(name+'_data');rig=bpy.data.objects.new(name,data);bpy.context.scene.collection.objects.link(rig);bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
    for row in rows:
        b=data.edit_bones.new(row['name']);w=np.asarray(worlds[row['name']]);m=w.copy();m[:3,3]*=meter;u,s,vt=np.linalg.svd(m[:3,:3]);need(max(abs(s-1))<2e-5 and np.linalg.det(u@vt)>.99999,'Actual female visual bone has unsupported scale/reflection')
        m[:3,:3]=u@vt;b.matrix=Matrix(m.tolist());b.length=max(meter*.1,meter*.03*np.linalg.norm(w[:3,3]))
        if row['parent']is not None:b.parent=data.edit_bones[row['parent']]
        b.use_connect=False
    bpy.ops.object.mode_set(mode='OBJECT');rig.select_set(False)
    return rig


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator existing sole heavy lease required')
    p=argparse.ArgumentParser();p.add_argument('--source-dir',type=Path,required=True);p.add_argument('--male-role-plan',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(pass_all=False,source_recovery_only=True,source_saved=False,native_compatibility_accepted=False,installed=False)
    def save():(out/'female-source-recovery.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        import bpy
        from mathutils import Matrix
        source=a.source_dir.resolve();before={str(f):sha(f)for f in source.rglob('*')if f.is_file()};contract=load(source,a.male_role_plan);contract_path=out/'female-source-contract.json';contract_path.write_text(json.dumps(contract,indent=2)+'\n',encoding='utf-8',newline='\n')
        bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.render.fps=60;meter=contract['metres_per_source_unit'];worlds={r['name']:r['world']for r in contract['visual_bones']};full=create_rig('GyaradosF_SourceRig',contract['visual_bones'],worlds,meter)
        positive={n for row in contract['weights']for n,w in row if w>1e-6}
        for b in full.data.bones:b.use_deform=b.name in positive
        materials={};packed={}
        for symbol,binding in contract['texture_bindings'].items():
            materials[symbol]={}
            for costume in('normal','shiny'):
                path=Path(binding[costume]);image=bpy.data.images.load(str(path),check_existing=False);image.name='GyaradosF_'+costume+'_'+path.name;image.pack();image.use_fake_user=True;need(__import__('hashlib').sha256(bytes(image.packed_file.data)).hexdigest()==binding[costume+'_sha256'],'Female packed PNG byte identity changed');packed[image.name]=binding[costume+'_sha256']
                material=bpy.data.materials.new('GyaradosF_'+costume+'_'+symbol);material.use_nodes=True;surface=next(n for n in material.node_tree.nodes if n.type=='BSDF_PRINCIPLED');tex=material.node_tree.nodes.new('ShaderNodeTexImage');tex.image=image;tex.extension='REPEAT';tex.interpolation='Linear';material.node_tree.links.new(tex.outputs['Color'],surface.inputs['Base Color']);material.node_tree.links.new(tex.outputs['Alpha'],surface.inputs['Alpha']);surface.inputs['Roughness'].default_value=.65;material.use_fake_user=True;materials[symbol][costume]=material
        symbols=list(contract['texture_bindings']);data=bpy.data.meshes.new('GyaradosF_Original_DAE_mesh');data.from_pydata((np.asarray(contract['positions'])*meter).tolist(),[],[f['vertices']for f in contract['faces']]);data.update();actor=bpy.data.objects.new('GyaradosF',data);bpy.context.scene.collection.objects.link(actor)
        for s in symbols:data.materials.append(materials[s]['normal'])
        uv=data.uv_layers.new(name='Female_Original_ST');uvp=data.attributes.new(name='female_source_UVP_P',type='FLOAT',domain='CORNER');normals=[]
        for f,raw in zip(data.polygons,contract['faces']):
            f.material_index=symbols.index(raw['material']);f.use_smooth=True
            for j,li in enumerate(f.loop_indices):uv.data[li].uv=raw['UVP'][j][:2];uvp.data[li].value=raw['UVP'][j][2];n=np.asarray(raw['normals'][j]);need(np.linalg.norm(n)>0,'Female source normal has zero length');normals.append((n/np.linalg.norm(n)).tolist())
        data.normals_split_custom_set(normals)
        groups={n:actor.vertex_groups.new(name=n)for n in sorted(positive)}
        for i,row in enumerate(contract['weights']):
            for n,w in row:groups[n].add([i],w,'REPLACE')
        modifier=actor.modifiers.new('Own full female DAE skin','ARMATURE');modifier.object=full;modifier.use_deform_preserve_volume=False
        selected=contract['proposed_joints'];rows=[dict(name='joint_'+str(r['index']).zfill(2),parent=None if r['parent']is None else 'joint_'+str(r['parent']).zfill(2))for r in selected];selected_world={'joint_'+str(r['index']).zfill(2):worlds[r['name']]for r in selected};rigid=create_rig('GyaradosF_RigidStudyRig',rows,selected_world,meter)
        rigid_actor=actor.copy();rigid_actor.data=actor.data.copy();rigid_actor.name='GyaradosF_RigidStudy';bpy.context.scene.collection.objects.link(rigid_actor)
        for m in rigid_actor.modifiers:
            if m.type=='ARMATURE':m.object=rigid
        rigid_actor.vertex_groups.clear();groups={r['index']:rigid_actor.vertex_groups.new(name='joint_'+str(r['index']).zfill(2))for r in selected};names={r['name']:r['index']for r in selected};owners=[];aggregated=[]
        for i,row in enumerate(contract['weights']):
            values=defaultdict(float)
            for n,w in row:values[names[contract['proposed_secondary_bone_folds'].get(n,n)]]+=w
            owner=max(values,key=lambda x:(values[x],-x));groups[owner].add([i],1.,'REPLACE');owners.append(owner);aggregated.append(dict(values))
        bpy.context.view_layer.update()
        need(np.array_equal(np.asarray([list(v.co)for v in data.vertices]),(np.asarray(contract['positions'])*meter).astype(np.float32).astype(float)),'Female source positions differ beyond exact Float32 storage')
        expected_UV=np.asarray([p[:2]for f in contract['faces']for p in f['UVP']]);expected_normals=np.asarray(normals);actual_normals=np.asarray([list(n.vector)for n in data.corner_normals]);normal_error=float(np.abs(actual_normals-expected_normals).max());need(np.array_equal(np.asarray([list(x.uv)for x in data.uv_layers.active.data]),expected_UV.astype(np.float32).astype(float))and normal_error<=2e-4,'Female own corner UV/normal direction preservation failed')
        weight_error=max(abs(next(g.weight for g in data.vertices[i].groups if actor.vertex_groups[g.group].name==n)-w)for i,row in enumerate(contract['weights'])for n,w in row);need(weight_error<=1e-7,'Female raw source weight changed beyond Float32 storage')
        original_mesh=mesh_record(actor);original_bones=bone_record(full);rigid_mesh=mesh_record(rigid_actor);rigid_bones=bone_record(rigid);U=np.diag([meter,meter,meter,1.]);Ui=np.linalg.inv(U);studies=[]
        neutral_bone_error=max(float(np.abs(np.asarray(full.data.bones[n].matrix_local)-((U@np.asarray(w))@Ui)).max())for n,w in worlds.items())
        need(neutral_bone_error<=2e-4,'Recovered female visual frames differ from actual source hierarchy')
        for label in('rest','body_sway','open_jaw','whisker_sway'):
            pose(full,rigid,contract,label);posed_world={b.name:(Ui@np.asarray(full.matrix_world@b.matrix)@U).tolist()for b in full.pose.bones};expected=analytic_skin(contract,posed_world);soft=points(actor);hard=points(rigid_actor);error=np.linalg.norm(soft-expected,axis=1);rigid_error=np.linalg.norm(hard-soft,axis=1)
            studies.append(dict(pose=label,actual_vertices=len(soft),maximum_DAE_vs_evaluated_Blender_metres=float(error.max()),RMS_DAE_vs_Blender_metres=float(np.sqrt(np.mean(error*error))),maximum_soft_vs_rigid_metres=float(rigid_error.max()),RMS_soft_vs_rigid_metres=float(np.sqrt(np.mean(rigid_error*rigid_error))),native_scale_not_applied=True))
            need(float(error.max())<=2e-4,'Actual full female DAE/recovered evaluated skin parity failed in '+label)
        pose(full,rigid,contract,'rest');need(mesh_record(actor)==original_mesh and bone_record(full)==original_bones and mesh_record(rigid_actor)==rigid_mesh and bone_record(rigid)==rigid_bones and not bpy.data.actions,'Female study changed preserved source/reference geometry/rig')
        rigid_actor.hide_render=True;rigid_actor.hide_set(True);full.hide_set(True);rigid.hide_set(True);candidate=out/'gyarados-female-source-study.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(candidate),relative_remap=False);candidate_hash=sha(candidate);bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False)
        need(mesh_record(bpy.data.objects['GyaradosF'])==original_mesh and bone_record(bpy.data.objects['GyaradosF_SourceRig'])==original_bones and mesh_record(bpy.data.objects['GyaradosF_RigidStudy'])==rigid_mesh and bone_record(bpy.data.objects['GyaradosF_RigidStudyRig'])==rigid_bones,'Female saved/readback records changed')
        need(all(sha(p)==h for p,h in before.items()),'A supplied raw female/male/Mega asset changed')
        result.update(pass_all=True,source_saved=True,candidate=str(candidate),candidate_sha256=candidate_hash,helper_sha256=sha(__file__),data_helper_sha256=sha(ROOT/'scripts/gyarados/female_source_data.py'),contract_sha256=sha(contract_path),original_input_RAW_sha256=before,source_vertices=contract['source_vertices'],source_faces=contract['source_faces'],source_visual_bones=contract['source_visual_bones'],source_positive_weighted_bones=contract['source_positive_weighted_bones'],provisional_runtime_joints=len(selected),original_full_mesh_digest=digest(original_mesh),original_full_bones_digest=digest(original_bones),rigid_mesh_digest=digest(rigid_mesh),rigid_bones_digest=digest(rigid_bones),source_original_normal_shiny_PNGs=packed,source_scene_materials={s:{k:v.name for k,v in row.items()}for s,row in materials.items()},actual_aggregated_weights=aggregated,actual_runtime_owner_histogram=dict(Counter(owners)),maximum_rest_visual_bone_reconstruction_metres=neutral_bone_error,independent_DAE_evaluated_skin_studies=studies,
            original_DAE_inverse_bind_decimal_values_retained=True,source_unit_applied_once=meter,female_own_UVP_and_normals_preserved=True,source_positions_and_UV_exact_Float32_storage=True,maximum_original_normal_component_storage_error=normal_error,maximum_original_weight_Float32_storage_error=weight_error,no_male_UV_or_runtime_material_substitution=True,full_source_normal_shiny_front_side_review_pending=True,neutral_fit_review_pins_unset=True,
            boundaries=['Full own female source and separate rigid-role proposal only; male counts/frames/UVs/materials are not substituted','Four own source body/jaw/whisker diagnostic poses are not supplied animation or native-motion acceptance','Original raw DAE inversebind decimal rounding remains in contract; independent source-vs-Blender parity is measured, not called byte-exact Float32','No geometry reduction/native2 acceptance, emitted textures/cache/File, own callbacks/ROM/GPU/manual gameplay or package adoption'])
        save();print(json.dumps(dict(pass_all=True,source_vertices=contract['source_vertices'],source_faces=contract['source_faces'],source_bones=contract['source_visual_bones'],native_accepted=False)))
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
