"""One native rightward run/CU opportunity and offstage air-spear retirement.

Only controller held bits and stick X are host inputs. The native MP publication
supplies the runway and map bounds. All spear callbacks, physics, animation,
state, scheduler and lifecycle assertions come from the frozen AIR experiment.
"""
from __future__ import annotations
import ast
import hashlib
import json
import math
from pathlib import Path
import struct

ROOT = Path(__file__).absolute().parents[2]
AIR = ROOT / 'scripts/blitz/observe_native_air_tackle_v1.py'
AIR_SHA = 'f0150fb9dff0f12e9bbaa614f023f5b139aef4db311e1393a63d3339a3f2f763'
PRIMARY = ('https://raw.githubusercontent.com/VetriTheRetri/ssb-decomp-re/'
           '572a747d8171137718fad472c5d7473dc7309ffd/src/mp/mptypes.h')
SCHEMA = 'blitz-natural-right-run-CU-offstage-air-spear-native-lifecycle-v1'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def wf(word):
    return struct.unpack('>f', struct.pack('>I', word))[0]


def block(q, at, n):
    need(q.region(at, n) is not None, 'Native observed range is unmapped: ' + hex(at))
    return bytes(q.read(at + i, 1) for i in range(n))


def stage_runway(q, fp, top):
    """Read the static connected horizontal floor supporting this actual actor."""
    need(q.read(fp + 0x78) == top + 0x1C and q.read(fp + 0x7C) == fp + 0x44,
         'Actual MPCollData TopN/LR pointer ABI differs')
    abi = {
        0x800FB024: 0x00042080, 0x800FB028: 0x00812021,
        0x800FB02C: 0x00042040, 0x800FB040: 0xAC22136C,
        0x800FB218: 0xA1DE0000, 0x800FB2B8: 0x2407000A,
        0x800FB2E8: 0x01270019, 0x800FB2F4: 0xA1620001,
        0x800FC77C: 0x00117880, 0x800FC780: 0x01F17821,
        0x800FC788: 0x000F7840, 0x800FC790: 0x93020000,
    }
    need(all(q.read(at, instruction=True) == word for at, word in abi.items()),
         'Native ten-byte MPVertexInfo producer/consumer ABI differs')
    ground, geometry = q.read(0x80131300), q.read(0x80131368)
    need(ground and geometry and q.read(ground + 0x40) == geometry,
         'Actual native ground/header publication differs')
    for cell, off in ((0x80131370, 4), (0x80131374, 8), (0x80131378, 12)):
        need(q.read(cell) == q.read(geometry + off), 'Native floor array/header join differs')
    info, count = q.read(0x8013136C), q.read(0x80131384)
    line = q.read(fp + 0xEC)
    need(0 <= line < count <= 1024 and q.region(info, count * 10) is not None,
         'Actual supported floor line is outside the native table')
    yak, kind = struct.unpack('>BB', block(q, info + line * 10, 2))
    need(kind == 0 and yak < q.read(geometry, 2), 'Actual support is not an ordinary floor')
    carrier = q.read(q.read(0x80131304) + yak * 4)
    identity = struct.pack('>3f', 0, 0, 0)
    need(block(q, carrier + 0x1C, 12) == identity
         and block(q, carrier + 0x30, 12) == identity
         and block(q, carrier + 0x40, 12) == struct.pack('>3f', 1, 1, 1),
         'This single-runway study requires the actual floor carrier to be static identity')
    links, ids, vertices = [q.read(at) for at in (0x80131378, 0x80131374, 0x80131370)]
    supported = []
    floor_y = wf(q.read(top + 0x20)) + wf(q.read(fp + 0xB8))
    need(math.isfinite(floor_y), 'Nonfinite actual support height')
    for candidate in range(count):
        row = block(q, info + candidate * 10, 10)
        if row[0] != yak or row[1] != 0:
            continue
        first, n = struct.unpack('>HH', block(q, links + candidate * 4, 4))
        need(2 <= n <= 256 and first + n <= 65536, 'Native floor polyline domain differs')
        points = []
        for i in range(n):
            index = q.read(ids + 2 * (first + i), 2)
            points.append(struct.unpack('>hhH', block(q, vertices + 6 * index, 6)))
        # A terrain measurement, not a floating actor's assumed floor. The one
        # unit comparison only selects the existing coplanar supporting line.
        if all(abs(p[1] - floor_y) <= 1.0 for p in points):
            supported.append(dict(line=candidate, points=points,
                                  left=min(p[0] for p in points), right=max(p[0] for p in points)))
    own = next((r for r in supported if r['line'] == line), None)
    need(own is not None, 'Actual supporting floor is not the declared horizontal runway')
    left, right = own['left'], own['right']
    members = {line}
    changed = True
    while changed:
        changed = False
        for row in supported:
            if row['line'] not in members and row['left'] <= right and row['right'] >= left:
                members.add(row['line']); left = min(left, row['left']); right = max(right, row['right'])
                changed = True
    bounds = dict(zip(('top', 'bottom', 'right', 'left'),
                      struct.unpack('>4h', block(q, ground + 0x74, 8))))
    x = wf(q.read(top + 0x1C))
    need(bounds['left'] < left <= x <= right < bounds['right'],
         'Actual root/runway/map-bound ordering differs')
    return dict(primary_struct_source=PRIMARY, ground_header=ground, geometry=geometry,
                vertex_info=info, line_count=count, support_line=line, yakumono=yak,
                carrier=carrier, carrier_TRS_RAW=block(q, carrier + 0x1C, 0x30).hex(),
                supporting_floor_y=floor_y, left=left, right=right, map_bounds=bounds,
                connected_floor_rows=[r for r in supported if r['line'] in members],
                native_stride_and_consumer_words={hex(at): hex(word) for at, word in abi.items()})


def edge_opportunity(q, g, fp, run, state, events, record):
    controller = 0x80045228
    need(q.read(g + 0x84) == fp and q.read(fp + 0x20) == 0, 'Actual human actor join required')
    need(q.read(0x800D847C, instruction=True) == 0x8ED9002C
         and q.read(0x800D8488, instruction=True) == 0xAEB901B0
         and q.read(fp + 0x1B0) == controller,
         'Actual native controller-publication ABI differs')
    before = block(q, controller, 10)
    need(before == bytes(10), 'Neutral controller required before the declared right/CU input')
    joypad = (ROOT / 'src/Joypad.asm').read_bytes()
    need(b'constant CU(0x0008)' in joypad and b'constant struct(0x80045228)' in joypad,
         'Locked CU/device constants differ')
    report = dict(controller=controller, held_mask=8, stick_X=80,
                  source='Joypad.CU and right stick', Joypad_source_sha256=sha(joypad),
                  before_RAW=before.hex(), rows=[], actual_jump_and_airborne=False,
                  actual_root_passed_support_edge=False,
                  no_host_FP_status_pose_velocity_or_position_write=True)
    record['air_opportunity'] = report
    initial = state(full=True)
    report['runway'] = runway = stage_runway(q, fp, initial['TopN'])
    attrs = q.read(fp + 0x9C8)
    speed = wf(q.read(attrs + 0x30)); width = wf(q.read(fp + 0xBC))
    need(0 < speed < 200 and 0 < width < 500 and initial['LR'] == 1,
         'Actual native run speed/collision width/right-facing opportunity differs')
    # Trigger from twelve native maximum-speed steps before the measured edge;
    # the subsequent proof is the observed Jump/ga1 and edge crossing, not this estimate.
    trigger = runway['right'] - 12 * speed
    report.update(native_run_speed=speed, native_map_collision_width=width, jump_trigger_x=trigger)
    need(runway['left'] < trigger < runway['right'], 'Measured runway is too short for the declared opportunity')

    def update(phase, tick):
        pre = state(full=True); start = len(events); run(0x8000A5E4); post = state(full=True)
        report['rows'].append(dict(opportunity_phase=phase, opportunity_tick=tick,
                                  before=pre, after=post, native_event_start=start,
                                  native_event_end=len(events)))
        return post

    try:
        q.write(controller + 8, 80, 1)
        for tick in range(96):
            now = state()
            if wf(now['TopN_TRS_words'][3]) >= trigger:
                break
            post = update('native_right_run', tick)
            need(post['ga'] == 0, 'Actor left the floor before the declared CU jump')
        else:
            raise ValueError('No native right-run approach within96 updates')
        q.write(controller, 8, 2)
        for tick in range(12):
            post = update('native_right_CU_jump', tick)
            if post['ga'] == 1 and post['status'] in (0x16, 0x17):
                report['actual_jump_and_airborne'] = True
                break
        need(report['actual_jump_and_airborne'], 'No genuine native Jump/ga1 within12 CU updates')
        q.write(controller, 0, 2)
        for tick in range(32):
            now = state()
            need(now['ga'] == 1, 'Actor landed before the measured support-edge crossing')
            if wf(now['TopN_TRS_words'][3]) > runway['right'] + width:
                report['actual_root_passed_support_edge'] = True
                break
            update('native_airborne_right_edge_crossing', tick)
        need(report['actual_root_passed_support_edge'], 'No airborne native root/collision-width edge crossing')
        now = state(full=True); x = wf(now['TopN_TRS_words'][3])
        vx = abs(wf(now['velocity_words'][0]))
        # A conservative launch-only horizontal planning bound. Actual retirement,
        # survival and eight post-return GC updates remain mandatory below.
        planned_right = x + 8 * max(vx, speed) + 17 * 76 + width
        report.update(before_initializer=now, launch_only_planning_right=planned_right)
        need(planned_right < runway['map_bounds']['right'],
             'Measured right blast margin cannot contain this one declared air-spear opportunity')
        need(block(q, runway['carrier'] + 0x1C, 0x30).hex() == runway['carrier_TRS_RAW'],
             'Native supporting carrier moved during the opportunity')
    finally:
        # Only the two declared HID fields are restored. Native FP input edges,
        # motion, facing, velocity and collision state are never restored by host.
        q.write(controller, int.from_bytes(before[:2], 'big'), 2)
        q.write(controller + 8, before[8], 1)
        report['after_release_RAW'] = block(q, controller, 10).hex()
    need(report['after_release_RAW'] == before.hex(), 'Controller bytes changed outside declared input fields')
    return report


class Labels(ast.NodeTransformer):
    def __init__(self):
        self.hits = dict(schema=0, context=0, input=0)

    def visit_Constant(self, node):
        mapping = {
            'blitz-natural-CU-air-spear-native-lifecycle-v1': (SCHEMA, 'schema'),
            'One fresh native actor, neutral grounding then held-CU jump, actual mapped Man callbacks.':
                ('One fresh native actor, measured right runway then right/CU jump past its edge; actual Man callbacks.', 'context'),
            'Declared held-CU0x0008 controller halfword and release':
                ('Declared held-CU0x0008 and stick-X+80 controller fields and release', 'input'),
        }
        if isinstance(node.value, str) and node.value in mapping:
            node.value, key = mapping[node.value]; self.hits[key] += 1
        return node


def observe(context):
    raw = AIR.read_bytes()
    need(sha(raw) == AIR_SHA, 'Frozen natural AIR observer differs')
    labels = Labels(); tree = labels.visit(ast.parse(raw))
    need(labels.hits == dict(schema=1, context=1, input=1),
         'Frozen natural AIR metadata shape differs: ' + repr(labels.hits))
    ns = dict(__name__='_blitz_native_offstage_air_private',
              __file__=str(Path(__file__).absolute()))
    exec(compile(ast.fix_missing_locations(tree), str(AIR) + '::<offstage-HID-opportunity>', 'exec'), ns)
    ns['jump'] = edge_opportunity
    receipt = Path(context['output']) / 'tackle-lifecycle/native-tackle-lifecycle.json'
    try:
        result = ns['observe'](context)
        report = json.loads(receipt.read_bytes())
        returns = [r for r in report['events'] if r['kind'] == 'SetStatus'
                   and any(report['events'][i]['kind'] == 'WaitOrFall' for i in r['ancestry'])]
        branch_ok = (len(returns) == 1 and returns[0]['args'][1] == 0x1A
                     and returns[0]['native_SetStatus_preserve_flags'] == 0
                     and report['final']['status'] == 0x1A and report['final']['ga'] == 1)
        report['actual_offstage_Fall_return_accepted'] = bool(report['passed'] and branch_ok)
        if not branch_ok:
            report['passed'] = False
            report['offstage_branch_error'] = 'Actual retirement/suffix did not remain native airborne Fall1A'
        receipt.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        need(branch_ok, report.get('offstage_branch_error', 'Actual Fall branch differs'))
    finally:
        need(AIR.read_bytes() == raw, 'Frozen natural AIR source changed')
        if receipt.exists():
            report = json.loads(receipt.read_bytes())
            report.update(frozen_natural_air_observer_sha256=AIR_SHA,
                          offstage_metadata_AST_matches=labels.hits,
                          unchanged_native_tackle_calls_and_lifecycle_assertions=True,
                          only_new_opportunity='Measured native floor; held right+CU; actual airborne edge crossing',
                          native_Fall_branch_is_required_for_this_case=True,
                          no_source_or_runtime_or_physics_change=True)
            receipt.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    result.update(receipt_sha256=sha(receipt.read_bytes()), actual_offstage_Fall_return_accepted=True)
    return result
