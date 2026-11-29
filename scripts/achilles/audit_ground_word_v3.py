"""Whole saved-source/native quarters and phase-specific in-place support."""
import argparse,json,math,os,struct,sys,traceback
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
from mathutils.kdtree import KDTree

sys.path[:0]=[str(Path(__file__).parent),str(Path.cwd())]
import ground_reach_data_v4 as D
import ground_reach_scene_v4 as S
from scripts.achilles import ground_word_export_contract_v3 as WC
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.achilles.native_audit import worlds


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole lease required')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--author-sha256',required=True)
    p.add_argument('--derived-dir',type=Path,required=True);p.add_argument('--derived-sha256',required=True);p.add_argument('--output-dir',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);study=a.study_dir.resolve();derived_dir=a.derived_dir.resolve();a.output_dir.mkdir(parents=True,exist_ok=False);out=a.output_dir/'source-packed-audit.json'
    D.need(not out.exists(),'Preserve failed and passed audits');result=dict(schema='achilles-ground-two-word-source-packed-v3',pass_all=False,samples=[],joins=[],unbound_source_study=True)
    def save():out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    try:
        D.need(study==WC.P.STUDY and a.author_sha256==WC.P.AUTHOR,'Original source55/author must remain the actual source authority')
        author,derived=WC.require_export(derived_dir,a.derived_sha256);bpy.ops.wm.open_mainfile(filepath=str(derived_dir/'achilles-ground-study.blend'),load_ui=False)
        scene,rig=bpy.context.scene,bpy.data.objects['HumanoidRig'];profile=S.load_profile(D.PACKAGE/'profile.json');D.require_mapping(profile)
        D.need((scene.render.fps,scene.render.fps_base)==(60,1.)and S.actions()==author['all55_Actions']and D.digest(S.assets(rig))==author['original_assets_sha256'],
               'Saved55/old53/assets/60Hz unchanged')
        S.protected43(profile,rig,D.read(D.PACKAGE/'source-manifest.json'))
        main=(D.PACKAGE/'main.bin').read_bytes();attr=profile['engine']['attribute_offset'];size=struct.unpack_from('>f',main,attr)[0]
        C=Matrix(profile['authoring_to_runtime']).to_4x4();Ci=C.inverted();rest=runtime_world_matrices(profile)
        inv=[m.inverted()for m in rest];bone_inv=[rig.data.bones[j['name']].matrix_local.inverted()for j in profile['joints']]
        owners={j['name']:j['index']for j in profile['joints']};mapping={};feet={side:[]for side in 'LR'}
        for obj in scene.objects:
            if obj.type!='MESH':continue
            rows=[]
            for vi,v in enumerate(obj.data.vertices):
                weights=[(obj.vertex_groups[g.group].name,g.weight)for g in v.groups if g.weight>1e-6]
                D.need(len(weights)==1 and abs(weights[0][1]-1)<1e-6,'Existing one-owner rigid skin required')
                owner=owners[weights[0][0]];local=inv[owner]@C@obj.matrix_world@v.co
                rows.append((owner,local,Vector(tuple(round(q)for q in local))))
                for side in 'LR':
                    if weights[0][0]=='foot.'+side:feet[side].append((obj.name,vi))
            mapping[obj.name]=rows
        D.need(sum(map(len,mapping.values()))==6695 and all(feet.values()),'Actual6695 source vertices and two complete foot volumes')
        hurt=[]
        for i in range(11):
            joint,placement,grabbable,*floats=struct.unpack_from('>3i6f',main,attr+0x104+i*0x24)
            if joint<0:continue
            D.need(4<=joint<30,'Actual existing descriptor-owned hurt joints only')
            center=Vector(floats[:3]);half=Vector(floats[3:])/2
            hurt.append((joint-4,[center+Vector((x*half.x,y*half.y,z*half.z))for x in(-1,1)for y in(-1,1)for z in(-1,1)]))
        S.bind(rig,bpy.data.actions['ACHILLES_IDLE'],0)
        idle_basis={b.name:b.matrix_basis.copy()for b in rig.pose.bones}
        idle_tracks=decode_tracks((D.PACKAGE/'animations/IDLE.bin').read_bytes(),26)
        maxima=dict(total=0.,motion=0.,rigid_skin=0.,hurt_corner_source_native=0.,stance_height=0.)
        minimum_floor=0.;clearances=[]
        for slot,row in D.MOTIONS.items():
            data=(derived_dir/'animations'/(slot+'.bin')).read_bytes();D.need(D.sha(derived_dir/'animations'/(slot+'.bin'))==derived['active50'][slot]['sha256'],'Actual complete matched derived active packet')
            tracks=decode_tracks(data,26);D.need(all(t.duration==row['duration']and t.loop==row['loop']for t in tracks.values()),'Native clock/loop contract')
            baseline=None
            for quarter in range(row['duration']*4+1):
                tick=quarter/4;S.bind(rig,bpy.data.actions[author['actions'][slot]['action']],tick);graph=bpy.context.evaluated_depsgraph_get()
                evaluated=rig.evaluated_get(graph);source_world=[C@evaluated.pose.bones[j['name']].matrix@bone_inv[j['index']]@Ci@rest[j['index']]for j in profile['joints']]
                native=[Matrix(m)for m in worlds(profile,data,tick)]
                source={};packed={};total=motion=rigid=0.
                for name,vertices in mapping.items():
                    obj=bpy.data.objects[name].evaluated_get(graph);mesh=obj.to_mesh()
                    try:source[name]=[size*(C@obj.matrix_world@v.co)for v in mesh.vertices]
                    finally:obj.to_mesh_clear()
                    packed[name]=[size*(native[owner]@rounded)for owner,local,rounded in vertices]
                    for vi,(owner,local,rounded)in enumerate(vertices):
                        total=max(total,(source[name][vi]-packed[name][vi]).length)
                        motion=max(motion,(size*(source_world[owner]@rounded)-packed[name][vi]).length)
                        rigid=max(rigid,(source[name][vi]-size*(source_world[owner]@local)).length)
                hurt_error=max((size*(source_world[j]@p)-size*(native[j]@p)).length for j,corners in hurt for p in corners)
                sole=[{side:min(subject[n][i].y for n,i in indices)for side,indices in feet.items()}for subject in(source,packed)]
                floor=[min(p.y for points in subject.values()for p in points)for subject in(source,packed)]
                if baseline is None:baseline=(sole,floor)
                floor_delta=min(x-y for x,y in zip(floor,baseline[1]));stance=0.
                for side in 'LR':
                    for which in range(2):
                        delta=sole[which][side]-baseline[0][which][side]
                        D.need(delta>=-2,'Swing/stance foot penetrates fixed floor by more than2')
                        if D.swing(slot,tick,side)['stance']:stance=max(stance,abs(delta))
                D.need(total<=2 and motion<=2 and rigid<=.003 and hurt_error<=2 and stance<=2 and floor_delta>=-2,
                       'Unchanged whole geometry/rigid/codec/hurt/support bound: '+str((slot,tick,total,motion,rigid,hurt_error,stance,floor_delta)))
                D.need(rig.pose.bones['root'].matrix_basis==Matrix.Identity(4),
                       'Immutable root0/engine4 and gameplay TopN/TransN stay unchanged')
                for j in profile['authoring']['immutable_joints']:
                    values=unpack_pose(tracks[j].sample(tick));original=unpack_pose(idle_tracks[j].sample(0))
                    D.need(values==original,'Every immutable native descriptor retains exact Idle0 channels')
                # Explicit new authored-body choice, not a relaxed numerical gate:
                # descriptor1 is pelvis/engine5, distinct from root0/engine4.
                # Whole source/native geometry and hurt/sole errors above retain2.
                pelvis=unpack_pose(tracks[1].sample(tick));pelvis_idle=unpack_pose(idle_tracks[1].sample(0))
                D.need(pelvis[6:]==pelvis_idle[6:],'Authored pelvis motion cannot scale the actor')
                for k,v in dict(total=total,motion=motion,rigid_skin=rigid,hurt_corner_source_native=hurt_error,stance_height=stance).items():maxima[k]=max(maxima[k],v)
                minimum_floor=min(minimum_floor,floor_delta)
                # A visible clearance proxy, never a solid-intersection/GPU claim.
                if quarter%4==0:
                    body='Achilles_actual_gamekorp_body'
                    for prop,excluded in D.PROPS.items():
                        points=[p for p,(owner,unused,unused2)in zip(source[body],mapping[body])if owner not in excluded]
                        kd=KDTree(len(points))
                        for i,pnt in enumerate(points):kd.insert(pnt,i)
                        kd.balance();gap=min(kd.find(pnt)[2]for pnt in source[prop])
                        clearances.append(dict(slot=slot,tick=tick,prop=prop,nearest_non_grip_body_vertex_native=gap,volume_collision_not_proven=True))
                result['samples'].append(dict(slot=slot,tick=tick,total=total,motion=motion,rigid=rigid,hurt_corner_error=hurt_error,
                    sole_heights=sole,phase_stance={s:D.swing(slot,tick,s)['stance']for s in 'LR'},stance_vertical_error=stance,
                    floor_delta=floor_delta,full_XZ_foot_drift_deliberately_not_Idle_plant_guard=True))
            for endpoint in(0,row['duration']):
                S.bind(rig,bpy.data.actions[author['actions'][slot]['action']],endpoint)
                error=max(abs(b.matrix_basis[r][c]-idle_basis[b.name][r][c])for b in rig.pose.bones for r in range(4)for c in range(4))
                D.need(error<=2e-5 and all(unpack_pose(tracks[j].sample(endpoint))==unpack_pose(idle_tracks[j].sample(0))for j in range(26)),
                       'Exact owned Idle0 source/native endpoint required')
                result['joins'].append(dict(slot=slot,tick=endpoint,source_matrix_error=error,packed_Idle0_channels_exact=True))
            if row['loop']:
                D.need(all(tracks[j].initial==tracks[j].final for j in tracks),'Exact loop EOF')
        D.need(len(result['samples'])==D.EXPECTED_QUARTERS and len(result['joins'])==14 and D.inventory()==author['complete_package_RAW_before']and
               D.sha(study/'achilles-ground-study.blend')==D.sha(derived_dir/'achilles-ground-study.blend')==author['candidate_sha256'],
               'Complete1319 quarters/14 exact joins/current86 unchanged')
        D.need(D.reference_inventory()==author['rejected_reference_RAW'],'Rejected51/50 and full movies remain exact after audit')
        result.update(pass_all=True,candidate_sha256=author['candidate_sha256'],author_sha256=a.author_sha256,
            derived_export_sha256=a.derived_sha256,derived_Run_sha256=derived['active50']['GROUND_RUN']['sha256'],
            original_source_author_unmodified=True,quarter_poses=len(result['samples']),actual_evaluated_vertices=6695,maximum_native_errors=maxima,
            minimum_floor_delta=minimum_floor,source_native_hurt_descriptor_bytes_exact=True,unchanged_hurt_descriptor_count=len(hurt),
            prop_clearance_vertex_proxies=clearances,body_intersection_and_live_foot_synchronization_not_verified=True,
            new_bindings_or_velocity_or_physics=False,original43_and44_readonly=True,helper_sha256=D.sha(__file__),
            declared_visual_body_pose_choice=D.BODY_POSE_CHOICE,rejected_reference_RAW_exact=D.reference_inventory()==author['rejected_reference_RAW'])
        save()
    except BaseException:
        result['exception']=traceback.format_exc();save();(a.output_dir/'audit-exception.txt').write_text(result['exception'],encoding='utf-8');raise


if __name__=='__main__':main()
