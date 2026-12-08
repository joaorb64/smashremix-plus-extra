"""Instrument only the frozen author's first two keys; never reach source save."""
import ast
import hashlib
import json
from pathlib import Path
import struct
import sys
import types

ROOT = Path(__file__).absolute().parents[2]
BASE = ROOT / 'scripts/bomberman/study_grab_lunge_ik_v3.py'
BASE_SHA = '4e7ff8f90e09dd803bc38de41843012c732b196a2b81a4fce4300187d5d2ea38'
GUARD = 'Integer feet/root/physical-link source guard exceeded2e-5'


class PrefixComplete(Exception):
    pass


def words(vector):
    return [struct.pack('>f', float(v)).hex() for v in vector]


def witness(report, slot, tick, base, local, rig, gs, profile):
    import numpy as np
    def direct(basis):
        result={}
        a,ai=np.array(gs.A,dtype=np.float64),np.array(gs.Ai,dtype=np.float64)
        for index in range(25):
            name=f'joint_{index:02d}';bone=rig.data.bones[name];parent=bone.parent
            if parent is None or parent.name not in gs.corr or bone.inherit_scale!='FULL' or not bone.use_local_location:
                raise ValueError('Unsupported direct physical chain semantics '+name)
            rest=np.linalg.inv(np.array(parent.matrix_local,dtype=np.float64))@np.array(bone.matrix_local,dtype=np.float64)
            result[index]=ai@np.array(gs.corr[parent.name],dtype=np.float64)@rest@np.array(basis[name],dtype=np.float64)@np.linalg.inv(np.array(gs.corr[name],dtype=np.float64))@a
        return result
    before=direct(base['basis']);after=direct({b.name:b.matrix_basis for b in rig.pose.bones})
    chains=[(10,11),(11,12),(15,16),(16,17,18),(20,21),(21,22,23)]
    rows=[]
    for chain in chains:
        matrices=[];vectors=[]
        for data in (before,after):
            product=np.eye(4)
            for index in chain[1:]:product=product@data[index]
            matrices.append(product.tolist());vectors.append(product[:3,3])
        lengths=[float(np.linalg.norm(v)) for v in vectors]
        rows.append(dict(chain=list(chain),before_length=lengths[0],after_length=lengths[1],
                         direct_length_delta=lengths[1]-lengths[0],before_matrix=matrices[0],after_matrix=matrices[1],
                         before_vector=vectors[0].tolist(),after_vector=vectors[1].tolist()))
    channels=[]
    for index in range(25):
        if index in (1,24):continue
        name=f'joint_{index:02d}';bone=rig.pose.bones[name]
        channels.append(dict(bone=name,location_before=words(base['channels'][name][0]),location_after=words(bone.location),
                             scale_before=words(base['channels'][name][1]),scale_after=words(bone.scale),
                             basis_before=[list(v) for v in base['basis'][name]],basis_after=[list(v) for v in bone.matrix_basis]))
    report['fixed_link_diagnostic_observer']=dict(base_sha256=BASE_SHA,
        helper_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),maximum_source_tick=1,
        original_2e5_guard_retained=True,source55_qualification=False)
    report.setdefault('fixed_link_definition_witness',[]).append(dict(slot=slot,tick=tick,chains=rows,channels=channels,
        maximum_direct_length_delta=max(abs(row['direct_length_delta']) for row in rows),
        all_basis_location_words_exact=all(row['location_before']==row['location_after'] for row in channels),
        all_basis_scale_words_exact=all(row['scale_before']==row['scale_after'] for row in channels)))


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
                    replacement.extend(ast.parse("if tick == 1: raise _PREFIX_COMPLETE('two-key fixed-link diagnostic prefix finished')").body)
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
    module=types.ModuleType('_private_bomberman_lunge_length_diagnosis')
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
