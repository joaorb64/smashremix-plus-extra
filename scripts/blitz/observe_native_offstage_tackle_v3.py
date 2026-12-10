"""Correct only the Fall return preservation-mask assertion in frozen V2.

Stock Fall preserves FASTFALL (0x8). This is distinct from animation reset and
does not alter any native call, input, pose, status, physics or result.
"""
from __future__ import annotations
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).absolute().parents[2]
BASE = ROOT / 'scripts/blitz/observe_native_offstage_tackle_v2.py'
BASE_SHA = '149047f54e0cf0466a2e7f7958cfd423dec1684c962b39e2436fb520dc0bb8f6'
WORDS = {0x800E70E8: 0x32080008, 0x800E7100: 0x15000003,
         0x800E7108: 0x31EA00F7, 0x800E710C: 0xA22A018D}


def need(ok, message):
    if not ok:
        raise ValueError(message)


def fix_guard(tree):
    class Guard(ast.NodeTransformer):
        def __init__(self):
            self.hits = 0

        def visit_Compare(self, node):
            target = ast.parse("returns[0]['native_SetStatus_preserve_flags'] == 0", mode='eval').body
            if ast.dump(node) == ast.dump(target):
                node.comparators[0] = ast.Constant(value=8); self.hits += 1
            return self.generic_visit(node)
    adapter = Guard(); tree = adapter.visit(tree)
    need(adapter.hits == 1, 'Exactly one frozen offstage Fall flags0 guard required')
    return tree


class Composition(ast.NodeTransformer):
    def __init__(self):
        self.hits = dict(schema=0, inner_guard=0)

    def visit_Constant(self, node):
        if node.value == 'blitz-natural-right-run-CU-offstage-air-spear-native-lifecycle-v2':
            node.value = 'blitz-natural-right-run-CU-offstage-air-spear-native-lifecycle-v3'
            self.hits['schema'] += 1
        return node

    def visit_Assign(self, node):
        target = ast.parse('tree = adapter.visit(ast.parse(raw))').body[0]
        if ast.dump(node) == ast.dump(target):
            node.value = ast.Call(func=ast.Name(id='_fix_fall_guard', ctx=ast.Load()),
                                  args=[node.value], keywords=[])
            self.hits['inner_guard'] += 1
        return self.generic_visit(node)


def observe(context):
    raw = BASE.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == BASE_SHA, 'Frozen offstage V2 differs')
    q = context['cpu']
    observed = {at: q.read(at, instruction=True) for at in WORDS}
    need(observed == WORDS and not any(at in q.traps for at in WORDS),
         'Matching native FASTFALL preservation branch differs or is trapped')
    adapter = Composition(); tree = adapter.visit(ast.parse(raw))
    need(adapter.hits == dict(schema=1, inner_guard=1), 'Frozen offstage V2 composition differs')
    ns = dict(__name__='_blitz_offstage_native_preserve_fastfall_v3',
              __file__=str(Path(__file__).absolute()), _fix_fall_guard=fix_guard)
    exec(compile(ast.fix_missing_locations(tree), str(BASE) + '::<stock-Fall-mask-only>', 'exec'), ns)
    receipt = Path(context['output']) / 'tackle-lifecycle/native-tackle-lifecycle.json'
    try:
        result = ns['observe'](context)
    finally:
        need(BASE.read_bytes() == raw, 'Frozen offstage V2 changed')
        if receipt.exists():
            report = json.loads(receipt.read_bytes())
            report.update(frozen_offstage_V2_sha256=BASE_SHA, exact_Fall_preserve_mask=8,
                preserve_mask_meaning='FTSTATUS_PRESERVE_FASTFALL only; no pose or animation override',
                native_FASTFALL_branch_words={hex(at): hex(w) for at, w in observed.items()},
                narrow_Fall_mask_AST_matches=adapter.hits,
                primary_Fall_source='https://raw.githubusercontent.com/VetriTheRetri/ssb-decomp-re/572a747d8171137718fad472c5d7473dc7309ffd/src/ft/ftcommon/ftcommonfall.c',
                V2_negative_unchanged=True, no_native_semantics_or_input_change=True)
            receipt.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    result['receipt_sha256'] = hashlib.sha256(receipt.read_bytes()).hexdigest()
    return result
