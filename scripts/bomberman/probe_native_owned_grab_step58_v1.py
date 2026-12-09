"""Actual284/R30 native reach research; coordinator executes through sole lease.

Only the compiled subject/CLI metadata changes from the qualified two-Man V5
fixture. No host pose, controller, radius, geometry or native result is altered.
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
from scripts.bomberman import owned_grab_step58_compiled_v1 as SUBJECT

PARENT=ROOT/'scripts/bomberman/probe_native_lower_grab_control_v5.py'
PARENT_SHA='1044d60ca2835e1637fb94a533d1e14fdcd157c2c849c42d9f89e321c7c1b4e5'
READER_SHA='9bd7d1f365748b4dae90c24608c3addd2aaa308680b49b83b95d7f381c4ded9c'


def need(ok,message):
    if not ok:raise ValueError(message)


def sha(raw):return hashlib.sha256(raw).hexdigest()


def prepare_namespace():
    raw=PARENT.read_bytes()
    need(sha(raw)==PARENT_SHA and sha(Path(SUBJECT.__file__).read_bytes())==READER_SHA,'Frozen native fixture/actual284 reader differs')
    tree=ast.parse(raw);counts=dict(subject_import=0,parser_domain=0,subject_call=0,schema=0,parser=0,main_guard=0)
    class Actual284(ast.NodeTransformer):
        def visit_ImportFrom(self,node):
            if node.module=='scripts.bomberman':
                for alias in node.names:
                    if alias.name=='lower_grab_compiled_subject_v2'and alias.asname=='SUBJECT':
                        counts['subject_import']+=1;alias.name='owned_grab_step58_compiled_v1'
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
                    'Exact historical subject call boundary differs')
                node.keywords=[k for k in node.keywords if k.arg.startswith('expected_')];counts['subject_call']+=1
            if isinstance(node.func,ast.Attribute)and isinstance(node.func.value,ast.Name)and node.func.value.id=='argparse'and node.func.attr=='ArgumentParser':
                counts['parser']+=1;node.keywords.append(ast.keyword(arg='allow_abbrev',value=ast.Constant(False)))
            return self.generic_visit(node)
        def visit_Constant(self,node):
            if node.value=='bomberman-matched277-private-R30-native-control-v4':
                counts['schema']+=1;return ast.copy_location(ast.Constant('bomberman-private-owned58-R30-native-control-v1'),node)
            return node
    tree=ast.fix_missing_locations(Actual284().visit(tree))
    need(counts==dict(subject_import=1,parser_domain=1,subject_call=1,schema=1,parser=1,main_guard=1),
        'Exact actual284 metadata-only native adaptation differs: '+repr(counts))
    name='_bomberman_owned58_native_'+sha(ast.dump(tree,include_attributes=False).encode())[:16]
    module=types.ModuleType(name);module.__file__=str(PARENT);sys.modules[name]=module
    exec(compile(tree,str(PARENT),'exec'),module.__dict__)
    return module,dict(parent_native_helper_sha256=PARENT_SHA,reader_sha256=READER_SHA,
        adapted_sites=counts,adapted_AST_sha256=sha(ast.dump(tree,include_attributes=False).encode()),
        native_fixture_and_passive_pose_readers_unchanged=True,radius_observer_still_R30=True,
        no_historical_study_or_R46_or_Bom_victim_only_CUB_domain_substitution=True)


def root_displacements(events):
    rows=[]
    for row in events:
        if row['kind']in('Capture','CapturePhysics','CaptureWait'):
            before=list(struct.unpack('>3f',bytes.fromhex(row['target_before']['position'])))
            after=list(struct.unpack('>3f',bytes.fromhex(row['target_after']['position'])))
            rows.append(dict(id=row['id'],kind=row['kind'],tick=row['tick'],before=before,after=after,distance=math.dist(before,after)))
    return rows


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in('capture','output'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--expected-rom-sha256',required=True);p.add_argument('--expected-symbols-sha256',required=True)
    p.add_argument('--expected-outcome',choices=('capture','miss'),required=True)
    p.add_argument('--target-kind',choices=('DK','Bomberman','Kirby','Pikachu'),default='DK')
    p.add_argument('--target-x-offset',type=float,choices=(32.,),default=32.)
    p.add_argument('--stage',type=int,choices=(6,),default=6)
    p.add_argument('--settle-updates',type=int,choices=(64,),default=64)
    p.add_argument('--release-held',action='store_true',required=True)
    a,remaining=p.parse_known_args()
    need(not remaining,'This bounded control accepts only its declared stationary scenario inputs')
    module,adaptation=prepare_namespace();argv=sys.argv;failure=None
    try:
        sys.argv=[argv[0],'--capture',str(a.capture),'--output',str(a.output),
            '--expected-rom-sha256',a.expected_rom_sha256,'--expected-symbols-sha256',a.expected_symbols_sha256,
            '--expected-outcome',a.expected_outcome,'--target-kind',a.target_kind,
            '--target-x-offset',str(a.target_x_offset),'--stage',str(a.stage),
            '--settle-updates',str(a.settle_updates),'--release-held']
        module.main()
    except BaseException as error:failure=error
    finally:sys.argv=argv
    control_path=a.output/'lower-grab-control.json';actor_path=a.output/'actor.json'
    need(control_path.is_file()and actor_path.is_file(),'No completed actual native receipt: '+repr(failure))
    control_raw,actor_raw=control_path.read_bytes(),actor_path.read_bytes()
    control,actor=json.loads(control_raw),json.loads(actor_raw)
    events=actor.get('events')or actor.get('native_capture_hold',{}).get('events')or[]
    geometry=[row for row in events if row['kind']=='geometry'];accepted=[row for row in geometry if row['result']]
    research=dict(schema='bomberman-private-owned58-R30-native-reach-research-v1',passed=control['passed'],
        target_kind=a.target_kind,stationary_inputs=dict(stage=6,target_x_offset=32,settle_updates=64),
        adapter=adaptation,actor_sha256=sha(actor_raw),native_control_sha256=sha(control_raw),
        actual_compiled_subject=control['subject'],first_native_accepted_geometry=accepted[0]if accepted else None,
        actual_geometry=geometry,actual_rectangles=[row for row in events if row['kind']=='rectangle'],
        actual_target_root_displacements=root_displacements(events),
        actual_native_paired_pose_snapshots=control.get('paired_pose_snapshots',[]),
        actual_native_alignment_operands=control.get('capture_alignment_snapshots',[]),
        gameplay_radius=30,cosmetic_glove_radius=30,push_range_width=72,
        host_pose_radius_geometry_controller_or_result_overrides=False,
        root_displacement_is_not_visible_mesh_gap=True,
        native_world_surface_or_visual_or_GPU_or_gameplay_or_adoption_accepted=False,
        base_exception=repr(failure)if failure else None,helper_sha256=sha(Path(__file__).read_bytes()))
    with(a.output/'owned-grab-step58-native-research.json').open('xb')as stream:
        stream.write((json.dumps(research,indent=2,allow_nan=False)+'\n').encode())
    if failure is not None:raise failure.with_traceback(failure.__traceback__)
    print(json.dumps(dict(passed=research['passed'],target_kind=a.target_kind,contact_or_adoption_accepted=False)))


if __name__=='__main__':main()
