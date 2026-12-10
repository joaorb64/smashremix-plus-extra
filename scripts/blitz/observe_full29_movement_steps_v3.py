"""Full29 successor: prove boot3C DMA, then use the actual custom ROM mapping.

The frozen twelve status/Step cases, native calls and every pose/ABI assertion
remain unchanged. Only bounded custom-instruction expected-byte lookup changes.
"""
from __future__ import annotations
import ast
import hashlib
import json
from pathlib import Path
import struct

ROOT=Path(__file__).absolute().parents[2]
BASE=ROOT/'scripts/blitz/observe_native_movement_steps_v2.py'
BASE_SHA='4612de8fdcb055cc715ebe73859aeb747343a8491bf8838f7ac9d77905b96cd6'
BOOTCODE_SHA='bf3620d30817007091ebe9bddd1b88c23b8a0052170b3309cde5b6b4238e45e7'
OLD='            elif 0x80400000<=address<0x80800000:offset=address-0x80400000+0x2C00000;expected=rom.data[offset:offset+size]\n'
NEW='            elif 0x80400000<=address<0x80800000:offset=rom.offset(address);expected=rom.block(address,size)\n'


def sha(raw):return hashlib.sha256(raw).hexdigest()


def need(ok,message):
    if not ok:raise ValueError(message)


def boot_mapping(context):
    rom=context['rom'];q=context['cpu'];labels=context['labels'];data=rom.data
    need(data[:4]==bytes.fromhex('80371240') and data[0x20:0x34].rstrip(b' ')==b'REMIX EXTRA SRAM96'
         and data[0x3C:0x40]==b'EDE\x40','Explicit full29 ED40 SRAM96 ROM required')
    need(sha(data[0x40:0x1000])==BOOTCODE_SHA and struct.unpack_from('>I',data,8)[0]==0x80100400,
         'Matching owned US bootcode and entry required')
    dest=0x80400000;source=0x03C00000;heap=labels['custom_heap'];pointer=labels['custom_heap_address']
    need(dest<heap<0x80800000 and heap&3==0 and pointer==heap-4,'Actual compiled heap extent differs')
    length=(((heap-dest)>>16)+1)<<16
    need(dest+length<=0x80800000 and source+length<=len(data),'Complete bounded boot3C payload required')
    boot=labels['Boot.load_'];need(dest<=boot<pointer,'Actual boot callback outside loaded program')
    jump=lambda a,link=False:(0x0C000000 if link else 0x08000000)|((a>>2)&0x03FFFFFF)
    expected=(jump(0x80002CA0,True),0x24060100,0x3C0403C0,0x3C058040,
              jump(0x80002CA0,True),0x3C060000|(length>>16),jump(boot),0)
    actual=struct.unpack_from('>8I',data,0x1038)
    need(actual==expected,'Exact compiled Boot3C DMA instructions differ from current symbols/extent')
    need(struct.unpack_from('>2I',data,0x1234)==(jump(0x80000438),0),'Actual boot entry hook differs')
    pointer_offset=source+pointer-dest
    need(struct.unpack_from('>I',data,pointer_offset)[0]==heap,'Actual boot-loaded heap pointer differs')
    need(getattr(rom,'source',None)==source and rom.offset(dest)==source and rom.offset(pointer)==pointer_offset,
         'Actual ROM reader does not implement the proved boot3C mapping')
    need(bytes(q.read(0x80000438+i,1) for i in range(32))==data[0x1038:0x1058],
         'Mapped native boot instruction words differ')
    need(rom.block(boot,16)==data[source+boot-dest:source+boot-dest+16],
         'Actual bounded custom callback mapping differs')
    return dict(schema='blitz-full29-compiled-boot3C-custom-instruction-map-v1',passed=True,
        source=source,destination=dest,length=length,custom_heap=heap,custom_heap_pointer=pointer,
        boot_callback=boot,boot_instruction_words=list(actual),ROM_sha256=context['ROM_sha256'],
        static_boot_contract_only=True,live_boot_or_GPU_claimed=False)


class Mapping(ast.NodeTransformer):
    def __init__(self):self.hits=0

    def visit_Assign(self,node):
        if any(isinstance(t,ast.Name) and t.id=='pairs' for t in node.targets):
            need(isinstance(node.value,ast.List),'Frozen mapping adapter pairs shape differs')
            node.value.elts.append(ast.Tuple(elts=[ast.Constant(value=OLD),ast.Constant(value=NEW)],ctx=ast.Load()))
            self.hits+=1
        return self.generic_visit(node)


def observe(context):
    raw=BASE.read_bytes();need(sha(raw)==BASE_SHA,'Frozen private2C battle Step observer differs')
    proof=boot_mapping(context)
    proof_path=Path(context['output'])/'full29-boot3C-instruction-mapping.json'
    need(not proof_path.exists(),'Fresh mapping proof output required')
    proof_path.write_text(json.dumps(proof,indent=2)+'\n',encoding='utf-8')
    adapter=Mapping();tree=adapter.visit(ast.parse(raw));need(adapter.hits==1,'Expected exactly one private mapping-list addition')
    ns=dict(__name__='_blitz_full29_step_actual_mapping_private',__file__=str(Path(__file__).absolute()))
    exec(compile(ast.fix_missing_locations(tree),str(BASE)+'::<proved-actual-custom-ROM-mapping-only>','exec'),ns)
    receipt=Path(context['output'])/'movement-steps/native-movement-steps.json'
    try:result=ns['observe'](context)
    finally:
        need(BASE.read_bytes()==raw,'Frozen private observer changed')
        if receipt.exists():
            report=json.loads(receipt.read_bytes())
            report.update(full29_custom_mapping_observer='blitz-full29-status-Step-actual-mapping-v3',
                frozen_private_V2_observer_sha256=BASE_SHA,boot3C_mapping_proof=proof,
                boot3C_mapping_proof_sha256=sha(proof_path.read_bytes()),mapping_only_AST_matches=adapter.hits,
                native_status_animation_and_pose_assertions_unchanged=True)
            receipt.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    result['receipt_sha256']=sha(receipt.read_bytes());return result
