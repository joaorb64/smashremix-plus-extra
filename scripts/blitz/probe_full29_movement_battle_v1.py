"""Explicit full29 capture-role adapter for the frozen native battle fixture.

Only the accepted input schema/message change. Current owned122 is validated
before the unchanged native initialization and selected observer run. No ROM,
actor, RAM, native status or animation result is substituted.
"""
from __future__ import annotations
import argparse
import ast
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz import owned_movement_source_v1 as O

BASE=ROOT/'scripts/blitz/probe_native_movement_battle_v1.py'
BASE_SHA='8458381c54e82f866e300e308fc049609f699f8d3563a2596e698dd5147a6308'
SCHEMA='blitz-full29-finishing-native-capture-v1'


class Role(ast.NodeTransformer):
    def __init__(self):self.hits=dict(schema_tuple=0,message=0)

    def visit_Tuple(self,node):
        if all(isinstance(x,ast.Constant) for x in node.elts) and [x.value for x in node.elts]==[
                'blitz-private-movement-polish-compiled-v2','blitz-private-movement-polish-compiled-v3']:
            node.elts.append(ast.Constant(value=SCHEMA));self.hits['schema_tuple']+=1
        return self.generic_visit(node)

    def visit_Constant(self,node):
        if node.value=='Explicit private movement compiled subject required':
            node.value='Explicit matched movement/full29 compiled subject required';self.hits['message']+=1
        return node


def main():
    p=argparse.ArgumentParser(add_help=False,allow_abbrev=False)
    p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a,_=p.parse_known_args();cap=O.chain(a.capture);out=O.chain(a.output)
    raw=BASE.read_bytes();O.need(O.sha(raw)==BASE_SHA,'Frozen battle initialization helper differs')
    build_raw=(cap/'build.json').read_bytes();build=json.loads(build_raw)
    O.need(build['schema']==SCHEMA,'This named adapter requires an honest actual full29 capture role')
    subject=O.guard(cap/'inputs')
    O.need(len(subject['inventory'])==122 and subject['inventory']==build['package_sha256'],
           'Exact whole owned122 source snapshot required; no projected private trial')
    adapter=Role();tree=adapter.visit(ast.parse(raw))
    O.need(adapter.hits==dict(schema_tuple=1,message=1),'Frozen native fixture source shape differs')
    ns=dict(__name__='_blitz_full29_native_battle_private_v1',__file__=str(BASE))
    exec(compile(ast.fix_missing_locations(tree),str(BASE)+'::<explicit-full29-input-role-only>','exec'),ns)
    try:ns['main']()
    finally:
        O.need(BASE.read_bytes()==raw and (cap/'build.json').read_bytes()==build_raw,
               'Frozen native helper/full29 capture metadata changed')
        receipt=out/'native-battle-context.json'
        if receipt.exists():
            report=json.loads(receipt.read_bytes())
            report.update(captured_subject_schema=SCHEMA,owned122_profile_sha256=subject['profile_sha256'],
                frozen_native_fixture_sha256=BASE_SHA,metadata_only_adapter_SHA256=O.sha(Path(__file__).read_bytes()),
                metadata_only_AST_matches=adapter.hits,native_initialization_and_observer_assertions_unchanged=True)
            receipt.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':main()
