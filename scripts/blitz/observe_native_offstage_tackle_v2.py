"""Correct MP group-count versus actual carrier-index domains in frozen V1.

The matching native code reads geometry.group_count as u16. Its line-info rows
contain independent carrier IDs; their count is not the carrier-array extent.
Retain V1's failure and every input/lifecycle/physics assertion unchanged.
"""
from __future__ import annotations
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).absolute().parents[2]
BASE = ROOT / 'scripts/blitz/observe_native_offstage_tackle_v1.py'
BASE_SHA = '1c34cf5c82f9e16e9d5d591f8a85dfd7b752156fa83ab0c865382706629d76eb'


def need(ok, message):
    if not ok:
        raise ValueError(message)


class Domains(ast.NodeTransformer):
    def __init__(self):
        self.hits = dict(stage_argument=0, stage_call=0, domain_guard=0, schema=0)

    def visit_Constant(self, node):
        if node.value == 'blitz-natural-right-run-CU-offstage-air-spear-native-lifecycle-v1':
            node.value = 'blitz-natural-right-run-CU-offstage-air-spear-native-lifecycle-v2'
            self.hits['schema'] += 1
        return node

    def visit_FunctionDef(self, node):
        node = self.generic_visit(node)
        if node.name == 'stage_runway':
            need([x.arg for x in node.args.args] == ['q', 'fp', 'top'], 'Frozen runway signature differs')
            node.args.args.append(ast.arg(arg='observation'))
            self.hits['stage_argument'] += 1
        return node

    def visit_Call(self, node):
        node = self.generic_visit(node)
        if isinstance(node.func, ast.Name) and node.func.id == 'stage_runway':
            need(len(node.args) == 3 and not node.keywords, 'Frozen runway call differs')
            node.args.append(ast.parse("report.setdefault('stage_proof_before_guards', {})", mode='eval').body)
            self.hits['stage_call'] += 1
        return node

    def visit_Expr(self, node):
        node = self.generic_visit(node)
        call = node.value
        if (isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == 'need'
                and len(call.args) == 2 and isinstance(call.args[1], ast.Constant)
                and call.args[1].value == 'Actual support is not an ordinary floor'):
            expected = ast.parse("kind == 0 and yak < q.read(geometry, 2)", mode='eval').body
            need(ast.dump(call.args[0]) == ast.dump(expected), 'Frozen support-domain guard differs')
            self.hits['domain_guard'] += 1
            return ast.parse('''
group_count = q.read(geometry, 2)
carrier_count = q.read(0x8013138C)
group_table = q.read(geometry + 0x10)
carrier_table = q.read(0x80131304)
observation.update(geometry=geometry, geometry_header_RAW=block(q, geometry, 0x1C).hex(),
    support_line=line, support_info_RAW=block(q, info + line * 10, 10).hex(),
    group_count_u16=group_count, carrier_count_u32=carrier_count,
    group_table=group_table, carrier_table=carrier_table, support_yakumono=yak, support_kind=kind)
count_words = {0x800FC0CC:0x3C068013, 0x800FC0D0:0x8CC61368,
    0x800FC0DC:0x94CE0000, 0x800FC0EC:0x8CC50010,
    0x800FC124:0x24A50012, 0x800FC13C:0x94D90000,
    0x800FB5B4:0x00062080, 0x800FB5B8:0x0C001260,
    0x800FB5C8:0xAC221304, 0x800FB7FC:0xAC26138C}
observation['native_count_and_carrier_allocation_words'] = {hex(at):hex(q.read(at,instruction=True)) for at in count_words}
need(all(q.read(at,instruction=True) == word for at,word in count_words.items()),
     'Native u16 group iteration and independent carrier allocation ABI differs')
need(0 < group_count <= 256 and 0 < carrier_count <= 1024
     and q.region(group_table, group_count * 18) is not None
     and q.region(carrier_table, carrier_count * 4) is not None,
     'Actual native group/carrier table domains are invalid')
group_rows = []
for group_index in range(group_count):
    raw_group = block(q, group_table + group_index * 18, 18)
    fields = struct.unpack('>9H', raw_group)
    group_rows.append(dict(index=group_index, RAW=raw_group.hex(), carrier=fields[0],
        floor_first=fields[1], floor_count=fields[2]))
observation['actual_line_info_groups'] = group_rows
owners = [r for r in group_rows if r['floor_first'] <= line < r['floor_first'] + r['floor_count']]
need(kind == 0 and yak < carrier_count and len(owners) == 1 and owners[0]['carrier'] == yak,
     'Actual ordinary floor/carrier is not owned by the exact native line-info group')
''').body
        return node


def observe(context):
    raw = BASE.read_bytes()
    need(hashlib.sha256(raw).hexdigest() == BASE_SHA, 'Frozen offstage V1 differs')
    adapter = Domains(); tree = adapter.visit(ast.parse(raw))
    need(adapter.hits == dict(stage_argument=1, stage_call=1, domain_guard=1, schema=1),
         'Frozen offstage V1 shape differs: ' + repr(adapter.hits))
    ns = dict(__name__='_blitz_native_offstage_v2_private', __file__=str(Path(__file__).absolute()))
    exec(compile(ast.fix_missing_locations(tree), str(BASE) + '::<native-MP-domains-only>', 'exec'), ns)
    receipt = Path(context['output']) / 'tackle-lifecycle/native-tackle-lifecycle.json'
    try:
        result = ns['observe'](context)
    finally:
        need(BASE.read_bytes() == raw, 'Frozen offstage V1 changed')
        if receipt.exists():
            report = json.loads(receipt.read_bytes())
            report.update(frozen_offstage_V1_sha256=BASE_SHA, native_MP_domain_adapter_AST_matches=adapter.hits,
                MP_count_width_u16_unchanged=True,
                native_group_count_is_not_carrier_array_extent=True,
                V1_failure_retained=True)
            receipt.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    result['receipt_sha256'] = hashlib.sha256(receipt.read_bytes()).hexdigest()
    return result
