"""Bounded actual-source depth/pole feasibility, never a saved candidate.

Original .08/.25 construction must reproduce saved integer source first.
Measure20 bounded choices over75 finite-quarter/Wait0 poses. This is neither
60Hz baked/native715 acceptance nor a relaxed floor/geometry policy.
"""
import argparse,hashlib,json,math,os,sys,traceback
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix,Vector
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.zangief import crouch_pose as P,inspect_tilt_source as inspect
from scripts.zangief.crouch_data import CROUCH
SOURCE='78a27238f24844febd7907a0e0984de60729fb3f8c478e0e5457a50c66e1ff0f'
AUTHOR='1d2879568f76f26724a342ab2d4e7f6ac0cd725f54ecb0aa7449c2f3d524cc6c'
FLOOR='58f857b41c9b3985986100000088d1ce80d79774f77aec3b6ab4fc6dc84f19b8'
DEPTHS=(.03,.04,.05,.06,.08);POLES=(0.,.25,.5,.7)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--floor-proof',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=a.study_dir.resolve();out=a.output_dir.resolve()
    if out.exists():raise FileExistsError('Fresh bounded source-construction measurement required')
    out.mkdir(parents=True);original_depth=P.PELVIS_DIP_M;result=dict(pass_all=False,measurement_completed=False,source_saved=False,native715_or_source_geometry_acceptance=False,candidates=[])
    def save():(out/'construction-grid.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        author=read(folder/'authoring.json');source=Path(author['candidate']);floor=read(a.floor_proof);package=inspect.PACKAGE;baseline=author['canonical33_RAW']
        if sha(source)!=SOURCE or sha(folder/'authoring.json')!=AUTHOR or sha(a.floor_proof)!=FLOOR or not floor['measurement_completed']or floor['rows_count']!=715 or floor['pass_all']or any(sha(package/n)!=h for n,h in baseline.items()):raise ValueError('Exact saved source/complete rejected715 source-floor proof required')
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene;profile=read(package/'profile.json');all_actions={**author['preserved_actions'],**author['new_actions']}
        if len(bpy.data.actions)!=12 or inspect.digest(inspect.assets(rig))!=author['all_old_source_assets_sha256']or any(inspect.digest(inspect.action_record(bpy.data.actions[n]))!=h for n,h in all_actions.items()):raise ValueError('Exact actual source12 Actions/selected4093 assets required')
        inspection=read(folder.parent/'source-inspection-v2/source-inspection.json')
        if sha(folder.parent/'source-inspection-v2/source-inspection.json')!=author['actual_inspection_sha256']:raise ValueError('Actual measured Idle source basis required')
        idle={n:Matrix(m)for n,m in inspection['source_Idle_samples']['0']['basis'].items()};guide=P.guide_from_idle(rig,idle);C=np.eye(4);C[:3,:3]=profile['authoring_to_runtime'];names={j['name']:j['index']for j in profile['joints']};objects=[];groups={};meta=[];cursor=0
        for obj in sorted((o for o in scene.objects if o.type=='MESH'),key=lambda o:o.name):
            used=sorted({i for f in obj.data.polygons for i in f.vertices});positions=[]
            for i in used:
                v=obj.data.vertices[i];weights=[g for g in v.groups if g.weight>1e-6]
                if len(weights)!=1 or abs(weights[0].weight-1)>1e-6:raise ValueError('Actual selected rigid single-owner skin required')
                j=names[obj.vertex_groups[weights[0].group].name];groups.setdefault(j,[]).append(cursor);positions.append(cursor);meta.append(dict(object=obj.name,source_vertex=i,owner=j,bone=profile['joints'][j]['name']));cursor+=1
            objects.append((obj,np.asarray(used,int),np.asarray(positions,int)))
        def skin():
            points=np.empty((cursor,3));graph=bpy.context.evaluated_depsgraph_get()
            for obj,used,positions in objects:
                evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh()
                try:
                    if len(mesh.vertices)!=len(obj.data.vertices):raise ValueError('Selected evaluated topology changed')
                    co=np.empty(len(mesh.vertices)*3,dtype=np.float32);mesh.vertices.foreach_get('co',co);co=co.reshape((-1,3))[used].astype(float);m=C@np.asarray(evaluated.matrix_world);points[positions]=co@m[:3,:3].T+m[:3,3]
                finally:evaluated.to_mesh_clear()
            return points
        import struct
        size=struct.unpack_from('>f',(package/'main.bin').read_bytes(),profile['engine']['attribute_offset'])[0];P.apply(rig,idle);idle_points=skin();idle_floor=float(idle_points[:,1].min());foot_ids={s:np.asarray(groups[names['foot.'+s]],int)for s in('L','R')};phases=[('CROUCH_DOWN',i/4)for i in range(33)]+[('CROUCH_WAIT',0.)]+[('CROUCH_UP',i/4)for i in range(41)];zero_rows=[];zero_max=0.
        # Match every saved integer, including all161 Wait-head samples.
        for slot in CROUCH:
            ticks=range(CROUCH[slot]['duration']+1)
            for tick in ticks:
                inspect.sample(rig,bpy.data.actions[CROUCH[slot]['action']],tick);saved_points=skin();saved_basis={b.name:b.matrix_basis.copy()for b in rig.pose.bones};P.PELVIS_DIP_M=.08;P.pose(rig,idle,guide,slot,tick);actual=skin();error=float(np.linalg.norm(actual-saved_points,axis=1).max())*size;basis=max(abs(rig.pose.bones[n].matrix_basis[r][c]-m[r][c])for n,m in saved_basis.items()for r in range(4)for c in range(4));zero_max=max(zero_max,error)
                if error>.003 or basis>2e-5:raise ValueError('Original .08/.25 does not reconstruct actual saved integer source: '+str((slot,tick,error,basis)))
                zero_rows.append(dict(slot=slot,tick=tick,actual_evaluated_source_point_error_default=error,basis_error=basis))
        result.update(source_sha256=SOURCE,authoring_sha256=AUTHOR,complete715_floor_proof_sha256=FLOOR,helper_sha256=sha(__file__),zero_control_integer_rows=zero_rows,zero_control_maximum_evaluated_source_error_default=zero_max,default_Size_once=size,depths_m=list(DEPTHS),outward_source_pole_ratios=list(POLES),source_floor_strict_bound=-2.,separate_construction_floor_target=-1.,native_bake_or_fractional_playback_measured=False,finite_source_quarter_plus_Wait0_poses_per_candidate=75);save()
        for depth in DEPTHS:
            for ratio in POLES:
                P.PELVIS_DIP_M=depth;g={s:{k:(v.copy()if hasattr(v,'copy')else v)for k,v in row.items()}for s,row in guide.items()}
                for side,sign in(('L',1),('R',-1)):g[side]['goal_pole']=Vector((sign*ratio,-1,0))
                candidate=dict(depth_m=depth,outward_ratio=ratio,outward_angle_degrees=math.degrees(math.atan(ratio)),complete75=False,source_floor_strict_pass=False,separate_one_native_margin_target_met=False,rows=[],minimum_source_body_absolute=math.inf,minimum_source_body_relative=math.inf,maximum_whole_boot_absolute_or_relative=0.,maximum_foot_head_plant_error=0.,maximum_knee_flex_degrees=0.,maximum_actual_knee_plane_rotation_degrees=0.);result['candidates'].append(candidate)
                try:
                    for slot,tick in phases:
                        detail=P.pose(rig,idle,g,slot,tick);points=skin();lowest=int(points[:,1].argmin());absolute=float(points[lowest,1])*size;relative=(float(points[lowest,1])-idle_floor)*size;feet={};plant=0.
                        for side in('L','R'):
                            ids=foot_ids[side];feet[side]=dict(absolute=float(points[ids,1].min())*size,relative=(float(points[ids,1].min())-float(idle_points[ids,1].min()))*size);plant=max(plant,float(np.linalg.norm(C[:3,:3]@np.asarray(rig.pose.bones['foot.'+side].head-g[side]['foot_target'])))*size)
                        sole=[v[k]for v in feet.values()for k in v];flex=max([0.]+[math.degrees(v['knee_flex_radians'])for v in detail['legs']]);plane=max([0.]+[abs(math.degrees(v['explicit_knee_plane_rotation_radians']))for v in detail['legs']])
                        if flex>100+1e-5 or plane>90+1e-5:raise ValueError('Candidate exceeds explicit100° flex/90° actual knee-plane bound')
                        record=dict(slot=slot,tick=tick,weight=detail['weight'],source_floor_absolute=absolute,source_floor_relative=relative,worst_source_point=meta[lowest],whole_boots=feet,foot_head_plant_error_default=plant,knee_flex_degrees=flex,actual_knee_plane_rotation_degrees=plane);candidate['rows'].append(record);candidate['minimum_source_body_absolute']=min(candidate['minimum_source_body_absolute'],absolute);candidate['minimum_source_body_relative']=min(candidate['minimum_source_body_relative'],relative);candidate['maximum_whole_boot_absolute_or_relative']=max(candidate['maximum_whole_boot_absolute_or_relative'],*map(abs,sole));candidate['maximum_foot_head_plant_error']=max(candidate['maximum_foot_head_plant_error'],plant);candidate['maximum_knee_flex_degrees']=max(candidate['maximum_knee_flex_degrees'],flex);candidate['maximum_actual_knee_plane_rotation_degrees']=max(candidate['maximum_actual_knee_plane_rotation_degrees'],plane)
                    candidate['complete75']=len(candidate['rows'])==75;minimum=min(candidate['minimum_source_body_absolute'],candidate['minimum_source_body_relative']);planted=candidate['maximum_whole_boot_absolute_or_relative']<=2 and candidate['maximum_foot_head_plant_error']<=2;candidate.update(source_floor_strict_pass=candidate['complete75']and minimum>=-2 and planted,separate_one_native_margin_target_met=candidate['complete75']and minimum>=-1 and planted,worst_body_row=min(candidate['rows'],key=lambda r:min(r['source_floor_absolute'],r['source_floor_relative'])))
                except ValueError:candidate['construction_geometry_rejection']=traceback.format_exc()
                save()
        if len(result['candidates'])!=20 or sha(source)!=SOURCE or inspect.digest(inspect.assets(rig))!=author['all_old_source_assets_sha256']or any(inspect.digest(inspect.action_record(bpy.data.actions[n]))!=h for n,h in all_actions.items())or any(sha(package/n)!=h for n,h in baseline.items()):raise ValueError('Complete bounded20-choice read-only measurement/preservation required')
        summary=[{k:c[k]for k in('depth_m','outward_ratio','complete75','source_floor_strict_pass','separate_one_native_margin_target_met','minimum_source_body_absolute','minimum_source_body_relative','maximum_whole_boot_absolute_or_relative','maximum_foot_head_plant_error')}for c in result['candidates']];result.update(measurement_completed=True,all12_Actions_native3_and33_RAW_unchanged=True,candidate_summary=summary,boundaries=['Source-construction feasibility only; all75 finite quarter/Wait0 poses per completed candidate; no source save/new Action/native acceptance','Original actual links/Idle feet/world rotation/root/mesh/skin/roll stay fixed; only approved depth/pole acting coefficients vary in memory','Strict floor−2 is unchanged; separate−1 construction target is explicitly not an audit acceptance threshold','No60Hz source key bake/native interpolation or641 Wait-head samples proved; every saved candidate must pass unchanged715 TOTAL2/motion2/sole/floor/hurt/link/join audit and source+packed review']);save();print(json.dumps(dict(measurement_completed=True,choices=20,summary=summary)))
    except BaseException:result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise
    finally:P.PELVIS_DIP_M=original_depth
if __name__=='__main__':main()
