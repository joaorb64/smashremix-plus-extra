"""Unbound90/30 scholarly arrival/settle; never a menu or native entry binding."""
from pathlib import Path
from scripts.mises.menu_study_data_v1 import (
    ROOT, PACKAGE, TEMPLATE, SOURCE_SHA, EXPORT_SHA, INVENTORY,
    INVENTORY_SHA, sha, read, need, baseline as selected_baseline)

ALLOWED = {'neck', 'head', 'upper_arm.R', 'forearm.R'}
STUDY = {
    'ENTRY_START_STUDY': dict(action='MISES_ENTRY_START_STUDY', native_actions=[0xE0, 0xE1], duration=90, loop=False),
    'ENTRY_END_STUDY': dict(action='MISES_ENTRY_END_STUDY', native_actions=[0xE2, 0xE3], duration=30, loop=False),
}
PINS = dict(author=None, strict482=None, full_visual=None, native_entry=None,
            export=None, install=None, repeat=None, public=None, audio=None)


def baseline():
    raw, current, record = selected_baseline()
    inv = read(INVENTORY)
    need(sha(INVENTORY) == INVENTORY_SHA and not inv['native_code_executed'], 'Preserve actual own-ROM data inventory')
    for row in inv['entries']:
        need(row['flags'] == 0x40000008 and
             row['parser_duration'] == (90 if row['action'] in (0xE0, 0xE1) else 30) and
             sha(ROOT / row['original_unmodified_copy']) == row['sha256'], 'Preserve original entry resource bytes/format; not playback approval')
    need(len(inv['entries']) == 4 and {r['action'] for r in inv['entries']} == set(range(0xE0, 0xE4)), 'Complete E0..E3 inventory required')
    return raw, current, record


def verify_author(folder, source_sha, author_sha):
    folder = Path(folder); r = read(folder / 'authoring.json')
    need(sha(folder / 'authoring.json') == author_sha and r['schema'] == 'mises-source-only-entry-author-v1' and
         r['pass_all'] and r['candidate_sha256'] == source_sha == sha(r['candidate']) and
         (r['original_Actions'], r['total_Actions']) == (25, 27) and r['unbound_source_only'] and not r['installed'],
         'Actual saved unbound source27 entrance study required')
    raw, current, _ = baseline()
    need(r['protected41_RAW'] == raw and r['canonical27_RAW'] == current and set(r['clips']) == set(STUDY) and
         r['entry_handoff']['source_basis_error'] <= 2e-5 and r['entry_handoff']['all26_native_format_channels_exact'],
         'Full old41/current27 and measured Start90/End0 source/packet seam required')
    return r
