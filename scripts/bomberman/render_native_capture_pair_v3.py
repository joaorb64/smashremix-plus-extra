"""V5 paired CPU renderer: primary-proven u8 DObj.flags interpretation.

The immutable V1 renderer has two producer filename substitutions and one
visibility-predicate field-width correction. Its raw word/header agreement,
subject, graph, geometry and rendering checks otherwise remain exact.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import sys
import types

ROOT = Path(__file__).absolute().parents[2]
BASE = ROOT / 'scripts/bomberman/render_native_capture_pair_v1.py'
BASE_SHA256 = 'd592a4f4090400b48ef26de34d6ae57e4852d6fc1918942dd15b04b84c9b3c0c'
PRIMARY = ROOT / 'artifacts/css-stability-audit-20261129/objtypes.h'
PRIMARY_SHA256 = '08b5b3edd14d8576d29aef2a69cd088fdc2c7de25ec86c85076fd2cab42310af'
OLD = 'scripts/bomberman/probe_native_lower_grab_control_v4.py'
NEW = 'scripts/bomberman/probe_native_lower_grab_control_v5.py'
OLD_TEST = "nodes[at]['flags54'] == 0"
NEW_TEST = "bytes.fromhex(nodes[at]['header88'])[0x54] == 0"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def adapted_tree(raw, primary_raw):
    if sha(raw) != BASE_SHA256 or sha(primary_raw) != PRIMARY_SHA256:
        raise ValueError('Exact frozen renderer and primary DObj declaration required')
    declaration = primary_raw.split(b'struct DObj                 // Draw Object',1)[1].split(b'struct SObj',1)[0]
    if not all(part in declaration for part in
               (b'u8 flags;',b'ub8 is_anim_root;',b'u8 xobjs_num;',b'XObj *xobjs[5];')):
        raise ValueError('Primary flags/adjacent-field declaration differs')
    old_test, new_test = (ast.parse(text,mode='eval').body for text in (OLD_TEST,NEW_TEST))
    dump = lambda value:ast.dump(value,include_attributes=False)
    tree, changes = ast.parse(raw), {'producer':[],'flags_width':[]}
    class CorrectMetadata(ast.NodeTransformer):
        def visit_Constant(self,node):
            if node.value == OLD:
                changes['producer'].append(node.lineno)
                return ast.copy_location(ast.Constant(value=NEW),node)
            return node
        def visit_Compare(self,node):
            if dump(node) == dump(old_test):
                changes['flags_width'].append(node.lineno)
                return ast.copy_location(ast.parse(NEW_TEST,mode='eval').body,node)
            return self.generic_visit(node)
    tree = ast.fix_missing_locations(CorrectMetadata().visit(tree))
    if len(changes['producer']) != 2 or len(changes['flags_width']) != 1:
        raise ValueError('Exactly two producer bindings and one flags-width predicate required')
    class Undo(ast.NodeTransformer):
        def visit_Constant(self,node):
            return ast.copy_location(ast.Constant(value=OLD),node) if node.value == NEW else node
        def visit_Compare(self,node):
            if dump(node) == dump(new_test):
                return ast.copy_location(ast.parse(OLD_TEST,mode='eval').body,node)
            return self.generic_visit(node)
    reverse = Undo().visit(ast.parse(ast.unparse(tree)))
    if dump(reverse) != dump(ast.parse(raw)):
        raise ValueError('Unexpected graph/render/subject/raw-header change')
    return tree, changes


def main():
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument('--output',type=Path)
    p.add_argument('--snapshots',type=Path)
    args,_unused = p.parse_known_args()
    own = Path(__file__).absolute()
    before = {str(f):sha(f.read_bytes()) for f in (BASE,PRIMARY,own)}
    tree,changes = adapted_tree(BASE.read_bytes(),PRIMARY.read_bytes())
    module = types.ModuleType('_bomberman_paired_renderer_v3')
    module.__file__ = str(BASE)
    sys.modules[module.__name__] = module
    output_was_present = args.output is not None and args.output.exists()
    failure = None
    try:
        exec(compile(tree,str(BASE),'exec'),module.__dict__)
        module.main()
    except BaseException as error:
        failure = repr(error)
        raise
    finally:
        sys.modules.pop(module.__name__,None)
        unchanged = {name:sha(Path(name).read_bytes()) == digest for name,digest in before.items()}
        if args.output is not None and not output_was_present:
            receipt = args.output/'paired-preview.json'
            if receipt.is_file() and json.loads(receipt.read_bytes()).get('schema') == getattr(module,'SCHEMA',None):
                hist = {}
                if args.snapshots is not None:
                    for row in json.loads(args.snapshots.read_bytes())['paired_pose_snapshots']:
                        for actor in row['actors'].values():
                            for dobj in actor['dobjs'].values():
                                field = bytes.fromhex(dobj['header88'])[0x54:0x58].hex()
                                hist[field] = hist.get(field,0) + 1
                context = dict(schema='bomberman-paired-renderer-primary-u8-flags-v3',
                    passed=failure is None and all(unchanged.values()),base_sha256=BASE_SHA256,
                    primary_path=str(PRIMARY),primary_sha256=PRIMARY_SHA256,primary_lines=[456,462],
                    primary_fields={'0x54':'u8 flags','0x55':'ub8 is_anim_root',
                        '0x56':'u8 xobjs_num','0x57':'alignment padding, recorded without reinterpretation'},
                    producer_filename=NEW,AST_changes=changes,
                    entire_AST_exact_after_reversing_three_changes=True,
                    raw_word_and_header_agreement_gate_retained=True,
                    accepted_visibility_flags_byte=0,raw54_57_histogram=hist,
                    inputs_unchanged=unchanged,exception=failure,
                    native_or_GPU_or_gameplay_accepted=False)
                with (args.output/'renderer-adapter-context.json').open('xb') as f:
                    f.write((json.dumps(context,indent=2)+'\n').encode('utf-8'))
        if not all(unchanged.values()):
            raise ValueError('Frozen renderer/primary/adapter changed during execution')


if __name__ == '__main__':
    main()
