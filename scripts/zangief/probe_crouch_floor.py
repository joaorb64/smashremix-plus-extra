"""Measurement-only all715 source/native floors; never source acceptance.

Same evaluated source, canonical native identities and independent float64 pose
math as failed strict auditv2. Collect every floor/sole/plant counterexample;
do not change source, source construction, limits or stop at the first bad pose.
"""
import argparse,hashlib,json,math,os,sys,traceback
from pathlib import Path
from collections import Counter
import bpy
import numpy as np
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
from scripts.zangief import audit_crouch as audit
from scripts.zangief import inspect_tilt_source as inspect
from scripts.zangief.crouch_data import CROUCH
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.blitz_humanoid.animation import decode_tracks
AUDIT='cbca4c4e3c0be2c505924e46c6d0c48209f3a1a63d0d85c95c6349becdf0cff1'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=a.study_dir.resolve();out=a.output_dir.resolve()
    if out.exists():raise FileExistsError('Fresh complete floor measurement required')
    out.mkdir(parents=True);result=dict(pass_all=False,measurement_completed=False,source_geometry_or_native_acceptance=False,rows=[],violations=[],per_slot={})
    def save():(out/'floor-scan.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        author=read(folder/'authoring.json');source=Path(author['candidate']);baseline=author['canonical33_RAW'];package=inspect.PACKAGE
        if sha(ROOT/'scripts/zangief/audit_crouch.py')!=AUDIT or sha(source)!=audit.SOURCE or sha(folder/'authoring.json')!=audit.AUTHOR or not author['pass_all']or any(sha(package/n)!=h for n,h in baseline.items()):raise ValueError('Exact failedv2 math/saved source/author/current33 required')
        profile=read(package/'profile.json');fighter=MF.load(package/'main.bin',package/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head']);hi=fighter.details['hi'];model,_=MF.decode_model(fighter,hi['joints'],hi['mobjs'],[(j.index,j.dl)for j in hi['joints']]);native_faces=Counter((t.corners[0][0],tuple(sorted(tuple(c[1])for c in t.corners)))for t in model.tris)
        if len(model.tris)!=4093:raise ValueError('Actual selected4093 native faces required')
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene;all_actions={**author['preserved_actions'],**author['new_actions']}
        if len(bpy.data.actions)!=12 or inspect.digest(inspect.assets(rig))!=author['all_old_source_assets_sha256']or any(inspect.digest(inspect.action_record(bpy.data.actions[n]))!=h for n,h in all_actions.items()):raise ValueError('Actual saved12 Actions/acquired source assets changed')
        bind32=runtime_world_matrices(profile);bind=[np.asarray(m)for m in bind32];C32=Matrix(profile['authoring_to_runtime']).to_4x4();inv32=[m.inverted()for m in bind32];C=np.eye(4);C[:3,:3]=profile['authoring_to_runtime'];Ci=np.linalg.inv(C);restinv=[np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local))for j in profile['joints']];names={j['name']:j['index']for j in profile['joints']};meta=[];groups={};points={};objects=[];faces=Counter();cursor=0
        for obj in sorted((o for o in scene.objects if o.type=='MESH'),key=lambda x:x.name):
            used=sorted({i for f in obj.data.polygons for i in f.vertices});positions={};rounded={};owners={}
            for i in used:
                v=obj.data.vertices[i];weights=[g for g in v.groups if g.weight>1e-6]
                if len(weights)!=1 or abs(weights[0].weight-1)>1e-6:raise ValueError('Actual same-owner selected source skin required')
                j=names[obj.vertex_groups[weights[0].group].name];q=tuple(round(x)for x in inv32[j]@C32@v.co);q64=(np.linalg.inv(bind[j])@C@np.asarray(obj.matrix_world)@np.asarray((*v.co,1.)))[:3];groups.setdefault(j,[]).append(cursor);points.setdefault(j,[]).append(q);positions[i]=cursor;rounded[i]=q;owners[i]=j;meta.append(dict(object=obj.name,source_vertex=i,owner=j,bone=profile['joints'][j]['name'],native_vertex=q,independent_source_q64=q64.tolist()));cursor+=1
            for f in obj.data.polygons:
                if len(f.vertices)!=3 or len({owners[i]for i in f.vertices})!=1:raise ValueError('Actual rigid source triangles required')
                faces[owners[f.vertices[0]],tuple(sorted(rounded[i]for i in f.vertices))]+=1
            objects.append((obj,used,positions))
        if faces!=native_faces:raise ValueError('Exact actual4093 canonical source/native identities required')
        groups={j:np.asarray(v,int)for j,v in groups.items()};points={j:np.asarray(v,float)for j,v in points.items()};inspection=read(folder.parent/'source-inspection-v2/source-inspection.json');idle_basis={n:Matrix(m)for n,m in inspection['source_Idle_samples']['0']['basis'].items()}
        if sha(folder.parent/'source-inspection-v2/source-inspection.json')!=author['actual_inspection_sha256']:raise ValueError('Exact measured source Idle reference required')
        def source_pose(name,tick):
            rig.animation_data.action=None
            for b in rig.pose.bones:b.matrix_basis=idle_basis[b.name]
            action=bpy.data.actions[name];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0];scene.frame_set(math.floor(tick),subframe=tick%1);bpy.context.view_layer.update()
            return[C@np.asarray(rig.matrix_world)@np.asarray(rig.pose.bones[j['name']].matrix)@restinv[j['index']]@Ci@bind[j['index']]for j in profile['joints']]
        def skin():
            p=np.empty((cursor,3));graph=bpy.context.evaluated_depsgraph_get()
            for obj,used,positions in objects:
                evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh()
                try:
                    if len(mesh.vertices)!=len(obj.data.vertices):raise ValueError('Actual source evaluated topology changed')
                    m=C@np.asarray(evaluated.matrix_world)
                    for i in used:p[positions[i]]=(m@np.asarray((*mesh.vertices[i].co,1.)))[:3]
                finally:evaluated.to_mesh_clear()
            return p
        def rigid(matrices):
            p=np.empty((cursor,3))
            for j,ids in groups.items():p[ids]=audit.transform(points[j],matrices[j])
            return p
        import struct
        size=struct.unpack_from('>f',(package/'main.bin').read_bytes(),profile['engine']['attribute_offset'])[0];idle_source=source_pose(inspection['all9_source_reexports']['IDLE']['action'],0);idle_skin=skin();idle_native=audit.worlds(profile,decode_tracks((package/'animations/IDLE.bin').read_bytes(),26),0);idle_points=rigid(idle_native)
        for slot,row in CROUCH.items():
            binary=folder/'animations'/(slot+'.bin')
            if sha(binary)!=author['new_animation_reports'][slot]['sha256']:raise ValueError('Exact saved native payload required')
            tracks=decode_tracks(binary.read_bytes(),26);summary=dict(quarters=0,violations=0,minimum_source_body_absolute=math.inf,minimum_source_body_relative=math.inf,minimum_native_body_absolute=math.inf,minimum_native_body_relative=math.inf,maximum_all_boot_absolute_or_relative=0.,maximum_plant_error=0.)
            for step in range(row['duration']*4+1):
                tick=step/4;s=source_pose(row['action'],tick);n=audit.worlds(profile,tracks,tick);source_points=skin();native_points=rigid(n);si=int(source_points[:,1].argmin());ni=int(native_points[:,1].argmin());sf=float(source_points[si,1])*size;nf=float(native_points[ni,1])*size;sd=(float(source_points[si,1])-float(idle_skin[:,1].min()))*size;nd=(float(native_points[ni,1])-float(idle_points[:,1].min()))*size;feet={};plant=0.
                for side in('L','R'):
                    j=names['foot.'+side];ids=groups[j];feet[side]=dict(source_absolute=float(source_points[ids,1].min())*size,native_absolute=float(native_points[ids,1].min())*size,source_delta=(float(source_points[ids,1].min())-float(idle_skin[ids,1].min()))*size,native_delta=(float(native_points[ids,1].min())-float(idle_points[ids,1].min()))*size);plant=max(plant,float(np.linalg.norm(s[j][:3,3]-idle_source[j][:3,3]))*size,float(np.linalg.norm(n[j][:3,3]-idle_native[j][:3,3]))*size)
                sole=[v[k]for v in feet.values()for k in v];bad_source=min(sf,sd)<-2;bad_native=min(nf,nd)<-2;bad_soles=min(sole)<-2 or max(map(abs,sole))>2;bad_plant=plant>2;record=dict(slot=slot,tick=tick,source_body_floor_absolute=sf,source_body_floor_relative=sd,native_body_floor_absolute=nf,native_body_floor_relative=nd,worst_source_point=meta[si],worst_native_point=meta[ni],whole_boots=feet,foot_head_plant_error=plant,source_body_violation=bad_source,native_body_violation=bad_native,all_boot_violation=bad_soles,plant_violation=bad_plant,actual_source_native_maximum=float(np.linalg.norm(source_points-native_points,axis=1).max())*size)
                result['rows'].append(record);summary['quarters']+=1;summary['minimum_source_body_absolute']=min(summary['minimum_source_body_absolute'],sf);summary['minimum_source_body_relative']=min(summary['minimum_source_body_relative'],sd);summary['minimum_native_body_absolute']=min(summary['minimum_native_body_absolute'],nf);summary['minimum_native_body_relative']=min(summary['minimum_native_body_relative'],nd);summary['maximum_all_boot_absolute_or_relative']=max(summary['maximum_all_boot_absolute_or_relative'],*map(abs,sole));summary['maximum_plant_error']=max(summary['maximum_plant_error'],plant)
                if bad_source or bad_native or bad_soles or bad_plant:result['violations'].append(record);summary['violations']+=1
            result['per_slot'][slot]=summary;save()
        if len(result['rows'])!=715 or sha(source)!=audit.SOURCE or inspect.digest(inspect.assets(rig))!=author['all_old_source_assets_sha256']or any(inspect.digest(inspect.action_record(bpy.data.actions[n]))!=h for n,h in all_actions.items())or any(sha(package/n)!=h for n,h in baseline.items()):raise ValueError('Complete715 read-only measurement/preservation required')
        result.update(measurement_completed=True,source_sha256=audit.SOURCE,authoring_sha256=audit.AUTHOR,helper_sha256=sha(__file__),strict_audit_math_sha256=AUDIT,rows_count=len(result['rows']),violations_count=len(result['violations']),all12_Actions_native3_and33_RAW_unchanged=True,actual_selected_native_faces=4093,default_Size_once=size,strict_absolute_and_relative_floor_bound=2,strict_whole_boot_bound=2,boundaries=['Measurement only: pass_all remainsfalse even if no offenders; no source/geometry/visual/native acceptance','Same evaluated selected-source skin and actual native identities; all715 quarters collected without relaxing any predicate','Full parity/local codec/fixed links/hurt/join and timed visual review remain the unchanged audit gates']);save();print(json.dumps(dict(measurement_completed=True,rows=715,violations=len(result['violations']),per_slot=result['per_slot'])))
    except BaseException:result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise
if __name__=='__main__':main()
