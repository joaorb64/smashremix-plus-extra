"""DK-only real native R46 research; coordinator executes under sole lease.

Uses the unchanged two-Man lower-grab fixture and passive paired-DObj reader.
No Bomberman-victim CUB-domain assertion applies to the native DK victim.
"""
import argparse
import ast
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
import types

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman import owned_grab_envelope_compiled_v1 as SUBJECT

PARENT=ROOT/'scripts/bomberman/probe_native_lower_grab_control_v5.py'
PARENT_SHA='1044d60ca2835e1637fb94a533d1e14fdcd157c2c849c42d9f89e321c7c1b4e5'
READER_SHA='3690b33dfa245f51567ec654d52b8d3a221a0df22a4f62f7b0f4c2f33680634e'
HISTORICAL_SHA='fa8c6f4652d6795ad036d7e9be0fa2225f830b03017a89c3a44cfd8a8ae47103'


def need(value,text):
    if not value:raise ValueError(text)


def sha(raw):return hashlib.sha256(raw).hexdigest()


def prepare_namespace():
    raw=PARENT.read_bytes()
    need(sha(raw)==PARENT_SHA and sha(Path(SUBJECT.__file__).read_bytes())==READER_SHA,'Frozen native fixture/reader changed')
    tree=ast.parse(raw);counts=dict(subject_import=0,parser_domain=0,subject_call=0,
        radius_word=0,radius_hex=0,radius_field=0,main_guard=0)
    class NamedSubject(ast.NodeTransformer):
        def visit_ImportFrom(self,node):
            if node.module=='scripts.bomberman':
                for alias in node.names:
                    if alias.name=='lower_grab_compiled_subject_v2'and alias.asname=='SUBJECT':
                        counts['subject_import']+=1;alias.name='owned_grab_envelope_compiled_v1'
            return node
        def visit_If(self,node):
            if isinstance(node.test,ast.Compare)and isinstance(node.test.left,ast.Name)and node.test.left.id=='__name__':
                counts['main_guard']+=1;return None
            return self.generic_visit(node)
        def visit_For(self,node):
            if isinstance(node.target,ast.Name)and node.target.id=='name'and isinstance(node.iter,ast.Tuple):
                if ast.literal_eval(node.iter)==('capture','output','predecessor-source','study','packets'):
                    counts['parser_domain']+=1;node.iter=ast.parse("('capture','output')",mode='eval').body
            return self.generic_visit(node)
        def visit_Call(self,node):
            if isinstance(node.func,ast.Attribute)and isinstance(node.func.value,ast.Name)and node.func.value.id=='SUBJECT'and node.func.attr=='read_subject':
                need({k.arg for k in node.keywords}=={'predecessor_source','study','packets','expected_rom_sha256','expected_symbols_sha256'},
                    'Unexpected historical source context call')
                node.keywords=[k for k in node.keywords if k.arg.startswith('expected_')];counts['subject_call']+=1
            if isinstance(node.func,ast.Attribute)and isinstance(node.func.value,ast.Name)and node.func.value.id=='argparse'and node.func.attr=='ArgumentParser':
                node.keywords.append(ast.keyword(arg='allow_abbrev',value=ast.Constant(False)))
            return self.generic_visit(node)
        def visit_Constant(self,node):
            if type(node.value)is int and node.value==0x41F00000:
                counts['radius_word']+=1;return ast.copy_location(ast.Constant(0x42380000),node)
            if node.value=='41f00000':counts['radius_hex']+=1;return ast.copy_location(ast.Constant('42380000'),node)
            if node.value=='0x41f00000':counts['radius_field']+=1;return ast.copy_location(ast.Constant('0x42380000'),node)
            if isinstance(node.value,str):
                value=node.value.replace('R30','R46').replace('matched277','owned280-parent')
                return ast.copy_location(ast.Constant(value),node)
            return node
    tree=ast.fix_missing_locations(NamedSubject().visit(tree))
    need(counts==dict(subject_import=1,parser_domain=1,subject_call=1,radius_word=1,radius_hex=1,radius_field=1,main_guard=1),
        'Unexpected R46 metadata/radius-observer adaptation: '+repr(counts))
    name='_bomberman_owned46_DK_'+sha(ast.dump(tree,include_attributes=False).encode())[:16]
    module=types.ModuleType(name);module.__file__=str(PARENT);sys.modules[name]=module
    exec(compile(tree,str(PARENT),'exec'),module.__dict__)
    return module,dict(parent_native_helper_sha256=PARENT_SHA,reader_sha256=READER_SHA,
        adapted_sites=counts,adapted_AST_sha256=sha(ast.dump(tree,include_attributes=False).encode()),
        only_subject_context_and_radius_observer_expectation_changed=True,
        real_native_actor_geometry_capture_hold_abort_and_passive_snapshot_functions_preserved=True)


def vec(state):return list(struct.unpack('>3f',bytes.fromhex(state['position'])))


def displacement(events):
    rows=[]
    for e in events:
        if e['kind']in('Capture','CapturePhysics','CaptureWait'):
            before,after=vec(e['target_before']),vec(e['target_after'])
            rows.append(dict(id=e['id'],kind=e['kind'],tick=e['tick'],before=before,after=after,
                distance=math.dist(before,after)))
    return rows


def source_glove_geometry(capture):
    """Parse the preserved source sprite; do not render or invent a solid glove."""
    import numpy as np
    from scripts.bomberman import render_preview as R
    from scripts.bomberman.prepare import load_folder
    source=capture/'inputs';f=load_folder(source)
    part=next(x for x in R.AttachedSprites(source,f).parts if x[0]==12)
    vertices=np.concatenate([triangle[0]for triangle in part[2]])
    return dict(source_sprite_resource_sha256=sha((source/'sprites.bin').read_bytes()),
        source_joint=12,game_joint=16,stored_billboard_center=part[1].tolist(),
        stored_view_plane_vertex_bounds=[vertices.min(0).tolist(),vertices.max(0).tolist()],
        stored_sprite_triangles=len(part[2]),
        camera_facing_billboard_not_solid_mesh=True,actual_native_draw_or_GPU_qualified=False)


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--historical-r110',type=Path,required=True)
    p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--expected-rom-sha256',required=True);p.add_argument('--expected-symbols-sha256',required=True)
    p.add_argument('--expected-outcome',choices=('capture','miss'),default='capture')
    p.add_argument('--target-kind',choices=('DK',),default='DK')
    p.add_argument('--target-x-offset',type=float,choices=(32.,),default=32.)
    p.add_argument('--stage',type=int,choices=(6,),default=6)
    p.add_argument('--settle-updates',type=int,choices=(64,),default=64)
    p.add_argument('--release-held',action='store_true',required=True)
    a,remaining=p.parse_known_args()
    historical_raw=a.historical_r110.read_bytes();historical=json.loads(historical_raw)
    need(sha(historical_raw)==HISTORICAL_SHA and historical['passed']is True
        and historical['status']=='POSITIVE_NATIVE_R110_CAPTURE_HOLD_ABORT','Exact historical completed R110 DK control required')
    old_actor_raw=(a.historical_r110.parent/'actor.json').read_bytes()
    need(sha(old_actor_raw)==historical['actor_report_sha256'],'Historical actor/control pair changed')
    old_actor=json.loads(old_actor_raw)
    module,adaptation=prepare_namespace();original=sys.argv;failure=None
    try:
        sys.argv=[original[0],'--capture',str(a.capture),'--output',str(a.output),
            '--expected-rom-sha256',a.expected_rom_sha256,'--expected-symbols-sha256',a.expected_symbols_sha256,
            '--expected-outcome',a.expected_outcome,'--target-kind','DK',
            '--target-x-offset',str(a.target_x_offset),'--stage',str(a.stage),
            '--settle-updates',str(a.settle_updates),'--release-held',*remaining]
        module.main()
    except BaseException as error:failure=error
    finally:sys.argv=original
    control_path=a.output/'lower-grab-control.json';actor_path=a.output/'actor.json'
    need(control_path.is_file()and actor_path.is_file(),'Native fixture produced no actual receipt: '+repr(failure))
    control_raw=control_path.read_bytes();control=json.loads(control_raw);actor_raw=actor_path.read_bytes();actor=json.loads(actor_raw)
    events=actor['events'];rectangles=[x for x in events if x['kind']=='rectangle'];geometry=[x for x in events if x['kind']=='geometry']
    accepted=[x for x in geometry if x['result']];first=accepted[0]if accepted else None
    comparison=dict(schema='bomberman-owned280-parent-R46-native-DK-research-v1',passed=control['passed'],
        actor_sha256=sha(actor_raw),native_control_sha256=sha(control_raw),adapter=adaptation,
        compiled_subject=control['subject'],first_native_accepted_geometry=first,
        actual_rectangle_operands=rectangles,actual_target_root_displacements=displacement(events),
        actual_paired_pose_snapshots=control.get('paired_pose_snapshots',[]),
        actual_capture_alignment_snapshots=control.get('capture_alignment_snapshots',[]),
        historical_R110=dict(control_sha256=HISTORICAL_SHA,actor_sha256=sha(old_actor_raw),
            actual_target_root_displacements=displacement(old_actor['events']),
            source_pose='original53 short GRAB; current R46 uses preserved lower-reach P5',
            radius_only_causal_comparison=False),
        source_glove_contract=dict(cosmetic_radius=30,gameplay_radius=46,unchanged_game_joint=16,
            unchanged_local_catch_center=[3,2,1],all199_poses_and_model_unchanged=True),
        preserved_source_glove_geometry=source_glove_geometry(a.capture),
        root_displacement_is_not_visible_mesh_gap=True,native_RAM_pose_radius_or_results_overridden=False,
        native_world_visual_or_GPU_or_gameplay_or_adoption_accepted=False,base_exception=repr(failure)if failure else None,
        helper_sha256=sha(Path(__file__).read_bytes()))
    # A false native prefix stays false; retain its concrete diagnostic result.
    with(a.output/'owned-grab46-DK-research.json').open('xb')as stream:
        stream.write((json.dumps(comparison,indent=2,allow_nan=False)+'\n').encode())
    if failure is not None:raise failure.with_traceback(failure.__traceback__)
    print(json.dumps(dict(passed=comparison['passed'],native_DK_only=True,adoption_selected=False)))


if __name__=='__main__':main()
