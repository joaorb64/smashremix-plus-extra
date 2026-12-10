"""Closed owned107 movement role; preparation only until actual root review.

The review pin deliberately remains pending. Native source/capture helpers do
not import this module, so a later actual review pin cannot alter that closure.
No guard here grants Man physics, GPU, complete-scene8Mi or manual acceptance.
"""
import hashlib
import json
import os
from pathlib import Path

from scripts.skellington import movement_source70_preview_context_v2 as C
from scripts.skellington_humanoid.bindings import OUTPUTS,SLOTS

SCHEMA = 'skellington-owned-movement-source70-private107-v1'
AUTHOR_SHA = 'b84332ee19a7524341ee1b30853d890f6dd19dc28e93e35cdd304b4bda9e62c1'
ROOT_REVIEW_SHA = 'e7cb34c8b48aff0d4a15a730267b08efcae0b84532d0aa66ae01221129a07168'
SOURCE70_SHA = '451fe751ab050130912dc2e70f24e20bba42aef3810f8afd04210bcb6f4afd41'
ORIGINAL65_SHA = '9da84acff6294be68c82cd4309fc992a25a5d9002d6c19b397c1dc682822c659'
HILL_SHA = 'b57a962d721739022ca94a2e3b924a94159597458b1fbb6285a003be5cf89260'
MARKER = 'movement_feedback.json'
ADDITIONS = {'movement_feedback.blend',MARKER}
MOTION_CHANGES = {'animations/'+s+'.bin' for s in C.SLOTS}
CANONICAL_CHANGES = {'config.yaml','SkellingtonUSP.asm','animation_sources.json'} | MOTION_CHANGES
MARKER_KEYS = {'schema','source_author_sha256','original_private_record_RAW','private107_RAW',
    'baseline105_RAW','private105_RAW','original_bindings_RAW','root_review_RAW',
    'Man_full_scene8Mi_GPU_manual_accepted'}


def encode(value):
    return (json.dumps(value,indent=2,allow_nan=False)+'\n').encode()


def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def complete_pins():
    C.need(type(ROOT_REVIEW_SHA) is str and len(ROOT_REVIEW_SHA) == 64,
           'Actual completed full-motion/native root review is pending; no owned107 writes allowed')


def review(raw):
    complete_pins()
    C.need(type(raw) is bytes and digest(raw) == ROOT_REVIEW_SHA,'Actual compact root review RAW differs')
    value = json.loads(raw)
    # This is the proposed NEW compact review schema, never guessed fields of
    # an existing native receipt. Root fills actual facts only after all gates.
    C.need(value['schema'] == 'root-skellington-movement107-owned-export-review-v1'
           and value['accepted_for_owned_export'] is True
           and value['source_author_sha256'] == AUTHOR_SHA
           and value['source70_sha256'] == SOURCE70_SHA
           and value['native_fractional_rows'] == 1914
           and value['compiled_semantic_cases'] == 53
           and value['Man_full_scene8Mi_GPU_manual_accepted'] is False,
           'Completed scoped root review authority differs')
    for key in ('native_fractional_sha256','compiled_semantics_sha256','complete_movie_review_sha256',
                'compiled_ROM_sha256','compiled_symbols_sha256'):
        C.need(type(value[key]) is str and len(value[key]) == 64,'Actual review digest missing: '+key)
    return value


def validate_marker(marker):
    complete_pins()
    C.need(type(marker) is dict and set(marker) == MARKER_KEYS and marker['schema'] == SCHEMA
           and marker['source_author_sha256'] == AUTHOR_SHA
           and marker['Man_full_scene8Mi_GPU_manual_accepted'] is False,
           'Named private-owned107 marker required; raw/private70 cannot fall through')
    for key in ('original_private_record_RAW','original_bindings_RAW','root_review_RAW'):
        C.need(type(marker[key]) is str,'Exact embedded RAW text required: '+key)
    qualification = review(marker['root_review_RAW'].encode())
    private,baseline,parent = (marker[k] for k in ('private107_RAW','baseline105_RAW','private105_RAW'))
    C.need(all(type(x) is dict for x in (private,baseline,parent))
           and len(private) == 107 and len(baseline) == len(parent) == 105
           and set(baseline) == set(parent) and set(private) == set(parent)|ADDITIONS
           and canonical(private) == canonical(qualification['private107_RAW'])
           and canonical(baseline) == canonical(qualification['baseline105_RAW'])
           and canonical(parent) == canonical(qualification['private105_RAW']),
           'Authenticated complete105/107 domains required')
    C.need({n for n in parent if parent[n] != baseline[n]} == {'config.yaml','SkellingtonUSP.asm'}
           and {n for n in parent if private[n] != parent[n]} == MOTION_CHANGES|{'animation_sources.json'},
           'Real canonical105/private4be/source107 roles differ outside declared paths')
    base_raw = marker['original_private_record_RAW'].encode()
    C.need(digest(base_raw) == private[MARKER]
           and digest(marker['original_bindings_RAW'].encode()) == parent['animation_sources.json'],
           'Exact private source record/original63 bindings bridge differs')
    base = json.loads(base_raw)
    C.need(base['schema'] == 'skellington-private-movement-source70-v5'
           and base['source'] == 'movement_feedback.blend' and base['source_sha256'] == SOURCE70_SHA
           and base['original65_source'] == 'skellington.blend'
           and base['original65_source_sha256'] == ORIGINAL65_SHA
           and base['baseline_private_stage_sha256'] == C.PARENT_STAGE_SHA
           and base['native_CPU_GPU_or_install_accepted'] is False
           and len(base['original65_Actions']) == 65 and set(base['active_new5']) == set(C.SLOTS),
           'Exact preserved65/selected70 source record required')
    C.need(private['movement_feedback.blend'] == SOURCE70_SHA
           and private['skellington.blend'] == ORIGINAL65_SHA and private['entry_hill.blend'] == HILL_SHA,
           'Actual selected scene roles changed')
    old_bindings = json.loads(marker['original_bindings_RAW'])
    C.need(set(old_bindings) == set(SLOTS) and len(old_bindings) == 63,'Complete original63 bindings required')
    return base,qualification,old_bindings


def guard(package):
    complete_pins()  # Refuse pending qualification before opening package data.
    C.need(os.environ.get('BLITZ_HEAVY_LOCK_HELD') == '1','Existing coordinator lease required')
    package = C.safe(package)
    marker_raw = C.safe(package/MARKER).read_bytes()
    marker = json.loads(marker_raw)
    base,qualification,old_bindings = validate_marker(marker)
    C.need(marker_raw == encode(marker),'Exact deterministic owned marker encoding required')
    raw = C.inventory(package)
    subject = marker['private107_RAW']
    C.need(set(raw) == set(subject) and all(raw[n] == subject[n] for n in raw if n != MARKER),
           'Complete107 physical source/resources differ from authenticated private subject')
    C.need(base['profile_sha256'] == raw['profile.json']
           and base['original_hill_entry_sources_RAW'] == raw['entry_sources.json'],
           'Original profile/hill source authority differs')
    bindings_raw = C.safe(package/'animation_sources.json').read_bytes()
    bindings = json.loads(bindings_raw)
    expected = json.loads(marker['original_bindings_RAW'])
    for slot in C.SLOTS:
        expected[slot] = dict(expected[slot],action=base['active_new5'][slot]['action'])
    C.need(canonical(bindings) == canonical(expected)
           and base['active63_packets'] == {s:raw['animations/'+s+'.bin'] for s in SLOTS},
           'Exactly five source selections with all63 matched packets required')
    entry = json.loads(C.safe(package/'entry_sources.json').read_bytes())
    C.need(canonical(entry['original_action_fingerprints']) == canonical(base['original65_Actions']),
           'Old entry authority must retain its actual original65 Action domain')
    C.need({n for n in marker['baseline105_RAW'] if raw[n] != marker['baseline105_RAW'][n]}
           == CANONICAL_CHANGES and len(CANONICAL_CHANGES) == 8,
           'True canonical install projection is eight changes plus two new files')
    return dict(package=package,marker=marker,base=base,qualification=qualification,
                old_bindings=old_bindings,bindings=bindings,RAW=raw)


def make_marker(private_record_raw,private107,baseline105,parent105,old_bindings_raw,review_raw):
    complete_pins()
    value = dict(schema=SCHEMA,source_author_sha256=AUTHOR_SHA,
        original_private_record_RAW=private_record_raw.decode(),private107_RAW=private107,
        baseline105_RAW=baseline105,private105_RAW=parent105,
        original_bindings_RAW=old_bindings_raw.decode(),root_review_RAW=review_raw.decode(),
        Man_full_scene8Mi_GPU_manual_accepted=False)
    validate_marker(value)
    return value
