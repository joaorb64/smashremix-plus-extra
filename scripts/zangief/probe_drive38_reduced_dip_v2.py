"""Three reach-derived authored-drop recipes per clip, no source save.

No Action/scene/packet is created. Exact saved quarter-pose whole feet, upper
body local channels, root, mesh and original solver are retained. Candidate
source floors are diagnostic; old packed bytes are baseline evidence only.
"""
import argparse,hashlib,math,os,struct,sys,traceback
from collections import Counter
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix,Quaternion
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
from scripts.zangief import ground_drive38_data_v2 as D
from scripts.zangief import ground_reach_scene_v2 as S
from scripts.zangief import ground_clearance_restore_v6 as R
from scripts.zangief.audit_punches import transform,native_worlds
from scripts.blitz_humanoid.animation import decode_tracks
from scripts.blitz_humanoid.rig import runtime_world_matrices

AUTHOR_SHA='c1986d6f877acb9603fb8ae1368db11864f10d8b091d2a5cff3a53b27f7d6053'
SOURCE_SHA='1f7206f788443d1aef10eadaafe41895320ce37776b1c37b02ab6979180f6a9f'
AUDIT=ROOT/'artifacts/zangief/ground-drive-source38-prefix18-v2/source-native-ground-audit.json'
AUDIT_SHA='3cc9c7a51d47763a030ca2ec256f05e3e72a4212b50270829488c6e3ad559f49'
OWNER=D.STUDY/'packed-floor-owner-review-v1.json'
OWNER_SHA='c8395d2ebdb9c13e84aab2bc50239c3a3b42efb1dde3a2406158b325e1c5e2a0'
PREP=ROOT/'artifacts/zangief/drive38-reduced-dip-preparation-v2'
PRIOR=ROOT/'artifacts/zangief/drive38-shin-clearance-preparation-v1/study-v1/shin-clearance-study.json'
PRIOR_SHA='78d9edd3543c41b8ca36f506a9bb467d13bd76d2892e159bfc97c80e288fae7f'
MUTABLE={'pelvis','thigh.L','shin.L','foot.L','thigh.R','shin.R','foot.R'}
SOLVER_REJECTIONS={'Owned squat exceeds measured source reach','Owned squat has no finite explicit knee plane',
    'Owned squat exceeds bounded source knee flex','Actual owned whole-foot/fixed-link source construction failed',
    'Declared own visual pelvis lowering bound exceeded'}


def derive_drops(author):
    """Actual82 integer reach geometry bounds requested dip, not solver epsilons.

    New requested vertical gap = old gap + (old_drop-new_drop)*L*dip.
    Retain a conservative full original reserve and the unchanged .02L extra
    correction. The finite .001 rounding/.01 offsets are study choices only.
    """
    result={}
    for slot,acting in author['acting_defaults'].items():
        rows=[]
        for r in author['source_integer_construction']:
            if r['slot']!=slot or r.get('exact_Idle'):continue
            length=r['own_leg_length_m'];dip=r['body_drop_envelope']
            if dip<1e-10:continue
            gaps=[]
            for g in r['reach']['reach_geometry'].values():
                h,t=g['thigh_head_before'],g['target_source'];reach=g['upper_length_m']+g['lower_length_m']
                gaps.append(h[2]-t[2]-math.sqrt(reach*reach-(h[0]-t[0])**2-(h[1]-t[1])**2))
            env=math.sin(math.pi*r['tick']/author['motions'][slot]['duration'])**2
            reserve=.00025*length*env;gap=max(gaps)
            minimum=acting['drop']+(gap+reserve-.02*length)/(length*dip)
            rows.append(dict(tick=r['tick'],minimum_requested_drop_for_original_extra_cap=minimum,
                maximum_signed_vertical_reach_gap_source_m=gap,original_reserve_source_m=reserve,
                original_extra_correction_cap_source_m=.02*length,dip=dip,length=length))
        worst=max(rows,key=lambda r:r['minimum_requested_drop_for_original_extra_cap'])
        lower=max(0.,math.ceil(worst['minimum_requested_drop_for_original_extra_cap']*1000)/1000)
        drops=tuple(round(min(acting['drop'],lower+d),6)for d in(0.,.01,.02))
        if len(set(drops))!=3 or any(not 0<d<acting['drop']for d in drops):raise ValueError('Three distinct positive reduced source drops required')
        result[slot]=dict(original_authored_drop=acting['drop'],trial_drops=drops,
            worst_measured_integer_reach=worst,all_nonzero_dip_integer_reach_constraints=rows,
            formula='old_drop+(max_signed_vertical_gap+original_reserve-.02L)/(L*dip); ceil .001, then +.00/.01/.02')
    return result


def error(a,b):return max(abs(a[r][c]-b[r][c])for r in range(4)for c in range(4))


def frozen(ready):
    for field in('helper_sha256','input_sha256'):
        for path,h in ready[field].items():D.need(D.sha(ROOT/path)==h,'Frozen source-only subject changed '+path)
    for path,archive in ready['helper_archives'].items():
        D.need(D.sha(ROOT/archive)==ready['helper_sha256'][path],'Frozen helper archive changed '+path)


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole heavy lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--readiness',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);ready=D.read(a.readiness);frozen(ready)
    out=a.output.resolve();D.need(not out.exists()and out.is_relative_to(PREP),'Fresh own diagnostic output required');out.mkdir(parents=True)
    result=dict(schema='zangief-source38-three-reduced-authored-drop-source-study-v2',diagnostic_completed=False,rows=[],
        source_Action_scene_or_packet_saved=False,source_repair_chosen=False,
        source41_or_full319_1347_native_visual_or_install_accepted=False)
    arrays={}
    def save():(out/'shin-clearance-study.json').write_bytes(D.encode(result))
    try:
        author=D.require_study(D.STUDY,AUTHOR_SHA);_,_,proof=S.D.base()
        D.need(D.sha(PRIOR)==PRIOR_SHA,'Exact actual216 negative required; never rebase as new source recipe proof')
        prior=D.read(PRIOR)
        D.need(prior['diagnostic_completed']and len(prior['rows'])==8 and
            sum(len(r['trials'])for r in prior['rows'])==216 and not prior['source_repair_chosen']and
            not prior['all8_poses_have_a_tested_source_floor_minus2_candidate']and
            prior['all_original38_Actions_assets_source_and_packets_current43_unchanged'],
            'Preserve actual capped-up216 insufficiency and unchanged source38')
        domains=derive_drops(author)
        D.need({s:list(r['trial_drops'])for s,r in domains.items()}==ready['derived_trial_drops'],
            'All three per-clip recipes must derive again from exact82-row author geometry')
        D.need(author['candidate_sha256']==SOURCE_SHA and D.sha(AUDIT)==AUDIT_SHA and D.sha(OWNER)==OWNER_SHA,'Exact source38 and floor negative required')
        audit,owners=D.read(AUDIT),D.read(OWNER)
        bad=[r for r in audit['quarters']if r['absolute_floor']<-2]
        D.need(audit['schema']=='zangief-source38-three-acting-contact-prefix18-v2'and not audit['pass_all']and
            (audit['quarter_rows'],audit['hurt_rows_count'],audit['join_rows'])==(18,198,6)and len(bad)==len(audit['violations'])==8 and
            audit['source_sha256']==SOURCE_SHA and audit['authoring_sha256']==AUTHOR_SHA and all(r['TOTAL']<=2 and r['motion']<=2 and r['rigid_skin']<=.003 and r['stance_sole']<=2 for r in bad),
            'Actual completed floor-only18 prefix; never a full-domain or acting pass')
        ownerrows={(r['slot'],r['tick']):r for r in owners['rows']}
        D.need(set(ownerrows)=={(r['slot'],r['tick'])for r in bad}and all(abs(ownerrows[r['slot'],r['tick']]['lowest_owners'][0]['minimum_floor_native']-r['absolute_floor'])<=2e-5 for r in bad),
            'All eight owner rows must reproduce actual current negative values')
        result['owner_review_metadata']=dict(actual_owner_sha256=OWNER_SHA,referenced_historical_audit_sha256=owners['audit_sha256'],
            actual_current_audit_sha256=AUDIT_SHA,reference_hash_matches_current=owners['audit_sha256']==AUDIT_SHA,
            all_eight_measured_slot_tick_floor_values_match_current=True,
            minimum_floor_native_label_is_world_as_confirmed_against_Size_once_audit=True)
        before=D.inventory(D.PACKAGE);source_before=D.inventory(D.STUDY)
        profile=D.read(D.PACKAGE/'profile.json');S.D.require_mapping(profile)
        main=(D.PACKAGE/'main.bin').read_bytes();size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0]
        fighter=MF.load(D.PACKAGE/'main.bin',D.PACKAGE/'character.bin',profile['donor']['main']['table_head'],profile['donor']['main']['resource_head'],profile['donor']['character']['table_head'])
        hi=fighter.details['hi'];geometry,_=MF.decode_model(fighter,hi['joints'],hi['mobjs'],[(j.index,j.dl)for j in hi['joints']])
        faces=Counter((t.corners[0][0],tuple(sorted(tuple(c[1])for c in t.corners)))for t in geometry.tris)
        bpy.ops.wm.open_mainfile(filepath=author['candidate'],load_ui=False);rig=bpy.data.objects['HumanoidRig']
        action_before=S.actions();assets=S.I.digest(S.I.assets(rig))
        D.need(action_before==author['all38_actions']and assets==author['source_asset_sha256']and
            (bpy.context.scene.render.fps,bpy.context.scene.render.fps_base)==(60,1.),'Actual38 Actions/assets/rig/60Hz required')
        S.protected23(rig,profile,proof,model=True)
        conv=np.eye(4);conv[:3,:3]=profile['authoring_to_runtime'];ci=np.linalg.inv(conv);C=Matrix(profile['authoring_to_runtime']).to_4x4()
        bind32=runtime_world_matrices(profile);bind=[np.asarray(m)for m in bind32]
        rest=[np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local))for j in profile['joints']]
        names={j['name']:j['index']for j in profile['joints']};objects=[];ids=[];owner_ids=[];q64=[];qcanon=[];source_faces=Counter();halves=[]
        for obj in sorted((o for o in bpy.context.scene.objects if o.type=='MESH'),key=lambda o:o.name):
            D.need(error(obj.matrix_world,Matrix.Identity(4))<=1e-6,'Exact original identity object transform required')
            used=sorted({v for face in obj.data.polygons for v in face.vertices});start=len(ids);localowners={};qs={}
            for vi in used:
                v=obj.data.vertices[vi];weights=[g for g in v.groups if g.weight>1e-6]
                D.need(len(weights)==1 and abs(weights[0].weight-1)<=1e-6,'Original one-hot rigid ownership required')
                owner=names[obj.vertex_groups[weights[0].group].name];localowners[vi]=owner
                point=(np.linalg.inv(bind[owner])@conv@np.asarray((*v.co,1.)))[:3]
                q=tuple(round(x)for x in bind32[owner].inverted()@C@v.co);qs[vi]=q
                if tuple(round(float(x))for x in point)!=q:halves.append(dict(object=obj.name,vertex=vi,owner=owner))
                ids.append(dict(object=obj.name,vertex=vi,owner=owner,bone=profile['joints'][owner]['name']));owner_ids.append(owner);q64.append(point);qcanon.append(q)
            for face in obj.data.polygons:
                D.need(len(face.vertices)==3 and len({localowners[v]for v in face.vertices})==1,'Exact same-owner triangle identity required')
                source_faces[localowners[face.vertices[0]],tuple(sorted(qs[v]for v in face.vertices))]+=1
            objects.append((obj,used,start))
        D.need(len(ids)==12279 and len(geometry.tris)==4093 and source_faces==faces and halves==audit['actual_half_cell_identities'],
            'Full4093 face/12279 corner pairing and all six original Float32 half-cells required')
        owner_ids=np.asarray(owner_ids,int);q64=np.asarray(q64);qcanon=np.asarray(qcanon)
        groups={o:np.where(owner_ids==o)[0]for o in sorted(set(owner_ids.tolist()))}
        def world():return[conv@np.asarray(rig.matrix_world)@np.asarray(rig.pose.bones[j['name']].matrix)@rest[j['index']]@ci@bind[j['index']]for j in profile['joints']]
        def rigid(frames,points):
            values=np.empty((len(ids),3))
            for owner,index in groups.items():values[index]=transform(points[index],frames[owner])
            return values*size
        def skin():
            values=np.empty((len(ids),3));graph=bpy.context.evaluated_depsgraph_get()
            for obj,used,start in objects:
                evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh()
                try:
                    D.need(len(mesh.vertices)==len(obj.data.vertices),'Original evaluated topology required')
                    matrix=conv@np.asarray(evaluated.matrix_world)
                    values[start:start+len(used)]=[(matrix@np.asarray((*mesh.vertices[v].co,1.)))[:3]*size for v in used]
                finally:evaluated.to_mesh_clear()
            return values
        def minimum(points):
            i=int(np.argmin(points[:,1]));return dict(**ids[i],point=points[i].tolist(),minimum_world_y=float(points[i,1]),point_index=i)
        def region(points):
            return{side:dict(shin_minimum_world=float(points[groups[names['shin.'+side]],1].min()),
                whole_lower_leg_minimum_world=float(points[np.where(np.isin(owner_ids,[names[n+'.'+side]for n in('shin','ankle','foot')]))[0],1].min()),
                foot_owner_minimum_world=float(points[groups[names['foot.'+side]],1].min()))for side in 'LR'}
        S.I.sample(rig,bpy.data.actions[proof['animations']['IDLE']['action']],0);idle_z=float(rig.pose.bones['pelvis'].matrix.translation.z)
        guides=S.guide(rig,{b.name:b.matrix_basis.copy()for b in rig.pose.bones});length=min(g['leg_length_m']for g in guides.values())
        D.need(conv[1,2]>0 and np.array_equal(conv[1,:2],np.zeros(2)),'Actual source-Z/native-Y height transport required')
        arrays.update(owner_ids=owner_ids,source_local_float64=q64,canonical_int16=qcanon.astype(np.int16))
        result.update(source_sha256=SOURCE_SHA,author_sha256=AUTHOR_SHA,actual_negative_audit_sha256=AUDIT_SHA,
            units=dict(Size_applied_once=size,source_metres_to_native_height=float(conv[1,2]),
                floor_bound_world=-2.,diagnostic_target_world=-1.5,packing_reserve_world=.5,
                packing_reserve_source_m=.5/(size*float(conv[1,2]))),own_leg_m=length,
            fixed_original_solver_sha256=D.sha(ROOT/'scripts/zangief/crouch_pose.py'),
            new_knee_plane_angles_radians=[0.],
            previous_saved35_clearance_is_reference_only=True)
        construction={(r['slot'],r['tick']):r for r in author['source_integer_construction']}
        D.need(len(construction)==82,'Exact actual82 integer source construction rows required')
        def linear_record(slot,tick,field):
            lo=math.floor(tick);hi=math.ceil(tick);f=tick-lo
            def value(t):
                r=construction[slot,t]
                if r.get('exact_Idle'):return 0.
                return r['body_drop_envelope']if field=='dip'else r['reach']['lowering_source_m']
            return(1-f)*value(lo)+f*value(hi)
        samples=[(slot,t)for slot,r in D.MOTIONS.items()for t in sorted(set(range(r['duration']+1))|set(D.contacts(r)))]
        D.need(len(samples)==87 and sum(float(t).is_integer()for _,t in samples)==82,'Real82 integer poses plus five distinct fractional contacts')
        negative={(r['slot'],r['tick']):r for r in bad}
        result.update(poses=87,integer_poses=82,additional_fractional_contacts=5,trials_per_pose=3,total_trials=261,
            old216_negative_sha256=PRIOR_SHA,derived_drop_domains=domains,
            source_drop_is_new_recipe_not_a_change_to_original_extra_lowering_cap=True,
            direct_quarter_geometry_not_a_claim_of_new_Euler_Action_or_packet_interpolation=True)
        for index,(slot,tick)in enumerate(samples):
            S.I.sample(rig,bpy.data.actions[D.MOTIONS[slot]['action']],tick)
            baseline=R.capture(rig);sw=world();actual=skin();floating=rigid(sw,q64);rounded=rigid(sw,qcanon)
            packet=(D.STUDY/'animations'/(slot+'.bin')).read_bytes();packed=rigid(native_worlds(profile,decode_tracks(packet,26),tick),qcanon)
            total=float(np.linalg.norm(actual-packed,axis=1).max());floor=min(float(actual[:,1].min()),float(packed[:,1].min()))
            old=negative.get((slot,tick))
            if old:D.need(abs(total-old['TOTAL'])<=2e-5 and abs(floor-old['absolute_floor'])<=2e-5,'All eight actual source38 negative floor/TOTAL rows must reproduce')
            i=int(np.argmin(packed[:,1]));o=int(owner_ids[i])
            row=dict(slot=slot,tick=tick,saved_source_minimum=minimum(actual),original_packed_minimum=minimum(packed),
                original_TOTAL=total,source_rigid_world=float(np.linalg.norm(actual-floating,axis=1).max()),
                worst_packed_point_decomposition=dict(**ids[i],source=actual[i].tolist(),rigid=floating[i].tolist(),rounded=rounded[i].tolist(),packed=packed[i].tolist(),
                    canonical_int16=qcanon[i].astype(int).tolist(),grid_y=float(rounded[i,1]-floating[i,1]),codec_y=float(packed[i,1]-rounded[i,1]),
                    source_owner_world=sw[o].tolist()),source_boots=region(actual),packed_boots=region(packed),trials=[])
            result['rows'].append(row);save()
            feet={s:rig.pose.bones['foot.'+s].matrix.copy()for s in 'LR'};pelvis=rig.pose.bones['pelvis'];pelvis0=pelvis.matrix.copy();targets={};allowance=float('inf');reach={}
            for side in 'LR':
                upper,lower,foot=[rig.pose.bones[n+'.'+side]for n in('thigh','shin','foot')];head=upper.head.copy();target=foot.head.copy();axis=(target-head).normalized()
                pole=lower.head-head-axis*(lower.head-head).dot(axis)
                if tick in(0,D.MOTIONS[slot]['duration'])and pole.length<=1e-6:pole=guides[side]['pole'].copy()
                D.need(pole.length>1e-6,'Actual saved knee must define its own nondegenerate plane')
                g=dict(guides[side]);g.update(foot_target=target,foot_q=foot.matrix.to_quaternion(),axis=axis,pole=pole.normalized(),
                    upper_direction=(lower.head-head).normalized(),lower_direction=(target-lower.head).normalized(),upper_q=upper.matrix.to_quaternion(),lower_q=lower.matrix.to_quaternion())
                targets[side]=g;r=g['upper_length_m']+g['lower_length_m'];horizontal=(head.x-target.x)**2+(head.y-target.y)**2
                D.need(horizontal<r*r,'Exact unchanged two-leg vertical-reach domain required')
                cap=math.sqrt(r*r-horizontal)-(head.z-target.z);allowance=min(allowance,cap)
                reach[side]=dict(thigh_head_source_m=list(head),whole_foot_target_source_m=list(target),original_wholefoot_matrix=[list(v)for v in feet[side]],
                    original_fixed_lengths_source_m=[g['upper_length_m'],g['lower_length_m']],exact_upward_reach_allowance_m=cap)
            dip=linear_record(slot,tick,'dip');old_extra=linear_record(slot,tick,'lowering');old_drop=D.ACTING[slot]['drop']
            D.need(abs(float(pelvis0.translation.z)-(idle_z-old_drop*length*dip-old_extra))<=2e-5,
                'Actual source pelvis height must match its original LINEAR integer recipe/extra correction before deriving a new drop')
            row['recipe_transport']=dict(original_drop=old_drop,actual_linear_dip_envelope=dip,
                recorded_original_extra_lowering_source_m=old_extra,actual_source_pelvis_height=float(pelvis0.translation.z),
                expected_original_pelvis_height=idle_z-old_drop*length*dip-old_extra,
                unchanged_original_extra_correction_cap_source_m=.02*length,both_current_wholefeet=reach)
            for drop in domains[slot]['trial_drops']:
                R.restore(rig,baseline,str((slot,tick,drop)))
                # Undo the old correction, choose the NEW authored visual drop,
                # then recompute the one ORIGINAL bounded correction. Never
                # stack two .02 corrections or silently clip a solver failure.
                shift=(old_drop-drop)*length*dip+old_extra
                trial=dict(requested_authored_drop=drop,requested_pelvis_shift_before_original_correction_source_m=shift,
                    no_added_knee_plane_angle=True,solver_pass=False)
                if shift:
                    rotation=pelvis.rotation_euler.copy();scale=pelvis.scale.copy();pelvis.matrix=Matrix.Translation((0,0,shift))@pelvis.matrix
                    pelvis.rotation_euler=rotation;pelvis.scale=scale;bpy.context.view_layer.update()
                    D.need(tuple(pelvis.rotation_euler)==tuple(rotation)and tuple(pelvis.scale)==tuple(scale),'Visual dip reduction must retain pelvis rotation/scale exactly')
                D.need(error(pelvis.matrix,Matrix.Translation((0,0,shift))@pelvis0)<=2e-5 and pelvis.matrix.translation.z<=idle_z+2e-5,
                    'New authored dip only changes body pelvis height, never above Idle or horizontal placement')
                try:
                    legs=[]
                    if tick in(0,D.MOTIONS[slot]['duration']):
                        D.need(shift==0 and R.compare(R.capture(rig),baseline)['all26_exact'],'All six original exact Idle endpoints must remain all26-word exact')
                        correction=dict(lowering_source_m=0.,route='exact_original_Idle_endpoint_no_solver')
                    else:
                        correction=S.lower_for_reach(rig,targets,slot,tick,length)
                        for side in 'LR':
                            g=dict(targets[side]);axis=(g['foot_target']-rig.pose.bones['thigh.'+side].head).normalized();pole=g['axis'].rotation_difference(axis)@g['pole'];pole-=axis*pole.dot(axis)
                            D.need(pole.length>1e-6,'Finite saved-pose transported knee plane required');pole.normalize();g['goal_pole']=pole
                            legs.append(S.solve_leg(rig,side,g,1.))
                except ValueError as e:
                    if str(e)not in SOLVER_REJECTIONS:raise
                    trial['solver_rejection']=str(e);row['trials'].append(trial);continue
                other=max(error(b.matrix_basis,Matrix(baseline[b.name]['basis']))for b in rig.pose.bones if b.name not in MUTABLE)
                foot_errors={side:error(rig.pose.bones['foot.'+side].matrix,feet[side])for side in 'LR'}
                D.need(other==0. and max(foot_errors.values())<=2e-5,'Original other-local0/both-wholefoot2e-5 guards unchanged')
                posed=skin();floating_trial=rigid(world(),q64);rigid_error=float(np.linalg.norm(posed-floating_trial,axis=1).max())
                D.need(rigid_error<=.003,'Original full-cloud source rigid .003 bound unchanged')
                deviation=float(np.linalg.norm(posed-actual,axis=1).max())
                trial.update(solver_pass=True,original_solver_results=legs,source_minimum=minimum(posed),whole_boots=region(posed),
                    other_local_basis_error=other,both_wholefoot_matrix_errors=foot_errors,source_rigid_world=rigid_error,
                    source_cloud_change_from_saved_world=deviation,original_bounded_extra_correction=correction,
                    final_body_pelvis_height_source_m=float(pelvis.matrix.translation.z),
                    original_root_physics_and_all_upperbody_local_drive_exact=True,
                    source_floor_minus2=bool(float(posed[:,1].min())>=-2),source_floor_reserve_minus1point5=bool(float(posed[:,1].min())>=-1.5))
                row['trials'].append(trial)
                trial['whole_cloud_float64_sha256']=hashlib.sha256(posed.astype('>f8').tobytes()).hexdigest()
                if old or tick in(0,D.MOTIONS[slot]['duration']):arrays[f'row{index}_drop{drop}_source']=posed
            D.need(len(row['trials'])==3,'Exactly three source recipes; all rejected poses remain in result')
            for key,points in(('saved_source',actual),('saved_rigid',floating),('saved_rounded',rounded),('saved_packed',packed)):
                if old or tick in(0,D.MOTIONS[slot]['duration']):arrays[f'row{index}_{key}']=points
            R.restore(rig,baseline,str((slot,tick,'finish')));save()
        summaries=[]
        for slot,domain in domains.items():
            for drop in domain['trial_drops']:
                records=[dict(tick=r['tick'],**next(t for t in r['trials']if t['requested_authored_drop']==drop))for r in result['rows']if r['slot']==slot]
                valid=[r for r in records if r['solver_pass']]
                summaries.append(dict(slot=slot,drop=drop,poses=len(records),solver_rejections=[r for r in records if not r['solver_pass']],
                    minimum_source_floor_world=min((r['source_minimum']['minimum_world_y']for r in valid),default=None),
                    all_direct_integer_and_contact_source_floor_minus2=len(valid)==len(records)and all(r['source_floor_minus2']for r in valid),
                    all_direct_integer_and_contact_source_reserve_minus1point5=len(valid)==len(records)and all(r['source_floor_reserve_minus1point5']for r in valid),
                    maximum_original_extra_correction_source_m=max((r['original_bounded_extra_correction']['lowering_source_m']for r in valid),default=0.),
                    source_recipe_or_Action_chosen=False))
        D.need(len(result['rows'])==87 and sum(len(r['trials'])for r in result['rows'])==261 and S.actions()==action_before and
            S.I.digest(S.I.assets(rig))==assets and D.inventory(D.PACKAGE)==before and D.inventory(D.STUDY)==source_before,
            'All87/261 and original38 Actions/assets/source/current43/old35/30 packet identities required')
        frozen(ready);np.savez_compressed(out/'source-and-baseline-clouds.npz',**arrays);(out/'point-identity.json').write_bytes(D.encode(ids))
        result.update(diagnostic_completed=True,cloud_sha256=D.sha(out/'source-and-baseline-clouds.npz'),point_identity_sha256=D.sha(out/'point-identity.json'),
            all_original38_Actions_assets_source_and_packets_current43_unchanged=True,original_other0_foot2e5_solver_caps_floor_and_all_future_bounds_unchanged=True,
            per_clip_recipe_summaries=summaries,
            full_source_packet_interpolation_TOTAL_hurt_joins_visual_native_still_unaccepted=True,helper_sha256=D.sha(__file__))
        save()
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8');raise
if __name__=='__main__':main()
