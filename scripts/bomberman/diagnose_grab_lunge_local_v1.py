"""Instrument only the frozen author's first three keys; never reach source save."""
import ast
import hashlib
import json
from pathlib import Path
import struct
import sys
import types

ROOT = Path(__file__).absolute().parents[2]
BASE = ROOT / 'scripts/bomberman/study_grab_lunge_ik_v1.py'
BASE_SHA = '73be2157655bbfccf692bf82a84d265f0196fa625f922e78711abf3324dbe9bf'
GUARD = 'Integer feet/root/physical-link source guard exceeded2e-5'


class PrefixComplete(Exception):
    pass


def words(vector):
    return [struct.pack('>f', float(v)).hex() for v in vector]


def witness(report, slot, tick, base, local, rig, gs, profile):
    import numpy as np
    rows = []
    # The same saved G-space correction, read without advancing the scene.
    current_global = {name: gs.Ai @ rig.pose.bones[name].matrix @ gs.corr[name].inverted() @ gs.A
                      for name in gs.bones}
    for j in profile['joints']:
        i = j['index']
        if i in (1, 24):
            continue
        name = f'joint_{i:02d}'
        bone = rig.pose.bones[name]
        parent = bone.bone.parent
        actual = [float(local[name][axis][3]) for axis in range(3)]
        expected = [float(base['local'][name][axis][3]) for axis in range(3)]
        row = dict(joint=i, bone=name, parent=parent.name if parent else None,
                   inverse_world_F32_before=expected, inverse_world_F32_after=actual,
                   F32_local_component_delta=[v-u for v,u in zip(actual,expected)],
                   basis_location_before=list(base['channels'][name][0]), basis_location_after=list(bone.location),
                   basis_location_words_before=words(base['channels'][name][0]),
                   basis_location_words_after=words(bone.location),
                   basis_scale_before=list(base['channels'][name][1]), basis_scale_after=list(bone.scale),
                   basis_matrix_before=[list(v) for v in base['basis'][name]],
                   basis_matrix_after=[list(v) for v in bone.matrix_basis],
                   rest_matrix=[list(v) for v in bone.bone.matrix_local],
                   inherit_scale=bone.bone.inherit_scale, use_local_location=bone.bone.use_local_location)
        if parent is not None and parent.name in current_global:
            for phase, global_ in (('before',base['global_']),('after',current_global)):
                g = np.array(global_[name],dtype=np.float64)
                p = np.array(global_[parent.name],dtype=np.float64)
                row['inverse_world_F64_'+phase] = (np.linalg.inv(p)@g)[:3,3].tolist()
            if bone.bone.inherit_scale == 'FULL' and bone.bone.use_local_location:
                # Exact ordinary parent/rest/basis algebra evaluated in Float64;
                # no inverse of the large posed world translation is involved.
                a = np.array(gs.A,dtype=np.float64)
                ai = np.array(gs.Ai,dtype=np.float64)
                cp = np.array(gs.corr[parent.name],dtype=np.float64)
                ci = np.linalg.inv(np.array(gs.corr[name],dtype=np.float64))
                rest = np.linalg.inv(np.array(parent.matrix_local,dtype=np.float64)) @ np.array(bone.bone.matrix_local,dtype=np.float64)
                for phase, basis in (('before',base['basis'][name]),('after',bone.matrix_basis)):
                    m = ai@cp@rest@np.array(basis,dtype=np.float64)@ci@a
                    row['direct_rest_basis_F64_'+phase] = m[:3,3].tolist()
        rows.append(row)
    worst = max(((abs(v),row['joint'],axis) for row in rows
                 for axis,v in enumerate(row['F32_local_component_delta'])))
    report['diagnostic_observer'] = dict(base_sha256=BASE_SHA,
        helper_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        maximum_source_tick=2, original_2e5_guard_retained=True,
        source55_qualification=False)
    report.setdefault('local_translation_diagnosis',[]).append(
        dict(slot=slot,tick=tick,worst_F32_local_delta=worst,rows=rows,
             physical_source_guard_unchanged=True,source_save_not_reached=True))


def main():
    raw = BASE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != BASE_SHA:
        raise ValueError('Frozen author RAW differs')
    original = ast.parse(raw)
    tree = ast.parse(raw)
    count = 0
    for node in ast.walk(tree):
        for field, value in ast.iter_fields(node):
            if not isinstance(value,list):
                continue
            replacement=[]
            for statement in value:
                match = (isinstance(statement,ast.Expr) and isinstance(statement.value,ast.Call)
                         and isinstance(statement.value.func,ast.Name) and statement.value.func.id=='need'
                         and len(statement.value.args)==2 and isinstance(statement.value.args[1],ast.Constant)
                         and statement.value.args[1].value==GUARD)
                if match:
                    replacement.extend(ast.parse('_DIAG(report,slot,tick,base,local,rig,gs,profile)').body)
                    replacement.append(statement)
                    replacement.extend(ast.parse("if tick == 2: raise _PREFIX_COMPLETE('three-key diagnostic prefix finished')").body)
                    count+=1
                else:
                    replacement.append(statement)
            setattr(node,field,replacement)
    if count != 1:
        raise ValueError('Exactly one unchanged physical source guard required')
    tree = ast.fix_missing_locations(tree)
    # Remove only our observation and bounded-stop additions to recover V1 AST.
    restored = ast.parse(ast.unparse(tree))
    for node in ast.walk(restored):
        for field,value in ast.iter_fields(node):
            if isinstance(value,list):
                setattr(node,field,[s for s in value if not
                    (isinstance(s,ast.Expr) and isinstance(s.value,ast.Call) and isinstance(s.value.func,ast.Name)
                     and s.value.func.id=='_DIAG') and not
                    (isinstance(s,ast.If) and any(isinstance(n,ast.Name) and n.id=='_PREFIX_COMPLETE' for n in ast.walk(s)))])
    if ast.dump(restored,include_attributes=False)!=ast.dump(original,include_attributes=False):
        raise ValueError('Diagnostic differs beyond observation/bounded stop')
    module=types.ModuleType('_private_bomberman_lunge_local_diagnosis')
    module.__file__=str(BASE)
    module.__dict__.update(_DIAG=witness,_PREFIX_COMPLETE=PrefixComplete)
    sys.modules[module.__name__]=module
    exec(compile(tree,str(BASE),'exec'),module.__dict__)
    try:
        module.main()
    except (ValueError,PrefixComplete) as error:
        if not isinstance(error,PrefixComplete) and str(error)!=GUARD:
            raise
        # Negative author report remains false. This return only completes the witness.
        print(json.dumps(dict(diagnostic_prefix_completed=True,source55_accepted=False,
                              author_failure=str(error),base_sha256=BASE_SHA,
                              helper_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())),flush=True)


if __name__=='__main__':main()
