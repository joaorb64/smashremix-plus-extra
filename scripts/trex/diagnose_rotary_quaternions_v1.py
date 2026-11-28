"""Read-only actual saved rotary winding/sign witness after failed source866.

Does not author, normalize or replace keys, save a scene or relax any guard.
"""
import argparse
import json
import math
import os
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.trex.source_motion import *

READY = '64f0996429d527faa43f02c6fd060b192e4eab577007fe4e5d76b120efb8190c'
AUTHOR = 'b7ed0bbbe1955911a72548c4daf4d2a97cc03cea024c660e68cb22832963bbb3'
CANDIDATE = '545e6e26ada078035145e55c9b535e2444624eac999cceae6a18a7f150bd5075'
FAILED_AUDIT = '4321a6fd3d578c9a59ce49937ab8afea582acc5dba904b064b6b48a3dbf5035d'


def product(a, b):
    w, x, y, z = a; v, p, q, r = b
    return np.asarray((w*v-x*p-y*q-z*r, w*p+x*v+y*r-z*q,
        w*q-x*r+y*v+z*p, w*r+x*q-y*p+z*v), float)


def signed_step(a, b, axis):
    a, b = np.asarray(a, float), np.asarray(b, float)
    delta = product(a * [1., -1., -1., -1.], b)
    if delta[0] < 0: delta = -delta
    length = float(np.linalg.norm(delta[1:]))
    return math.copysign(2 * math.atan2(length, delta[0]), float(delta[1:] @ axis)) if length > 1e-12 else 0.


def continuous_quaternion(axis, angle):
    return np.r_[math.cos(angle / 2), np.asarray(axis) * math.sin(angle / 2)]


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing sole lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--motion-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    args.motion_dir, args.output = args.motion_dir.resolve(), args.output.resolve()
    args.output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='trex-saved43-two-rotary-quaternion-diagnosis-v1', diagnosis_completed=False,
        source_changed=False, audit_bound_changed=False, source_or_native_fit_accepted=False, bones={})
    def save():
        (args.output / 'rotary-quaternion-diagnosis.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    try:
        import bpy
        from mathutils import Quaternion, Vector
        ready_path = ROOT / 'artifacts/trex/source-two-motion-ready-v1/readiness-v3.json'
        ready = read(ready_path)
        need(sha(ready_path) == READY and all(sha(ROOT / p) == h for p, h in ready['helper_sha256'].items()) and
            all(sha(p) == h for p, h in ready['actual_input_RAW_sha256'].items()), 'Preserved FPS9/source19 authority required')
        author = read(args.motion_dir / 'authoring.json')
        failed = ROOT / 'artifacts/trex/source-motion-audit-v1/source-motion-audit.json'
        need(sha(args.motion_dir / 'authoring.json') == AUTHOR and author['saved_readback_passed'] and
            sha(author['candidate']) == author['candidate_sha256'] == CANDIDATE and sha(failed) == FAILED_AUDIT,
            'Actual saved source and first866 failure must remain exact')
        bpy.ops.wm.open_mainfile(filepath=author['candidate'], load_ui=False)
        rig = bpy.data.objects['TrexAuthoringRig43']
        need((bpy.context.scene.render.fps, bpy.context.scene.render.fps_base) == (60, 1.) and len(rig.data.bones) == 43,
            'Actual saved60/1 source43 required')
        action = bpy.data.actions[SPECS['FIVE_GUN']['action']]
        need(action_fingerprint(action) == author['source43_actions']['FIVE_GUN']['sha256'], 'Saved source Action changed')
        before = assets()
        rig.animation_data.action = action; rig.animation_data.action_slot = action.slots[0]
        for name, turns in (('TrexRotaryL_Spin', 6), ('TrexRotaryR_Spin', -4)):
            axis = np.asarray(author['measured_actual_rotary_local_spin_axes'][name], float)
            need(abs(float(np.linalg.norm(axis)) - 1.) < 2e-6, 'Actual measured rotary axis is not unit')
            table = {c.array_index: c for c in curves(action) if c.data_path == f'pose.bones["{name}"].rotation_quaternion'}
            need(set(table) == {0, 1, 2, 3}, 'All four saved quaternion curves required')
            keys = np.asarray([[table[i].evaluate(t) for i in range(4)] for t in range(97)], float)
            dots = np.sum(keys[:-1] * keys[1:], axis=1)
            key_steps = [signed_step(keys[t-1], keys[t], axis) for t in range(1, 97)]
            output = dict(actual_axis=axis.tolist(), intended_turns=turns,
                intended_angle=2 * math.pi * turns, actual_saved_keys=keys.tolist(),
                actual_consecutive_key_dots=dots.tolist(), negative_key_dot_intervals=[i for i, value in enumerate(dots) if value < 0],
                integer_short_arc_integral=float(sum(key_steps)), quarter_samples=[],
                constructor_examples=[dict(angle=a, actual_axis_angle_constructor=list(Quaternion(Vector(axis), a)),
                    continuous_tuple=continuous_quaternion(axis, a).tolist()) for a in (0., math.pi-.01, math.pi+.01, 2*math.pi, 3*math.pi+.01, 12*math.pi)])
            previous = Quaternion((1, 0, 0, 0)); previous64 = np.asarray(previous, float)
            audit_integral = independent_integral = corrected_key_counterfactual = 0.
            lifted = keys.copy()
            for t in range(1, len(lifted)):
                if float(lifted[t-1] @ lifted[t]) < 0: lifted[t] *= -1
            previous_lifted = lifted[0]
            for quarter in range(385):
                tick = quarter / 4; left = min(math.floor(tick), 95); fraction = tick-left
                bpy.context.scene.frame_set(math.floor(tick), subframe=tick % 1)
                bpy.context.view_layer.update()
                bone = rig.pose.bones[name]
                actual = bone.matrix_basis.to_quaternion()
                delta = previous.conjugated() @ actual
                if delta.w < 0: delta.negate()
                vector = np.asarray((delta.x, delta.y, delta.z)); length = float(np.linalg.norm(vector))
                old_step = math.copysign(2*math.atan2(length, delta.w), float(vector @ axis)) if length > 1e-12 else 0.
                new_step = signed_step(previous64, np.asarray(actual, float), axis)
                audit_integral += old_step; independent_integral += new_step
                raw_interpolant = keys[left]*(1-fraction)+keys[left+1]*fraction
                lifted_interpolant = lifted[left]*(1-fraction)+lifted[left+1]*fraction
                lifted_interpolant /= np.linalg.norm(lifted_interpolant)
                corrected_key_counterfactual += signed_step(previous_lifted, lifted_interpolant, axis)
                output['quarter_samples'].append(dict(tick=tick, evaluated_RNA_quaternion=list(bone.rotation_quaternion),
                    evaluated_matrix_quaternion=list(actual), actual_raw_key_interpolant_norm=float(np.linalg.norm(raw_interpolant)),
                    original_audit_signed_step=old_step, independent_float64_signed_step=new_step,
                    expected_monotone_angle=2*math.pi*turns*smooth((tick-8)/72)))
                previous, previous64, previous_lifted = actual.copy(), np.asarray(actual, float), lifted_interpolant
            output.update(original_audit_integral=audit_integral, independent_float64_integral=independent_integral,
                original_unchanged_0_002_guard_pass=abs(audit_integral-2*math.pi*turns) <= 2e-3,
                sign_continuous_saved_key_counterfactual_integral=corrected_key_counterfactual,
                counterfactual_only_not_authored=True)
            result['bones'][name] = output
            save()
        need(assets() == before and action_fingerprint(action) == author['source43_actions']['FIVE_GUN']['sha256'] and
            sha(author['candidate']) == CANDIDATE and sha(failed) == FAILED_AUDIT and
            all(sha(ROOT / p) == h for p, h in ready['helper_sha256'].items()), 'Read-only diagnosis changed source/helper/evidence')
        result.update(diagnosis_completed=True, actual_source_author_sha256=AUTHOR, actual_candidate_sha256=CANDIDATE,
            preserved_first866_failure_sha256=FAILED_AUDIT, retained_FPS9_readiness_sha256=READY,
            helper_sha256=sha(__file__), installed_Blender_version=bpy.app.version_string,
            unchanged_integrated_angle_guard=2e-3, measured_quarters_each=385,
            boundary='Two saved rotary bases only; no full source866 re-audit, source save, new motion or tolerance acceptance')
        save()
    except BaseException:
        result['exception'] = traceback.format_exc(); save()
        (args.output / 'exception.txt').write_text(result['exception'], encoding='utf-8')
        raise


if __name__ == '__main__':
    main()
