"""Unbound defensive source33, four append-only variants, unchanged native timing."""
import hashlib,json
from pathlib import Path
from copy import deepcopy
from scripts.rodman.crouch_motion_data import SOURCE25,BASE,AUTHOR25,AUDIT524,CONTRACT,LEG_DOMAIN,smooth,crouch_weight,hand_weight,JOINS
from scripts.rodman.crouch_motion_data import TAKES as ORIGINAL_TAKES
TAKES=deepcopy(ORIGINAL_TAKES)
for slot,row in TAKES.items():row['action']=row['action'].replace('_OWN_V1','_DEFENSIVE_NECK_V3')
PARENT='artifacts/rodman/crouch-motion-20261128/source29-v2'
SOURCE29='20620a5249e8a88569b0b4fb417c951f605369ee1fe7a3bea5fb100450948161'
AUTHOR29='2f272cc22bb627a26709515dd7f0038fb1822fe417e4a5dc94c61eb50c550183'
STRICT840='f328b96897f251a6fd1c8743a000fa659fd01082aa1c379b181aef2a2b0fb9e1'
VISUAL29='4716f031d2d6fe31dc61c36ed02dea1e20f42d966237e1a47360ccb8bb0dd6da'
EXPORT20='eb65818071467303b4ef91887fbe5cc730d9f07e657cbc10fe6cd034883eda49'
PROOF20='bfd936c0ce094f9b90d29d6125456e7553bdec8c8c3f9e981e8fb67a1ed8ae62'
PREFIX={'CROUCH_DOWN':[0,4,8],'CROUCH_WAIT':[0],'CROUCH_UP':[0,5,10],
        'DOWN_TILT':[0,1,5,8,9.75,10,10.25,12,14,14.25,20,30,31]}
BODY_DOMAIN={'spine','neck','upper_arm.L','forearm.L','upper_arm.R','forearm.R'}
def changed(slot):return LEG_DOMAIN|BODY_DOMAIN
def contacts(row):return PREFIX[next(s for s,r in TAKES.items()if r['action']==row['action'])]
# Reversible body-pose choices, not physics or a gameplay timing decision.
KNEE_FLEX_DEGREES=82.
ACTIVE_EXTRA_KNEE_DEGREES=4.
MAX_PELVIS_LOWER_FRACTION=.30
PELVIS_PITCH_DEGREES=10.
SPINE_EXTRA_DEGREES=4.
ACTIVE_EXTRA_PITCH_DEGREES=4.
HEAD_COUNTER_DEGREES=8.
def guard_readiness(path):
    root=next(p for p in Path(__file__).resolve().parents if(p/'Pipfile').is_file())
    ready=json.loads(Path(path).read_bytes())
    if ready['schema']!='rodman-artifact-only-defensive-source33-neck-local-preparation-v2' or not ready['prepared_only']:raise ValueError('Exact named defensive study preparation required')
    for key in ('helper_sha256','actual_input_RAW_sha256'):
        for name,wanted in ready[key].items():
            p=(root/name).resolve()
            if not p.is_relative_to(root)or hashlib.sha256(p.read_bytes()).hexdigest()!=wanted:raise ValueError('Frozen defensive study input changed: '+name)
    subject=ready['actual_parent_numeric_negative'];path=root/subject['path'];negative=json.loads(path.read_bytes())
    if hashlib.sha256(path.read_bytes()).hexdigest()!=subject['sha256']or not negative['prefix_completed']or negative['pass_all']or (negative['quarter_rows'],negative['hurt_rows_count'],negative['join_rows'])!=(20,220,9)or len(negative['violations'])!=18 or any(r['kind']!='hurt_region'or r['engine_joint']!=12 for r in negative['violations']):raise ValueError('Actual completed20/220/9 with18 head-region-only negatives required; no unrelated cause may be normalized')
    return ready
