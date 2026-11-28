"""DRAFT narrow historical87 metadata after complete physicalUI88 validation.

No file reader is replaced. All non-UI old bytes remain physical. Only old
portrait/stock ledger records and the old manifest self-record are historical;
the current selected PNG pixels and full88 inventory pass their own guard first.
This projection does not support a later95/new-source menu composition.
"""
import copy
import json
from pathlib import Path
from scripts.subzero.head_ui_contract import outer_guard, BASELINE_MANIFEST

HISTORICAL_UI_RECORDS = frozenset(('portrait.png', 'stock_icon_0.png', 'export-manifest.json'))


def historical87_view(package, report=None):
    current = json.loads((Path(package) / 'export-manifest.json').read_text(encoding='utf-8'))
    if current.get('own_original_menus'):
        from scripts.subzero.menu_subject import historical87_view as menu_history
        return menu_history(package, report)
    view = outer_guard(Path(package), report)
    manifest = copy.deepcopy(view['historical87_manifest'])
    historical_report = copy.deepcopy(manifest)
    raw = view['proof']['previous87_manifest_text'].encode('utf-8')
    historical_report['files']['export-manifest.json'] = dict(bytes=len(raw), sha256=BASELINE_MANIFEST)
    return dict(manifest=manifest, report=historical_report,
        physical88_manifest=view['current_manifest'], current88_already_validated=True,
        old_PNGs_or_manifest_are_current_physical=False)


def historical_UI_record(view, name):
    """Only three named historical records; never bytes or arbitrary digests."""
    if view is None or not view['current88_already_validated'] or name not in HISTORICAL_UI_RECORDS:
        raise ValueError('Only explicitly historical87 UI ledger records after current88 guard')
    return copy.deepcopy(view['report']['files'][name])
