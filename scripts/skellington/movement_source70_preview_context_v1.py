"""Strict read set for private movement70 source/decoded review only.

No pending authoring receipt can qualify this context. The caller supplies the
actual completed receipt SHA; acceptance of any resulting pictures is separate.
This module has no Blender, image-library, native CPU, or file-write imports.
"""
import hashlib
import json
import math
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SLOTS = ('USP_GROUND', 'JUMP', 'JUMP_BACK', 'JUMP_AERIAL', 'JUMP_AERIAL_BACK')
DURATIONS = dict(zip(SLOTS, (38, 35, 40, 50, 35)))
PARENT_STAGE_SHA = '4be2469954bf90df5e7c530bb225cb38b599e19a78a1718a873a0a34eaa51ded'


def need(value, message):
    if not value:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def safe(path):
    path = Path(path).absolute()
    for p in (*reversed(path.parents), path):
        if os.path.lexists(p):
            st = p.lstat()
            need(not p.is_symlink() and not getattr(st, 'st_file_attributes', 0) & 0x400,
                 'Reparse input/output refused: ' + str(p))
    return path


def inventory(folder):
    folder = safe(folder)
    result = {}
    for p in sorted(folder.rglob('*')):
        safe(p)
        if p.is_file():
            result[p.relative_to(folder).as_posix()] = sha(p)
    return result


def ticks(slot, sequence):
    need(slot in DURATIONS and sequence in ('contacts', 'all'), 'Known five-motion domain required')
    duration = DURATIONS[slot]
    if sequence == 'all':
        return list(range(duration + 1))
    if slot == 'USP_GROUND':
        return [0, 5, 8, 15.5, 23, 38]
    return [duration * i / 5 for i in range(6)]


def require_study(folder, actual_author_sha256):
    folder = safe(folder)
    report_path = folder / 'authoring.json'
    need(len(actual_author_sha256) == 64 and sha(report_path) == actual_author_sha256,
         'Actual completed authoring receipt SHA required')
    report = json.loads(report_path.read_bytes())
    need(report['schema'].startswith('skellington-movement-source70-private107-v')
         and report['pass_all'] is True and report['source_saved'] is True
         and report['native_CPU_GPU_or_install_accepted'] is False,
         'Saved complete private107 source study required')
    for key in ('original65_preserved', 'protected58_clips_exact',
                'all_other63_export_outputs_exact', 'separate_hill_and_original65_source_RAW_exact'):
        need(report[key] is True, 'Required preservation false: ' + key)
    need(report['new_source_Actions'] == 70 and report['source797_quarters'] == 797
         and report['endpoint_joins'] == 10 and len(report['joins']) == 10,
         'Actual source70/797/10 domain required')
    need(math.isfinite(report['saved_readback797_maximum'])
         and report['saved_readback797_maximum'] <= 2e-5,
         'Complete saved-source readback required')
    expected = [(slot, q / 4) for slot in SLOTS for q in range(4 * DURATIONS[slot] + 1)]
    actual = [(row['slot'], row['tick']) for row in report['geometry_rows']]
    need(actual == expected, 'Complete ordered797 source/packet geometry observations required')
    for row in report['geometry_rows']:
        need(math.isfinite(row['source_native_world_maximum'])
             and row['source_native_world_maximum'] <= 2
             and row['immutable_basis_error'] <= 2e-5,
             'Source/packet geometry or immutable-root refusal retained')
        if row['slot'] == 'USP_GROUND':
            need(set(row['lower_leg_support_relative_Idle_world']) == {'L', 'R'}
                 and all(math.isfinite(v[k]) and abs(v[k]) <= 2
                         for v in row['lower_leg_support_relative_Idle_world'].values()
                         for k in ('source', 'native')),
                 'Complete grounded153 source/decoded support observations required')
    expected_joins = [(s, t) for s in SLOTS for t in (0, DURATIONS[s])]
    need([(r['slot'], r['tick']) for r in report['joins']] == expected_joins
         and all(0 <= r['basis_error'] <= 2e-5 for r in report['joins']),
         'Ten source endpoints required')
    package = safe(folder / 'package')
    raw = inventory(package)
    need(len(raw) == 107 and raw == report['private107_RAW'], 'Complete private107 RAW identity changed')
    parent = report['parent105_RAW']
    changed = {'animations/' + s + '.bin' for s in SLOTS} | {'animation_sources.json'}
    need(len(parent) == 105 and set(raw) == set(parent) | {'movement_feedback.blend', 'movement_feedback.json'}
         and {n for n in parent if raw[n] != parent[n]} == changed,
         'Exact105→107 declared source/packet delta required')
    meta = json.loads((package / 'movement_feedback.json').read_bytes())
    bindings = json.loads((package / 'animation_sources.json').read_bytes())
    need(meta['source'] == 'movement_feedback.blend'
         and meta['source_sha256'] == report['candidate_source_sha256'] == raw[meta['source']]
         and meta['original65_source'] == 'skellington.blend'
         and meta['original65_source_sha256'] == raw['skellington.blend']
         and meta['baseline_private_stage_sha256'] == PARENT_STAGE_SHA
         and meta['profile_sha256'] == raw['profile.json']
         and meta['original_hill_entry_sources_RAW'] == raw['entry_sources.json']
         and meta['native_CPU_GPU_or_install_accepted'] is False,
         'Explicit new70/original65/hill/profile roles required')
    takes = report['pose_construction']['new5']
    need(set(takes) == set(SLOTS) and meta['active_new5'] == takes and len(bindings) == 63,
         'Exactly five selected takes in63 current bindings required')
    for slot in SLOTS:
        need(takes[slot]['action'] == bindings[slot]['action']
             and takes[slot]['duration_ticks'] == DURATIONS[slot]
             and report['animations'][slot]['duration_ticks'] == DURATIONS[slot],
             'Explicit new source take/packet clock differs: ' + slot)
    need(meta['active63_packets'] == {s: raw['animations/' + s + '.bin'] for s in bindings},
         'Every active63 native packet must match owned source metadata')
    return dict(folder=folder, package=package, report=report, metadata=meta,
                bindings=bindings, takes=takes, RAW=raw, author_sha256=actual_author_sha256)


def unchanged(context):
    need(sha(context['folder'] / 'authoring.json') == context['author_sha256']
         and inventory(context['package']) == context['RAW'], 'Read-only preview changed a source input')


def fresh_output(context, output):
    output = safe(output)
    need(not os.path.lexists(output), 'Fresh preview output required')
    for root in (context['folder'], ROOT / 'extra_characters/Skellington'):
        root = root.absolute()
        need(output != root and root not in output.parents and output not in root.parents,
             'Preview output must be disjoint from study/canonical inputs')
    return output
