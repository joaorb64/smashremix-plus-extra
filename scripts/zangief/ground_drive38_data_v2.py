"""Uninstalled three-clip acting subject on actual saved35; no old proof rebasing."""
from pathlib import Path
from scripts.zangief import ground_clearance_visual_data_v1 as PARENT

ROOT=PARENT.ROOT
PACKAGE=PARENT.PACKAGE
need,read,sha,encode,inventory=PARENT.need,PARENT.read,PARENT.sha,PARENT.encode,PARENT.OLD.inventory
STUDY=ROOT/'artifacts/zangief/ground-drive-source38-v2'
REASON=ROOT/'artifacts/zangief/ground-clearance-saved35-movies-v1/worker-full-visual-review-v1/review.json'
REASON_SHA='0a3d61ef6d64921d33d24027b8dedb7ad88c27b7b0897f48d2849497d8a4c65d'
WITNESS=ROOT/'artifacts/zangief/ground-drive-source38-reach-witness-v1/witness.json'
WITNESS_SHA='17cdc5e5ebd603efb2b192863bd559d24578fde3618b5b897f9700d76e7d8aae'
POSE_RECIPE='Loop body dip follows sin(tau*phase)^2; finite dip unchanged; maximum .12 own-leg unchanged'
BASE=PARENT.STUDY
SLOTS=('GROUND_DASH','GROUND_RUN','GROUND_BRAKE')
MOTIONS={s:{**PARENT.MOTIONS[s], 'action':PARENT.MOTIONS[s]['action']+'_DRIVE_STUDY_V2'} for s in SLOTS}
EXPECTED_INTEGERS=sum(r['duration']+1 for r in MOTIONS.values())
EXPECTED_QUARTERS=sum(4*r['duration']+1 for r in MOTIONS.values())
PREFIX_ROWS=18
PREFIX_HURT=198
PREFIX_JOINS=6
PREFIX_LOOPS=1

# Source acting defaults only. Distances are fractions of the measured own leg;
# positive authoring X rotation leans +Z toward the actor's forward -Y axis.
# No native speeds, inputs, attributes, topology or character scale changes.
ACTING={
 'GROUND_RUN':dict(stride=.34,lift=.13,drop=.12,pelvis_forward=.055,
     chest_pitch=.20,arm_swing=.55,arm_carry=.18,elbow_flex=.85,brace=False),
 'GROUND_DASH':dict(stride=.32,lift=.11,drop=.10,pelvis_forward=.075,
     chest_pitch=.25,arm_swing=.52,arm_carry=.22,elbow_flex=.75,brace=False),
 'GROUND_BRAKE':dict(stride=.22,lift=0.,drop=.10,pelvis_forward=-.065,
     chest_pitch=-.17,arm_swing=.12,arm_carry=.30,elbow_flex=.70,brace=True),
}


def envelope(slot,tick):
    return PARENT.OLD.envelope(slot,tick)


def step(slot,tick,side):
    import math
    row=MOTIONS[slot];acting=ACTING[slot];phase=tick/row['duration']
    env=1. if row['loop'] else envelope(slot,tick)
    if tick in (0,row['duration']):
        return dict(forward=0.,lift=0.,stance=True,yaw=0.)
    if acting['brace']:
        return dict(forward=-acting['stride']*math.sin(math.pi*phase)*(1 if side=='L'else-1),
                    lift=0.,stance=True,yaw=0.)
    wave=math.sin(math.tau*phase)*(1 if side=='L'else-1)
    return dict(forward=-acting['stride']*wave*env,
                lift=acting['lift']*max(0.,wave)**2*env,
                stance=wave<=1e-9 or env<1e-12,yaw=0.)


def contacts(row):
    return sorted({0,1,row['duration']/4,row['duration']/2,3*row['duration']/4,row['duration']})


def require_parent():
    witness=read(WITNESS)
    need(sha(WITNESS)==WITNESS_SHA and witness['measurement_completed'] and
         witness['original_rejection_reproduced'] and not witness['source_saved'] and
         not witness['packet_saved'] and not witness['native_executed'] and
         (witness['first_failure']['slot'],witness['first_failure']['tick'])==('GROUND_RUN',3) and
         witness['all35_Actions_and_assets_unchanged'] and
         witness['original_solver_bounds_and_results_unchanged'],
         'Actual unchanged-cap V1 Run3 rejection required before this distinct source recipe')
    author=PARENT.require_study(BASE,PARENT.AUTHOR_SHA)
    reason=read(REASON)
    need(sha(REASON)==REASON_SHA and reason['actual_source35_sha256']==PARENT.SOURCE_SHA and
         reason['all28_movies56_complete_boards_and_full_timelines_verified'] and
         reason['structural_visual_preservation_pass'] and not reason['whole7_acting_visual_pass'] and
         set(reason['recommended_next_source_refinement'])==set(SLOTS),
         'Actual complete saved35 acting review is required; no whole-seven visual pass')
    need((EXPECTED_INTEGERS,EXPECTED_QUARTERS)==(82,319),'Exact three unchanged clock domains')
    return author


def require_study(study,author_sha):
    study=Path(study).resolve();require_parent();path=study/'authoring.json';a=read(path)
    need(study==STUDY.resolve() and len(author_sha)==64 and sha(path)==author_sha and a['pass_all'] and
         a['schema']=='zangief-source38-three-acting-variants-v2' and
         sha(a['candidate'])==a['candidate_sha256'] and a['base_source35_sha256']==PARENT.SOURCE_SHA and
         (a['actual_source_Actions'],a['active_packet_count'])==(38,30) and
         len(a['preserved35_actions'])==35 and len(a['appended3_actions'])==3 and
         a['all38_actions']=={**a['preserved35_actions'],**a['appended3_actions']} and
         a['preserved35_actions']==read(BASE/'authoring.json')['all35_actions'] and
         a['motions']==MOTIONS and a['acting_defaults']==ACTING and
         a['loop_pelvis_drop_recipe']==POSE_RECIPE and a['actual_V1_failure_witness_sha256']==WITNESS_SHA and
         a['parent_visual_review_sha256']==REASON_SHA and
         a['helper_sha256']==sha(ROOT/'scripts/zangief/author_ground_drive38_v2.py') and
         a['scene_helper_sha256']==sha(ROOT/'scripts/zangief/ground_drive38_scene_v2.py') and
         a['data_helper_sha256']==sha(__file__) and inventory(PACKAGE)==a['canonical43_RAW'],
         'Actual38 save/readback, original35/30 packet subjects and exact producers required')
    for slot,row in a['new_animation_reports'].items():
        need(sha(study/'animations'/(slot+'.bin'))==row['sha256'],'New matched byte subject changed: '+slot)
    for slot,h in a['parent_active7_packet_sha256'].items():
        need(sha(study/'parent-active7'/(slot+'.bin'))==h==PARENT.PACKET_SHA[slot],
             'Historical saved35 packet archive changed: '+slot)
        if slot not in SLOTS:
            need(sha(study/'animations'/(slot+'.bin'))==h,'Unchanged walk/Turn active packet changed: '+slot)
    for slot,row in a['protected23_exports'].items():
        need(sha(study/'animations'/(slot+'.bin'))==row['sha256']==
             sha(PARENT.OLD.EXPORT/'animations'/(slot+'.bin')),'Protected23 output changed: '+slot)
    need(len(a['protected23_exports'])==23 and
         {p.stem for p in (study/'animations').glob('*.bin')}==set(a['protected23_exports'])|set(PARENT.MOTIONS),
         'Exactly30 active study packets; no inferred installed fighter-file count')
    for name in ('main.bin','character.bin','moves_data.asm','tilt_data.asm','jab_data.asm'):
        need((study/name).read_bytes()==(PARENT.OLD.EXPORT/name).read_bytes(),
             'Own source23 Main/model/commands must remain byte exact: '+name)
    return a


def require_prefix(study,author_sha,path):
    a=require_study(study,author_sha);audit=read(path)
    need(audit['schema']=='zangief-source38-three-acting-contact-prefix18-v2' and audit['pass_all'] and
         not audit['violations'] and audit['source_sha256']==a['candidate_sha256'] and
         audit['authoring_sha256']==author_sha and
         audit['helper_sha256']==sha(ROOT/'scripts/zangief/audit_ground_drive38_prefix18_v2.py') and
         (audit['quarter_rows'],audit['hurt_rows_count'],audit['join_rows'])==(18,198,6) and
         len(audit['quarters'])==len({(r['slot'],r['tick'])for r in audit['quarters']})==18 and
         len(audit['loop_endpoints'])==1 and audit['previous_adjacent_quarter_basis_controls']==15 and
         not audit['full319_and1347_accepted'] and audit['selected_contact_prefix_only'] and
         audit['matched_active3_packet_sha256']=={s:r['sha256']for s,r in a['new_animation_reports'].items()} and
         audit['maximum_TOTAL']<=2 and audit['maximum_motion']<=2,
         'Actual same-source18-contact/198-hurt prefix before complete3 movies; no full319/1347 credit')
    return a,audit
