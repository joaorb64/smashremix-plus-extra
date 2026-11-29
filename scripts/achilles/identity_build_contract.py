"""Exact43/86 production branch; actual adoption pin is intentionally unset."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.achilles.identity_package import validate_complete, inventory
from scripts.achilles.identity_layer import SOURCE, CLIPS, BASELINE83, dictionary_sha

# Set only after coordinator review of the actual queued native gate and actual
# first/install/canonical-only complete86 repeat. No prospective-positive pin.
ACCEPTANCE_SHA256 = 'fc86a460264ac3091adc6e6e7b0270a03962930e0585979dad0496454a65e22c'
ACCEPTANCE = ROOT / 'artifacts/achilles/identity-20261128/production-acceptance-v3.json'
SCHEMA = 'achilles-quiet-identity-source-export-v6'
CANONICAL_INPUTDELAY_SHA256 = 'a7bf31d8878f167f6038b6847d9a2f455515e92d619d2f78a7e4752cfe4f80d6'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def need(value, message):
    if not value:
        raise ValueError(message)


def identity_branch(package, manifest=None):
    package = Path(package)
    m = manifest if manifest is not None else json.loads((package / 'source-manifest.json').read_text())
    signal = (m.get('own_quiet_identity') or m.get('schema') == SCHEMA or
              (package / 'AchillesIdentity.asm').is_file() or
              bool(set(m.get('animations', {})) & set(CLIPS)))
    if not signal:
        return False
    need(m.get('own_quiet_identity') is True and m.get('schema') == SCHEMA and
         m.get('own_recovery_throws') is True and m.get('own_spear_combat') is True and
         m.get('own_spear_normals') is True, 'Exact guarded43 identity schema and prior groups required')
    actual, raw = validate_complete(package)
    need(actual == m and len(raw) == 86 and len(m['animations']) == 43 and
         len(m['quiet_identity']['original83_RAW']) == 83,
         'Complete captured/installed86 including all support/images required')
    return True


def adoption(package):
    package = Path(package)
    need(identity_branch(package), 'Actual matched identity86 required')
    need(isinstance(ACCEPTANCE_SHA256, str) and len(ACCEPTANCE_SHA256) == 64,
         'Actual native identity and complete86 install/repeat adoption pin is unset; no prospective build approval')
    need(ACCEPTANCE.is_file() and sha(ACCEPTANCE) == ACCEPTANCE_SHA256,
         'Exact reviewed actual adoption receipt required')
    record = json.loads(ACCEPTANCE.read_text())
    need(record['schema'] == 'achilles-reviewed-complete86-native-identity-adoption-v1' and
         record['accepted_for_fresh_build'] is True and record['canonical_only_repeat_from_installed_source'] is True and
         record['source_sha256'] == SOURCE and record['actual_live_gameplay_verified'] is False,
         'Actual reviewed adoption/reproduction facts required')
    current = inventory(package)
    need(record['full86_RAW'] == current and len(current) == 86, 'Reviewed complete86 current RAW differs')
    for name in ('first86_package', 'canonical_repeat86_package'):
        location = Path(record[name])
        _, raw = validate_complete(location)
        need(raw == current and location.resolve() != package.resolve(), 'Actual independent first/repeat full86 differs')
    need(Path(record['first86_package']).resolve() != Path(record['canonical_repeat86_package']).resolve(),
         'First and repeat must be separate actual exports/compositions')
    original = json.loads((package / 'source-manifest.json').read_text())['quiet_identity']['original83_RAW']
    need(dictionary_sha(original) == BASELINE83 and inventory(Path(record['original83_backup'])) == original,
         'Immutable complete original83 backup required')
    native_path = Path(record['native_identity']['path'])
    need(sha(native_path) == record['native_identity']['sha256'], 'Actual prospective native receipt changed')
    native = json.loads(native_path.read_text())
    need(native['schema'] == 'achilles-prospective43-owned-quiet-identity-native-v1' and native['pass_all'] is True and
         native['actual_source_sha256'] == SOURCE and native['actual_new_clip_sha256'] == CLIPS and
         native['compiled_new_File_proof'] is False,
         'Actual completed queued native identity gate required; no compiled File claim')
    rows = native['rows']
    need([(r['initial'], r['tick']) for r in rows] == [('IDLE', i) for i in range(241)] + [('TAUNT', i) for i in range(61)] and
         all(r['maximum_native25_TRS_error'] <= 1e-4 and r['quiet_END'] and r['actual_flags'] == 0 for r in rows),
         'Every actual native Idle/two-cycle and finite Taunt row required')
    finish = native['finite_end_rows']
    need(len(finish) == 5 and finish[0]['tick'] == 60 and finish[0]['source_slot'] == 'TAUNT' and
         [r['post_matched_Idle_tick'] for r in finish[1:]] == [1, 2, 3, 4], 'Actual finite60/own Idle constructor boundary required')
    return record, current
