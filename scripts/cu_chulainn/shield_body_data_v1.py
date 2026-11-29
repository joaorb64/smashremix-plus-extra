"""Fresh shield body posing;72/88 remain unbound comparison timings."""
from pathlib import Path
from scripts.cu_chulainn.shield_study_data_v1 import (ROOT,PACKAGE,SOURCE,REPEAT_SHA256,
    QUALIFIED_SHA256,baseline,read,sha,need,STUDY as ORIGINAL)

REFERENCE=ROOT/'artifacts/cu_chulainn/shield-study-20261129/body-preparation-v1/reference-inputs.json'
REFERENCE_SHA='b7625981911b304b9399ebc38c008e42b53454bc1e7437e1aff92471483362ba'
VISUAL=ROOT/'artifacts/cu_chulainn/root-shield-timing2-full-visual-review-v1/review.json'
VISUAL_SHA='b78943da49cc1c0f7e2e47b2eb859eec9bcb3d606d248248325b36dff7d6f464'
ALLOWED_POSE_BONES={'pelvis','spine','neck','upper_arm.L','forearm.L','upper_arm.R','forearm.R',
                    'thigh.L','shin.L','foot.L','thigh.R','shin.R','foot.R'}
ADDITIONAL_BODY_CHANNELS=sorted(ALLOWED_POSE_BONES-{'upper_arm.L','forearm.L'})
BODY_CHOICE='Own pelvis descriptor1/engine5 vertical body dip and rotation, torso/neck/right-arm counter-motion, measured own-leg rotations to hold both original foot frames. Immutable root0/engine4, hidden TopN/TransN, FP velocity and physics unchanged.'
STUDY={}
for old,row in ORIGINAL.items():
    slot=old.replace('_STUDY','_BODY_STUDY')
    STUDY[slot]=dict(action=row['action'].replace('_STUDY','_BODY_STUDY'),duration=row['duration']*2,
        knots=[(t*2,*v)for t,*v in row['knots']],markers={k:t*2 for k,t in row['markers'].items()},
        design='Supported anticipation, hip/torso shield sweep and follow-through; unbound72/88 comparison only')
# time,pelvis yaw,spine yaw,spine pitch,body dip fraction,right-arm counter yaw
STUDY['SHIELD_COMPACT_BODY_STUDY']['body_knots']=[
    (0,0,0,0,0,0),(12,-.055,-.11,-.035,.010,.025),
    (24,.075,.17,.075,.025,-.045),(38,-.08,-.19,.065,.027,.045),
    (52,-.025,-.065,.025,.012,.015),(72,0,0,0,0,0)]
STUDY['SHIELD_WIDE_BODY_STUDY']['body_knots']=[
    (0,0,0,0,0,0),(16,-.08,-.15,-.045,.012,.035),
    (32,.11,.23,.105,.032,-.065),(48,-.115,-.25,.085,.034,.065),
    (68,-.035,-.08,.030,.014,.020),(88,0,0,0,0,0)]
QUARTERS=sum(r['duration']*4+1 for r in STUDY.values())
INTEGER_FRAMES=sum(r['duration']+1 for r in STUDY.values())


def reference_inventory():
    need(sha(REFERENCE)==REFERENCE_SHA and sha(VISUAL)==VISUAL_SHA,'Exact rejected/timing reference and visual review required')
    r=read(VISUAL)
    need(r['source_packed_pose_and_equipment_continuity']and r['pose_refinement_next']and
         r['readability_and_gameplay_promotion']is False and r['timing72_88_is_unbound_proposal_not_chosen_gameplay'],
         'Actual review authorizes body-pose refinement, not promotion')
    files=read(REFERENCE)
    need(all(sha(ROOT/n)==h for n,h in files.items()),'An original29/31 study/candidate/packet/audit/movie changed')
    return files


def require_mapping(profile):
    a,b=profile['joints'][:2]
    need((a['index'],a['name'],a['parent'],a['engine_id'])==(0,'root',None,4)and
         (b['index'],b['name'],b['parent'],b['engine_id'])==(1,'pelvis',0,5)and
         profile['authoring']['translation_joints']==[1]and 0 in profile['authoring']['immutable_joints']and
         profile['engine']['topn_owned_by_gameplay']and profile['engine']['common_start']==4,
         'Actual own visual pelvis5 must be distinct from root4 and gameplay TopN/TransN')


def verify_author(study,source_sha,author_sha):
    study=Path(study);r=read(study/'authoring.json');raw,actions=baseline()
    need(len(source_sha)==len(author_sha)==64 and sha(study/'authoring.json')==author_sha and
         r['schema']=='cu-source-only-supported-shield-body-author-v1'and r['pass_all']and not r['installed']and
         r['candidate_sha256']==source_sha==sha(r['candidate'])and
         r['actual_old_Action_count']==27 and r['actual_total_source_Action_count']==29 and
         r['no_gameplay_binding_or_physics_choice']and r['old27_actions']==actions and r['baseline42_RAW']==raw and
         r['rejected_reference_RAW']==reference_inventory()and r['cause_visual_review_sha256']==VISUAL_SHA and
         r['declared_body_pose_choice']==BODY_CHOICE and r['additional_body_pose_channels']==ADDITIONAL_BODY_CHANNELS,
         'Actual saved fresh29/two supported-body takes preserving27/16/42 and all rejected references required')
    need(set(r['new_animation_reports'])==set(STUDY),'Both fresh body takes required')
    for slot,row in STUDY.items():
        q=r['new_animation_reports'][slot]
        need(q['report']['duration_ticks']==row['duration']and q['report']['loop']is False and
             sha(study/'animations'/(slot+'.bin'))==q['sha256'],'Exact finite72/88 body-study packets required')
    return r
