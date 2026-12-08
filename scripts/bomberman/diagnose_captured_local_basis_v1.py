"""Four baseline capture clocks through a direct local-basis inverse; no save.

This diagnoses representability and actual GS.sample precision. A completed
witness is not a source author pass, and no scale component is forced to one.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import sys
import types

import bpy
import numpy as np
from mathutils import Matrix

ROOT = Path(__file__).absolute().parents[2]
BASE = ROOT/'scripts/bomberman/study_captured_body_pitch_v2.py'
BASE_SHA = '0358ff50ccfade7126700d9e9efb15edf24aa978c77547da9e886bfa2be42560'


class WitnessComplete(Exception):
    pass


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def array(value):
    return np.array([list(row) for row in value], dtype=np.float64)


def main():
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument('--output', type=Path, required=True)
    args, _ = parser.parse_known_args(sys.argv[sys.argv.index('--')+1:])
    raw = BASE.read_bytes()
    if sha(raw) != BASE_SHA:
        raise ValueError('Exact failed V2 helper required')
    own_sha = sha(Path(__file__).read_bytes())
    tree = ast.parse(raw)
    changes = []
    class Adapt(ast.NodeTransformer):
        def visit_FunctionDef(self, node):
            if node.name == 'apply_pose':
                if node.lineno != 228:
                    raise ValueError('Unexpected inverse function location')
                changes.append(('apply_pose', node.lineno))
                node.body = ast.parse('return _LOCAL_BASIS_WITNESS(gs,local,frame)').body
                return node
            return self.generic_visit(node)
        def visit_For(self, node):
            if node.lineno == 247:
                if ast.unparse(node.iter) != 'range(4)' or ast.unparse(node.body[0]) != 'base = expected_pose(frame, 0.0)':
                    raise ValueError('Unexpected baseline loop')
                changes.append(('baseline_stop', node.lineno))
                statements = ast.parse("""
for frame in range(4):
    apply_pose(expected_pose(frame,0.))
raise _WITNESS_COMPLETE('Four direct local-basis baselines observed; no Action created')
""").body
                return [ast.copy_location(x,node) for x in statements]
            return self.generic_visit(node)
    tree = ast.fix_missing_locations(Adapt().visit(tree))
    if changes != [('apply_pose',228),('baseline_stop',247)]:
        raise ValueError('Exact two diagnostic substitutions required: '+repr(changes))
    poses = []
    module = types.ModuleType('_bomberman_capture_local_basis_witness')
    module.__file__ = str(BASE)
    def observe(gs, desired, frame):
        rig = gs.arm
        rig.animation_data.action = None
        a, ai = array(gs.A), array(gs.Ai)
        rows = []
        for name in sorted(gs.bones, key=lambda n:len(rig.data.bones[n].parent_recursive)):
            b, pb = rig.data.bones[name], rig.pose.bones[name]
            inheritance = dict(inherit_scale=b.inherit_scale,
                inherit_rotation=bool(b.use_inherit_rotation),
                local_location=bool(b.use_local_location),connected=bool(b.use_connect))
            if inheritance != dict(inherit_scale='FULL',inherit_rotation=True,local_location=True,connected=False):
                raise ValueError('Unsupported source inheritance: '+name+' '+repr(inheritance))
            parent = b.parent.name if b.parent is not None else None
            if parent is not None and parent not in gs.bones:
                raise ValueError('Unmodeled physical parent: '+name)
            rb, cb = array(b.matrix_local), array(gs.corr[name])
            rp = array(rig.data.bones[parent].matrix_local) if parent else np.eye(4)
            cp = array(gs.corr[parent]) if parent else np.eye(4)
            # P_b=P_p R_p^-1 R_b B_b; G_b=A^-1 P_b C_b^-1 A.
            # Thus B_b=R_b^-1 R_p C_p^-1 A L_b A^-1 C_b.
            basis = np.linalg.inv(rb) @ rp @ np.linalg.inv(cp) @ a @ array(desired[name]) @ ai @ cb
            if not np.isfinite(basis).all():
                raise ValueError('Nonfinite direct basis: '+name)
            location, quaternion, scale = Matrix(basis.tolist()).decompose()
            pb.location, pb.rotation_quaternion, pb.scale = location, quaternion, scale
            rows.append(dict(bone=name,parent=parent,inheritance=inheritance,
                rest=rb.tolist(),parent_rest=rp.tolist(),correction=cb.tolist(),
                parent_correction=cp.tolist(),desired_native_local=array(desired[name]).tolist(),
                derived_basis_Float64=basis.tolist()))
        bpy.context.view_layer.update()
        exported = gs.sample(frame)
        global_ = {n:gs.Ai@rig.pose.bones[n].matrix@gs.corr[n].inverted()@gs.A for n in gs.bones}
        for row in rows:
            name, parent = row['bone'], row['parent']
            pb = rig.pose.bones[name]
            local = global_[parent].inverted()@global_[name] if parent else global_[name]
            actual_basis = array(pb.matrix_basis)
            target = np.array(row['desired_native_local'])
            actual = np.array(exported[name],dtype=np.float64)
            basis_error = np.abs(actual_basis-np.array(row['derived_basis_Float64']))
            error = np.abs(actual-target)
            index = np.unravel_index(np.argmax(error),error.shape)
            s = list(pb.scale)
            snap = list(gs.snap[name])
            d = [s[i] for i in snap]
            corrected = not (max(s)-min(s)<1e-6 or min(abs(x)for x in s)<1e-9 or
                (all(abs(d[k]-s[k])<1e-9 for k in range(3)) and gs.aligned[name]>.9999))
            row.update(actual_basis=actual_basis.tolist(),actual_pose_matrix=array(pb.matrix).tolist(),
                actual_source_location=list(pb.location),actual_source_quaternion=list(pb.rotation_quaternion),
                actual_source_scale=s,snap=snap,aligned=float(gs.aligned[name]),
                exporter_scale_correction_applied=corrected,
                direct_basis_TRS_residual=float(basis_error.max()),
                raw_native_local=array(local).tolist(),actual_exported_local=actual.tolist(),
                raw_roundtrip_error=float(np.abs(array(local)-target).max()),
                exporter_roundtrip_error=float(error.max()),
                worst=dict(row=int(index[0]),column=int(index[1]),
                    expected=float(target[index]),actual=float(actual[index])))
        poses.append(dict(native_clock=frame,rows=rows,
            maximum_exporter_error=max((r['exporter_roundtrip_error'],r['bone'])for r in rows),
            maximum_TRS_residual=max((r['direct_basis_TRS_residual'],r['bone'])for r in rows)))
        return exported
    module.__dict__.update(_LOCAL_BASIS_WITNESS=observe,_WITNESS_COMPLETE=WitnessComplete)
    sys.modules[module.__name__] = module
    try:
        exec(compile(tree,str(BASE),'exec'),module.__dict__)
        try:
            module.main()
        except WitnessComplete:
            if [p['native_clock'] for p in poses] != [0,1,2,3]:
                raise ValueError('Incomplete four-clock witness')
            companion = json.loads((args.output/'capture-body-study.json').read_text())
            checks = companion['final_protection']
            if not (len(checks['checks'])==7 and all(v is True for v in checks['checks'].values())
                    and not checks['errors'] and companion['source_saved'] is False
                    and companion['all_native_body_scale_words_unit'] is True):
                raise ValueError('Companion source/native protections failed')
            receipt = dict(schema='bomberman-captured-native-local-basis-four-clock-diagnosis-v1',
                witness_complete=True,source_author_passed=False,source_saved=False,
                base_helper_sha256=BASE_SHA,witness_helper_sha256=own_sha,
                substitutions=changes,poses=poses,native_scale_tracks=companion['native_body_scale_tracks'],
                all_native_scale_words_unit=True,companion_sha256=sha((args.output/'capture-body-study.json').read_bytes()),
                direct_basis_derivation='inv(Rb) @ Rp @ inv(Cp) @ A @ nativeLocal @ inv(A) @ Cb',
                actual_exporter_roundtrip_bound=module.EPS,
                all_four_within_existing_bound=all(p['maximum_exporter_error'][0]<=module.EPS for p in poses),
                no_scale_normalization_or_shared_guard_change=True,no_Action_or_source_scene_saved=True)
            with (args.output/'local-basis-witness.json').open('x',encoding='utf-8') as f:
                json.dump(receipt,f,indent=2,allow_nan=False);f.write('\n')
            print('Four direct local-basis clocks observed; no source author acceptance',flush=True)
        else:
            raise ValueError('Witness failed to stop before Action creation')
    finally:
        sys.modules.pop(module.__name__,None)
        if sha(BASE.read_bytes())!=BASE_SHA or sha(Path(__file__).read_bytes())!=own_sha:
            raise ValueError('Diagnostic helper changed')


if __name__ == '__main__':
    main()
