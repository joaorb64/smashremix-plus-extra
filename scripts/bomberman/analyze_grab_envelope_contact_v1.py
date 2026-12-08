"""Read saved native contact operands; no native execution or visual acceptance."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).absolute().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from scripts.bomberman import hurt_audio_contract_v2 as V2

PRIVATE_SHA = '1e3b5ba4ef2c11846a50ed029603e6423fa554efabca232748a54d96503c8a1a'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def absolute(path, missing=False):
    path = Path(path)
    if not path.is_absolute():
        path = Path.cwd() / path
    return V2.chain(path, missing=missing)


def floats(raw, count):
    values = struct.unpack('>' + str(count) + 'f', bytes.fromhex(raw))
    require(all(math.isfinite(v) for v in values), 'Nonfinite saved operand')
    return list(values)


def word_float(word):
    value = int(word, 0) if isinstance(word, str) else word
    return struct.unpack('>f', struct.pack('>I', value))[0]


def f32(value):
    return struct.unpack('>f', struct.pack('>f', value))[0]


def difference(after, before):
    delta = [a - b for a, b in zip(after, before)]
    return dict(vector=delta, magnitude=math.sqrt(sum(v * v for v in delta)))


def root_state(state):
    return dict(position=floats(state['position'], 3), status=state['status'],
                motion=state['motion'], clock=word_float(state['clock']), LR=state['LR'])


def pair_state(owner, target):
    owner, target = root_state(owner), root_state(target)
    return dict(owner=owner, target=target,
                target_from_owner=difference(target['position'], owner['position']))


def rectangle_math(event, radius):
    point = floats(event['current_position'], 3)
    previous = floats(event['previous_position'], 3)
    require(event['operation'] == 2 or (event['operation'] == 3 and point == previous),
            'Only point or exactly degenerate segment operands are supported')
    matrix = floats(event['matrix'], 16)
    offset, extent, scale = [floats(event[name], 3) for name in ('offset', 'extent', 'scale')]
    require(all(v > 0 for v in scale) and all(v >= 0 for v in extent), 'Invalid proxy scales/extents')
    q = [sum(point[j] * matrix[4*j+i] for j in range(3)) + matrix[12+i] - offset[i]
         for i in range(3)]
    bounds = [extent[i] + radius / scale[i] for i in range(3)]
    margins = [bounds[i] - abs(q[i]) for i in range(3)]
    # Sensitivity control only: this is not an instruction-order-native oracle.
    q32 = []
    for i in range(3):
        total = f32(point[0] * matrix[i])
        for j in (1, 2):
            total = f32(total + f32(point[j] * matrix[4*j+i]))
        q32.append(f32(f32(total + matrix[12+i]) - offset[i]))
    bounds32 = [f32(extent[i] + f32(radius / scale[i])) for i in range(3)]
    margins32 = [f32(bounds32[i] - abs(q32[i])) for i in range(3)]
    minimum_radius = max(0, *(scale[i] * (abs(q[i]) - extent[i]) for i in range(3)))
    return dict(radius=radius, point_world=point, proxy_local_minus_offset=q,
                extent=extent, scale=scale, expanded_bounds=bounds,
                axis_margins=margins, host_point_test=all(v >= 0 for v in margins),
                left_associated_F32_sensitivity=dict(q=q32, axis_margins=margins32,
                                                    point_test=all(v >= 0 for v in margins32)),
                minimum_radius_for_this_expanded_box_point_test=minimum_radius,
                minimum_radius_is_not_Euclidean_mesh_surface_distance=True)


def analyze_actor(report):
    require(report.get('passed') is True, 'Use a completed positive native actor receipt')
    hold = report['native_capture_hold']
    require(hold['passed'] is True and hold['paired_hold_updates'] == 3,
            'Completed three-update paired hold required')
    events = report.get('events') or hold['events']
    require(events and all(e['returned'] for e in events), 'Unclosed native event')
    geometry = next(e for e in events if e['kind'] == 'geometry' and e['result'])
    rectangles = [e for e in events if e['kind'] == 'rectangle' and geometry['id'] in e['ancestry']]
    accepted = next(e for e in rectangles if e['result'])
    radius = word_float(accepted['radius_word'])
    attack = bytes.fromhex(geometry['attack_bytes'])
    require(struct.unpack_from('>f', attack, 0x24)[0] == radius,
            'Actual attack size+24 and rectangle radius disagree')
    actual = rectangle_math(accepted, radius)
    thirty = rectangle_math(accepted, 30)
    require(actual['host_point_test'] and actual['left_associated_F32_sensitivity']['point_test'],
            'Saved native acceptance does not reproduce under the declared point equation')
    pull = next(e for e in events if e['kind'] == 'PullCatch')
    capture = next(e for e in events if e['kind'] == 'Capture')
    wait = next(e for e in events if e['kind'] == 'CaptureWait')
    pre = pair_state(capture['owner_before'], capture['target_before'])
    immediate = pair_state(capture['owner_after'], capture['target_after'])
    held = pair_state(wait['owner_after'], wait['target_after'])
    query_root = root_state(accepted['owner_before'])['position']
    result = dict(
        base_native_passed=True, base_phase=report['phase'],
        rom_sha256=report['rom_sha256'], symbols_sha256=report['symbols_sha256'],
        control_actor_owner_kind=report['control_actor_owner_kind'],
        initial_accepted_geometry_event=geometry['id'], initial_accepted_rectangle_event=accepted['id'],
        tick=accepted['tick'], source_clock=word_float(accepted['owner_before']['clock']),
        target_joint_word_at_hurt_offset04=struct.unpack_from('>I', bytes.fromhex(geometry['hurt_bytes']), 4)[0],
        actual_radius=radius, native_rectangle_result=accepted['result'],
        original_operands=accepted, actual_point_equation=actual,
        frozen_same_point_R30_counterfactual=thirty,
        query_point_from_owner_root=difference(actual['point_world'], query_root),
        pre_Pull=pair_state(pull['owner_before'], pull['target_before']),
        post_Pull_initializer=pair_state(pull['owner_after'], pull['target_after']),
        pre_Capture=pre, immediate_post_Capture=immediate, first_CaptureWait=held,
        immediate_target_root_snap=difference(immediate['target']['position'], pre['target']['position']),
        target_root_total_to_first_hold=difference(held['target']['position'], pre['target']['position']),
        owner_root_change_at_Capture=difference(immediate['owner']['position'], pre['owner']['position']),
        frames=[dict(tick=f['tick'], **pair_state(f['owner'], f['target']))
                for f in (report.get('frames') or hold['frames'])],
    )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('actor', 'observations', 'capture', 'comparison-actor', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    paths = dict(actor=absolute(args.actor), observations=absolute(args.observations),
                 comparison_actor=absolute(args.comparison_actor),
                 private_profile=absolute(args.capture / 'inputs/grab_envelope_source/profile.json'),
                 build=absolute(args.capture / 'build.json'), analyzer=absolute(__file__))
    raw = {name: path.read_bytes() for name, path in paths.items()}
    actor, observations, comparison, private, build = [json.loads(raw[name]) for name in
        ('actor', 'observations', 'comparison_actor', 'private_profile', 'build')]
    require(sha(raw['private_profile']) == PRIVATE_SHA, 'Wrong private source provenance')
    require(private['source_visual_glove_radius'] == 30 and private['gameplay_catch_radius'] == 110,
            'Wrong declared visual/gameplay radius roles')
    subject = observations['subject']
    require(build['passed'] is True and build['rom_sha256'] == actor['rom_sha256'] == subject['rom_sha256']
            and build['symbols_sha256'] == actor['symbols_sha256'] == subject['symbols_sha256']
            and subject['build_receipt_sha256'] == sha(raw['build'])
            and subject['private_profile_sha256'] == PRIVATE_SHA, 'Mismatched saved subjects')
    bomberman, mario = analyze_actor(actor), analyze_actor(comparison)
    require(bomberman['actual_radius'] == 110 and bomberman['control_actor_owner_kind'] == 77,
            'Primary actor is not the private Bomberman R110 study')
    require(mario['control_actor_owner_kind'] == 0, 'Comparison must be the original Mario actor')
    report = dict(schema='bomberman-saved-R110-contact-readability-analysis-v1',
        analysis_completed=True, diagnostic_only=True, four_control_qualification_accepted=False,
        source_or_native_adoption_selected=False, visible_mesh_or_GPU_overlap_proved=False,
        inputs={name: dict(path=str(paths[name]), sha256=sha(value)) for name, value in raw.items()},
        Bomberman_R110=bomberman, original_Mario_separate_control=mario,
        declared_cosmetic_glove_radius=30, gameplay_to_declared_cosmetic_radius_ratio=110/30,
        limitations=[
            'Primary input is completed V2 base native positive; its outer wrapper failed schema validation.',
            'No V1/V2/V3 rows are combined into native qualification; all four fresh controls remain separate.',
            'Point equation uses saved inverse-matrix/offset/extent/scale; it tests an expanded box, not skin distance.',
            'F32 calculation is a rounding sensitivity check, not a qualified replay of native instruction order.',
            'R30 counterfactual freezes the accepted point and DK pose; it is not a native R30 run or source acting path.',
            'Cosmetic R30 is pinned source provenance, not a new measurement of rendered glove triangles or billboard scale.',
            'Mario has different actual attributes, hurt-part query and active pose; this is not a one-factor experiment.',
            'Root displacement measures native attachment snap, not visible hand-to-mesh contact or GPU readability.',
            'These sampled source arm constraints do not prove that all possible source acting refinements are impossible.',
            'ROM subject hashes come from matched saved receipts; this analysis does not rehash or execute the ROM.',
        ])
    require(all(path.read_bytes() == raw[name] for name, path in paths.items()), 'Input changed while analyzing')
    out = absolute(args.output, missing=True)
    artifact_root = absolute(ROOT / 'artifacts/bomberman')
    require(out.is_relative_to(artifact_root) and out != artifact_root and not out.exists(),
            'Fresh unique own-artifact directory required')
    require(all(not (out == p or out.is_relative_to(p) or p.is_relative_to(out)) for p in paths.values()),
            'Output overlaps an input')
    out.mkdir(parents=True, exist_ok=False)
    (out / 'contact-analysis.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    rows = []
    for name, item in (('Bomberman R110', bomberman), ('Original Mario control', mario)):
        rows.append(f"| {name} | {item['source_clock']:g} | {item['actual_radius']:g} | "
                    f"{item['pre_Capture']['target_from_owner']['vector'][0]:.3f} | "
                    f"{item['immediate_target_root_snap']['magnitude']:.3f} | "
                    f"{item['target_root_total_to_first_hold']['magnitude']:.3f} |")
    minimum = bomberman['actual_point_equation']['minimum_radius_for_this_expanded_box_point_test']
    text = (
        '# Saved grab contact diagnostic\n\n'
        'This does not approve R110 or the four-control suite. The V2 native base completed; '
        'its outer wrapper failed a schema assertion. Mario is an independent comparison.\n\n'
        '| Case | Source clock | Native radius | Pre-capture root X gap | Immediate target snap | To first hold |\n'
        '|---|---:|---:|---:|---:|---:|\n' + '\n'.join(rows) + '\n\n'
        f'At the initial accepted Bomberman point, the saved expanded-box test needs approximately '
        f'R{minimum:.6f}. The same frozen point with R30 rejects; this is not a mesh-surface gap. '
        'The actual proxy centre and root chronology are preserved in contact-analysis.json.\n\n'
        'The large capture relocation warrants visual contact review before adoption. Native hurtbox '
        'proxy acceptance does not establish visible glove contact. This sample neither rules out '
        'a source acting refinement nor isolates radius from the different Mario pose/attributes.\n'
    )
    (out / 'summary.md').write_text(text, encoding='utf-8')
    print(json.dumps(dict(output=str(out), minimum_frozen_point_radius=minimum,
                         Bomberman_immediate_snap=bomberman['immediate_target_root_snap'],
                         Mario_immediate_snap=mario['immediate_target_root_snap']), indent=2))


if __name__ == '__main__':
    main()
