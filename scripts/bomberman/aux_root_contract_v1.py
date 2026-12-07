"""Versioned raw-source producer selection; compiled/native evidence is separate."""
import hashlib
import json
from pathlib import Path
import yaml


def select_aux_contract(source: Path, manifest: dict) -> dict:
    source = source.resolve()
    hashes = {}
    def read_checked(name):
        raw = (source/name).read_bytes()
        actual = hashlib.sha256(raw).hexdigest()
        if actual != manifest.get('files', {}).get(name):
            raise ValueError('Source-manifest hash mismatch: '+name)
        hashes[name] = actual
        return raw
    config = yaml.safe_load(read_checked('config.yaml'))
    raw = read_checked('main.bin')
    rows = [line.strip() for line in read_checked('main_reqlist.txt').decode('utf-8-sig').splitlines() if line.strip()]
    prefix = ['00CA MARIO moveset', '0164', '00CC']+['${CHARACTER}']*28+['${SHIELD_POSE}']*9+['${CHARACTER}']
    pending = config.get('extend_main_reqlist', 0)
    if 'extend_main_reqlist' in config:
        if type(pending) is not int or pending != 2:
            raise ValueError('Only the exact deferred two-anchor extension is supported')
        wanted = prefix+['${FILE_6}', '${FILE_7}', 'END OF REQ LIST']
        producer, contract = 'export_v9', 'original-Jet-deferred43-v1'
    else:
        wanted = prefix+['END OF REQ LIST']
        producer, contract = 'export_v7', 'original-Jet-raw41-v1'
    if rows != wanted or len(raw) != 1904 or config.get('offsets', {}).get('main') != ['0420', '0000']:
        raise ValueError('Unsupported raw Main size/offsets/request prefix or already materialized pending anchors')
    if config.get('files') != [['bomb', '0040', '3FFFC'], ['sprites', '0014', '3FFFC'], '0x129', '0x0']:
        raise ValueError('Unsupported owned auxiliary file assignments')
    return dict(contract=contract, producer=producer, pending_stock_processor_anchor_slots=pending,
        raw_Main_bytes=len(raw), declared_request_rows=len(rows)-1, resolved_source_package=str(source),
        input_RAW_sha256=hashes, blend_sha256=manifest['blend_sha256'],
        manifest_canonical_sha256=hashlib.sha256(json.dumps(manifest, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest(),
        compiled_graph_verified=False, native_publication_verified=False)
