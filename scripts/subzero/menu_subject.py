"""UNBOUND typed historical88/87 views after the complete physical95 guard.

The current source is07b. Historical5ea source and old images are ledger
records only. These functions never replace Path/read_bytes or return an old
scene/model/image as if it were a current physical file.
"""
import copy
import json
from pathlib import Path
from scripts.subzero.menu_contract import outer_guard, digest, OLD_SOURCE, SOURCE, previous88_manifest_bytes

HISTORICAL87_OVERLAYS = frozenset(('portrait.png', 'stock_icon_0.png',
    'subzero.blend', 'main.asm', 'animation_sources.json', 'export-manifest.json'))


def historical88_view(package, report=None):
    view = outer_guard(Path(package), report)
    manifest = copy.deepcopy(view['historical88_manifest'])
    historical_report = copy.deepcopy(manifest)
    raw = previous88_manifest_bytes(view['proof'])
    historical_report['files']['export-manifest.json'] = dict(bytes=len(raw), sha256=digest(raw))
    return dict(manifest=manifest, report=historical_report,
        actual_current95_manifest=view['current95_manifest'], current95_already_validated=True,
        actual_source_sha256=SOURCE, historical_source_sha256=OLD_SOURCE,
        historical_source_or_UI_records_are_current_physical=False,
        previous_main_and_bindings=copy.deepcopy(view['proof']['previous88_binding_reference']))


def historical87_view(package, report=None):
    """Qualified UI88's exact original87 subject, reached through actual95."""
    view = historical88_view(package, report)
    ui_proof = json.loads((Path(package) / 'head-ui-source.json').read_text(encoding='utf-8'))
    raw = ui_proof['previous87_manifest_text'].encode('utf-8')
    # Actual95 already checked the whole physical UI proof against the exact
    # qualified88 ledger. Independently bind its previous87 text to the source
    # author's recorded original87 input, rather than accepting a caller view.
    current = outer_guard(Path(package))
    author = current['records']['authoring']
    if digest(raw) != author['baseline87_files']['export-manifest.json']:
        raise ValueError('Exact qualified original87 UI/source subject required')
    manifest = json.loads(raw)
    if manifest['source_blend_sha256'] != OLD_SOURCE or len(manifest['animations']) != 54 or len(manifest['files']) + 1 != 87:
        raise ValueError('Typed historical87 must remain the54-Action5ea subject')
    historical_report = copy.deepcopy(manifest)
    historical_report['files']['export-manifest.json'] = dict(bytes=len(raw), sha256=digest(raw))
    view.update(manifest=manifest, report=historical_report,
        current88_already_validated=True, old_PNGs_or_manifest_are_current_physical=False,
        original87_author_input_is_historical=True)
    return view


def historical_record(view, name):
    """Six declared overlay records, not bytes and not an arbitrary digest API."""
    if view is None or not view.get('current95_already_validated') or name not in HISTORICAL87_OVERLAYS:
        raise ValueError('Only declared historical overlay metadata after actual95 guard')
    return copy.deepcopy(view['report']['files'][name])


def previous_binding_bytes(view, name):
    """Only previously pinned main/animation-source text; no source/art reader."""
    if view is None or not view.get('current95_already_validated') or name not in ('main.asm', 'animation_sources.json'):
        raise ValueError('Only exact historical main/binding text after actual95 guard')
    return view['previous_main_and_bindings'][name].encode('utf-8')


def require_actual_current_source(view, package):
    """Keep the historical source equality distinct from actual source07b."""
    from scripts.subzero.menu_contract import sha
    if view is None or not view.get('current95_already_validated') or sha(Path(package) / 'subzero.blend') != SOURCE or view['manifest']['source_blend_sha256'] != OLD_SOURCE:
        raise ValueError('Actual07b and explicitly historical5ea source identities required')
    return True
