"""Unbound, source-only shield timing proposals; no gameplay semantics."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / 'extra_characters/CuChulainn'
SOURCE = 'd986d54b2b086a4ff002bfa98cd390f89a913fcc9a35367c2d7eaebde05f1e49'
REPEAT = ROOT / 'artifacts/cu_chulainn/next-kit-scout-20261128/hurley-source-v6/production-canonical-repeat-v1.json'
REPEAT_SHA256 = 'dea032482e8b87c0a52cfaeff9a7646aa7b525457e5321c822a8502dad515309'
QUALIFIED = ROOT / 'artifacts/cu_chulainn/builds/20261129-003400-159781/hurley-qualification.json'
QUALIFIED_SHA256 = '2d53e06a2c7b5fd8f96e1fca61ca119d7e5c2717775786344e9d7844c09e96d9'
ALLOWED_POSE_BONES = {'upper_arm.L', 'forearm.L'}
ACTOR_MESHES = ('CuChulainnOriginalWarrior', 'CuChulainnVisualSpear', 'CuChulainnVisualShield')
STUDY = {
    'SHIELD_COMPACT_STUDY': dict(action='CUCHULAINN_SHIELD_COMPACT_STUDY', duration=36,
        knots=[(0, 0., 0., 0.), (6, -.25, -.12, .10), (12, .48, -.38, .25),
               (19, -.48, -.38, .25), (26, -.15, -.15, .12), (36, 0., 0., 0.)],
        markers={'STUDY_WIND': 6, 'STUDY_ARC_A': 12, 'STUDY_ARC_B': 19, 'STUDY_RECOVER': 26},
        design='Compact low shield arc across both sides; source timing proposal only'),
    'SHIELD_WIDE_STUDY': dict(action='CUCHULAINN_SHIELD_WIDE_STUDY', duration=44,
        knots=[(0, 0., 0., 0.), (8, -.35, -.16, .12), (16, .70, -.45, .30),
               (24, -.70, -.45, .30), (34, -.20, -.18, .14), (44, 0., 0., 0.)],
        markers={'STUDY_WIND': 8, 'STUDY_ARC_A': 16, 'STUDY_ARC_B': 24, 'STUDY_RECOVER': 34},
        design='Longer, wider restrained shield arc; source timing proposal only'),
}
QUARTERS = sum(r['duration'] * 4 + 1 for r in STUDY.values())
INTEGER_FRAMES = sum(r['duration'] + 1 for r in STUDY.values())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def need(ok, message):
    if not ok:
        raise ValueError(message)


def baseline():
    need(sha(QUALIFIED) == QUALIFIED_SHA256, 'Actual qualified35 predecessor evidence changed')
    q = read(QUALIFIED)
    need(q['all_gates_passed'] and q['actual_unique_cases'] == 35 and q['actual_resources'] == 19
         and q['actual_source_Actions'] == 27 and q['canonical_source_repeat_sha256'] == REPEAT_SHA256,
         'Actual qualified current42/source27/native16 evidence required')
    need(sha(REPEAT) == REPEAT_SHA256, 'Actual complete42 canonical repeat changed')
    r = read(REPEAT)
    need(r['pass_all'] and r['routine_canonical_only'] and r['source_sha256'] == SOURCE
         and (r['physical_inputs'], r['source_Actions'], r['native_clips']) == (42, 27, 16),
         'Actual current42/source27/native16 authority required')
    raw = r['all42_RAW']
    need(len(raw) == 42 and all(sha(PACKAGE / n) == h for n, h in raw.items())
         and sha(PACKAGE / 'cu_chulainn.blend') == SOURCE, 'All42 canonical inputs must stay exact')
    manifest = read(PACKAGE / 'source-manifest.json')
    actions = manifest['source_Actions']
    need(len(actions) == 27 and not any('SHIELD' in n.upper() for n in actions),
         'Inspect all actual27 Actions; refuse duplicate owned shield study')
    return raw, actions


def verify_author(study, source_sha, author_sha):
    study = Path(study)
    r = read(study / 'authoring.json')
    need(len(source_sha) == len(author_sha) == 64 and sha(study / 'authoring.json') == author_sha
         and r['schema'] == 'cu-source-only-shield-author-v1' and r['pass_all']
         and r['candidate_sha256'] == source_sha == sha(r['candidate'])
         and r['actual_old_Action_count'] == 27 and r['actual_total_source_Action_count'] == 29
         and r['no_gameplay_binding_or_physics_choice'] and not r['installed'],
         'Actual saved source29 shield author receipt required')
    raw, actions = baseline()
    need(r['baseline42_RAW'] == raw and r['old27_actions'] == actions,
         'Actual canonical42 and original27 Action lineage required')
    return r
