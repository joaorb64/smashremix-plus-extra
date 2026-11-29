"""Matched x2 source-motion contract; original1x helpers remain unchanged."""
import json
from pathlib import Path
import numpy as np

from scripts.dragonite import motion_support as S
from scripts.dragonite import motion_data as ORIGINAL
from scripts.dragonite import native_model_data_v1 as D

ROOT = Path(__file__).resolve().parents[2]
ACTUAL_X2_CANDIDATE_SHA256 = 'd17da1ebcc9c83e87879431a7808636074cd7634c31342df0cc0abbddeb267a2'
ACTUAL_X2_NATIVE785_SHA256 = 'de2e9c421b5816d96e4a58f764bb6f99195fba8baed95cd269363562cd1b1c37'
ACTUAL_X2_VIEWS_SHA256 = '8e5ad1d4dc124674382625b87e3179d4b2f39caf71f6b9ff9c949f2fd2bae0d2'
ACTUAL_ROOT_X2_VIEWS_REVIEW_SHA256 = 'c5944d324e919528864cdb389ad5de1f8ebd6221e1cf78f46cd5981dbaf9f163'
ACTUAL_X2_SOURCE_AUTHOR_SHA256 = 'a01b732119cfdffe9d01c5e22ad54cb4ea2f1e687faa4f40699b3ade51bcf6f3'
ACTUAL_X2_SOURCE578_SHA256 = None

CLIPS = {'IDLE':dict(action='DRAGONITE_IDLE_X2_V1',duration=96,loop=True),
         'WALK':dict(action='DRAGONITE_WALK_X2_V1',duration=48,loop=True)}
FACTOR, DEFAULT_SIZE, STRIDE, LIFT = 2., 1.25, 48., 16.


def require_frozen(readiness):
    ready = D.read(readiness)
    D.need(all(D.sha(ROOT/k) == h for k,h in ready['helper_sha256'].items()) and
           all(D.sha(k) == h for k,h in ready['actual_input_RAW_sha256'].items()),'Frozen x2 motion helpers/inputs changed')
    return ready


def require_neutral(candidate, native_audit, views, root_review):
    paths = ((candidate/'neutral-bind-candidate.json',ACTUAL_X2_CANDIDATE_SHA256),
             (native_audit,ACTUAL_X2_NATIVE785_SHA256),(views,ACTUAL_X2_VIEWS_SHA256),
             (root_review,ACTUAL_ROOT_X2_VIEWS_REVIEW_SHA256))
    D.need(all(pin is not None and D.sha(path) == pin for path,pin in paths),
           'Literal actual same-candidate neutral/native785/eight views/root review pins required')
    proof,audit,visual = D.read(paths[0][0]),D.read(native_audit),D.read(views)
    D.need(proof['emitted'] and audit['pass_all'] and visual['pass_render'] and len(visual['views']) == 8 and
           audit['actual_candidate_proof_sha256'] == visual['actual_candidate_sha256'] == ACTUAL_X2_CANDIDATE_SHA256 and
           visual['actual_native785_sha256'] == ACTUAL_X2_NATIVE785_SHA256 and
           D.sha(candidate/'main.bin') == proof['main_sha256'] and D.sha(candidate/'character.bin') == proof['character_sha256'] and
           D.sha(candidate/'native-profile.json') == proof['profile_sha256'],'Actual complete same-x2 neutral inputs required')
    profile = D.read(candidate/'native-profile.json')
    import model_files as MF
    import jointattrs as JAT
    fighter = MF.load(candidate/'main.bin',candidate/'character.bin',*proof['main_heads'],proof['character_head'])
    D.need(profile['native_joint_attributes'] == JAT.joint_attrs(fighter) and
           profile['proposed_default_actor_Size'] == MF.f32(fighter.main,fighter.attr) == DEFAULT_SIZE and
           profile['source_model_units_factor'] == FACTOR and len(profile['joints']) == 32 and
           profile['native_joint_attributes']['texture_parts'] == [[0,0,0],[0,0,0]],
           'Actual new Main/native Float32 attributes must govern x2 source metadata')
    old = D.read(ROOT/'artifacts/dragonite/native32-fit-v1/native-fit-study.json')
    D.need(D.sha(ROOT/'artifacts/dragonite/native32-fit-v1/native-fit-study.json') == D.FIT and
           profile['original_source_fit_sha256'] == D.FIT and
           D.sha(old['candidate']) == D.SOURCE,'Original source/reference fit changed')
    return profile,old,proof


def desired(original_fit, slot, tick):
    # Reuse the exact original source design. Only its model-unit translations
    # convert, so source-space art and world motion remain the same.
    frames = [m.copy()for m in ORIGINAL.desired(original_fit,slot,tick)]
    for matrix in frames:matrix[:3,3] *= FACTOR
    return frames


def foot_path(slot,tick,side):
    result = dict(ORIGINAL.foot_path(slot,tick,side))
    result['forward'] *= FACTOR;result['lift'] *= FACTOR
    return result


def require_author(study):
    path = Path(study)/'authoring.json'
    D.need(ACTUAL_X2_SOURCE_AUTHOR_SHA256 is not None and D.sha(path) == ACTUAL_X2_SOURCE_AUTHOR_SHA256,
           'Literal actual saved/readback x2 author pin required')
    author = D.read(path)
    D.need(author['pass_all'] and author['source_only'] and D.sha(author['candidate']) == author['candidate_sha256'],
           'Actual x2 saved-source author required')
    return author,json.loads(author['fit_RAW'])
