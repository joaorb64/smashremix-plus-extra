"""Seven unbound original in-place studies; native movement stays engine-owned."""
import hashlib
import json
import math
from pathlib import Path

ROOT=Path.cwd().resolve()
PACKAGE=ROOT/'extra_characters/Achilles'
SOURCE='ac8b66db2a749dcc018a038fb29b869d4456e95d49602a503f05e82c266aae9c'
MOTIONS={
    'GROUND_WALK_SLOW':dict(duration=85,loop=True,stride=.035,lift=.020),
    'GROUND_WALK_MIDDLE':dict(duration=95,loop=True,stride=.045,lift=.027),
    'GROUND_WALK_FAST':dict(duration=64,loop=True,stride=.055,lift=.035),
    'GROUND_DASH':dict(duration=16,loop=False,stride=.060,lift=.035),
    'GROUND_RUN':dict(duration=32,loop=True,stride=.065,lift=.040),
    'GROUND_BRAKE':dict(duration=20,loop=False,stride=.030,lift=.015),
    'GROUND_TURN':dict(duration=16,loop=False,stride=.012,lift=.012),
}
PROPS={'Achilles_original_right_spear_shaft':{10,11,12},
       'Achilles_original_leaf_spearhead':{10,11,12},
       'Achilles_original_left_round_shield':{4,5,6}}
EXPECTED_QUARTERS=sum(r['duration']*4+1 for r in MOTIONS.values())
EXPECTED_INTEGER_LABELS=sum(r['duration']+1 for r in MOTIONS.values())


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True).encode()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def need(ok,message):
    if not ok:raise ValueError(message)
def inventory():return{p.relative_to(PACKAGE).as_posix():sha(p)for p in sorted(PACKAGE.rglob('*'))if p.is_file()}
def swing(slot,tick,side):
    row=MOTIONS[slot];phase=tick/row['duration'];wave=math.sin(math.tau*phase)*(1 if side=='L'else-1)
    envelope=1. if row['loop']else math.sin(math.pi*phase)**2
    if tick==0 or tick==row['duration']:wave=0.
    return dict(forward=-row['stride']*wave*envelope,
                lift=row['lift']*max(0.,wave)**2*envelope,
                stance=wave<=1e-9 or envelope<1e-12)
def require_study(study,author_sha,audit_sha=None):
    study=Path(study).resolve();need(len(author_sha)==64 and sha(study/'authoring.json')==author_sha,'Actual author receipt SHA required')
    a=read(study/'authoring.json');need(a['pass_all']and a['base_source_sha256']==SOURCE and a['unbound_source_study']and
        a['old44_Actions_exact']and a['protected43_packets_exact']and a['saved_readback_verified']and
        sha(study/'achilles-ground-study.blend')==a['candidate_sha256'],'Actual saved51-Action study/protected43 required')
    need(inventory()==a['complete_package_RAW_before'],'Protected current86 source/model/profile/pixels changed')
    if audit_sha is not None:
        need(len(audit_sha)==64 and sha(study/'source-packed-audit.json')==audit_sha,'Actual strict audit SHA required')
        q=read(study/'source-packed-audit.json');need(q['pass_all']and q['candidate_sha256']==a['candidate_sha256']and
            q['author_sha256']==author_sha and q['quarter_poses']==EXPECTED_QUARTERS,'Actual complete strict quarter audit required')
    return a
