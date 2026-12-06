"""Selected18-contact prefix for NEW saved38 acting; full319/1347 remains unproved.

Own unchanged TOTAL2/motion2/skin.003/codec/hurt bounds; swing feet may lift.
Body pelvis1/game5 posing is distinct from root0/TopN/TransN gameplay carry.
"""
import argparse,hashlib,math,os,struct,sys,traceback
from collections import Counter
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
import figatree as FT
import shieldpose as SP
from scripts.zangief import ground_reach_data_v2 as D
from scripts.zangief import ground_reach_scene_v2 as S
from scripts.zangief import ground_clearance_rule_v6 as RULE
from scripts.zangief import ground_drive38_data_v2 as M
from scripts.zangief.audit_punches import transform,native_worlds,rotation_error
from scripts.zangief.crouch_hurt import descriptors,derive_regions,compare
from scripts.blitz_humanoid.animation import CHANNELS,decode_tracks,unpack_pose
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.zangief.pose_coverage import local


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole resource lease required')
    p=argparse.ArgumentParser();p.add_argument('--study',required=True,type=Path);p.add_argument('--author-sha256',required=True)
    p.add_argument('--output',required=True,type=Path);a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    study=a.study.resolve();out=a.output.resolve()
    M.require_parent()
    D.need(out!=D.PACKAGE and D.PACKAGE not in out.parents and study not in out.parents and D.EXPORT not in out.parents,
           'Fresh isolated diagnostic output must preserve canonical/source/export directories')
    out.mkdir(parents=True,exist_ok=False)
    result=dict(schema='zangief-source38-three-acting-contact-prefix18-v2',pass_all=False,quarters=[],hurt_rows=[],joins=[],loop_endpoints=[],violations=[],
        source_scene_saved=True,source38_saved=True,source38_adopted=False,native_CPU_or_GPU_accepted=False,
        full_domain_rule_selected_for_real_authoring=False)
    def save():(out/'source-native-ground-audit.json').write_bytes(D.encode(result))
    try:
        author=M.require_study(study,a.author_sha256);old,export,proof=D.base();before=D.inventory(D.PACKAGE)
        profile=D.read(D.PACKAGE/'profile.json');D.require_mapping(profile);main=(D.PACKAGE/'main.bin').read_bytes()
        size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0]
        fighter=MF.load(D.PACKAGE/'main.bin',D.PACKAGE/'character.bin',main_int_head=profile['donor']['main']['table_head'],
            main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head'])
        hi=fighter.details['hi'];geometry,_=MF.decode_model(fighter,hi['joints'],hi['mobjs'],[(j.index,j.dl)for j in hi['joints']])
        D.need(len(geometry.tris)==4093,'All actual selected4093 faces required')
        faces=Counter((t.corners[0][0],tuple(sorted(tuple(c[1])for c in t.corners)))for t in geometry.tris)
        clouds={}
        for t in geometry.tris:clouds.setdefault(t.corners[0][0],set()).update(tuple(c[1])for c in t.corners)
        clouds={i:np.asarray(sorted(v),float)for i,v in clouds.items()}
        bpy.ops.wm.open_mainfile(filepath=author['candidate'],load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig']
        D.need((scene.render.fps,scene.render.fps_base)==(60,1.)and S.actions()==author['all38_actions']and
            S.I.digest(S.I.assets(rig))==author['source_asset_sha256'],'Actual saved38/historical35/old23/assets/60Hz required')
        S.protected23(rig,profile,proof)
        C=Matrix(profile['authoring_to_runtime']).to_4x4();conv=np.eye(4);conv[:3,:3]=profile['authoring_to_runtime'];Ci=np.linalg.inv(conv)
        bind32=runtime_world_matrices(profile);bind=[np.asarray(m)for m in bind32]
        rest_inv=[np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local))for j in profile['joints']]
        names={j['name']:j['index']for j in profile['joints']};groups={};q64={};qcanon={};qindependent={};objects=[];source_faces=Counter();cursor=0;half_cells=[]
        for obj in sorted((o for o in scene.objects if o.type=='MESH'),key=lambda o:o.name):
            D.need(max(abs(obj.matrix_world[r][c]-(r==c))for r in range(4)for c in range(4))<=1e-6,'Original identity mesh transforms required')
            used=sorted({i for f in obj.data.polygons for i in f.vertices});positions={i:cursor+k for k,i in enumerate(used)};owners={};canonical={}
            for i in used:
                v=obj.data.vertices[i];weights=[g for g in v.groups if g.weight>1e-6]
                D.need(len(weights)==1 and abs(weights[0].weight-1)<=1e-6,'Original rigid weight1 source required')
                owner=names[obj.vertex_groups[weights[0].group].name];owners[i]=owner
                independent=(np.linalg.inv(bind[owner])@conv@np.asarray((*v.co,1.)))[:3]
                integer=tuple(round(x)for x in bind32[owner].inverted()@C@v.co);canonical[i]=integer
                if tuple(round(float(x))for x in independent)!=integer:half_cells.append(dict(object=obj.name,vertex=i,owner=owner))
                groups.setdefault(owner,[]).append(positions[i]);q64.setdefault(owner,[]).append(independent)
                qcanon.setdefault(owner,[]).append(integer);qindependent.setdefault(owner,[]).append([round(float(x))for x in independent])
            for f in obj.data.polygons:
                D.need(len(f.vertices)==3 and len({owners[i]for i in f.vertices})==1,'Original same-owner triangles required')
                source_faces[owners[f.vertices[0]],tuple(sorted(canonical[i]for i in f.vertices))]+=1
            objects.append((obj,used,positions));cursor+=len(used)
        D.need(source_faces==faces and len(half_cells)==6,'Actual full face pairing and six serializer half-cells changed')
        groups={i:np.asarray(v,int)for i,v in groups.items()};q64={i:np.asarray(v,float)for i,v in q64.items()}
        qcanon={i:np.asarray(v,float)for i,v in qcanon.items()};qindependent={i:np.asarray(v,float)for i,v in qindependent.items()}
        def pose(action,tick):
            S.I.sample(rig,bpy.data.actions[action],tick)
            return[conv@np.asarray(rig.matrix_world)@np.asarray(rig.pose.bones[j['name']].matrix)@rest_inv[j['index']]@Ci@bind[j['index']]for j in profile['joints']]
        def skin():
            values=np.empty((cursor,3));graph=bpy.context.evaluated_depsgraph_get()
            for obj,used,positions in objects:
                evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh()
                try:
                    D.need(len(mesh.vertices)==len(obj.data.vertices),'Evaluated topology changed');matrix=conv@np.asarray(evaluated.matrix_world)
                    for i in used:values[positions[i]]=(matrix@np.asarray((*mesh.vertices[i].co,1.)))[:3]
                finally:evaluated.to_mesh_clear()
            return values
        def rigid(world,coordinates):
            values=np.empty((cursor,3))
            for i,ids in groups.items():values[ids]=transform(coordinates[i],world[i])
            return values
        idle_name=proof['animations']['IDLE']['action'];idle_basis=S.I.sample(rig,bpy.data.actions[idle_name],0)
        idle_source=pose(idle_name,0);idle_skin=skin();idle_tracks=decode_tracks((D.EXPORT/'animations/IDLE.bin').read_bytes(),26)
        idle_native=native_worlds(profile,idle_tracks,0);idle_packed=rigid(idle_native,qcanon)
        raw,boxes=descriptors(main,profile);regions,region_proof=derive_regions(profile,boxes,clouds,idle_native)
        reference=D.read(D.GROUND_AUDIT)
        D.need({str(k):v for k,v in regions.items()}==reference['own_tree_derived_hurt_regions']and
            hashlib.sha256(raw).hexdigest()==reference['hurt_descriptor_RAW_sha256'],'Original strict649 hurt regions/descriptors changed')
        envelope={int(k):v for k,v in reference['inherited_regional_exposure_native'].items()}
        idle_controls=[compare(box,idle_source,idle_native,clouds,regions,envelope[box['engine_joint']])for box in boxes]
        result.update(source_sha256=author['candidate_sha256'],authoring_sha256=a.author_sha256,default_size_applied_once=size,
            source_faces_exact=4093,actual_half_cell_identities=half_cells,original_ground_audit_sha256=D.GROUND_AUDIT_SHA,
            original_hurt_descriptor_sha256=hashlib.sha256(raw).hexdigest(),original_regional_envelope=envelope,
            derived_regions=regions,derived_region_proof=region_proof,unchanged_Idle_controls=idle_controls,
            maximum_TOTAL=0.,maximum_motion=0.,maximum_rigid_skin=0.,maximum_stance_sole=0.,minimum_floor=None)
        D.need(cursor==12279,'All original12279 source face-corner vertices required')
        motions=author['motions']
        packets={slot:(study/'animations'/(slot+'.bin')).read_bytes()for slot in motions}
        new_reports={slot:row['report']for slot,row in author['new_animation_reports'].items()}
        construction=author['source_integer_construction']
        D.need({slot:D.sha(study/'animations'/(slot+'.bin'))for slot in motions}=={slot:row['sha256']for slot,row in author['new_animation_reports'].items()},
               'Actual new source38 three packet hashes must match their author receipt')
        result['source_integer_construction']=construction
        result['matched_active3_actions']={slot:row['action']for slot,row in motions.items()}
        result['matched_active3_packet_sha256']={slot:row['sha256']for slot,row in author['new_animation_reports'].items()}
        result['parent_saved35_full1347_sha256']=M.PARENT.AUDIT_SHA
        result['parent_saved35_full1347_root_sha256']=M.PARENT.REVIEW_SHA
        result['saved_source38_author_sha256']=a.author_sha256
        save()
        independent_rows=adjacent_controls=0
        for slot,row in motions.items():
            binary=packets[slot];again,report=S.export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
            D.need(binary==again and hashlib.sha256(binary).hexdigest()==new_reports[slot]['sha256'],
                'Actual temporary source/serializer matched packet identity changed')
            decoded=FT.load(fighter,binary,0,1);tracks=decode_tracks(binary,26)
            D.need((decoded['frames'],decoded['loop'],decoded['entries'])==(row['duration']+1,row['loop'],26)and
                FT.joint_order(fighter,1)==list(range(4,29)),'Actual ordinary25-body/unused29 FigaTree contract changed')
            for tick in range(row['duration']+1):
                for i in range(25):
                    native=decoded['values'][SP.joint_name(i+4)];own=unpack_pose(tracks[i].sample(tick))
                    D.need(max(abs(native[k][tick]-v)for k,v in zip(CHANNELS,own))<=1e-9,'Independent integer parser differs')
                    independent_rows+=1
            previous=None;cycle_source=cycle_native=None
            for tick in M.contacts(row):
                quarter=round(tick*4)
                pose(M.PARENT.MOTIONS[slot]['action'],tick);original_skin=skin()
                original_feet={side:np.asarray(rig.pose.bones['foot.'+side].matrix).copy()for side in 'LR'}
                previous=pose(row['action'],tick-.25)if tick>0 else None
                adjacent_controls+=int(tick>0)
                s=pose(row['action'],tick);n=native_worlds(profile,tracks,tick);actual=skin();packed=rigid(n,qcanon)
                if quarter==0:cycle_source=actual.copy();cycle_native=packed.copy()
                total=float(np.linalg.norm(actual-packed,axis=1).max())*size
                motion=float(np.linalg.norm(rigid(s,qindependent)-packed,axis=1).max())*size
                rigid_error=float(np.linalg.norm(actual-rigid(s,q64),axis=1).max())*size
                fixed=local_r=local_t=0.
                for j in profile['joints']:
                    i=j['index'];v=unpack_pose(tracks[i].sample(tick));parent=j['parent'];sl=s[i]if parent is None else np.linalg.inv(s[parent])@s[i]
                    local_r=max(local_r,rotation_error(sl[:3,:3],np.asarray(local(v))[:3,:3]))
                    local_t=max(local_t,float(np.abs(sl[:3,3]-np.asarray(local(v))[:3,3]).max()))
                    if i not in profile['authoring']['translation_joints']:fixed=max(fixed,float(np.abs(np.asarray(v[3:6])-j['bind_local']['translation']).max()))
                    D.need(max(abs(x-1)for x in v[6:])<=1e-6,'New actor scale changed')
                    if i in profile['authoring']['immutable_joints']:
                        D.need(tracks[i].sample(tick)==idle_tracks[i].sample(0),'Immutable root/item/compatibility native channels changed')
                    if j['name']not in D.CHANGED:
                        D.need(max(abs(rig.pose.bones[j['name']].matrix_basis[r][c]-idle_basis[j['name']][r][c])for r in range(4)for c in range(4))<=2e-5,
                            'Undeclared source basis changed')
                soles={side:dict(source=float(actual[groups[names['foot.'+side]],1].min())*size,
                    native=float(packed[groups[names['foot.'+side]],1].min())*size,stance=M.step(slot,tick,side)['stance'])for side in 'LR'}
                stance=max([abs(v[k])for v in soles.values()if v['stance']for k in('source','native')]+[0.])
                floor=min(float(actual[:,1].min()),float(packed[:,1].min()))*size
                foot_floor=min(v[k]for v in soles.values()for k in('source','native'))
                carrier=float(np.abs(n[0][[0,2],3]-idle_native[0][[0,2],3]).max())
                angle=0. if previous is None else max(rotation_error(previous[i][:3,:3],s[i][:3,:3])for i in range(26));previous=s
                current=dict(slot=slot,tick=tick,TOTAL=total,motion=motion,rigid_skin=rigid_error,normalized_local_rotation=local_r,
                    local_translation=local_t,fixed_links=fixed,absolute_floor=floor,soles=soles,stance_sole=stance,
                    minimum_foot_floor=foot_floor,immutable_root_carrier=carrier,quarter_angle=angle,
                    body_pelvis1_game5_authored_translation=unpack_pose(tracks[1].sample(tick))[3:6])
                reference_foot={}
                for side in 'LR':
                    now=np.asarray(rig.pose.bones['foot.'+side].matrix);old=original_feet[side]
                    points=groups[names['foot.'+side]]
                    reference_foot[side]=dict(source_matrix_maximum_error=float(np.abs(now-old).max()),
                        foot_owner_source_cloud_maximum_world_deviation=float(np.linalg.norm(actual[points]-original_skin[points],axis=1).max())*size,
                        foot_head_world_deviation=float(np.linalg.norm((conv[:3,:3]@(now[:3,3]-old[:3,3]))))*size)
                    # New acting deliberately changes source feet. Preserve old35
                    # as a separate exact subject; measure this delta, never call it
                    # the old clearance equality PASS. New subject still uses the
                    # unchanged TOTAL2/stance2/floor-2/source-packed predicates.
                current['original_source_wholefoot_reference_deviation']=reference_foot
                current['quarter_XZ_foot_deviation_recorded_not_new_world_sync_acceptance']=True
                result['quarters'].append(current);result['active_row']=current
                for key,value in [('maximum_TOTAL',total),('maximum_motion',motion),('maximum_rigid_skin',rigid_error),('maximum_stance_sole',stance)]:result[key]=max(result[key],value)
                result['minimum_floor']=floor if result['minimum_floor']is None else min(result['minimum_floor'],floor)
                if total>2 or motion>2 or rigid_error>.003 or local_r>.01 or local_t>.1251 or fixed>.1251 or floor<-2 or foot_floor<-2 or stance>2 or carrier>.25 or angle>=.5:
                    result['violations'].append(current)
                for box in boxes:
                    try:
                        h=compare(box,s,n,clouds,regions,envelope[box['engine_joint']]);result['hurt_rows'].append(dict(slot=slot,tick=tick,pass_all=True,**h))
                    except ValueError as error:
                        failed=dict(slot=slot,tick=tick,pass_all=False,engine_joint=box['engine_joint'],exception=str(error))
                        result['hurt_rows'].append(failed);result['violations'].append(failed)
                if tick in(0,row['duration']):
                    se=float(np.linalg.norm(actual-idle_skin,axis=1).max())*size;ne=float(np.linalg.norm(packed-idle_packed,axis=1).max())*size
                    result['joins'].append(dict(slot=slot,tick=tick,reference='IDLE',source_vertex_error=se,native_vertex_error=ne))
                    if se>.003 or ne>2:result['violations'].append(dict(slot=slot,tick=tick,failed_join='IDLE',source=se,native=ne))
                if row['loop']and tick==row['duration']:
                    se=float(np.linalg.norm(actual-cycle_source,axis=1).max())*size
                    ne=float(np.linalg.norm(packed-cycle_native,axis=1).max())*size
                    result['loop_endpoints'].append(dict(slot=slot,source_vertex_error=se,native_vertex_error=ne))
                    if se>.003 or ne>2:result['violations'].append(dict(slot=slot,failed_loop=True,source=se,native=ne))
            save()
        S.protected23(rig,profile,proof)
        for slot,row in M.PARENT.MOTIONS.items():
            preserved,unused=S.export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
            D.need(preserved==(M.BASE/'animations'/(slot+'.bin')).read_bytes()==
                   (study/'parent-active7'/(slot+'.bin')).read_bytes(),
                   'Any original ground source packet changed')
        D.need(all(S.actions().get(n)==h for n,h in author['preserved35_actions'].items())and len(S.actions())==38 and
               S.actions()==author['all38_actions']and not list(out.rglob('*.blend')),
               'Saved38 exact Actions preserved; audit writes no source scene')
        D.need(independent_rows==2050 and adjacent_controls==15 and M.EXPECTED_QUARTERS==319 and len(result['quarters'])==18 and len(result['hurt_rows'])==198 and len(result['joins'])==6 and len(result['loop_endpoints'])==1,
            'Exactly18 selected-contact rows/198hurt/6joins/1loop; no full319 credit')
        D.need(D.inventory(D.PACKAGE)==before and D.sha(author['candidate'])==author['candidate_sha256']and
            all(S.actions().get(n)==h for n,h in author['preserved35_actions'].items())and S.I.digest(S.I.assets(rig))==author['source_asset_sha256'],
            'Prefix audit changed saved38/historical35/current43/protected23/assets')
        result.update(pass_all=not result['violations'],quarter_rows=18,hurt_rows_count=len(result['hurt_rows']),join_rows=6,
            preserved23_native_exports_and_source_Actions_exact=True,saved_source_Action_count=38,helper_sha256=D.sha(__file__),
            historical35_Actions_and_all_parent7_packets_preserved=True,source_scene_saved=True,
            data_helper_sha256=D.sha(M.__file__),full319_and1347_accepted=False,
            previous_adjacent_quarter_basis_controls=adjacent_controls,independent_integer_decoder_rows=independent_rows,old_exact_foot_reference_is_a_different_subject=True,
            exact_all_historical35_Actions_and_all_parent7_packets_retained=True,selected_contact_prefix_only=True,
            source_fps=60,phase_specific_stance_only_absolute_sole2=True,swing_and_body_floor_minus2_unchanged=True,
            original_TOTAL2_motion2_rigid003_codec_hurt_bounds_unchanged=True,body_pelvis_distinct_from_gameplay_TransN=True,
            native_binding_physics_world_foot_sync_GPU_or_gameplay_accepted=False)
        M.require_parent()
        save();D.need(result['pass_all'],'Strict ground source audit measured violations; preserve this attempt')
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8');raise


if __name__=='__main__':main()
