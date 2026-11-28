"""Gated female-own full-surface neutral33 giant fit, never a native adoption.

Actual source recovery, all8 source/rigid normal/shiny front+side views and a
root source-review receipt are prerequisites. Original source files and both
source subjects remain intact; Giga supplies measured unscaled height only.
"""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import re
import sys
import traceback
import numpy as np

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.gyarados.female_source_data import sha,digest,need


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator existing sole lease required')
    p=argparse.ArgumentParser()
    for name in('recovery','source-preview','source-review','donor-dir','output'):p.add_argument('--'+name,type=Path,required=True)
    for name in('recovery-sha256','source-preview-sha256','source-review-sha256'):p.add_argument('--'+name,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);result=dict(pass_neutral_study=False,native_cache_or_File_pass=False,functional_fighter=False,installed=False,native_materials_adopted=False)
    def save():(out/'female-native-fit-study.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        import bpy
        from mathutils import Matrix
        import model_files as MF
        import gbi_writer as GW
        from scripts.gyarados.recover_female_source import mesh_record,bone_record,points
        proof_path=a.recovery/'female-source-recovery.json'
        for path,h in((proof_path,a.recovery_sha256),(a.source_preview,a.source_preview_sha256),(a.source_review,a.source_review_sha256)):need(re.fullmatch('[0-9a-f]{64}',h or '')is not None and sha(path)==h,'Actual completed female source/preview/root review SHA required')
        recovery=json.loads(proof_path.read_bytes());preview=json.loads(a.source_preview.read_bytes());review=json.loads(a.source_review.read_bytes());contract_path=a.recovery/'female-source-contract.json';contract=json.loads(contract_path.read_bytes())
        need(recovery['pass_all']and recovery['source_recovery_only']and not recovery['native_compatibility_accepted']and sha(contract_path)==recovery['contract_sha256']and preview['pass_all']and preview['stage']=='source'and preview['stage_proof_sha256']==a.recovery_sha256 and len(preview['records'])==8,'Same actual recovered female/full8 source views required')
        need(review['schema']=='gyarados-female-own-source-root-review-v1'and review['accepted_for_neutral_fit']and review['actual_recovery_sha256']==a.recovery_sha256 and review['actual_source_preview_sha256']==a.source_preview_sha256 and review['personally_viewed_all8'],'Actual root full8 source/rigid normal/shiny front/side review required; prospective pins remain unset')
        images={r['image']:r['sha256']for r in preview['records']};need(review['viewed_image_sha256']==images,'Every actual source view must be named in root review')
        for n,h in images.items():need(sha(a.source_preview.parent/n)==h,'Reviewed female source image changed')
        selected=Path(recovery['candidate']);need(sha(selected)==recovery['candidate_sha256'],'Original recovered female scene changed');before={str(p):sha(p)for p in(selected,proof_path,contract_path,a.source_preview,a.source_review)}
        for name,h in recovery['original_input_RAW_sha256'].items():need(sha(name)==h,'Supplied female source/UV/pixels/credits changed');before[name]=h
        manifest_path=a.donor_dir/'manifest.json';manifest=json.loads(manifest_path.read_bytes());files=manifest['fighter_files'];native=MF.load(a.donor_dir/files['main'],a.donor_dir/files['char'],files['main_int_head'],files['main_ext_head'],files['char_int_head'])
        need(sha(manifest_path)=='3f98cadd9e4f0cc21f52ae814e8b41eae229a98b17a22eabf58c2187c0751279'and manifest['source']['name']=='GBOWSER'and MF.f32(native.main,native.attr)==2.5,'Actual matched native Giga height/defaultSize guide required')
        for p_ in(manifest_path,a.donor_dir/files['main'],a.donor_dir/files['char']):before[str(p_)]=sha(p_)
        h=native.details['hi'];geometry,_=MF.decode_model(native,h['joints'],h['mobjs'],[(j.index,j.dl)for j in h['joints']]);guide=np.asarray([(h['joints'][owner].world@[*position,1])[:3]for tri in geometry.tris for owner,position,n,st,rgba in tri.corners]);native_height=float(np.ptp(guide[:,1]));need(native_height>1,'Actual unscaled Giga guide degenerate')
        bpy.ops.wm.open_mainfile(filepath=str(selected),load_ui=False);source=bpy.data.objects['GyaradosF'];source_rig=bpy.data.objects['GyaradosF_SourceRig'];actor=bpy.data.objects['GyaradosF_RigidStudy'];rig=bpy.data.objects['GyaradosF_RigidStudyRig'];source_record=mesh_record(source);source_bones=bone_record(source_rig);actor_record=mesh_record(actor);rig_bones=bone_record(rig)
        need(digest(source_record)==recovery['original_full_mesh_digest']and digest(source_bones)==recovery['original_full_bones_digest']and digest(actor_record)==recovery['rigid_mesh_digest']and digest(rig_bones)==recovery['rigid_bones_digest'],'Actual own female source/recovered rig references changed')
        rows=contract['proposed_joints'];need(len(rows)==len(rig.data.bones)<=33 and len(source.data.vertices)==recovery['source_vertices']and len(source.data.polygons)==recovery['source_faces']and not bpy.data.actions,'Own derived female counts/37-slot bound/no supplied motion contract changed')
        need(max(abs(b.matrix_basis[r][c]-int(r==c))for b in rig.pose.bones for r in range(4)for c in range(4))<=2e-5,'Female rigid study is not the measured neutral pose')
        for n,h_ in recovery['source_original_normal_shiny_PNGs'].items():need(bpy.data.images[n].packed_file and __import__('hashlib').sha256(bytes(bpy.data.images[n].packed_file.data)).hexdigest()==h_,'Female source packed pixels changed')
        source_points=np.asarray([list(source.matrix_world@v.co)for v in source.data.vertices]);q=np.asarray([list(actor.matrix_world@v.co)for v in actor.data.vertices]);height=float(np.ptp(source_points[:,2]));need(height>1e-6,'Actual female height degenerate');scale=native_height/height;bottom=float(source_points[:,2].min());C=np.asarray([[scale,0,0,0],[0,0,scale,-bottom*scale],[0,-scale,0,0],[0,0,0,1.]]);display=np.diag([scale,scale,scale,1.]);display[2,3]=-bottom*scale
        worlds=[];joints=[]
        for row in rows:
            frame=np.asarray(rig.matrix_world@rig.data.bones['joint_'+str(row['index']).zfill(2)].matrix_local);m=np.eye(4);u,s,vt=np.linalg.svd(C[:3,:3]@frame[:3,:3]);need(min(s)>1e-8 and np.linalg.det(u@vt)>.99999,'Actual female bind frame degenerate/mirrored');m[:3,:3]=u@vt;m[:3,3]=(C@frame[:,3])[:3];worlds.append(m);local=m if row['parent']is None else np.linalg.inv(worlds[row['parent']])@m;joints.append(dict(row,bind_world_native=m.tolist(),bind_local_native=local.tolist(),source_frame_world=frame.tolist(),removed_uniform_singular_values=s.tolist()))
        owners=[]
        for v in actor.data.vertices:
            weights=[(actor.vertex_groups[g.group].name,g.weight)for g in v.groups if g.weight>1e-6];need(len(weights)==1 and weights[0][0].startswith('joint_')and abs(weights[0][1]-1)<1e-6,'Actual female rigid-study owner changed');owners.append(int(weights[0][0][6:]))
        native_points=q@C[:3,:3].T+C[:3,3];packed=[];bind_error=0.;quant_error=0.
        for point,owner in zip(native_points,owners):
            local=np.linalg.inv(worlds[owner])@[*point,1.];need(np.abs(local[:3]).max()<32767.5,'Female local native coordinates exceed signed16; no clipping');bind_error=max(bind_error,float(np.linalg.norm((worlds[owner]@local)[:3]-point)));encoded=GW.vertex(local[:3],np.asarray((0.,1.,0.)),np.zeros(2));s16=__import__('struct').unpack_from('>3h',encoded);packed.append(list(s16));quant_error=max(quant_error,float(np.linalg.norm((worlds[owner]@[*s16,1.])[:3]-point)))
        result.update(actual_model_s16_error_native=quant_error,actual_physical_s16_error_after_defaultSize_once=quant_error*2.5,maximum_neutral_bind_error_native=bind_error)
        need(bind_error<=2e-5 and quant_error*2.5<=2,'Female neutral bind/physical native2 guard failed; preserve measurement')
        pos=[];norm=[];uv=[];owner_rows=[];triangles=[];normalC=np.linalg.inv(C[:3,:3]@np.asarray(actor.matrix_world)[:3,:3]).T
        for f in actor.data.polygons:
            need(len(f.vertices)==3,'Actual female triangulation changed');ids=[]
            for li in f.loop_indices:
                vi=actor.data.loops[li].vertex_index;ids.append(len(pos));pos.append(native_points[vi].tolist());n=normalC@np.asarray(actor.data.corner_normals[li].vector);n/=np.linalg.norm(n);norm.append(n.tolist());uv.append(list(actor.data.uv_layers.active.data[li].uv));owner_rows.append(owners[vi])
            triangles.append([actor.data.materials[f.material_index].name,ids])
        fitrig=rig.copy();fitrig.data=rig.data.copy();fitrig.name='GyaradosF_GiantFitStudyRig';bpy.context.scene.collection.objects.link(fitrig);fitrig.matrix_world=Matrix(display.tolist())@rig.matrix_world;fit=actor.copy();fit.data=actor.data.copy();fit.name='GyaradosF_GiantFitStudy';bpy.context.scene.collection.objects.link(fit);fit.matrix_world=Matrix(display.tolist())@actor.matrix_world
        for m in fit.modifiers:
            if m.type=='ARMATURE':need(m.object==rig,'Foreign female rigid modifier');m.object=fitrig
        bpy.context.view_layer.update();actual=points(fit);wanted=q@display[:3,:3].T+display[:3,3];display_error=float(np.linalg.norm(actual-wanted,axis=1).max());need(display_error<=2e-4,'Actual female fitted Blender skin applied giant conversion incorrectly')
        need(mesh_record(source)==source_record and bone_record(source_rig)==source_bones and mesh_record(actor)==actor_record and bone_record(rig)==rig_bones,'Female neutral fit modified original source/reference subjects')
        for o in bpy.context.scene.objects:
            if o.type in('MESH','ARMATURE'):o.hide_render=o not in(fit,fitrig);o.hide_set(o not in(fit,fitrig))
        candidate=out/'gyarados-female-neutral-fit.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(candidate),relative_remap=False);bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False)
        need(mesh_record(bpy.data.objects['GyaradosF'])==source_record and bone_record(bpy.data.objects['GyaradosF_SourceRig'])==source_bones,'Saved female neutral fit lost original source records')
        payload=dict(schema='gyarados-female-own-neutral-source-corners-v1',joints=joints,native_body_joints=len(rows),total_engine_slots=len(rows)+4,pos=pos,nrm=norm,joint=owner_rows,original_female_Blender_UV=uv,tris=triangles,original_female_UVP_P_preserved_in_source=True,source_vertex_native_local_s16=packed,authoring_world_to_native_model=C.tolist(),default_Size=2.5,default_Size_not_baked=True,source_unit_already_applied_once_by_DAE_recovery=True,native_materials_or_cache_emitted=False);payload_path=out/'female-source-geometry.json';payload_path.write_text(json.dumps(payload,indent=2)+'\n',encoding='utf-8',newline='\n')
        need(all(sha(p_)==h_ for p_,h_ in before.items()),'Female source/raw/guide inputs changed')
        result.update(pass_neutral_study=True,candidate=str(candidate),candidate_sha256=sha(candidate),actual_recovery_path=str(proof_path.resolve()),actual_recovery_sha256=a.recovery_sha256,actual_source_review_sha256=a.source_review_sha256,actual_source_preview_sha256=a.source_preview_sha256,actual_input_RAW_sha256=before,helper_sha256=sha(__file__),source_geometry_sha256=sha(payload_path),native_model_units_per_recovered_metre=scale,source_height_recovered_metres=height,actual_guide_height_before_defaultSize=native_height,source_unit=contract['source_unit'],source_unit_applied_once_before_fit=True,default_Size_baked_zero_times=True,physical_height_after_defaultSize_once=native_height*2.5,defaultSize=2.5,maximum_evaluated_fit_error=display_error,all_female_source_counts_preserved={k:recovery[k]for k in('source_vertices','source_faces','source_visual_bones','source_positive_weighted_bones')},rigid_owner_histogram=dict(Counter(owners)),fitted_normal_shiny_front_side_review_pending=True,
            boundaries=['Giga is a measured geometry/defaultSize guide only, no donor body/rig/motion/helper/callback replacement','Neutral full female surface/own33-role source study only; all original soft skin/UVP/normals/pixels/raw files remain reference','Model conversion excludes defaultSize; physical signed16 error multiplies actual default2.5 once and retains native2 bound','No male tile/ST/UV/LOD/RGB candidate is reused; female runtime material/cache/File budgets must be measured separately','No actual native constructor/encoded motion/full moving surfaces/ROM/heap/GPU/manual female gameplay or package adoption']);save()
    except BaseException:result['exception']=traceback.format_exc();save();raise


if __name__=='__main__':main()
