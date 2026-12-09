"""Exact private284 source guard without its unused packet producer imports.

No image functions or modules are substituted. All actual matched-source guard
bodies remain byte-authoritative, executed with the existing exact parent guard.
"""
import ast
import hashlib
from pathlib import Path
from types import ModuleType

from scripts.bomberman.owned56_source_guard_blender_v1 import load_guard as parent_guard

ROOT = Path(__file__).absolute().parents[2]
SOURCE = ROOT/'scripts/bomberman/owned_grab_step58_contract_v1.py'
SOURCE_SHA = '75cab0241c421b802f8e6d26b7bceb793217e5ec086aeb49a328d2a465628e15'


def load_guard():
    parent, context = parent_guard()
    raw = SOURCE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA:
        raise ValueError('Frozen actual private284 contract changed')
    original = ast.parse(raw); body=[]; removed=[]
    alias = ast.parse('replay_packet, packet_metadata = PARENT.replay_packet, PARENT.packet_metadata').body[0]
    for node in original.body:
        if (isinstance(node,ast.ImportFrom) and node.module=='scripts.bomberman'
                and len(node.names)==1 and node.names[0].name=='owned_captured_source56_v1'
                and node.names[0].asname=='PARENT'):
            removed.append('unused_producer_parent_import');continue
        if ast.dump(node,include_attributes=False)==ast.dump(alias,include_attributes=False):
            removed.append('unused_packet_aliases');continue
        body.append(node)
    if removed!=['unused_producer_parent_import','unused_packet_aliases']:
        raise ValueError('Only exact unused producer edges may be omitted')
    module=ModuleType('_bomberman_exact_private284_source_guard');module.__file__=str(SOURCE)
    module.PARENT=parent
    exec(compile(ast.Module(body=body,type_ignores=[]),str(SOURCE),'exec'),module.__dict__)
    names=('_parent_bytes','validate_authority','profile','restore_parent','matched_manifest','validate_matched_files','guard_matched')
    proof=dict(schema='bomberman-private284-exact-source-guard-Blender-facade-v1',
        source_SHA256={**context['source_SHA256'],SOURCE.relative_to(ROOT).as_posix():SOURCE_SHA},
        exact_parent_context=context,
        unchanged_guard_function_AST_SHA256={n.name:hashlib.sha256(ast.dump(n,include_attributes=False).encode()).hexdigest()
            for n in original.body if isinstance(n,ast.FunctionDef) and n.name in names},
        omitted_unused_exports=['replay_packet','packet_metadata'],
        image_service_synthesized=False,no_shared_module_or_source_file_mutated=True)
    return module,proof
