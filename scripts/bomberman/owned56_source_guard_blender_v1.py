"""Exact owned280 guard without importing its unused packet/render producer graph.

No image module is supplied or replaced. The original source guard functions,
SAFE filesystem implementation and chain/need bodies remain authoritative.
"""
import ast
import hashlib
from pathlib import Path
from types import ModuleType,SimpleNamespace

from scripts.bomberman import hurt_audio_contract_v2 as SAFE

ROOT=Path(__file__).absolute().parents[2]
FILES={
 'scripts/bomberman/owned_captured_source56_v1.py':'9327c9261737c3a979dac5ab34d733d7f91da96ed261083df4e6f877afcc70d8',
 'scripts/bomberman/captured_tuck_matched_contract_v2.py':'ed5d59c08183b09064ddd43db8fb4ad97748c5a857f2be16f8a58f1164d5923f',
 'scripts/bomberman/capture_alignment_source_v1.py':'fecbbf810659111faff9a95639a4c5b805e5c96c0120457284e48bee6dbf3757',
 'scripts/bomberman/captured_tuck_source_contract_v1.py':'c49518c0c404441decef727ec1d81e7f781e9ab659545ff8623e44d21d3ac3a5',
 'scripts/bomberman/hurt_audio_contract_v2.py':'d94bc120f0357ff5ad1ce8e5a72fbcb207499e385916e0dde1e3e518111044b5'}


def sha(raw):return hashlib.sha256(raw).hexdigest()


def literal(tree,name):
    rows=[n for n in tree.body if isinstance(n,ast.Assign)and len(n.targets)==1
        and isinstance(n.targets[0],ast.Name)and n.targets[0].id==name]
    if len(rows)!=1:raise ValueError('Unique pinned declaration required: '+name)
    return ast.literal_eval(rows[0].value)


def load_guard():
    raw={name:(ROOT/name).read_bytes()for name in FILES}
    if any(sha(raw[name])!=want for name,want in FILES.items()):raise ValueError('Frozen actual guard/safety sources changed')
    own_name,private_name,need_name,role_name=list(FILES)[:4]
    private_tree=ast.parse(raw[private_name]);role_tree=ast.parse(raw[role_name])
    constants={n:literal(private_tree,n)for n in('PROFILE','SCENE','SCENE_SHA','PACKET_SHA')}
    packet=next(n for n in private_tree.body if isinstance(n,ast.Assign)and len(n.targets)==1
        and isinstance(n.targets[0],ast.Name)and n.targets[0].id=='PACKET')
    expected=ast.parse("'animations/'+ROLES.FILE_STEM+'.bin'",mode='eval').body
    if ast.dump(packet.value,include_attributes=False)!=ast.dump(expected,include_attributes=False):
        raise ValueError('Exact source-role packet name expression changed')
    constants['PACKET']='animations/'+literal(role_tree,'FILE_STEM')+'.bin'
    chain_node=next(n for n in private_tree.body if isinstance(n,ast.FunctionDef)and n.name=='chain')
    need_node=next(n for n in ast.parse(raw[need_name]).body if isinstance(n,ast.FunctionDef)and n.name=='need')
    namespace=dict(Path=Path,SAFE=SAFE)
    exec(compile(ast.Module(body=[chain_node,need_node],type_ignores=[]),'<exact source-only chain and need>','exec'),namespace)
    facade=SimpleNamespace(SAFE=SAFE,chain=namespace['chain'],need=namespace['need'],**constants)
    original=ast.parse(raw[own_name]);removed=[];body=[]
    alias=ast.parse('replay_packet,packet_metadata = PRIVATE.replay_packet,PRIVATE.packet_metadata').body[0]
    for node in original.body:
        if(isinstance(node,ast.ImportFrom)and node.module=='scripts.bomberman'
            and len(node.names)==1 and node.names[0].name=='captured_tuck_matched_contract_v2'and node.names[0].asname=='PRIVATE'):
            removed.append('unused_producer_import');continue
        if ast.dump(node,include_attributes=False)==ast.dump(alias,include_attributes=False):
            removed.append('unused_packet_aliases');continue
        body.append(node)
    if removed!=['unused_producer_import','unused_packet_aliases']:
        raise ValueError('Only the exact unused producer import and aliases may be omitted')
    module=ModuleType('_bomberman_exact_owned280_source_guard');module.__file__=str(ROOT/own_name)
    module.PRIVATE=facade
    exec(compile(ast.Module(body=body,type_ignores=[]),str(ROOT/own_name),'exec'),module.__dict__)
    guard_names=('sha','encode','canonical','public_profile','public_manifest','source_files','guard')
    context=dict(schema='bomberman-owned280-exact-source-guard-Blender-facade-v1',source_SHA256=FILES,
        unchanged_guard_function_AST_SHA256={n.name:sha(ast.dump(n,include_attributes=False).encode())for n in original.body
            if isinstance(n,ast.FunctionDef)and n.name in guard_names},
        exact_private_chain_AST_SHA256=sha(ast.dump(chain_node,include_attributes=False).encode()),
        exact_native_wrapper_need_AST_SHA256=sha(ast.dump(need_node,include_attributes=False).encode()),
        omitted_unused_exports=['replay_packet','packet_metadata'],image_service_synthesized=False,
        no_shared_module_or_source_file_mutated=True)
    return module,context
