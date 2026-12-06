"""Full840 actual defensive source33 quarters under the original numeric bounds."""
import argparse
from collections import Counter
import hashlib
import json
import math
import os
from pathlib import Path
import re
import struct
import sys
import traceback

import bpy
import numpy as np
from mathutils import Matrix

ROOT=next(p for p in Path(__file__).resolve().parents if(p/'Pipfile').is_file());sys.path[:0]=[str(ROOT/'artifacts/rodman/defensive-neck-local-preparation-v2/proposed/scripts/rodman'),str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
import figatree as FT
import shieldpose as SP
from scripts.rodman import visual_contract as V
import defensive_data_v2 as D
from defensive_data_v2 import TAKES as TILTS,changed
from scripts.rodman.author_kit import assets,action_record,digest,sample
from scripts.rodman.author_crouch_motion import scene_state
from scripts.rodman.audit_visual_geometry import contact_gap
from scripts.rodman.audit_kit import REGIONS,local,worlds
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.blitz_humanoid.animation import CHANNELS,decode_tracks,unpack_pose
from scripts.rodman.tilt_branch_export import export_action


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def transform(q,m):return q@m[:3,:3].T+m[:3,3]


def angle(a,b):
    u,_,v=np.linalg.svd(a);a=u@v;u,_,v=np.linalg.svd(b);b=u@v
    return math.acos(float(np.clip((np.trace(a.T@b)-1)/2,-1,1)))


def region_row(box,s,n,clouds,envelope):
    engine,center,half=box;si,ni=np.linalg.inv(s[engine-4]),np.linalg.inv(n[engine-4]);sv=nv=-math.inf;bound=actual=0.
    for child in REGIONS[engine]:
        owner=child-4
        if owner not in clouds:continue
        q=clouds[owner];a,b=si@s[owner],ni@n[owner]
        left,right=transform(q,a),transform(q,b);sv=max(sv,float((np.abs(left-center)-half).max()));nv=max(nv,float((np.abs(right-center)-half).max()))
        bound=max(bound,float(np.linalg.norm(a[:3,:3]-b[:3,:3],2))*float(np.linalg.norm(q,axis=1).max())+float(np.linalg.norm(a[:3,3]-b[:3,3])))
        actual=max(actual,float(np.linalg.norm(left-right,axis=1).max()))
    return dict(engine_joint=engine,source_outside_native=sv,packed_outside_native=nv,qualified12_envelope_native=envelope,
        derived_local_operator_bound_native=bound,actual_source_packed_local_delta_native=actual,
        pass_all=actual<=bound+1e-6 and sv<=envelope+1e-5 and nv<=envelope+bound+1e-5)


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--readiness',type=Path,required=True);p.add_argument('--study',type=Path,required=True);p.add_argument('--source-sha256',required=True);p.add_argument('--author-sha256',required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--prefix',type=Path,required=True);p.add_argument('--prefix-sha256',required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);study,out=a.study.resolve(),a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    D.guard_readiness(a.readiness)
    prefix=read(a.prefix)
    if sha(a.prefix)!=a.prefix_sha256 or not prefix['pass_all']or prefix['violations']or(prefix['quarter_rows'],prefix['hurt_rows_count'],prefix['join_rows'])!=(20,220,9)or prefix['source_sha256']!=a.source_sha256 or prefix['authoring_sha256']!=a.author_sha256:raise ValueError('Actual same-source passed20/220/9 prefix required')
    result=dict(schema='rodman-defensive-source33-full840-v1',pass_all=False,source_saved=False,quarters=[],hurt_rows=[],joins=[],shoulder_contacts=[],active_hand_surface_rows=[],violations=[],
        ray_diagnostics=dict(old_1e5_step_float32_stalls=0,maximum_actual_advance_native=0.,actual_stall_witnesses=[]))
    def save():(out/'source-native-crouch-audit.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        if any(re.fullmatch('[0-9a-f]{64}',h)is None for h in (a.source_sha256,a.author_sha256)):raise ValueError('Explicit actual source/author64-byte identities required')
        package=ROOT/'extra_characters/Rodman';visual,_=V.guard(package);before=V.inventory(package);old_author=json.loads(visual['author_RAW']);prior=visual['evidence']['geometry']
        author=read(study/'authoring.json');source=Path(author['candidate'])
        if sha(study/'authoring.json')!=a.author_sha256 or sha(source)!=a.source_sha256 or author['candidate_sha256']!=a.source_sha256 or not author['pass_all']or not author['source_only']or author['source_Actions']!=33 or author['canonical63_RAW']!=before:raise ValueError('Actual completed four-tilt25 author receipt/current63 required')
        base=read(ROOT/D.PARENT/'authoring.json');old840=read(ROOT/D.PARENT/'audit-v1/source-native-crouch-audit.json')
        if sha(ROOT/D.PARENT/'authoring.json')!=D.AUTHOR29 or sha(ROOT/D.PARENT/'audit-v1/source-native-crouch-audit.json')!=D.STRICT840 or sha(base['candidate'])!=D.SOURCE29 or not old840['pass_all']or old840['quarter_rows']!=840 or author['base_source_sha256']!=D.SOURCE29 or author['all29_reference_Actions']!={**base['all25_reference_Actions'],**base['new4_Actions']}or author['original_source_assets_sha256']!=visual['evidence']['source_asset_sha256']or author['data_sha256']!=sha(D.__file__):raise ValueError('Actual old29/strict840/assets/source-data identity changed')
        if not prior['pass_all']or prior['quarter_rows']!=1780 or prior['actual_source_Action_count']!=21 or V.GEOMETRY!=visual['evidence']['geometry_sha256']:raise ValueError('Preserve actual qualified1780 source/native/grounded/shoulder history')
        profile=load_profile(package/'profile.json');main=(package/'main.bin').read_bytes();size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0]
        fighter=MF.load(package/'main.bin',package/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head']);hi=fighter.details['hi']
        geometry,_=MF.decode_model(fighter,hi['joints'],hi['mobjs'],[(j.index,visual['evidence']['model']['held_display']if j.index==12 else j.dl)for j in hi['joints']])
        body,_=MF.decode_model(fighter,hi['joints'],hi['mobjs'],[(j.index,j.dl)for j in hi['joints']])
        if (len(geometry.tris),len(body.tris))!=(2216,1992):raise ValueError('Actual current2216 held/1992 photographic body faces required')
        native_faces=Counter((t.corners[0][0],tuple(sorted(tuple(c[1])for c in t.corners)))for t in geometry.tris)
        clouds={}
        for t in body.tris:clouds.setdefault(t.corners[0][0],set()).update(tuple(c[1])for c in t.corners)
        clouds={i:np.asarray(sorted(v),float)for i,v in clouds.items()}
        if {i+4 for i in clouds}!={i for values in REGIONS.values()for i in values}:raise ValueError('Actual Rodman body owners differ from original qualified hurt-region anatomy')
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene
        expected={**author['all29_reference_Actions'],**author['new4_Actions']}
        if len(bpy.data.actions)!=33 or {x.name:digest(action_record(x))for x in bpy.data.actions}!=expected or digest(assets(rig))!=author['original_source_assets_sha256']or scene_state(rig)!=author['source_scene_state']:raise ValueError('Saved29 source/old25/photos/rig/visibility/UVs changed')
        bindings=read(package/'animation_sources.json')['bindings']
        for slot,row in bindings.items():
            data,_=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
            if data!=(package/'animations'/(slot+'.bin')).read_bytes():raise ValueError('One of12 current native reexports changed: '+slot)
        from scripts.rodman.tilt_data import TILTS as OLD_TILTS
        for slot,row in OLD_TILTS.items():
            data,_=export_action(profile,rig,bpy.data.actions[row['action']],loop=False)
            if data!=(ROOT/D.BASE/'animations'/(slot+'.bin')).read_bytes()or sha(ROOT/D.BASE/'animations'/(slot+'.bin'))!=author['all4_V5_tilt_BINs_exact'][slot]:raise ValueError('Retained V5 tilt/branch packet changed: '+slot)
        for slot,row in author['protected20_native'].items():
            data,_=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
            if data!=(study/'protected20/animations'/(slot+'.bin')).read_bytes()or sha(study/'protected20/animations'/(slot+'.bin'))!=row['sha256']:raise ValueError('One of20 old packet identities changed '+slot)
        C32=Matrix(profile['authoring_to_runtime']).to_4x4();conv=np.eye(4);conv[:3,:3]=profile['authoring_to_runtime'];Ci=np.linalg.inv(conv)
        bind32=runtime_world_matrices(profile);bind=[np.asarray(m,dtype=float)for m in bind32];rest_inv=[np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local,dtype=float))for j in profile['joints']]
        names={j['name']:j['index']for j in profile['joints']};parts={};source_faces=Counter();half_cells=[]
        for obj in sorted((o for o in scene.objects if o.type=='MESH'),key=lambda o:o.name):
            if max(abs(obj.matrix_world[r][c]-(r==c))for r in range(4)for c in range(4))>1e-6:raise ValueError('Canonical identity mesh transform required')
            used=sorted({i for f in obj.data.polygons for i in f.vertices});positions={v:i for i,v in enumerate(used)};qfloat=[];qnative=[];qindependent=[];owners=[]
            for i in used:
                vertex=obj.data.vertices[i];weights=[g for g in vertex.groups if g.weight>1e-6]
                if len(weights)!=1 or abs(weights[0].weight-1)>1e-6:raise ValueError('Actual rigid one-owner skin changed')
                owner=names[obj.vertex_groups[weights[0].group].name];owners.append(owner)
                canonical=tuple(round(v)for v in bind32[owner].inverted()@C32@obj.matrix_world@vertex.co)
                q=(np.linalg.inv(bind[owner])@conv@np.asarray((*vertex.co,1.),float))[:3];independent=tuple(round(float(v))for v in q)
                if independent!=canonical:half_cells.append(dict(object=obj.name,source_vertex=i,owner=owner,canonical=canonical,independent=independent))
                qnative.append(canonical);qfloat.append(q);qindependent.append(independent)
            faces=[[positions[i]for i in f.vertices]for f in obj.data.polygons]
            for f in faces:
                if len(f)!=3 or len({owners[i]for i in f})!=1:raise ValueError('Actual triangulation/rigid face ownership changed')
                source_faces[owners[f[0]],tuple(sorted(qnative[i]for i in f))]+=1
            parts[obj.name]=dict(obj=obj,used=np.asarray(used,int),owners=np.asarray(owners,int),qfloat=np.asarray(qfloat,float),qnative=np.asarray(qnative,float),qindependent=np.asarray(qindependent,float),faces=faces,ball=bool(obj.get('blitz_role')))
        if source_faces!=native_faces:raise ValueError('All2216 current source/native faces must pair exactly, including retained ball')
        topology={}
        for name in ('Rodman_photo_tank',*('Rodman_connected_deltoid_'+s for s in ('L','R')),*('Rodman_photo_upper_arm_'+s for s in ('L','R'))):
            p_=parts[name];edges=Counter(tuple(sorted((f[i],f[(i+1)%3])))for f in p_['faces']for i in range(3))
            if any(n!=2 for n in edges.values()):raise ValueError('Actual existing shoulder target is not closed: '+name)
            topology[name]=dict(vertices=len(p_['used']),faces=len(p_['faces']),every_edge_has_two_faces=True)
        old_tracks={s:decode_tracks((package/'animations'/(s+'.bin')).read_bytes(),26)for s in bindings};new_tracks={s:decode_tracks((study/'animations'/(s+'.bin')).read_bytes(),26)for s in TILTS}
        def posed(action,tracks,tick):
            sample(rig,bpy.data.actions[action],tick);s=[conv@np.asarray(rig.matrix_world,dtype=float)@np.asarray(rig.pose.bones[j['name']].matrix,dtype=float)@rest_inv[j['index']]@Ci@bind[j['index']]for j in profile['joints']];n=worlds(tracks,tick,profile);graph=bpy.context.evaluated_depsgraph_get();outparts={}
            for name,p_ in parts.items():
                evaluated=p_['obj'].evaluated_get(graph);mesh=evaluated.to_mesh()
                try:
                    if len(mesh.vertices)!=len(p_['obj'].data.vertices):raise ValueError('Evaluated original topology changed')
                    xyz=np.asarray([list(mesh.vertices[int(i)].co)for i in p_['used']],float);actual=transform(xyz,conv)*size
                finally:evaluated.to_mesh_clear()
                native=np.empty_like(actual);motion=np.empty_like(actual);rigid=np.empty_like(actual)
                for owner in set(p_['owners'].tolist()):
                    ids=np.where(p_['owners']==owner)[0];native[ids]=transform(p_['qnative'][ids],n[owner])*size;motion[ids]=transform(p_['qindependent'][ids],s[owner])*size;rigid[ids]=transform(p_['qfloat'][ids],s[owner])*size
                outparts[name]=dict(source=actual,native=native,motion=motion,rigid=rigid)
            return s,n,outparts
        idle_name=bindings['IDLE']['action'];_,idle_native,idle=posed(idle_name,old_tracks['IDLE'],0);idle_basis={b.name:b.matrix_basis.copy()for b in rig.pose.bones}
        foot_parts={side:['Rodman_photo_shoe_'+side,'Rodman_photo_sock_'+side]for side in ('L','R')}
        def sole(p_,mode,side):return min(float(p_[name][mode][:,1].min())for name in foot_parts[side])
        hurt_raw=main[profile['engine']['attribute_offset']+0x104:][:11*36];boxes=[]
        for off in range(0,len(hurt_raw),36):
            engine,placement,grab,*v=struct.unpack_from('>3i6f',hurt_raw,off)
            if engine not in REGIONS:raise ValueError('Original11 hurt descriptor ownership changed')
            boxes.append((engine,np.asarray(v[:3]),np.asarray(v[3:])/2))
        envelope={b[0]:-math.inf for b in boxes};old_pose_count=0
        for slot,row in bindings.items():
            duration=round(bpy.data.actions[row['action']].frame_range[1]-bpy.data.actions[row['action']].frame_range[0])
            for tick in range(duration+1):
                m=worlds(old_tracks[slot],tick,profile);old_pose_count+=1
                for b in boxes:envelope[b[0]]=max(envelope[b[0]],region_row(b,m,m,clouds,math.inf)['packed_outside_native'])
        result.update(source_sha256=a.source_sha256,authoring_sha256=a.author_sha256,default_size_applied_once=size,qualified63_receipt_sha256=author['qualified63_receipt_sha256'],retained1780_geometry_sha256=V.GEOMETRY,
            retained1780_summary_unchanged=prior,old1780_not_reexecuted=True,retained_V5_524_sha256=D.AUDIT524,old524_not_reexecuted=True,all_old21_Actions_assets_12_native_reexports_exact=True,
            actual_body_faces=1992,actual_full_retained_faces=2216,all2216_source_native_faces_exact=True,canonical_Float32_face_identity_only=True,independent_Float64_profile_geometry=True,
            actual_canonical_independent_half_cells=half_cells,shoulder_closed_topology=topology,hurt_descriptor_RAW_sha256=hashlib.sha256(hurt_raw).hexdigest(),qualified12_integer_envelope_poses=old_pose_count,qualified12_regional_envelope_native=envelope,
            maximum_TOTAL=0.,maximum_motion=0.,maximum_rigid_skin=0.,maximum_absolute_sole=0.,maximum_sole_delta=0.,maximum_source_shoulder_gap=0.,maximum_native_shoulder_gap=0.,minimum_body_floor=math.inf)
        for slot,row in TILTS.items():
            action=bpy.data.actions[row['action']];binary=(study/'animations'/(slot+'.bin')).read_bytes();again,report=export_action(profile,rig,action,loop=row['loop'])
            if binary!=again or sha(study/'animations'/(slot+'.bin'))!=author['new_animation_reports'][slot]['sha256']or report['duration_ticks']!=row['duration']:raise ValueError('Actual new saved-source/native clock or binary differs')
            decoded=FT.load(fighter,binary,0,1);tracks=new_tracks[slot]
            if decoded['frames']!=row['duration']+1 or decoded['loop']!=row['loop']or decoded['entries']!=26 or FT.joint_order(fighter,1)!=list(range(4,29)):raise ValueError('Actual ordinary25/unused29 finite format differs')
            for tick in range(row['duration']+1):
                for i in range(25):
                    values=decoded['values'][SP.joint_name(i+4)]
                    if max(abs(values[k][tick]-v)for k,v in zip(CHANNELS,unpack_pose(tracks[i].sample(tick))))>1e-9:raise ValueError('Independent native integer parser differs')
            for tick in (q/4 for q in range(4*row['duration']+1)):
                previous=posed(row['action'],tracks,tick-.25)[0]if tick>0 else None
                s,n,actual=posed(row['action'],tracks,tick);selected=[v for name,v in actual.items()if not parts[name]['ball']]
                total=max(float(np.linalg.norm(v['source']-v['native'],axis=1).max())for v in selected);motion=max(float(np.linalg.norm(v['motion']-v['native'],axis=1).max())for v in selected);rigid=max(float(np.linalg.norm(v['source']-v['rigid'],axis=1).max())for v in selected)
                absolute=max(abs(sole(actual,mode,side))for mode in ('source','native')for side in ('L','R'));delta=max(abs(sole(actual,mode,side)-sole(idle,mode,side))for mode in ('source','native')for side in ('L','R'));floor=min(float(v[k][:,1].min())for v in selected for k in ('source','native'))
                fixed=lr=lt=0.
                for j in profile['joints']:
                    i=j['index'];v=unpack_pose(tracks[i].sample(tick));parent=j['parent'];sl=s[i]if parent is None else np.linalg.inv(s[parent])@s[i];lr=max(lr,angle(sl[:3,:3],local(v)[:3,:3]));lt=max(lt,float(np.abs(sl[:3,3]-np.asarray(v[3:6])).max()))
                    if i not in profile['authoring']['translation_joints']:fixed=max(fixed,float(np.abs(np.asarray(v[3:6])-j['bind_local']['translation']).max()))
                    if any(abs(x-1)>1e-6 for x in v[6:]):raise ValueError('New body scale changed')
                    if j['name']not in changed(slot)and max(abs(rig.pose.bones[j['name']].matrix_basis[r][c]-idle_basis[j['name']][r][c])for r in range(4)for c in range(4))>2e-5:raise ValueError('Corrected Idle body/feet/hand or compatibility basis moved')
                carrier=max(float(np.abs(n[i][[0,2],3]-idle_native[i][[0,2],3]).max())for i in (0,1));step_angle=0. if previous is None else max(angle(previous[i][:3,:3],s[i][:3,:3])for i in range(26));previous=s
                current=dict(slot=slot,tick=tick,TOTAL=total,motion=motion,rigid_skin=rigid,absolute_sole=absolute,sole_delta=delta,body_floor=floor,fixed_links=fixed,normalized_local_rotation=lr,local_translation=lt,root_carrier=carrier,quarter_angle=step_angle)
                result['quarters'].append(current)
                if total>2 or motion>2 or rigid>.003 or absolute>2 or delta>2 or floor< -2 or fixed>.1251 or lr>.01201 or lt>.1252 or carrier>.25 or step_angle>=.5:result['violations'].append(dict(kind='pose',**current))
                for key,v in [('maximum_TOTAL',total),('maximum_motion',motion),('maximum_rigid_skin',rigid),('maximum_absolute_sole',absolute),('maximum_sole_delta',delta)]:result[key]=max(result[key],v)
                result['minimum_body_floor']=min(result['minimum_body_floor'],floor)
                for box in boxes:
                    h=region_row(box,s,n,clouds,envelope[box[0]]);result['hurt_rows'].append(dict(slot=slot,tick=tick,**h))
                    if not h['pass_all']:result['violations'].append(dict(kind='hurt_region',slot=slot,tick=tick,**h))
                for side in ('L','R'):
                    bridge='Rodman_connected_deltoid_'+side
                    for mode in ('source','native'):
                        for other in ('Rodman_photo_tank','Rodman_photo_upper_arm_'+side):
                            gap=contact_gap(actual[bridge][mode],actual[other][mode],parts[bridge]['faces'],parts[other]['faces'],result['ray_diagnostics'],dict(slot=slot,tick=tick,side=side,mode=mode,target=other))
                            result['maximum_'+mode+'_shoulder_gap']=max(result['maximum_'+mode+'_shoulder_gap'],gap);h=dict(slot=slot,tick=tick,side=side,mode=mode,target=other,gap=gap)
                            result['shoulder_contacts'].append(h)
                            if gap>(.05 if mode=='source'else 2):result['violations'].append(dict(kind='shoulder',**h))
                if slot=='DOWN_TILT'and row['markers']['HAND_ON']<=tick<row['markers']['HAND_OFF']:
                    for side in ('R',):
                        owner=names['hand.'+side];q=clouds[owner];center=(q.min(axis=0)+q.max(axis=0))/2
                        physical={mode:np.concatenate([actual[name][mode][part['owners']==owner]for name,part in parts.items()if not part['ball']and np.any(part['owners']==owner)],axis=0)for mode in ('source','native')}
                        result['active_hand_surface_rows'].append(dict(slot=slot,tick=tick,side=side,actual_engine_joint=owner+4,actual_native_local_center=center.tolist(),actual_native_local_surface_radius=float(np.linalg.norm(q-center,axis=1).max()),actual_source_hand_cloud_native=physical['source'].tolist(),actual_packed_hand_cloud_native=physical['native'].tolist(),default_Size_applied_once=size,held_ball_excluded=True,hitbox_damage_angle_knockback_not_adopted=True))
            save()
        def endpoint(slot,tick):
            if slot=='IDLE':return posed(idle_name,old_tracks['IDLE'],tick)[2]
            return posed(TILTS[slot]['action'],new_tracks[slot],tick)[2]
        for left,right in D.JOINS:
            lp,rp=endpoint(*left),endpoint(*right)
            se=max(float(np.linalg.norm(v['source']-rp[name]['source'],axis=1).max())for name,v in lp.items()if not parts[name]['ball'])
            ne=max(float(np.linalg.norm(v['native']-rp[name]['native'],axis=1).max())for name,v in lp.items()if not parts[name]['ball'])
            join=dict(left=left,right=right,source_vertex_error=se,native_vertex_error=ne);result['joins'].append(join)
            if se>.003 or ne>2:result['violations'].append(dict(kind='owned_crouch_join',**join))
            def packet_channels(key):
                slot,tick=key;tracks=old_tracks['IDLE']if slot=='IDLE'else new_tracks[slot]
                return [list(tracks[i].sample(tick))for i in range(26)]
            if packet_channels(left)!=packet_channels(right):result['violations'].append(dict(kind='exact_native_join_channels',left=left,right=right))
        wait=new_tracks['CROUCH_WAIT'];held=[wait[i].sample(0)for i in range(26)]
        for quarter in range(641):
            if [wait[i].sample(quarter/4)for i in range(26)]!=held:raise ValueError('Declared constant Wait has a nonzero native tangent or changed pose')
        result['constant_Wait641_channels_exact']=True
        result['actual_constructor_contract_pending']=dict(CrouchWait=dict(SetStatus=0x801432BC,requested_frame=0,init_player_after_constructor=False,required_DTilt_terminal='Wait0'),CrouchEnd=dict(SetStatus=0x801434EC,init_player=0x801434F4,observed_result_clock=1,source_terminal_reference='Idle0',native_execution_of_new_takes_pending=True))
        if (len(result['quarters']),len(result['hurt_rows']),len(result['joins']),len(result['shoulder_contacts']),len(result['active_hand_surface_rows']))!=(840,9240,9,6720,16):raise ValueError('All840/9240/9/6720/16 full-domain records required')
        if V.inventory(package)!=before or sha(source)!=a.source_sha256 or digest(assets(rig))!=author['original_source_assets_sha256']or any(digest(action_record(bpy.data.actions[n]))!=h for n,h in expected.items()):raise ValueError('Read-only source audit changed actual source/current63')
        result.update(full840_completed=True,full840_not_measured=False,actual_prefix_sha256=a.prefix_sha256,retained_source29_strict840_sha256=D.STRICT840,pass_all=not result['violations'],quarter_rows=840,hurt_rows_count=9240,join_rows=9,helper_sha256=sha(__file__),native_binary_sha256={s:sha(study/'animations'/(s+'.bin'))for s in TILTS},actual_source_Actions=33,all63_RAW=before,live_gameplay_verified=False,
            boundaries=['Actual source33/current2216 face identity,1992 actor-only new poses; retained ball remains unchanged and hidden for new tilts',
                'Qualified1780 result is retained by exact21 Action/assets/12BIN identity, not claimed reexecuted',
                'All840 quarters measured under TOTAL2/motion2/.003/sole2/source shoulder.05/native2 and native packing bounds',
                'New regional comparison uses RAW original11 descriptors and current qualified12 native integer envelope; older proof pins are not rebased',
                'Four new ordinary25+unused29 source packets; production0/1 flags and real constructors remain unadopted',
                'Own Wait is a constant160 loop: DTilt0/1/30/31 joins Wait0/1/159/0 with zero boundary tangent; actual constructor semantics separately required',
                'CrouchUp terminal source Idle0 is preserved; native CrouchEnd initializes/player-advances clock1 and must be measured independently',
                'No new compiled File, native input/contact damage, world movement, GPU or gameplay acceptance'])
        save()
        if not result['pass_all']:raise ValueError('Complete840 unchanged-bound audit measured failures: '+str(len(result['violations'])))
        print(json.dumps(dict(pass_all=True,quarters=840,hurt_regions=9240,joins=9,shoulder_contacts=6720)))
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
