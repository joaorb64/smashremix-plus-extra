"""Unbound seven-motion study on the actual reviewed23-Action Zangief source."""
import hashlib,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
PACKAGE=ROOT/'extra_characters/Zangief'
SEED=ROOT/'artifacts/zangief/jabs-20261128/source-v4'
EXPORT=SEED/'source-export-v1'
DONOR=ROOT/'artifacts/zangief/exports/20261128-080155-500188/donor'
SOURCE='da2a412e1c486095fe2e90697f70aa50626256820e960fdbf7b7b71ab067f802'
AUTHOR='ed6d5fc7f923b4c6e4c73eaba94f8dcb928e75b2d8ca8754ac73f185bd87bfaa'
STRICT522='9418bdd01ff561eca4fa2a1aec146ee033a0b24598e2d914ea267436a5caf86c'
VISUAL='e1e8b05317bb52a4222d4d0069018ee126e588b1ad892285507e11a0ef8c34b8'
SOURCE_EXPORT='1f209a3f290fba298632ebbe0c1495b91e692fca0ddd7cfc7811b6d30e085975'
HEADERS=ROOT/'artifacts/zangief/ground-motion-preparation-v1/actual-ground-headers.json'
HEADERS_SHA='814bf7aac33eee1596068f0cdb149f3e4454077017e6f22a64c582b19112513b'
GROUND_AUDIT=ROOT/'artifacts/zangief/tilts-20261127/tilt-source-v2/audit-v1/source-native-tilt-audit.json'
GROUND_AUDIT_SHA='a5cf0140bffdd8f999d035eb4fb9c984119b9f272f50c67e473a2d7b43a9eb54'
# Durations are the actual current ground resource headers, retained only as
# reversible source defaults; native input/velocity/animation rate is unbound.
# Distances are fractions of the measured own thigh->shin->whole-foot length.
MOTIONS={
 'GROUND_WALK_SLOW':dict(duration=85,loop=True,stride=.08,lift=.035,drop=.018,lean=.035,arm=.045),
 'GROUND_WALK_MIDDLE':dict(duration=95,loop=True,stride=.12,lift=.045,drop=.025,lean=.045,arm=.060),
 'GROUND_WALK_FAST':dict(duration=64,loop=True,stride=.15,lift=.060,drop=.035,lean=.065,arm=.075),
 'GROUND_DASH':dict(duration=29,loop=False,stride=.18,lift=.070,drop=.040,lean=.12,arm=.095),
 'GROUND_RUN':dict(duration=20,loop=True,stride=.21,lift=.080,drop=.050,lean=.10,arm=.10),
 'GROUND_BRAKE':dict(duration=30,loop=False,stride=.09,lift=0.,drop=.030,lean=-.08,arm=.045),
 'GROUND_TURN':dict(duration=12,loop=False,stride=.025,lift=.018,drop=.018,lean=.025,arm=.035),
}
for slot,row in MOTIONS.items():row['action']='ZANGIEF_'+slot
EXPECTED_QUARTERS=sum(r['duration']*4+1 for r in MOTIONS.values())
EXPECTED_INTEGERS=sum(r['duration']+1 for r in MOTIONS.values())
CHANGED={'pelvis','spine','head','upper_arm.L','upper_arm.R','forearm.L','forearm.R',
    'thigh.L','thigh.R','shin.L','shin.R','foot.L','foot.R'}


def need(ok,message):
    if not ok:raise ValueError(message)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())
def encode(x):return(json.dumps(x,indent=2,allow_nan=False)+'\n').encode()
def inventory(p):return{q.relative_to(p).as_posix():sha(q)for q in sorted(Path(p).rglob('*'))if q.is_file()}
def envelope(slot,tick):
    r=MOTIONS[slot];return math.sin(math.pi*tick/r['duration'])**2
def contacts(row):return sorted({0,1,row['duration']/4,row['duration']/2,3*row['duration']/4,row['duration']})


def step(slot,tick,side):
    r=MOTIONS[slot];phase=tick/r['duration'];env=1. if r['loop']else envelope(slot,tick)
    wave=math.sin(math.tau*phase)*(1 if side=='L'else-1)
    if tick in(0,r['duration']):wave=0.
    if slot=='GROUND_BRAKE':return dict(forward=-r['stride']*math.sin(math.pi*phase)*(1 if side=='L'else-1),lift=0.,stance=True,yaw=0.)
    if slot=='GROUND_TURN':return dict(forward=(-r['stride']if side=='R'else 0.)*env,
        lift=(r['lift']if side=='R'else 0.)*env,stance=side=='L'or env<1e-12,yaw=(.08 if side=='R'else-.025)*env)
    return dict(forward=-r['stride']*wave*env,lift=r['lift']*max(0.,wave)**2*env,stance=wave<=1e-9 or env<1e-12,yaw=0.)


def require_mapping(profile):
    need((profile['joints'][0]['name'],profile['joints'][0]['engine_id'])==('root',4)and
        (profile['joints'][1]['name'],profile['joints'][1]['engine_id'])==('pelvis',5)and
        profile['authoring']['translation_joints']==[1]and profile['engine']['topn_owned_by_gameplay'],
        'Body pelvis descriptor1/game5 is distinct from immutable root0/game4 and gameplay TopN/TransN/game1')


def base():
    paths={SEED/'authoring.json':AUTHOR,SEED/'audit-v1/source-native-punch-audit.json':STRICT522,
        SEED/'root-full-punch-visual-review-v1.json':VISUAL,EXPORT/'punch-export.json':SOURCE_EXPORT,HEADERS:HEADERS_SHA,
        GROUND_AUDIT:GROUND_AUDIT_SHA}
    need(all(sha(p)==h for p,h in paths.items()),'Actual accepted23/strict522/full316 visual/source23 export/header subjects changed')
    author,export,proof=read(SEED/'authoring.json'),read(EXPORT/'punch-export.json'),read(EXPORT/'punch-proof-base.json')
    need(author['pass_all']and sha(author['candidate'])==SOURCE and export['pass_all']and export['source_sha256']==SOURCE and
        (export['source_Actions'],export['native_clips'])==(23,23)and proof['all23_Actions']=={**author['preserved17_actions'],**author['new6_actions']}and
        inventory(PACKAGE)==author['canonical43_RAW']==export['current_inputs_RAW'],
        'Canonical qualified43 and actual full accepted23 source are distinct required subjects')
    need(len(proof['animations'])==23 and all(sha(EXPORT/n)==r['sha256']for n,r in export['files'].items()),
        'Actual29 source export outputs/all23 packets changed')
    return author,export,proof


def require_study(study,author_sha):
    a=read(Path(study)/'authoring.json')
    need(len(author_sha)==64 and sha(Path(study)/'authoring.json')==author_sha and a['pass_all']and
        a['schema']=='zangief-source23-original-ground7-v1'and a['base_source_sha256']==SOURCE and
        a['actual_source_Actions']==30 and a['protected23_save_reload_reexports_exact']and sha(a['candidate'])==a['candidate_sha256'],
        'Actual completed fresh source30 author/readback required before audit or preview')
    need(a['data_sha256']==sha(__file__)and a['scene_helper_sha256']==sha(ROOT/'scripts/zangief/ground_motion_scene_v1.py')and
        a['helper_sha256']==sha(ROOT/'scripts/zangief/author_ground_motion_v1.py')and len(a['preserved23_actions'])==23 and
        len(a['new7_actions'])==7 and set(a['new_animation_reports'])==set(MOTIONS),
        'Actual author must use the same declared source/clock/leg construction helpers')
    base();return a
