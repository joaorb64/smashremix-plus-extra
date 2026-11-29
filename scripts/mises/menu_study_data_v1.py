"""Unbound scholarly selected/victory3/4 study; no native menu binding."""
from pathlib import Path
from scripts.mises.taunt_study_data_v1 import (
    ROOT, PACKAGE, TEMPLATE, EXPORT, EXPORT_SHA, RECORD_SHA, SOURCE_SHA,
    sha, read, need, baseline as normal_baseline)

INVENTORY = ROOT / 'artifacts/mises/menu-entry-source-preparation-v1/inventory-v2/current-own-menu-entry-static.json'
INVENTORY_SHA = 'a50c79769c5db47d319329371b9f75880ad6b03fd3b90c4bf864c2e868bf9a18'
SLOT = 'MENU_SELECTED_STUDY'
ACTION = 'MISES_MENU_SELECTED_STUDY'
DURATION = 120
INTEGER_FRAMES = 121
STUDY = {SLOT: dict(action=ACTION, duration=DURATION)}
ALLOWED = {'neck', 'head', 'upper_arm.R', 'forearm.R'}
MARKERS = {'STUDY_SETTLE': 12, 'STUDY_ACKNOWLEDGE': 36,
           'STUDY_BOOK_GLANCE': 62, 'STUDY_WITHDRAW': 100,
           'STUDY_HELD_IDLE': 114, 'STUDY_FINITE_TERMINAL': 120}
PINS = dict(author=None, strict481=None, full_source_packed_visual=None,
            native_menu_lifecycle=None, matched_export=None, install=None,
            canonical_repeat=None, public_build=None, audio_binding=None)


def baseline():
    raw, current, record = normal_baseline()
    inv = read(INVENTORY)
    need(sha(INVENTORY) == INVENTORY_SHA and inv['schema'] == 'mises-own-qualified9-static-menu15-entry4-data-v2'
         and inv['menu_count'] == 15 and inv['actual_menu3_and4_complete_alias']
         and inv['rom_sha256'] == 'b9a5a400ae19534d4b1de54eb8184c65160b254d4e1e323d8e38c48a0a94ed97'
         and not inv['native_code_executed'], 'Actual own-ROM static inventory required; never native playback credit')
    for slot in (3, 4):
        row = inv['rows'][slot]
        need((row['slot'], row['file'], row['flags'], row['parser_duration'], row['parser_loop']) == (slot, 0x1AF, 0, 120, False)
             and sha(ROOT / row['original_unmodified_copy']) == row['sha256'], 'Preserve actual selected finite120 menu resource bytes')
    return raw, current, record


def verify_author(folder, source_sha, author_sha):
    folder = Path(folder)
    r = read(folder / 'authoring.json')
    need(sha(folder / 'authoring.json') == author_sha and r['schema'] == 'mises-source-only-selected-menu-author-v1'
         and r['pass_all'] and r['candidate_sha256'] == source_sha == sha(r['candidate'])
         and (r['original_Actions'], r['total_Actions']) == (25, 26)
         and r['unbound_source_only'] and not r['installed'] and r['final6tick_held_quarters'] == 25, 'Actual saved unbound selected-menu source26 required')
    raw, current, _ = baseline()
    need(r['protected41_RAW'] == raw and r['canonical27_RAW'] == current, 'Normal41/current27 lineage changed')
    return r
