"""All four source53 native-capture inverse witnesses; no Action/save."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import sys
import types

import bpy
import numpy as np

ROOT=Path(__file__).absolute().parents[2]
BASE=ROOT/'scripts/bomberman/study_captured_body_pitch_v1.py'
BASE_SHA='09ac0c2b852cf0c0ec0c80ffeb32468c553e3fddab66811d4eb408fc6214ee1c'


class WitnessComplete(Exception):
    pass


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def matrix(m):
    return [[float(x) for x in row] for row in m]


def main():
    p=argparse.ArgumentParser(add_help=False)
    p.add_argument('--output',type=Path,required=True)
    args,_unused=p.parse_known_args(sys.argv[sys.argv.index('--')+1:])
    raw=BASE.read_bytes()
    if sha(raw)!=BASE_SHA:
        raise ValueError('Exact failed V1 source helper required')
    own_before=sha(Path(__file__).read_bytes())
    tree=ast.parse(raw)
    target=ast.dump(ast.parse('I.current_game_pose(gs)[0]',mode='eval').body,include_attributes=False)
    changes=[]
    loops=[]
    class Observe(ast.NodeTransformer):
        def visit_Return(self,node):
            if node.value is not None and ast.dump(node.value,include_attributes=False)==target:
                changes.append(node.lineno)
                node.value=ast.copy_location(ast.parse('_WITNESS(gs,local,frame)',mode='eval').body,node.value)
            return node
        def visit_For(self,node):
            if ast.dump(node.iter,include_attributes=False)==ast.dump(
                    ast.parse('enumerate(PITCH_DEGREES)',mode='eval').body,include_attributes=False):
                loops.append(node.lineno)
                replacement=ast.parse("""
_NATIVE_SCALE_PROOF(decoded,f)
for frame in range(4):
    apply_pose(expected_pose(frame,0.))
raise _WITNESS_COMPLETE('All four native baseline poses observed before Action creation')
""").body
                return [ast.copy_location(x,node) for x in replacement]
            return self.generic_visit(node)
    tree=ast.fix_missing_locations(Observe().visit(tree))
    if changes!=[202] or len(loops)!=1:
        raise ValueError('Exact single pre-Action inverse observation required: '+repr(changes))
    module=types.ModuleType('_bomberman_capture_scale_witness')
    module.__file__=str(BASE)
    poses=[]
    native_scale_proof={}
    def native_scales(decoded,f):
        import struct
        import jointanim as JA
        for joint in f.details['hi']['joints']:
            name=f'joint_{joint.index:02d}'
            rest=JA.rest_values(joint)
            values=decoded['values'].get(name,{})
            native_scale_proof[name]=[[values.get(k,[rest[k]]*4)[frame]
                for k in ('sx','sy','sz')] for frame in range(4)]
        if any(struct.pack('>f',x)!=bytes.fromhex('3f800000')
               for rows in native_scale_proof.values() for row in rows for x in row):
            raise ValueError('Previously measured native unit-scale subject differs')
    def observe(gs,desired,frame):
        # The actual exporter evaluates the frame first. Inspect that same state,
        # rather than comparing an unevaluated matrix with its sampled result.
        exported=gs.sample(frame)
        pb=gs.arm.pose.bones
        global_={n:gs.Ai@pb[n].matrix@gs.corr[n].inverted()@gs.A for n in gs.bones}
        rawlocal={n:global_[pb[n].parent.name].inverted()@global_[n]
            if pb[n].parent is not None and pb[n].parent.name in global_ else global_[n]
            for n in gs.bones}
        channels={n:dict(location=list(pb[n].location),scale=list(pb[n].scale),
            quaternion=list(pb[n].rotation_quaternion),matrix_basis=matrix(pb[n].matrix_basis),
            pose_matrix=matrix(pb[n].matrix),correction=matrix(gs.corr[n]),
            snap=list(gs.snap[n]),aligned=gs.aligned[n]) for n in gs.bones}
        rows=[]
        for name,expected in desired.items():
            e=np.array(expected,dtype=float);r=np.array(rawlocal[name],dtype=float);g=np.array(exported[name],dtype=float)
            row=dict(bone=name,desired_native_local=matrix(expected),raw_source_local=matrix(rawlocal[name]),
                actual_exported_local=g.tolist(),desired_column_scales=np.linalg.norm(e[:3,:3],axis=0).tolist(),
                raw_column_scales=np.linalg.norm(r[:3,:3],axis=0).tolist(),
                exported_column_scales=np.linalg.norm(g[:3,:3],axis=0).tolist(),
                raw_roundtrip_error=float(np.max(np.abs(e-r))),
                exporter_roundtrip_error=float(np.max(np.abs(e-g))),**channels[name])
            rows.append(row)
        poses.append(dict(native_clock=frame,snapped=sorted(gs.snapped),rows=rows))
        return exported
    module.__dict__.update(_WITNESS=observe,_NATIVE_SCALE_PROOF=native_scales,
        _WITNESS_COMPLETE=WitnessComplete)
    sys.modules[module.__name__]=module
    try:
        exec(compile(tree,str(BASE),'exec'),module.__dict__)
        try:
            module.main()
        except WitnessComplete:
            if [p['native_clock'] for p in poses]!=[0,1,2,3]:
                raise ValueError('Incomplete four-clock scale witness')
            result=dict(schema='bomberman-capture-source-inverse-scale-four-pose-witness-v1',
                witness_complete=True,source_author_passed=False,source_saved=False,
                base_helper_sha256=BASE_SHA,witness_helper_sha256=own_before,
                AST_observation_lines=changes,AST_baseline_only_loop_lines=loops,
                source_exporter_correction_executed=True,poses=poses,
                native_scale_tracks=native_scale_proof,all_native_scale_words_unit=True,
                no_uniform_or_shared_guard_changed=True,
                no_Action_or_scene_or_packet_or_source_written=True)
            with (args.output/'scale-witness.json').open('x',encoding='utf-8')as f:
                json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
            print('Read-only four-clock scale witness complete; source54 remains unqualified',flush=True)
        else:
            raise ValueError('Witness did not stop before authoring')
    finally:
        sys.modules.pop(module.__name__,None)
        if sha(BASE.read_bytes())!=BASE_SHA or sha(Path(__file__).read_bytes())!=own_before:
            raise ValueError('Witness source helper changed')


if __name__=='__main__':
    main()
