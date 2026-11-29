"""Independent saved-source/packed845, actual props/hurt corners and declared joins.

Ground-only support applies to squat and light/heavy landing. Flight feet are
not forced to Idle plants or an invented stage floor. All geometry/codec/rigid
and source/native hurt-corner bounds remain identical across grounded and air.
"""
import argparse,json,os,struct,sys,traceback
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
from mathutils.kdtree import KDTree

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(Path(__file__).parent)]
from scripts.achilles import air_study_data_v1 as D,air_study_scene_v1 as S
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.achilles.native_audit import worlds


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole lease required')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--author-sha256',required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);study=a.study_dir.resolve();out=study/'source-packed-audit.json'
    D.need(not out.exists(),'Preserve failed and passed audits');result=dict(schema='achilles-unbound-air-source-packed845-v1',pass_all=False,samples=[],joins=[],unbound_source_study=True)
    def save():out.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
    try:
        author=D.require_study(study,a.author_sha256);bpy.ops.wm.open_mainfile(filepath=str(study/'achilles-air-study.blend'),load_ui=False)
        scene,rig=bpy.context.scene,bpy.data.objects['HumanoidRig'];profile=S.load_profile(D.PACKAGE/'profile.json');S.require_mapping(profile)
        D.need((scene.render.fps,scene.render.fps_base)==(60,1.)and S.actions()==author['all53_Actions']and
               D.digest(S.assets(rig))==author['original_assets_sha256'],'Saved53/old44/assets/60Hz unchanged')
        S.protected43(profile,rig,D.read(D.PACKAGE/'source-manifest.json'))
        main=(D.PACKAGE/'main.bin').read_bytes();attr=profile['engine']['attribute_offset'];size=struct.unpack_from('>f',main,attr)[0]
        C=Matrix(profile['authoring_to_runtime']).to_4x4();Ci=C.inverted();rest=runtime_world_matrices(profile);inv=[m.inverted()for m in rest]
        bone_inv=[rig.data.bones[j['name']].matrix_local.inverted()for j in profile['joints']];owners={j['name']:j['index']for j in profile['joints']}
        mapping={};feet={side:[]for side in'LR'}
        for obj in scene.objects:
            if obj.type!='MESH':continue
            rows=[]
            for vi,v in enumerate(obj.data.vertices):
                weights=[(obj.vertex_groups[g.group].name,g.weight)for g in v.groups if g.weight>1e-6]
                D.need(len(weights)==1 and abs(weights[0][1]-1)<1e-6,'Own one-owner rigid skin required')
                owner=owners[weights[0][0]];local=inv[owner]@C@obj.matrix_world@v.co
                rows.append((owner,local,Vector(tuple(round(q)for q in local))))
                for side in'LR':
                    if weights[0][0]=='foot.'+side:feet[side].append((obj.name,vi))
            mapping[obj.name]=rows
        D.need(sum(map(len,mapping.values()))==6695 and all(feet.values()),'Actual full6695 vertices and both foot volumes')
        hurt=[]
        for i in range(11):
            joint,placement,grabbable,*floats=struct.unpack_from('>3i6f',main,attr+0x104+i*0x24)
            if joint<0:continue
            D.need(4<=joint<30,'Actual descriptor-owned hurt joints only')
            center=Vector(floats[:3]);half=Vector(floats[3:])/2
            hurt.append((joint-4,[center+Vector((x*half.x,y*half.y,z*half.z))for x in(-1,1)for y in(-1,1)for z in(-1,1)]))
        binaries={'IDLE':(D.PACKAGE/'animations/IDLE.bin').read_bytes()}
        binaries.update({slot:(study/'animations'/(slot+'.bin')).read_bytes()for slot in D.MOTIONS})
        tracks={s:decode_tracks(b,26)for s,b in binaries.items()}

        def measure(slot,tick):
            S.bind(rig,bpy.data.actions['ACHILLES_'+slot],tick);graph=bpy.context.evaluated_depsgraph_get();evaluated=rig.evaluated_get(graph)
            source_world=[C@evaluated.pose.bones[j['name']].matrix@bone_inv[j['index']]@Ci@rest[j['index']]for j in profile['joints']]
            native=[Matrix(m)for m in worlds(profile,binaries[slot],tick)];source={};packed={};total=motion=rigid=0.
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
            basis={b.name:b.matrix_basis.copy()for b in rig.pose.bones}
            return dict(source=source,packed=packed,total=total,motion=motion,rigid=rigid,hurt=hurt_error,sole=sole,floor=floor,basis=basis)

        idle=measure('IDLE',0);idle_tracks=tracks['IDLE'];saved={('IDLE',0):idle};clearances=[]
        maxima=dict(total=0.,motion=0.,rigid_skin=0.,hurt_corner_source_native=0.,grounded_sole=0.);minimum_floor=0.
        for slot,row in D.MOTIONS.items():
            D.need(D.sha(study/'animations'/(slot+'.bin'))==author['actions'][slot]['sha256']and
                   all(t.duration==row['duration']and t.loop==row['loop']for t in tracks[slot].values()),'Exact new packet/finite-loop clocks')
            for quarter in range(row['duration']*4+1):
                tick=quarter/4;m=measure(slot,tick);sole_error=max(abs(m['sole'][i][s]-idle['sole'][i][s])for i in range(2)for s in'LR')
                floor_delta=min(x-y for x,y in zip(m['floor'],idle['floor']))
                D.need(m['total']<=2 and m['motion']<=2 and m['rigid']<=.003 and m['hurt']<=2,
                       'Unchanged full geometry/codec/rigid/hurt bound '+str((slot,tick,m['total'],m['motion'],m['rigid'],m['hurt'])))
                if row['grounded']:
                    D.need(sole_error<=2 and floor_delta>=-2,'Actual source/packed ground support/floor bound '+str((slot,tick,sole_error,floor_delta)))
                    maxima['grounded_sole']=max(maxima['grounded_sole'],sole_error);minimum_floor=min(minimum_floor,floor_delta)
                D.need(rig.pose.bones['root'].matrix_basis==Matrix.Identity(4),'Immutable root0/engine4 and external TopN/TransN unchanged')
                for j in profile['authoring']['immutable_joints']:
                    D.need(unpack_pose(tracks[slot][j].sample(tick))==unpack_pose(idle_tracks[j].sample(0)),'Every immutable native descriptor keeps exact Idle0 channels')
                D.need(unpack_pose(tracks[slot][1].sample(tick))[6:]==unpack_pose(idle_tracks[1].sample(0))[6:],'Authored pelvis cannot scale actor')
                if quarter%4==0:
                    body='Achilles_actual_gamekorp_body'
                    for prop,excluded in D.PROPS.items():
                        points=[p for p,(owner,unused,unused2)in zip(m['source'][body],mapping[body])if owner not in excluded]
                        kd=KDTree(len(points))
                        for i,pnt in enumerate(points):kd.insert(pnt,i)
                        kd.balance();gap=min(kd.find(pnt)[2]for pnt in m['source'][prop])
                        clearances.append(dict(slot=slot,tick=tick,prop=prop,nearest_non_grip_body_vertex_native=gap,volume_collision_not_proven=True))
                for k,v in dict(total=m['total'],motion=m['motion'],rigid_skin=m['rigid'],hurt_corner_source_native=m['hurt']).items():maxima[k]=max(maxima[k],v)
                result['samples'].append(dict(slot=slot,tick=tick,total=m['total'],motion=m['motion'],rigid=m['rigid'],hurt_corner_error=m['hurt'],
                    sole_heights=m['sole'],relative_to_Idle_floor=floor_delta,ground_support_required=row['grounded'],
                    grounded_sole_error=sole_error if row['grounded']else None,airborne_soles_measured_not_ground_constrained=not row['grounded']))
                if any((slot,tick)==(s,t)for aa,ta,bb,tb in D.JOINS for s,t in((aa,ta),(bb,tb))):saved[slot,tick]=m
            if row['loop']:D.need(all(t.initial==t.final for t in tracks[slot].values()),'Exact loop EOF')
        for left,lt,right,rt in D.JOINS:
            x,y=saved[left,lt],saved[right,rt]
            matrix_error=max(abs(x['basis'][n][r][c]-y['basis'][n][r][c])for n in x['basis']for r in range(4)for c in range(4))
            source_error=max((p-q).length for name in x['source']for p,q in zip(x['source'][name],y['source'][name]))
            packed_error=max((p-q).length for name in x['packed']for p,q in zip(x['packed'][name],y['packed'][name]))
            exact=all(unpack_pose(tracks[left][j].sample(lt))==unpack_pose(tracks[right][j].sample(rt))for j in range(26))
            D.need(matrix_error<=2e-5 and source_error<=.003 and packed_error<=2 and exact,'Explicit air/contact/Idle source+packet join failed '+str((left,lt,right,rt,matrix_error,source_error,packed_error,exact)))
            result['joins'].append(dict(left=[left,lt],right=[right,rt],source_matrix_error=matrix_error,source_mesh_error=source_error,packed_mesh_error=packed_error,all26_channels_exact=exact))
        D.need(len(result['samples'])==D.EXPECTED_QUARTERS and len(result['joins'])==len(D.JOINS)and
               D.inventory()==author['complete_package_RAW_before']and D.sha(study/'achilles-air-study.blend')==author['candidate_sha256']and
               S.actions()==author['all53_Actions']and D.digest(S.assets(rig))==author['original_assets_sha256'],'Full845/all joins/current86/source53/assets exact')
        D.baseline();result.update(pass_all=True,candidate_sha256=author['candidate_sha256'],author_sha256=a.author_sha256,
            quarter_poses=len(result['samples']),actual_evaluated_vertices=6695,maximum_native_errors=maxima,minimum_grounded_floor_delta=minimum_floor,
            actual_hurt_descriptor_count=len(hurt),source_native_hurt_descriptor_bytes_exact=True,prop_clearance_vertex_proxies=clearances,
            airborne_ground_plant_or_stage_trajectory_not_claimed=True,new_bindings_or_velocity_or_physics=False,
            original43_and44_and_ground39_1705_unchanged=True,native_XRotN_visible_squat_heavy_rate_and_Gameplay_acceptance_pending=True,helper_sha256=D.sha(__file__))
        save()
    except BaseException:
        result['exception']=traceback.format_exc();save();(study/'air-audit-exception.txt').write_text(result['exception'],encoding='utf-8');raise


if __name__=='__main__':main()
