"""Fresh reversible body-pose/stride study; timing and gameplay root stay owned."""
import math
from pathlib import Path
from scripts.achilles.ground_study_data_v1 import ROOT, PACKAGE, SOURCE, PROPS, sha, digest, read, need, inventory

REFERENCE=ROOT/'artifacts/achilles/ground-study-source-v1'
REFERENCE_PINS={
 'authoring.json':'64317386d510f4deb5397f3f7fc56712a68dfe82fea49984c0465b62f92e29ca',
 'achilles-ground-study.blend':'d8332ee409e147ba08758f3fad76bf3877e56a98963ce822aca23aa72457f430',
 'source-packed-audit.json':'555d02f64457f79d93d11609dccca6c2fe5b2d5eb1c18377f2f260fb1e631fc6',
 'encoded-v1/encoding.json':'1701de00560ca0894310c16d0dc491b5ae44a3a43f208fe5f9f100b76a827f16',
 'encoded-v1/worker-full-ground-visual-review-v1.json':'64e52c85b8e3a34ec070a0341eabb7de1233a9a7cdefe6df533b191ac2e99e17',
}
# Distances are fractions of the measured own thigh->shin->foot length.
# These are unbound pose defaults, never velocity, damage, slot or physics data.
MOTIONS={
 'GROUND_WALK_SLOW':dict(duration=85,loop=True,stride=.10,lift=.045,drop=.020,lean=.035,arm=.055),
 'GROUND_WALK_MIDDLE':dict(duration=95,loop=True,stride=.14,lift=.065,drop=.035,lean=.055,arm=.075),
 'GROUND_WALK_FAST':dict(duration=64,loop=True,stride=.18,lift=.085,drop=.050,lean=.085,arm=.095),
 'GROUND_DASH':dict(duration=16,loop=False,stride=.22,lift=.11,drop=.070,lean=.24,arm=.14),
 'GROUND_RUN':dict(duration=32,loop=True,stride=.22,lift=.11,drop=.070,lean=.18,arm=.14),
 'GROUND_BRAKE':dict(duration=20,loop=False,stride=.12,lift=0.,drop=.045,lean=-.13,arm=.055),
 'GROUND_TURN':dict(duration=16,loop=False,stride=.025,lift=.020,drop=.025,lean=.035,arm=.045),
}
EXPECTED_QUARTERS=sum(r['duration']*4+1 for r in MOTIONS.values())
EXPECTED_INTEGER_LABELS=sum(r['duration']+1 for r in MOTIONS.values())
BODY_POSE_CHOICE='Authored pelvis descriptor1/engine5 translation and rotation; no root0/engine4, hidden TopN/TransN, FP velocity, profile or physics edits.'


def envelope(slot,tick):
    r=MOTIONS[slot]
    return math.sin(math.pi*tick/r['duration'])**2


def swing(slot,tick,side):
    r=MOTIONS[slot];phase=tick/r['duration'];env=1. if r['loop']else envelope(slot,tick)
    wave=math.sin(math.tau*phase)*(1 if side=='L'else-1)
    if tick==0 or tick==r['duration']:wave=0.
    if slot=='GROUND_BRAKE':
        return dict(forward=-r['stride']*math.sin(math.pi*phase)*(1 if side=='L'else-1),lift=0.,stance=True,ankle=0.,yaw=0.)
    if slot=='GROUND_TURN':
        return dict(forward=(-r['stride'] if side=='R'else 0.)*envelope(slot,tick),
                    lift=(r['lift'] if side=='R'else 0.)*envelope(slot,tick),
                    stance=side=='L'or env<1e-12,ankle=0.,yaw=(.08 if side=='R'else-.035)*envelope(slot,tick))
    return dict(forward=-r['stride']*wave*env,lift=r['lift']*max(0.,wave)**2*env,
                stance=wave<=1e-9 or env<1e-12,ankle=.16*max(0.,wave)*env,yaw=0.)


def require_mapping(profile):
    a,b=profile['joints'][:2]
    need((a['index'],a['name'],a['parent'],a['engine_id'])==(0,'root',None,4)and
         (b['index'],b['name'],b['parent'],b['engine_id'])==(1,'pelvis',0,5)and
         profile['authoring']['translation_joints']==[1]and 0 in profile['authoring']['immutable_joints']and
         profile['engine']['common_start']==4 and profile['engine']['topn_owned_by_gameplay'],
         'Actual own pelvis5 must stay distinct from immutable root4 and gameplay TopN/TransN')


def reference_inventory():
    for n,h in REFERENCE_PINS.items():need(sha(REFERENCE/n)==h,'Rejected reference changed: '+n)
    enc=read(REFERENCE/'encoded-v1/encoding.json');paths={REFERENCE/n for n in REFERENCE_PINS}
    old=read(REFERENCE/'authoring.json')
    packets={n:r['sha256'] for n,r in old['protected43_exports'].items()}
    packets.update({n:r['sha256'] for n,r in old['actions'].items()})
    actual={p.stem:p for p in (REFERENCE/'animations').glob('*.bin')}
    need(len(packets)==50 and set(actual)==set(packets),'Preserve exact50 rejected/reference packet names')
    for n,p in actual.items():need(sha(p)==packets[n],'Rejected packet changed: '+n);paths.add(p)
    for r in enc['boards']:paths.add(Path(r['image']));need(sha(r['image'])==r['sha256'],'Reference board changed')
    for r in enc['movies']:paths.add(Path(r['gif']));need(sha(r['gif'])==r['sha256'],'Reference movie changed')
    for r in enc['inputs']:
        p=Path(r['path']);paths.add(p);need(sha(p)==r['sha256'],'Reference frame manifest changed')
        for row in read(p)['records']:
            image=Path(row['image']);h=row.get('image_sha256',row.get('sha256'))
            need(sha(image)==h,'Reference RAW image changed');paths.add(image)
    return {str(p.resolve()):sha(p)for p in sorted(paths)}


def require_study(study,author_sha,audit_sha=None):
    study=Path(study).resolve();need(len(author_sha)==64 and sha(study/'authoring.json')==author_sha,'Actual fresh author SHA required')
    a=read(study/'authoring.json')
    need(a['schema']=='achilles-unbound-ground-source-refinement-v2'and a['pass_all']and a['base_source_sha256']==SOURCE and
         a['old44_Actions_exact']and a['protected43_packets_exact']and a['saved_readback_verified']and
         a['unbound_source_study']and sha(study/'achilles-ground-study.blend')==a['candidate_sha256']and
         a['rejected_reference_RAW']==reference_inventory(),'Actual fresh51 source/readback plus immutable rejected study required')
    need(inventory()==a['complete_package_RAW_before'],'Protected current86 changed')
    if audit_sha is not None:
        need(len(audit_sha)==64 and sha(study/'source-packed-audit.json')==audit_sha,'Actual fresh strict SHA required')
        q=read(study/'source-packed-audit.json');need(q['schema']=='achilles-unbound-ground-source-packed-refinement-v3'and
             q['pass_all']and q['candidate_sha256']==a['candidate_sha256']and q['author_sha256']==author_sha and
             q['quarter_poses']==EXPECTED_QUARTERS,'Actual full unchanged-bound1319 required')
    return a
