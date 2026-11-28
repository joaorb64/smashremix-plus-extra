"""UNBOUND88-file actual-head UI layer over qualified87; review pins unset.

Validate the complete physical88 subject before exposing historical87 metadata.
An old portrait/stock hash is never represented as a current physical image.
"""
import copy
import hashlib
import io
import json
from pathlib import Path
from PIL import Image

SCHEMA = 'subzero-actual-MK4-head-UI-v1'
PROOF_FILE = 'head-ui-source.json'
OVERLAYS = {'portrait.png', 'stock_icon_0.png', 'export-manifest.json'}
ADDED = {PROOF_FILE}
BASELINE_MANIFEST = '8538f4f89376f588170879cd26d474fcba315e37abbf5a60495f0b67fd4b4c8d'
BASELINE_QUALIFICATION = 'f073dfa57d010442a9f9d431220f70d19a1c40272ff202aa78c043d24256ff00'
SOURCE = '5ea88e156986c0d3226640086a84a15c0ec30783f058b0fd99b0884608fbf1fd'
# Intentionally fail closed until actual decoded native-size visual/prototype
# review selects one of the two genuine source-pose camera variants.
SELECTED_VIEW = 'three-quarter'
PNG_SHA256 = {
    'portrait.png': '452272ceb478aca65dd24ee131cab03b8270af6bdeeeef10a0c2de90dd923650',
    'stock_icon_0.png': '6fc345402de8754f6b9f6f6fb011676daacf9786a197f5eb91963c363182169e',
}
RECORD_SHA256 = {
    'qualified87': BASELINE_QUALIFICATION,
    'source_head': 'bbcdb88ff6493327373e7484ab354f990fa2b96928e1f7bfd16e5a4e4330cd1b',
    'source_head_after': 'a7520256a419a1676aba63a644617f7a79c4618203a725e5f12e29fd5596bcb3',
    'derived_UI': 'fb7ab7d221122c01a4ac5d1b140358b6d219de27a29886ff41b4edbc245b5e32',
    'selected_native_UI_review': '5510d80cd64876a925d9bff9a48d7f9e0df646166a02a81dbaa8187f19547c15',
    'native_draw_prototype': '7a39afc6f67f6960aeefd13cc9c27e95282cc52e7165ad6fed14bd2f420c95ce',
}
QUALIFIED88_FOR_MENU_COMPOSITION = 'a0e21be5d0f1b4cea3e8f5e5eb47b977f39cade1e00a3d56b897297f155d912b'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def json_bytes(value):
    return (json.dumps(value, indent=2) + '\n').encode('utf-8')


def raw_record(path):
    raw = Path(path).read_bytes()
    return dict(sha256=digest(raw), text=raw.decode('utf-8'))


def image_pixels(name, raw):
    if name not in PNG_SHA256 or PNG_SHA256[name] is None or digest(raw) != PNG_SHA256[name]:
        raise ValueError('Only exact visually selected actual-source UI pixels are allowed')
    with Image.open(io.BytesIO(raw)) as image:
        size = (32, 32) if name == 'portrait.png' else (8, 10)
        if image.format != 'PNG' or image.mode != 'RGBA' or image.size != size:
            raise ValueError('Actual native RGBA PNG dimensions required')
        pixels = list(image.getdata())
    if not any(a for r, g, b, a in pixels) or any(a not in (0, 255) or (a == 0 and (r or g or b)) for r, g, b, a in pixels):
        raise ValueError('Nonempty clean binary alpha required')
    if name == 'stock_icon_0.png' and len({((r >> 3) << 11) | ((g >> 3) << 6) | ((b >> 3) << 1) | 1 for r, g, b, a in pixels if a}) > 15:
        raise ValueError('Shared native CI4 budget exceeded')
    return pixels


def proof_guard(proof):
    if SELECTED_VIEW is None or any(value is None for value in [*PNG_SHA256.values(), *RECORD_SHA256.values()]):
        raise ValueError('Actual UI selection/native review/prototype pins are pending; do not stage')
    if proof.get('schema') != SCHEMA or proof.get('selected_view') != SELECTED_VIEW or set(proof.get('records', {})) != set(RECORD_SHA256):
        raise ValueError('Exact typed source-head UI proof family required')
    previous_text = proof['previous87_manifest_text']
    if digest(previous_text.encode('utf-8')) != BASELINE_MANIFEST:
        raise ValueError('Historical subject is not the exact qualified87 manifest')
    previous = json.loads(previous_text)
    records = {}
    for name, expected in RECORD_SHA256.items():
        row = proof['records'][name]
        if row['sha256'] != expected or digest(row['text'].encode('utf-8')) != expected:
            raise ValueError('Immutable reviewed evidence changed: ' + name)
        records[name] = json.loads(row['text'])
    qualification = records['qualified87']
    if not qualification['pass_all'] or (qualification['unique_checks'], qualification['data_checks'], qualification['native_checks'], qualification['source_actions'], qualification['registered_clips']) != (113, 40, 73, 54, 54) or not qualification['all87_RAW_five_way_exact'] or qualification['RAW_exceptions']:
        raise ValueError('Exact successful113/87/54 predecessor required')
    if previous['source_blend_sha256'] != SOURCE or len(previous['animations']) != 54 or len(previous['files']) != 86 or not previous['own_taunt']:
        raise ValueError('Source/art/animation subject differs')
    head, after = records['source_head'], records['source_head_after']
    if not head['pass_all'] or head['source_sha256'] != SOURCE or head['qualification_sha256'] != BASELINE_QUALIFICATION or not after['pass_all'] or not after['all4_current_archived_before_after_equal']:
        raise ValueError('Actual unchanged-source head render identity required')
    derived = records['derived_UI']
    selected = [row for row in derived['records'] if row['view_label'] == SELECTED_VIEW]
    if not derived['pass_all'] or len(selected) != 1 or derived['source_sha256'] != SOURCE or derived['qualified113_sha256'] != BASELINE_QUALIFICATION or not derived['current87_RAW_unchanged']:
        raise ValueError('Actual selected deterministic native UI derivation required')
    selected = selected[0]
    if (selected['portrait_sha256'], selected['stock_sha256']) != (PNG_SHA256['portrait.png'], PNG_SHA256['stock_icon_0.png']) or not selected['native_portrait']['native_normal_flash_decoded_pixels_exact'] or not selected['native_stock']['all_six_decoded_pixels_equal_source'] or selected['native_stock']['six_authored_colorways_claimed']:
        raise ValueError('Actual decoded portrait/flash and six shared stock palettes required')
    visual, native = records['selected_native_UI_review'], records['native_draw_prototype']
    if not visual['accepted_for_UI_stage'] or visual['selected_view'] != SELECTED_VIEW or visual['selected_png_sha256'] != PNG_SHA256 or not visual['actual_native_size_images_reviewed'] or visual['six_authored_colorways_claimed']:
        raise ValueError('Actual selected native-size UI visual review required')
    if not native['pass_all'] or not native['temporary_resources_only'] or not native['actual_native_sprite_construction_executed'] or native['actual_UI_GPU_verified']:
        raise ValueError('Actual bounded native draw prototype required; no synthetic/GPU acceptance')
    return previous, records, selected


def expected_manifest(previous, proof, folder):
    folder = Path(folder)
    result = copy.deepcopy(previous)
    result.update(schema=SCHEMA, own_source_head_UI=True,
        head_UI_source_proof_sha256=sha(folder / PROOF_FILE), selected_head_view=SELECTED_VIEW,
        original87_preserved_except_declared_UI_images=True,
        declared_UI_overlays=sorted(OVERLAYS), six_authored_body_colorways_claimed=False)
    names = set(previous['files']) | {'export-manifest.json'} | ADDED
    if len(names) != 88:
        raise ValueError('Complete unchanged87 plus one UI proof required')
    result['files'] = {name: dict(bytes=(folder / name).stat().st_size, sha256=sha(folder / name)) for name in sorted(names) if name != 'export-manifest.json'}
    return result


def outer_guard(package, report=None):
    """Current88 physical validation FIRST; no historical reader substitutions."""
    package = Path(package)
    manifest = read(package / 'export-manifest.json')
    if manifest.get('own_original_menus'):
        from scripts.subzero.menu_contract import outer_guard as menu_guard
        current = menu_guard(package, report)
        # Exact UI proof/PNG bytes stay physical in95. The source5ea is
        # historical88 metadata; actual07b was checked by menu_guard first.
        proof = read(package / PROOF_FILE)
        previous, records, selected = proof_guard(proof)
        for name in PNG_SHA256:
            image_pixels(name, (package / name).read_bytes())
        return dict(current_manifest=current['current95_manifest'],
            historical88_manifest=current['historical88_manifest'],
            historical87_manifest=previous, proof=proof, records=records, selected=selected,
            current95_already_validated=True, historical_UI_source_is_not_current_physical=True)
    if manifest.get('schema') != SCHEMA or manifest.get('own_source_head_UI') is not True:
        raise ValueError('Current physical UI88 subject required')
    names = set(manifest['files']) | {'export-manifest.json'}
    if len(names) != 88:
        raise ValueError('Complete88 physical inventory required')
    for name, row in manifest['files'].items():
        path = package / name
        if path.stat().st_size != row['bytes'] or sha(path) != row['sha256']:
            raise ValueError('Current physical88 file changed: ' + name)
    if sha(package / PROOF_FILE) != manifest['head_UI_source_proof_sha256']:
        raise ValueError('Current physical UI proof differs')
    proof = read(package / PROOF_FILE)
    previous, records, selected = proof_guard(proof)
    old_names = set(previous['files']) | {'export-manifest.json'}
    if names != old_names | ADDED or len(old_names - OVERLAYS) != 84:
        raise ValueError('Only the declared three overlays/one addition allowed')
    for name, row in previous['files'].items():
        if name not in OVERLAYS and (sha(package / name) != row['sha256'] or (package / name).stat().st_size != row['bytes']):
            raise ValueError('Protected84 physical predecessor file changed: ' + name)
    for name in PNG_SHA256:
        image_pixels(name, (package / name).read_bytes())
    if manifest != expected_manifest(previous, proof, package):
        raise ValueError('Full current88 manifest differs from exact declared UI layer')
    if sha(package / 'subzero.blend') != SOURCE or len(manifest['animations']) != 54 or len(manifest['model']['textures']) != 32:
        raise ValueError('Actual matched source54/selected32 body pixels changed')
    if report is not None:
        if set(report['files']) != names or any(row['sha256'] != sha(package / name) or row['bytes'] != (package / name).stat().st_size for name, row in report['files'].items()):
            raise ValueError('Actual88 stage report differs from physical files')
        if {key: value for key, value in report.items() if key != 'files'} != {key: value for key, value in manifest.items() if key != 'files'}:
            raise ValueError('Actual current stage metadata differs')
    return dict(current_manifest=manifest, historical87_manifest=previous, proof=proof, records=records, selected=selected)


def prior87_subject(package):
    """Typed historical metadata only, after actual current88 passes."""
    view = outer_guard(package)
    return copy.deepcopy(view['historical87_manifest'])


def menu_composition_subject(package, author, qualified_UI):
    """Explicit old87 author input versus ACTUAL qualified88 predecessor.

    Never exposes old image bytes as current files. A future menu implementation
    must preserve this actual UI layer while reusing reviewed59-Action source.
    """
    view = outer_guard(package)
    if QUALIFIED88_FOR_MENU_COMPOSITION is None or sha(qualified_UI) != QUALIFIED88_FOR_MENU_COMPOSITION:
        raise ValueError('Actual fresh88 pixel/draw qualification must be pinned before menu composition')
    old = view['historical87_manifest']
    expected = {name: row['sha256'] for name, row in old['files'].items()}
    expected['export-manifest.json'] = BASELINE_MANIFEST
    if author['baseline87_files'] != expected or author['baseline_source_sha256'] != SOURCE or not author['all54_old_source_Actions_native_reexports_and87_RAW_exact']:
        raise ValueError('Reviewed menu author is not the exact historical87 source input subject')
    return dict(author_input_subject='historical qualified87/source5ea', physical_predecessor_subject='actual freshly qualified UI88',
        historical_author_input_RAW=expected, physical_predecessor_RAW={name: sha(Path(package) / name) for name in view['current_manifest']['files']} | {'export-manifest.json': sha(Path(package) / 'export-manifest.json')},
        unchanged54_source_and_native_inputs=True, physical_UI_images_must_be_preserved={name: sha(Path(package) / name) for name in PNG_SHA256},
        old_portrait_or_stock_is_current_physical=False, menu_source_reauthoring_or_native_replay_required=False)
