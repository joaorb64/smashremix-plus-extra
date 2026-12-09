"""V1 cross-size diagnostic, distinguishing direct physics from nested hook.

The immutable V1 negative mistook an ancestor CapturePhysics event for the
direct caller at mirror tick18. Only the operand-selection expression changes.
Both actual snapshots remain evidence; no pose, equation or geometry changes.
"""
import argparse
import ast
import json
from pathlib import Path
import sys
import types

ROOT=Path(__file__).absolute().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman import study_owned_grab_step58_grasp_pivot_v1 as BASE
from tests.blitz_mips import CompiledRom

BASE_SHA='f583db4bc299b68d2048df7cfff9bb830e3cb9eb8987b41e7b1cad2ac402a84b'
SCHEMA='bomberman-owned58-native-cross-size-visible-grasp-pivot-design-v2'
ABI={0x8014A5F0:0x27BDFF98,0x8014A6B4:0x27BDFFD8,0x8014A6D0:0x0C05297C}


def select_direct(snapshots,tick,events,ledger):
    direct=[];nested=[]
    for snapshot in snapshots:
        if snapshot['tick']!=tick:continue
        ids=snapshot['pending_event_ids']
        BASE.OWN.need(ids and all(i in events for i in ids),'Complete actual pending event ancestry required')
        kinds=[events[i]['kind']for i in ids]
        if 'CapturePhysics'not in kinds:continue
        BASE.OWN.need(snapshot['PC']==0x8014A63C,'Actual post-C9A38 observation PC required')
        last=events[ids[-1]]
        if kinds[-1]=='CapturePhysics':
            # Native caller reserves0x28, A5F0 reserves0x68. The actual frame
            # records must agree with the separately pinned compiled prologues.
            BASE.OWN.need(last['sp']-snapshot['stack']==0x90,'Direct native physics/A5 frame provenance differs')
            direct.append(snapshot)
        else:
            BASE.OWN.need(kinds[-3:]==['CapturePhysics','CaptureWait','SetStatus']
                and last['args'][:2]==[snapshot['victim_GObj'],172]
                and last['target_before']['status']==171 and last['target_after']['status']==172,
                'Unrecognized nested helper; never deduplicate or use a first-row fallback')
            nested.append(dict(tick=tick,victim_GObj=snapshot['victim_GObj'],stack=snapshot['stack'],
                pending_event_ids=ids,pending_kinds=kinds,matrix_RAW=snapshot['matrix_after_actual_C9A38_RAW'],
                exact_SetStatus_args=last['args'],scope='Actual qualified171→172 rotation-only package hook; no position-commit credit'))
    BASE.OWN.need(len(direct)==1,'Exactly one innermost direct CapturePhysics operand record required')
    ledger.append(dict(tick=tick,victim_GObj=direct[0]['victim_GObj'],direct_event=direct[0]['pending_event_ids'][-1],
        direct_stack=direct[0]['stack'],direct_physics_frame_delta=0x90,nested_rotation_only_snapshots=nested))
    return direct


def adapted_tree(raw):
    BASE.OWN.need(BASE.sha(raw)==BASE_SHA,'Exact executed V1 negative required')
    old=ast.parse("[s for s in control['capture_alignment_snapshots'] if s['tick'] == row['tick'] and any(events.get(i, {}).get('kind') == 'CapturePhysics' for i in s['pending_event_ids'])]",mode='eval').body
    new=ast.parse("_direct_operand_snapshots(control['capture_alignment_snapshots'], row['tick'], events)",mode='eval').body
    edits=[];schemas=[];dump=lambda n:ast.dump(n,include_attributes=False)
    class Change(ast.NodeTransformer):
        def visit_ListComp(self,node):
            if dump(node)==dump(old):edits.append(node.lineno);return ast.copy_location(ast.parse(ast.unparse(new),mode='eval').body,node)
            return self.generic_visit(node)
        def visit_Constant(self,node):
            if node.value=='bomberman-owned58-native-cross-size-visible-grasp-pivot-design-v1':schemas.append(node.lineno);return ast.copy_location(ast.Constant(SCHEMA),node)
            return node
    tree=ast.fix_missing_locations(Change().visit(ast.parse(raw)))
    BASE.OWN.need(len(edits)==len(schemas)==1,'Exactly one selection expression and one schema required')
    class Undo(ast.NodeTransformer):
        def visit_Call(self,node):
            if dump(node)==dump(new):return ast.copy_location(ast.parse(ast.unparse(old),mode='eval').body,node)
            return self.generic_visit(node)
        def visit_Constant(self,node):
            return ast.copy_location(ast.Constant('bomberman-owned58-native-cross-size-visible-grasp-pivot-design-v1'),node)if node.value==SCHEMA else node
    BASE.OWN.need(dump(Undo().visit(ast.parse(ast.unparse(tree))))==dump(ast.parse(raw)),
        'Unexpected equation/geometry/source/pose/raster/readset change')
    return tree,dict(operand_selection_lines=edits,schema_lines=schemas,all_remaining_AST_exact=True)


def main():
    p=argparse.ArgumentParser(add_help=False,allow_abbrev=False)
    p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a,_=p.parse_known_args()
    own=Path(__file__).absolute();base=Path(BASE.__file__);before={own:BASE.sha(own.read_bytes()),base:BASE_SHA}
    BASE.OWN.need(BASE.sha(base.read_bytes())==BASE_SHA,'Frozen V1 changed')
    cap=BASE.OWN.chain(a.capture);rom=CompiledRom(cap/'ssb64asm_extra.z64')
    plan=json.loads(BASE.PLAN.read_bytes());BASE.OWN.need(BASE.sha(rom.data)==plan['ROM_sha256']and all(rom.word(pc)==word for pc,word in ABI.items()),
        'Exact current ROM/direct physics/A5F0 native caller ABI required')
    tree,changes=adapted_tree(base.read_bytes());ledger=[]
    module=types.ModuleType('_owned58_grasp_pivot_direct_operands_v2');module.__file__=str(own)
    module.__dict__['_direct_operand_snapshots']=lambda snapshots,tick,events:select_direct(snapshots,tick,events,ledger)
    failure=None;output_was_present=a.output.exists()
    try:
        exec(compile(tree,str(base),'exec'),module.__dict__);module.main()
    except BaseException as error:failure=repr(error);raise
    finally:
        checks={str(f):BASE.sha(f.read_bytes())==h for f,h in before.items()}
        if not output_was_present and a.output.is_dir():
            receipt=a.output/'grasp-pivot-design.json'
            if receipt.is_file()and json.loads(receipt.read_bytes()).get('schema')==SCHEMA:
                context=dict(schema='bomberman-grasp-pivot-direct-native-operand-selection-v2',passed=failure is None and all(checks.values()),
                    original_negative_V1_sha256=BASE_SHA,AST_changes=changes,actual_compiled_ABI_words={hex(pc):hex(word)for pc,word in ABI.items()},
                    direct_and_nested_native_evidence=ledger,exception=failure,protections=checks,
                    no_byte_equality_dedup_or_first_row_or_pose_fallback=True,native_source_or_visual_acceptance=False)
                with(a.output/'operand-selection-context.json').open('xb')as f:f.write(BASE.OWN.encode(context))
        BASE.OWN.need(all(checks.values()),'Frozen diagnostic/helpers changed')


if __name__=='__main__':main()
