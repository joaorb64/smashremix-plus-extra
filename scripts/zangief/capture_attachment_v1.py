"""Closed source layer for HOLD attachment lifetime.

The source fix has bounded native capture/land/release evidence. Final compiled
scene/cleanup and manual acceptance are tracked separately; this guard admits
only the exact source candidate and does not confer gameplay acceptance.
"""
import copy
import hashlib
import json
from pathlib import Path

from scripts.zangief import ground_kit_contract as G

SUPPORTED_LAYER_SHA = 'b708a4126653337dda8d2df29d323de889eb10d726a843af5b1da6c0a32ad6be'
MARKER = 'capture-attachment-source.json'
KEY = '_capture_attachment_layer_v1'
OLD = b'Character.add_new_action_params(ZANGIEF, ZANGIEF_SPD_HOLD, -1, File.ZANGIEF_ANIM_SPD_HOLD, ZangiefMovesData.hold_moveset, 0x1)'
NEW = OLD[:-4] + b'0x10000001)'


def need(condition, message):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def base(proof):
    result = copy.deepcopy(proof)
    result.pop(KEY, None)
    return result


def marker(proof):
    layer = proof.get(KEY)
    need(isinstance(layer, dict) and digest(G.encode(layer)) == SUPPORTED_LAYER_SHA,
         'Exact supported HOLD source layer required')
    return layer


def main_source(proof):
    marker(proof)
    raw = G.main_source(base(proof))
    need(raw.count(OLD) == 1 and NEW not in raw, 'One original HOLD flags1 declaration required')
    result = raw.replace(OLD, NEW)
    need(result.replace(NEW, OLD) == raw, 'Only the HOLD flag token may change')
    return result


def manifest(package, proof):
    layer = marker(proof)
    result = G.manifest(package, base(proof))
    result['capture_attachment_fix'] = dict(source=MARKER, status=239, old_flags=1,
        new_flags=0x10000001, source_Actions_unchanged=17,
        native_experiment_SHA=layer['native_experiment_SHA'],
        compiled_delivery_and_manual_acceptance_tracked_separately=True)
    result['files'][MARKER] = G.record(MARKER, (Path(package) / MARKER).read_bytes())
    return result


def guard(package):
    package = Path(package)
    raw = (package / MARKER).read_bytes()
    need(digest(raw) == SUPPORTED_LAYER_SHA, 'Exact immutable HOLD source provenance required')
    layer = json.loads(raw)
    need(raw == G.encode(layer), 'Canonical HOLD source provenance encoding required')
    need(layer['schema'] == 'zangief-native-HOLD-attachment-lifetime-layer-v1'
         and layer['old_flags'] == 1 and layer['new_flags'] == 0x10000001
         and layer['status'] == 239, 'Named HOLD-only source layer required')
    old, actual = layer['baseline43_RAW'], G.inventory(package)
    need(len(old) == 43 and len(actual) == 44 and set(actual) == set(old) | {MARKER},
         'Exact baseline43 plus the owned source marker required')
    need(all(actual[n] == h for n, h in old.items() if n not in ('main.asm', 'export-manifest.json')),
         'One of41 preserved matched inputs changed')
    proof_raw = (package / 'ground-kit-source.json').read_bytes()
    need(digest(proof_raw) == G.SOURCE_PROOF_SHA256, 'Original source17 proof cannot be rebased')
    proof = json.loads(proof_raw)
    need(proof['schema'] == 'zangief-owned-crouch-five-tilt-layer-v1'
         and proof['source_sha256'] == G.SOURCE and proof['strict_audit_sha256'] == G.AUDIT,
         'Original selected source17 proof required')
    need(len(proof['all17_Actions']) == len(proof['animations']) == 17,
         'All17 source Actions and packets must remain')
    need(digest(G.main_source(proof)) == old['main.asm'], 'Original generator changed')
    need((package / 'animation_sources.json').read_bytes() == G.source_bindings(proof)
         and (package / 'tilt_data.asm').read_bytes() == G.commands(proof),
         'Preserved bindings or physical commands changed')
    for slot, row in proof['animations'].items():
        need(actual['animations/' + slot + '.bin'] == row['sha256'], 'Matched packet changed: ' + slot)
    proof[KEY] = layer
    need((package / 'main.asm').read_bytes() == main_source(proof), 'HOLD-only source regeneration differs')
    expected = manifest(package, proof)
    need((package / 'export-manifest.json').read_bytes() == G.encode(expected),
         'Complete matched export manifest differs')
    return proof, expected
