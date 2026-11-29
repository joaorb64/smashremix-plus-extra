"""Unbound quiet arrival source study; E0..E3 and menu roles stay separate."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / 'extra_characters/SubZero'
CAPTURE = ROOT / 'artifacts/subzero/builds/20261128-152546-497080'
SOURCE = '07b89a5285c080117075699eab6b1afdbc4a2b8fe631dffa78d27318b2fc668e'
MANIFEST = '21f8a50db7173729f8dcf30566e7f83b8a6bf362e4bc70d9227e7594b9d16b2b'
QUALIFICATION = '2f9bd80377a025f948afd9e7d872b6d6e4371e009c5f6a4e7cbf0ea5ea8ff279'
OLD_V8 = ROOT / 'artifacts/subzero/presentation-next-20261127/native-entrance-reference-v8.json'
OLD_V8_SHA = 'dbb74df96995c3a05db3cba41c27460850e393cb5e1e3283405dcacbe5f0dbf8'
ENTRY = {
    'ENTRY_START': dict(duration=90, loop=False, proposed_actions=[0xE0, 0xE1],
        meaning='Idle0 to quiet ready hold; two facing roles may share one body resource'),
    'ENTRY_END': dict(duration=30, loop=False, proposed_actions=[0xE2, 0xE3],
        meaning='same ready hold to exact Idle0; real Wait constructor remains a native gate'),
}
CONTACTS = {'ENTRY_START': (0, 6, 12, 24, 36, 48, 60, 72, 84, 90),
            'ENTRY_END': (0, 3, 6, 9, 12, 15, 18, 24, 27, 30)}
PINS = dict(author=None, strict482=None, source_packed_full_visual=None,
            actual_current129_reference=None, own_entry_native=None,
            matched_export=None, install=None, canonical_repeat=None,
            public_qualification=None, live_gameplay=None)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def baseline_guard():
    """Actual current95 and qualified129; historical6874 is never authority."""
    from scripts.subzero.menu_contract import outer_guard
    outer_guard(PACKAGE)
    manifest = read(PACKAGE / 'export-manifest.json')
    if sha(PACKAGE / 'export-manifest.json') != MANIFEST or sha(PACKAGE / 'subzero.blend') != SOURCE:
        raise ValueError('Exact qualified compact95/source59 required')
    baseline = {name: sha(PACKAGE / name) for name in sorted(set(manifest['files']) | {'export-manifest.json'})}
    qpath = CAPTURE / 'menu95-qualification.json'
    q, build = read(qpath), read(CAPTURE / 'build.json')
    if sha(qpath) != QUALIFICATION or not q['pass_all'] or (q['unique_checks'], q['data_checks'], q['native_checks'], q['source_Actions'], q['registered_clips'], q['actual_public_wrapper_exit_code']) != (129, 50, 79, 59, 59, 0):
        raise ValueError('Actual completed129 source/native/menu qualification required')
    if sha(build['captured_rom']) != q['rom_sha256'] or sha(build['symbols']) != q['symbols_sha256'] or len(baseline) != 95 or len(manifest['animations']) != 59:
        raise ValueError('Exact qualified ROM/symbols/complete95/59 required')
    if any(sha(CAPTURE / 'source-inputs' / name) != value for name, value in baseline.items()):
        raise ValueError('Every current95 physical file must match qualified capture')
    old = read(OLD_V8)
    if sha(OLD_V8) != OLD_V8_SHA or old['pass_all'] or old['source_saved'] or old['production_changed']:
        raise ValueError('Preserve actual failed inherited V8 as negative evidence')
    return baseline


def sample_counts():
    return dict(integer_poses=122, quarter_poses=482, contact_poses=20)
