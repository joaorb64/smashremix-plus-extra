"""One measured donor rule: one-hand catch to existing two-hand support.

Pure functions only. No reader/main, native calls, source save or pose edits.
"""
import ast
import inspect
from pathlib import Path
import struct
import textwrap

import numpy as np

from scripts.bomberman import derive_owned_grab_step58_hold_frame_v1 as D

DONOR_HELPER_SHA='d7af49fa85cd76807890d8ad777d49e323d7493883696df29d9980b6fdbd93d7'


def donor(rom,table,mario):
    """Expose three existing local matrices; donor calculation stays exact."""
    D.OWN.need(D.sha(Path(D.__file__).read_bytes())==DONOR_HELPER_SHA,'Exact original measured donor helper required')
    original=ast.parse(textwrap.dedent(inspect.getsource(D.donor_frame)))
    tree=ast.parse(ast.unparse(original));edits=[]
    added={'actual_left_joint_world':'world[10].tolist()',
           'actual_right_joint_world':'world[16].tolist()',
           'actual_actor_world':'world[0].tolist()'}
    class Expose(ast.NodeTransformer):
        def visit_Call(self,node):
            if isinstance(node.func,ast.Name)and node.func.id=='dict'and{'Main_File','model_File','heavy_world'}.issubset({k.arg for k in node.keywords}):
                edits.append(node.lineno)
                for name,value in added.items():node.keywords.append(ast.keyword(arg=name,value=ast.parse(value,mode='eval').body))
            return self.generic_visit(node)
    tree=ast.fix_missing_locations(Expose().visit(tree));D.OWN.need(len(edits)==1,'One donor metadata exposure required')
    class Undo(ast.NodeTransformer):
        def visit_Call(self,node):
            node.keywords=[k for k in node.keywords if k.arg not in added];return self.generic_visit(node)
    dump=lambda n:ast.dump(n,include_attributes=False)
    D.OWN.need(dump(Undo().visit(ast.parse(ast.unparse(tree))))==dump(original),'Donor math changed beyond metadata')
    ns=dict(D.__dict__);exec(compile(tree,'<private exact donor metadata exposure>','exec'),ns)
    delta,rotation,scale,metadata=ns['donor_frame'](rom,table,mario)
    metadata['exact_original_donor_math_AST']=True
    return dict(midpoint_delta=delta,rotation=rotation,scale=scale,metadata=metadata,
        actor=np.array(metadata['actual_actor_world']),left=np.array(metadata['actual_left_joint_world'])[:3,3],
        right=np.array(metadata['actual_right_joint_world'])[:3,3],heavy=np.array(metadata['heavy_world']))


def engagement(status,clock):
    """Clock-only authored support engagement; no target/geometry input."""
    if status==166:return 0.
    if status==168:
        D.OWN.need(clock==12.,'Descriptorless A8 must use the declared retained Pull endpoint')
        return 1.
    D.OWN.need(status==167 and 0<=clock<=12,'Actual Pull clock domain required')
    u=clock/12.;return u*u*(3.-2.*u)


def reference(donor_data,root,left,right,status,clock,measured_scale):
    weight=engagement(status,clock)
    donor_point=donor_data['right']+weight*.5*(donor_data['left']-donor_data['right'])
    offset=np.linalg.inv(donor_data['actor'][:3,:3])@(donor_data['heavy'][:3,3]-donor_point)
    hero_point=right+weight*.5*(left-right)
    anchor=hero_point+root[:3,:3]@offset
    unit=root[:3,:3]/measured_scale
    D.OWN.need(np.max(abs(unit.T@unit-np.eye(3)))<1e-12,'Measured native actor basis must be unit orthogonal')
    rotation=unit@donor_data['rotation']
    # The same weighted definition must exactly recover the donor's one frame
    # at every engagement value; weight is not an offset-fitting parameter.
    recovered=donor_point+donor_data['actor'][:3,:3]@offset
    D.OWN.need(np.max(abs(recovered-donor_data['heavy'][:3,3]))<1e-9,'Weighted donor identity failed')
    return anchor,rotation,dict(support_weight=weight,source_clock=clock,reference_definition='R + w/2*(L−R)',
        source_status=status,donor_reference_world=donor_point.tolist(),hero_actual_glove_reference_world=hero_point.tolist(),
        measured_model_offset=offset.tolist(),measured_world_scale_ratio=measured_scale/donor_data['scale'],
        same_donor_frame_recovered_for_this_weight=True,hero_arm_or_glove_pose_changed=False)


def frame_input(snapshot,anchor,rotation):
    raw=bytearray.fromhex(snapshot['matrix_after_actual_C9A38_RAW'])
    for i in range(3):
        for j in range(3):struct.pack_into('>f',raw,4*(i*4+j),float(rotation[j,i]))
    struct.pack_into('>3f',raw,0x30,*map(float,anchor))
    return bytes(raw)
