"""Resolve actual Jack preview bindings and their declared owned scene.

Pure host selection: no Blender, image library, native execution or writes.
Raw/private or incomplete movement layers cannot fall back to original65.
"""
import json
import os
from pathlib import Path

from scripts.skellington import movement_owned107_contract_v1 as Q
from scripts.skellington import movement_source70_preview_context_v2 as C
from scripts.skellington_humanoid.bindings import load_bindings


def has_movement_layer(package):
    package = C.safe(package)
    return any(os.path.lexists(package/name)for name in Q.ADDITIONS)


def select_source(package):
    package = C.safe(package)
    if has_movement_layer(package):
        subject = Q.guard(package)
        base = subject['base']
        expected = dict(base['original65_Actions'])
        expected.update({r['action']:r['fingerprint']for r in base['active_new5'].values()})
        return dict(package=package,source=package/'movement_feedback.blend',
            source_role='qualified_owned70_current63_bindings',bindings=subject['bindings'],
            expected_actions=expected,RAW=subject['RAW'],source_author_sha256=Q.AUTHOR_SHA)
    raw = C.inventory(package)
    C.need(len(raw) == 105,'This named wrapper admits original105 or qualified owned107')
    entry = json.loads(C.safe(package/'entry_sources.json').read_bytes())
    source = C.safe(package/'skellington.blend')
    C.need(raw['skellington.blend'] == entry['original_source_sha256'],
           'Legacy original65 scene differs from its installed entry authority')
    return dict(package=package,source=source,source_role='legacy105_original65',
        bindings=load_bindings(package/'animation_sources.json'),
        expected_actions=entry['original_action_fingerprints'],RAW=raw,source_author_sha256=None)


def resolve_actions(bindings,actions,slots):
    """Actual bindings only; a missing new take never selects its old name."""
    melee = slots.upper() == 'MELEE'
    names = list(bindings) if melee else [s.strip()for s in slots.split(',')]
    result = []
    for slot in names:
        if slot not in bindings:
            raise ValueError('No active Skellington animation binding: '+slot)
        name = bindings[slot]['action']
        action = actions.get(name)
        if action is None or action.name != name:
            raise ValueError('Missing actively bound saved Skellington Action: '+slot+' -> '+name)
        if melee and (slot.startswith(('USP_','DSP_')) or
                      not any(m.name == 'HIT_1_ON'for m in action.pose_markers)):
            continue
        result.append((slot,action))
    if not result:
        raise ValueError('No actively bound Skellington Actions selected')
    return result
