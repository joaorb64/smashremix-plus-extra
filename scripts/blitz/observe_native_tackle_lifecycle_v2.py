"""Passive V1 successor recording actual status preservation and motion rows.

The frozen lifecycle experiment, scheduler calls and assertions are unchanged.
Only two read-only fields and schema/provenance labels are added privately.
"""
from __future__ import annotations
import ast
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).absolute().parents[2]
BASE=ROOT/'scripts/blitz/observe_native_tackle_lifecycle_v1.py'
BASE_SHA='70e61d0638aabbee9e5264c1ebe23f591490fdef1c0f7e6d211c2fd90b78afb5'


def need(ok,message):
    if not ok:raise ValueError(message)


def sha(raw):return hashlib.sha256(raw).hexdigest()


class Fields(ast.NodeTransformer):
    def __init__(self):self.hits=dict(schema=0,preserve_flags=0,motion_descriptor=0)

    def visit_Constant(self,node):
        if node.value=='blitz-grounded-native-GC-Man-spear-lifecycle-v1':
            node.value='blitz-grounded-native-GC-Man-spear-lifecycle-v2';self.hits['schema']+=1
        return node

    def visit_Call(self,node):
        node=self.generic_visit(node)
        if isinstance(node.func,ast.Name) and node.func.id=='dict':
            keys={k.arg for k in node.keywords}
            if {'id','kind','tick','args','return_pc','SP','before','ancestry'}<=keys:
                node.keywords.append(ast.keyword(arg='native_SetStatus_preserve_flags',
                    value=ast.parse("q.read(q.r[29]+0x10) if name=='SetStatus' else None",mode='eval').body))
                self.hits['preserve_flags']+=1
            if {'status','motion','clock_word','clock','ga','event_cursor','TopN','velocity_words'}<=keys:
                node.keywords.append(ast.keyword(arg='actual_motion_descriptor',
                    value=ast.Call(func=ast.Name(id='_descriptor',ctx=ast.Load()),args=[],keywords=[])))
                self.hits['motion_descriptor']+=1
        return node


def observe(context):
    raw=BASE.read_bytes();need(sha(raw)==BASE_SHA,'Frozen V1 lifecycle helper differs')
    q=context['cpu'];fp=context['fp'];g=context['actor']
    def descriptor():
        need(q.read(g+0x84)==fp,'Native actor join changed')
        data=q.read(fp+0x9C4);motion=q.read(fp+0x28);params=q.read(data+0x64);count=q.read(data+0x6C)
        need(0<count<=512,'Actual native motion extent is invalid')
        if motion>=count:return dict(FTData=data,motion=motion,count=count,descriptor=None,
                                    reason='Actual out-of-array motion sentinel; not a published row')
        row=[q.read(params+motion*12+i*4) for i in range(3)]
        return dict(FTData=data,motion=motion,count=count,descriptor_address=params+motion*12,
                    File_id=row[0],moveset_offset=row[1],flags=row[2])
    adapter=Fields();tree=adapter.visit(ast.parse(raw))
    need(adapter.hits==dict(schema=1,preserve_flags=1,motion_descriptor=1),
         'Frozen lifecycle source shape differs: '+repr(adapter.hits))
    ns=dict(__name__='_blitz_native_tackle_lifecycle_private_v2',__file__=str(Path(__file__).absolute()),
            _descriptor=descriptor)
    exec(compile(ast.fix_missing_locations(tree),str(BASE)+'::<native-metadata-fields-only>','exec'),ns)
    receipt=Path(context['output'])/'tackle-lifecycle/native-tackle-lifecycle.json'
    try:result=ns['observe'](context)
    finally:
        need(BASE.read_bytes()==raw,'Frozen V1 helper changed')
        if receipt.exists():
            report=json.loads(receipt.read_bytes())
            report.update(frozen_V1_helper_sha256=BASE_SHA,passive_adapter_AST_matches=adapter.hits,
                native_lifecycle_calls_and_acceptance_unchanged=True)
            receipt.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    result['receipt_sha256']=sha(receipt.read_bytes());return result
