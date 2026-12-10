"""V2 typed Gengar fixed32 + exact static hidden-heavy descriptor observer.

Preserves V1's negative. No arbitrary NULL filtering, model/source generation,
simulation policy or numerical threshold change. Static geometry keeps all33.
"""
import ast
import hashlib
from pathlib import Path
import struct

ROOT=Path(__file__).absolute().parents[2]
BASE=Path(__file__).with_name('audit_movement_transitions_v1.py')
BASE_SHA='841b77bc4a554b00a4b9b6878167b79d769f1ac44453523fcb24ce72e495dffa'
AUX_RAW=bytes.fromhex('000000010000000000000000c3b21329000000000000000000000000000000003f8000003f8000003f800000')


def typed_domain(f):
    from scripts.gengar_runtime_layout import CONTRACT
    from scripts.gengar_action_contract import runtime_order,model_slots
    abi=CONTRACT['runtime_abi'];desc=abi['descriptor'];joints=abi['joints']
    heavy=abi['dynamic_attachments']['heavy_item']
    if heavy!={'engine_joint':36,'descriptor_index':32,'source':'hidden_part_3','inside_fixed_32_joint_array':False}:
        raise ValueError('Exact declared dynamic heavy domain differs')
    reports={}
    for detail,key in (('hi','high_offset'),('lo','low_offset')):
        actual=f.details[detail];head=actual['dobjdesc']
        if head!=desc[key] or len(actual['joints'])!=33:raise ValueError('Expected exact fixed32 plus named static heavy descriptor')
        for i,j in enumerate(joints):
            raw=f.char[head+i*44:head+(i+1)*44];node=actual['joints'][i];b=j['bind_local']
            if struct.unpack_from('>I',raw)[0]!=desc['kind_depth_words'][i] or node.index!=i or node.parent!=j['parent']:
                raise ValueError('Actual fixed32 word/parent differs at '+str(i))
            if raw[8:]!=struct.pack('>9f',*b['translation'],*b['rotation_radians'],*b['scale']):
                raise ValueError('Actual fixed32 full bind differs at '+str(i))
        at=head+32*44;extra=actual['joints'][32]
        if f.char[at:at+44]!=AUX_RAW or extra.index!=32 or extra.parent!=0 or extra.dl is not None:
            raise ValueError('Specific static hidden-heavy descriptor differs')
        if any(at<=field<at+44 for field in f.char_int) or f.char[at+44:at+52]!=bytes.fromhex('0000001200000000'):
            raise ValueError('Hidden-heavy relocation-free/sentinel boundary differs')
        reports[detail]=dict(static_descriptor_count=33,fixed_authored_count=32,head=head,
            all_fixed32_kind_parent_bind_exact=True,heavy_descriptor_index=32,heavy_game_joint=36,
            heavy_RAW=AUX_RAW.hex(),heavy_parent=0,heavy_DL=None,heavy_translation=list(extra.t),
            sentinel_descriptor_index=33,sentinel_RAW=f.char[at+44:at+52].hex())
    orders={}
    for flags in (1,0x40000001):
        order=runtime_order(flags)
        if 36 in order or [i for i in order if i>=4]!=list(range(4,36)) or set(model_slots(flags))!=set(range(32)):
            raise ValueError('Focused motion domain must be exact32 authored parts plus only declared structural prefix')
        orders[f'{flags:08X}']=list(order)
    return dict(details=reports,focused_actual_live_orders=orders,static33_not_projected_away=True,
        generic_NULL_filter_used=False,other_hidden_flag_combinations_qualified=False)


class Typed(ast.NodeTransformer):
    def __init__(self):self.hits=dict(schema=0,domain=0,report=0)
    def visit_Constant(self,n):
        if n.value=='gengar-current-ghost-movement-source-key-packed-transition-audit-v1':
            n.value='gengar-current-ghost-movement-source-key-packed-transition-audit-v2';self.hits['schema']+=1
        return n
    def visit_Expr(self,n):
        expected=ast.parse("need(len(joints)==32,'Actual32-joint native rig required')").body[0]
        if ast.dump(n)==ast.dump(expected):
            self.hits['domain']+=1;return ast.parse('typed_descriptor_domain=_typed_descriptor_domain(f)').body[0]
        return self.generic_visit(n)
    def visit_Call(self,n):
        if isinstance(n.func,ast.Attribute) and isinstance(n.func.value,ast.Name) and n.func.value.id=='report' and n.func.attr=='update' and any(k.arg=='clips' for k in n.keywords):
            n.keywords.append(ast.keyword(arg='typed_descriptor_domain',value=ast.Name(id='typed_descriptor_domain',ctx=ast.Load())));self.hits['report']+=1
        return self.generic_visit(n)


def main():
    raw=BASE.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=BASE_SHA:raise ValueError('Frozen negative V1 source differs')
    adapter=Typed();tree=adapter.visit(ast.parse(raw))
    if adapter.hits!=dict(schema=1,domain=1,report=1):raise ValueError('Exact typed-only V2 adapter shape differs')
    ns=dict(__name__='_gengar_frozen_V1_with_explicit_fixed32_heavy_observer',__file__=str(Path(__file__).absolute()),_typed_descriptor_domain=typed_domain)
    exec(compile(ast.fix_missing_locations(tree),str(BASE)+'::<typed32-plus-static-heavy-only>','exec'),ns)
    ns['main']()


if __name__=='__main__':main()
