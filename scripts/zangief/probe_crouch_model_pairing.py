"""Read-only exact source/native owner pairing; no pose audit or acceptance."""
import argparse,hashlib,json,os,sys,traceback
from pathlib import Path
from collections import Counter
import bpy
import numpy as np
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.zangief import inspect_tilt_source as inspect
SOURCE='78a27238f24844febd7907a0e0984de60729fb3f8c478e0e5457a50c66e1ff0f'
AUTHOR='1d2879568f76f26724a342ab2d4e7f6ac0cd725f54ecb0aa7449c2f3d524cc6c'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole lease required')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=a.study_dir.resolve();out=a.output_dir.resolve()
    if out.exists():raise FileExistsError('Fresh measurement directory required')
    out.mkdir(parents=True);result=dict(measurement_completed=False,geometry_or_source_acceptance=False)
    def save():(out/'model-pairing.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        author=json.loads((folder/'authoring.json').read_text(encoding='utf-8'));source=Path(author['candidate']);package=inspect.PACKAGE;baseline=author['canonical33_RAW']
        if sha(source)!=SOURCE or sha(folder/'authoring.json')!=AUTHOR or not author['pass_all']or any(sha(package/n)!=h for n,h in baseline.items()):raise ValueError('Exact actual saved source/author/canonical33 required')
        profile=json.loads((package/'profile.json').read_text(encoding='utf-8'));fighter=MF.load(package/'main.bin',package/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head']);hi=fighter.details['hi'];model,_=MF.decode_model(fighter,hi['joints'],hi['mobjs'],[(j.index,j.dl)for j in hi['joints']]);native=Counter((t.corners[0][0],tuple(sorted(tuple(c[1])for c in t.corners)))for t in model.tris);clouds={}
        for t in model.tris:clouds.setdefault(t.corners[0][0],set()).update(tuple(c[1])for c in t.corners)
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];before={a.name:inspect.digest(inspect.action_record(a))for a in bpy.data.actions};assets=inspect.digest(inspect.assets(rig));names={j['name']:j['index']for j in profile['joints']};bind=runtime_world_matrices(profile);conversion32=Matrix(profile['authoring_to_runtime']).to_4x4();inverse32=[m.inverted()for m in bind];conversion64=np.eye(4);conversion64[:3,:3]=profile['authoring_to_runtime'];inverse64=[np.linalg.inv(np.asarray(m))for m in bind];f32=Counter();f64=Counter();mismatches=[];vertices=0;maximum_q_delta=0.;f32missing=0
        for obj in sorted((o for o in bpy.context.scene.objects if o.type=='MESH'),key=lambda o:o.name):
            if max(abs(obj.matrix_world[r][c]-Matrix.Identity(4)[r][c])for r in range(4)for c in range(4))>1e-6:raise ValueError('Canonical exporter requires actual identity mesh transform')
            records={}
            for i in sorted({i for f in obj.data.polygons for i in f.vertices}):
                v=obj.data.vertices[i];weights=[g for g in v.groups if g.weight>1e-6]
                if len(weights)!=1 or abs(weights[0].weight-1)>1e-6:raise ValueError('Actual rigid full-weight source ownership differs')
                j=names[obj.vertex_groups[weights[0].group].name];q32=tuple(inverse32[j]@conversion32@v.co);q64=tuple((inverse64[j]@conversion64@np.asarray(obj.matrix_world)@np.asarray((*v.co,1.)))[:3]);i32=tuple(round(x)for x in q32);i64=tuple(round(float(x))for x in q64);delta=max(abs(a-b)for a,b in zip(q32,q64));maximum_q_delta=max(maximum_q_delta,delta);vertices+=1;f32missing+=i32 not in clouds.get(j,set());records[i]=(j,i32,i64)
                if i32!=i64:
                    nearest=min(clouds[j],key=lambda x:sum((a-b)**2 for a,b in zip(x,q64)))
                    mismatches.append(dict(object=obj.name,source_vertex=i,owner=j,bone=profile['joints'][j]['name'],canonical_exporter_float32_q=q32,audit_float64_q=q64,canonical_rounded=i32,audit_rounded=i64,canonical_exact_native_owner_match=i32 in clouds[j],audit_exact_native_owner_match=i64 in clouds[j],nearest_native_q=nearest,nearest_is_diagnostic_only=True))
            for face in obj.data.polygons:
                ids=[records[i][0]for i in face.vertices]
                if len(ids)!=3 or len(set(ids))!=1:raise ValueError('Actual same-owner triangles required')
                j=ids[0];f32[j,tuple(sorted(records[i][1]for i in face.vertices))]+=1;f64[j,tuple(sorted(records[i][2]for i in face.vertices))]+=1
        if sha(source)!=SOURCE or inspect.digest(inspect.assets(rig))!=assets or {a.name:inspect.digest(inspect.action_record(a))for a in bpy.data.actions}!=before or any(sha(package/n)!=h for n,h in baseline.items()):raise ValueError('Read-only measurement changed protected source/Actions/assets/canonical33')
        result.update(measurement_completed=True,source_sha256=SOURCE,authoring_sha256=AUTHOR,helper_sha256=sha(__file__),actual_source_Actions=len(before),source_vertices=vertices,actual_native_faces=len(model.tris),float32_counter_exact_native=f32==native,float64_counter_exact_native=f64==native,float32_vertices_missing_native_owner=f32missing,maximum_float32_float64_local_q_difference=maximum_q_delta,rounding_difference_rows=mismatches,rounding_difference_count=len(mismatches),float32_missing_faces=sum((native-f32).values()),float32_extra_faces=sum((f32-native).values()),float64_missing_faces=sum((native-f64).values()),float64_extra_faces=sum((f64-native).values()),all33_RAW_unchanged=True,boundaries=['Measurements only; no strict715 pose/skin/floor/sole/hurt/join or visual acceptance','Float32 formula reproduces canonical collect_triangles order exactly; no closest-point remapping or tolerance','No source, native model, profile, exporter or Actions are modified']);save();print(json.dumps({k:result[k]for k in('measurement_completed','actual_native_faces','float32_counter_exact_native','float64_counter_exact_native','rounding_difference_count')}))
    except BaseException:result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise
if __name__=='__main__':main()
