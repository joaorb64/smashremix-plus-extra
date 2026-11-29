"""Remaining four unbound scholar menu resources, separate from selected3/4."""
from pathlib import Path
from scripts.mises.menu_study_data_v1 import (
    ROOT, PACKAGE, TEMPLATE, SOURCE_SHA, EXPORT_SHA, INVENTORY,
    INVENTORY_SHA, sha, read, need, baseline as selected_baseline)

ALLOWED = {'neck', 'head', 'upper_arm.R', 'forearm.R'}
STUDY = {
    'MENU_WAIT_STUDY': dict(action='MISES_MENU_WAIT_STUDY', slot=0, file=0x5E8, duration=275, loop=True),
    'MENU_WIN1_STUDY': dict(action='MISES_MENU_WIN1_STUDY', slot=1, file=0x1AD, duration=120, loop=False),
    'MENU_WIN2_STUDY': dict(action='MISES_MENU_WIN2_STUDY', slot=2, file=0x1AE, duration=120, loop=False),
    'MENU_LOSE_STUDY': dict(action='MISES_MENU_LOSE_STUDY', slot=5, file=0x1B0, duration=36, loop=True),
}
PINS = dict(author=None, strict2208=None, full_source_packed_visual=None,
            native_menu=None, export=None, install=None, repeat=None,
            public=None, audio=None)


def baseline():
    raw, current, record = selected_baseline()
    inv = read(INVENTORY)
    need(sha(INVENTORY) == INVENTORY_SHA, 'Preserve actual own-ROM inventory')
    for spec in STUDY.values():
        row = inv['rows'][spec['slot']]
        need((row['file'], row['flags'], row['parser_duration'], row['parser_loop']) ==
             (spec['file'], 0, spec['duration'], spec['loop']) and
             sha(ROOT / row['original_unmodified_copy']) == row['sha256'],
             'Exact inherited resource/header bytes, never native playback acceptance')
    return raw, current, record


def verify_author(folder, source_sha, author_sha):
    folder = Path(folder)
    r = read(folder / 'authoring.json')
    need(sha(folder / 'authoring.json') == author_sha and
         r['schema'] == 'mises-source-only-four-menu-author-v1' and r['pass_all'] and
         r['candidate_sha256'] == source_sha == sha(r['candidate']) and
         (r['original_Actions'], r['total_Actions']) == (25, 29) and
         r['unbound_source_only'] and not r['installed'], 'Actual saved source29 menu group required')
    raw, current, _ = baseline()
    need(r['protected41_RAW'] == raw and r['canonical27_RAW'] == current and
         set(r['clips']) == set(STUDY), 'Complete original41/current27/four resource lineage required')
    return r
