"""Explicit private123/93 captured-subject adapter for frozen native engine845.

The full static private subject is authenticated before admitting its named
schema. Native initialization, services, controller opportunities, observers and
assertions remain unchanged; no93 scene is projected through the owned92 guard.
"""
from __future__ import annotations
import argparse
import ast
import json
from pathlib import Path
import sys

ROOT = Path(__file__).absolute().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.blitz import owned_movement_source_v1 as O
from scripts.blitz import grounded_tackle_compiled_v7 as C

BASE = ROOT / 'scripts/blitz/probe_native_movement_battle_v1.py'
BASE_SHA = '8458381c54e82f866e300e308fc049609f699f8d3563a2596e698dd5147a6308'


class Role(ast.NodeTransformer):
    def __init__(self):
        self.hits = dict(schema_tuple=0, message=0)

    def visit_Tuple(self, node):
        if all(isinstance(x, ast.Constant) for x in node.elts) and [x.value for x in node.elts] == [
                'blitz-private-movement-polish-compiled-v2', 'blitz-private-movement-polish-compiled-v3']:
            node.elts.append(ast.Constant(value=C.SCHEMA)); self.hits['schema_tuple'] += 1
        return self.generic_visit(node)

    def visit_Constant(self, node):
        if node.value == 'Explicit private movement compiled subject required':
            node.value = 'Explicit matched private123/93 compiled supported tackle subject required'; self.hits['message'] += 1
        return node


def main():
    p = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    for n in ('capture', 'output'):
        p.add_argument('--' + n, type=Path, required=True)
    for n in ('rom-sha256', 'symbols-sha256'):
        p.add_argument('--' + n, required=True)
    a, _ = p.parse_known_args()
    C.require_profile_pin()
    cap, out = O.chain(a.capture), O.chain(a.output)
    raw = BASE.read_bytes(); O.need(O.sha(raw) == BASE_SHA, 'Frozen native battle engine differs')
    build_raw = (cap / 'build.json').read_bytes()
    reader_raw = Path(C.__file__).read_bytes()
    subject = C.load(cap, a.rom_sha256, a.symbols_sha256)
    adapter = Role(); tree = adapter.visit(ast.parse(raw))
    O.need(adapter.hits == dict(schema_tuple=1, message=1), 'Frozen native engine schema shape differs')
    ns = dict(__name__='_blitz_private123_Ground93_native_v7', __file__=str(BASE))
    exec(compile(ast.fix_missing_locations(tree), str(BASE) + '::<explicit-private123-role-only>', 'exec'), ns)
    try:
        ns['main']()
    finally:
        O.need(BASE.read_bytes() == raw and (cap / 'build.json').read_bytes() == build_raw
               and Path(C.__file__).read_bytes() == reader_raw, 'Native engine/capture/subject reader changed')
        receipt = out / 'native-battle-context.json'
        if receipt.exists():
            report = json.loads(receipt.read_bytes())
            report.update(captured_subject_schema=C.SCHEMA, private93_profile_sha256=C.PROFILE_SHA,
                actual_subject_readback_sha256=subject['build']['compiled_readback_sha256'],
                frozen_native_engine_sha256=BASE_SHA, typed_reader_sha256=O.sha(reader_raw),
                metadata_adapter_sha256=O.sha(Path(__file__).read_bytes()), metadata_only_AST_matches=adapter.hits,
                native_initialization_and_observer_assertions_unchanged=True,
                source93_projected_into_owned92=False)
            receipt.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
