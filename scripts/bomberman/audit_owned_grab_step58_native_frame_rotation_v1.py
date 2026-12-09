"""Replay the actual compiled C9-frame to victim-Euler consumer, without actors.

Run only under Root's existing heavy lease. Native routines execute untrapped;
the fixture declares only matrix/output/stack storage. This is an ABI/function
replay, not a fresh capture, source change, or a geometry/contact qualification.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import traceback

ROOT = Path(__file__).absolute().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
from scripts.bomberman.probe_native_source_throw_v1 import Cpu, InitRom
from scripts.bomberman import derive_owned_grab_step58_hold_frame_v1 as D
from scripts.bomberman import study_owned_grab_step58_grasp_pivot_v2 as SELECT

PLAN = Path(__file__).with_name('grab_step58_native_frame_rotation_plan_v1.json')
PLAN_SHA = 'd191cc86de54964e6e4265a02ea8c84c2c33e71f61ca9219de8fffb9e2cf9470'
ENTRY, END, STOP = 0x800EDA0C, 0x800EDB88, 0x8FFFFFFC
MATRIX, OUTPUT = 0x81000200, 0x81000300
CANARY = bytes.fromhex('5afea11c') * 4
TICKS = (6, 7, 17, 18, 20)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def need(value, message):
    if not value:
        raise ValueError(message)


def encode(value):
    return (json.dumps(value, indent=2, allow_nan=False) + '\n').encode()


def block(q, at, n):
    match = q.region(at, n)
    need(match is not None, 'Replay reads must use declared matrix/output/stack storage')
    memory, off = match
    return bytes(memory[off:off + n])


def native_rotation(rom, raw):
    """The actual EDA0C, native sqrt/atan/asin code, and locked CPU semantics."""
    need(len(raw) == 64, 'Complete actual row-vector matrix required')
    q = Cpu(rom)
    q.map(MATRIX - 16, CANARY + raw + CANARY)
    q.map(OUTPUT - 16, CANARY + bytes.fromhex('a5' * 12) + CANARY)
    need(not q.traps and q.read(ENTRY, instruction=True) == rom.word(ENTRY),
         'No trapped native routine or altered entry is permitted')
    writes, words, jal_calls, data_reads = [], {}, [], set()
    original_write, original_read = q.write, q.read
    active = [False]

    def read(at, size=4, instruction=False):
        if active[0] and not instruction:
            data_reads.add((at, size))
            if q.region(at, size) is None:
                need(0x80000400 <= at and at + size <= 0x8003FAD0 or
                     0x800D6490 <= at and at + size <= 0x80130D40,
                     'Native math read an undeclared/BSS/nonconstant region')
        return original_read(at, size, instruction=instruction)

    def write(at, value, size=4):
        if active[0]:
            need(OUTPUT <= at and at + size <= OUTPUT + 12 or
                 0x81300000 <= at and at + size <= 0x81301100,
                 'Native matrix-to-rotation wrote outside output/real stack')
        result = original_write(at, value, size)
        if active[0]:
            writes.append(dict(PC=q.pc, word=rom.word(q.pc), address=at,
                               size=size, committed=original_read(at, size)))
        return result

    def dispatch(pc):
        word = rom.word(pc)
        need(original_read(pc, instruction=True) == word, 'Effective native word differs')
        words[pc] = word
        if word >> 26 == 3:
            target = ((pc + 4) & 0xF0000000) | ((word & 0x3FFFFFF) << 2)
            jal_calls.append(dict(PC=pc, word=word, target=target,
                                  a0=q.r[4], a1=q.r[5], sp=q.r[29]))

    q.read, q.write, q.native_entry_observer = read, write, dispatch
    before = {i: q.r[i] for i in (*range(16, 24), 29, 30)}
    q.r[5] = OUTPUT
    active[0] = True
    try:
        q.run(ENTRY, a0=MATRIX, limit=100000)
    finally:
        active[0] = False
    need(q.pc == STOP and all(q.r[i] == v for i, v in before.items()),
         'Native math return/stack/callee-saved ABI differs')
    need(block(q, MATRIX - 16, 96) == CANARY + raw + CANARY and
         block(q, OUTPUT - 16, 16) == CANARY and block(q, OUTPUT + 12, 16) == CANARY,
         'Native input/output canary changed')
    output = block(q, OUTPUT, 12)
    output_writes = [w for w in writes if OUTPUT <= w['address'] < OUTPUT + 12]
    need({w['address'] for w in output_writes} == {OUTPUT, OUTPUT + 4, OUTPUT + 8}
         and all(w['size'] == 4 for w in output_writes), 'All three native Euler outputs required')
    return dict(rotation_RAW=output.hex(), rotation=list(struct.unpack('>3f', output)),
                output_writes=output_writes, native_store_count=len(writes),
                native_JALs=jal_calls, native_PC_words={f'{p:08X}': f'{w:08X}' for p, w in sorted(words.items())},
                native_data_reads=[dict(address=a, bytes=n) for a, n in sorted(data_reads)],
                traps_used=False, original_native_math_executed=True,
                input_and_canaries_exact=True, callee_saved_and_stack_preserved=True)


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument('--capture', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator sole existing lease required')
    own = D.OWN
    cap, out = own.chain(a.capture), own.chain(a.output, missing=True)
    need(not out.exists() and out.is_relative_to(ROOT / 'artifacts/bomberman'), 'Fresh own output required')
    plan_raw = PLAN.read_bytes()
    need(sha(plan_raw) == PLAN_SHA, 'Exact bounded native-math/readset plan required')
    plan = json.loads(plan_raw)
    paths = {ROOT / n: h for n, h in plan['input_sha256'].items()}
    paths.update({ROOT / n: h for n, h in plan['helper_sha256'].items()})
    rom_path, sym_path = cap / 'ssb64asm_extra.z64', cap / 'symbols.log'
    paths.update({rom_path: plan['ROM_sha256'], sym_path: plan['symbols_sha256'],
                  PLAN: PLAN_SHA, Path(__file__): sha(Path(__file__).read_bytes())})
    need(all(sha(f.read_bytes()) == h for f, h in paths.items()), 'Frozen native/primary/helper inputs changed')
    for directory in (cap, ROOT / 'extra_characters/Bomberman', *(f.parent for f in paths)):
        need(not (out == directory or out.is_relative_to(directory) or directory.is_relative_to(out)),
             'Output overlaps a protected input')
    rom = InitRom(rom_path)
    # Actual current compiled caller, saved argument, and TopN.rotate output ABI.
    expected = {0x8014A5F0: 0x27BDFF98, 0x8014A5FC: 0xAFA60070,
                0x8014A640: 0x0C03B683, 0x8014A644: 0x8FA50070,
                0x8014A6C0: 0x8C860074, 0x8014A6D0: 0x0C05297C,
                0x8014A6D4: 0x24C60030}
    need(all(rom.word(pc) == word for pc, word in expected.items()), 'Matched native caller/output ABI word differs')
    out.mkdir()
    report = dict(schema='bomberman-native-capture-frame-to-Euler-ABI-replay-v1', passed=False,
                  compiled_callsite_words={f'{k:08X}': f'{v:08X}' for k, v in expected.items()},
                  baseline_rows=[], paired_output_joins=[], donor_matrix_consequences=[],
                  no_actor_or_source_or_native_result_changed=True,
                  no_new_geometry_or_facing_or_contact_or_adoption_accepted=True)
    try:
        prototype = json.loads((ROOT / plan['position_only_prototype']).read_bytes())
        need(prototype['passed'] is True and prototype['victim_all_rotations_facing_and_Y_frozen'] is True,
             'Original position-only study must remain an explicitly frozen-yaw negative')
        for case in ('DK', 'Kirby', 'mirror'):
            directory = ROOT / f'artifacts/bomberman/owned-grab-step58-native-{case}-20261208-v1'
            control = json.loads((directory / 'lower-grab-control.json').read_bytes())
            actor = json.loads((directory / 'actor.json').read_bytes())
            need(control['passed'] is True and actor['passed'] is True, 'Complete native baseline required')
            events = {e['id']: e for e in actor['events']}
            for index, snapshot in enumerate(control['capture_alignment_snapshots']):
                proof = D.validate_frame(snapshot)
                result = native_rotation(rom, bytes.fromhex(snapshot['matrix_after_actual_C9A38_RAW']))
                report['baseline_rows'].append(dict(case=case, index=index, tick=snapshot['tick'],
                                                    full_C9_proof=proof, native=result))
            for row in control['paired_pose_snapshots']:
                if row['tick'] not in TICKS:
                    continue
                selection = []
                snapshot = SELECT.select_direct(control['capture_alignment_snapshots'], row['tick'], events, selection)[0]
                result = native_rotation(rom, bytes.fromhex(snapshot['matrix_after_actual_C9A38_RAW']))
                target = row['actors']['target']
                actual = target['dobjs'][str(target['TopN'])]['rotate']
                match = result['rotation_RAW'] == actual
                later_reset = row['tick'] == 18 and case != 'mirror'
                need(match or later_reset, 'Normal actual postGC Euler output differs from native replay')
                if later_reset:
                    need(not match, 'Expected inherited t18 reset is missing from this recorded baseline')
                report['paired_output_joins'].append(dict(case=case, tick=row['tick'],
                    native_EDA0C_rotation_RAW=result['rotation_RAW'], actual_postGC_rotation_RAW=actual,
                    exact_match=match, later_native_172_reset_separate=later_reset,
                    operand_selection=selection))
            for row in prototype['cases'][case]['rows']:
                result = native_rotation(rom, bytes.fromhex(row['proposed_C9_input_RAW']))
                report['donor_matrix_consequences'].append(dict(case=case, tick=row['tick'],
                    original_position_only_frozen_rotation_RAW=row['actual_victim_rotation_RAW_unchanged'],
                    native_implied_rotation=result,
                    same_as_original_frozen_rotation=result['rotation_RAW'] == row['actual_victim_rotation_RAW_unchanged'],
                    not_applied_to_actor_geometry_or_source=True, t18_later_order_remains_separate=row['tick'] == 18))
        need(len(report['baseline_rows']) == 46 and len(report['paired_output_joins']) == 15
             and len(report['donor_matrix_consequences']) == 15, 'Complete bounded replay domain required')
        report.update(passed=True, dependency='Native A5F0 passes the same C9 matrix to EDA0C for TopN.rotate and to ED3C0 for position. A complete frame study must derive both outputs.',
                      position_only_negative_preserved=True,
                      new_full_consequence_geometry_study_not_yet_executed=True)
    except BaseException:
        report['exception'] = traceback.format_exc()
        raise
    finally:
        checks = {str(f): sha(f.read_bytes()) == h for f, h in paths.items()}
        report['final_protection'] = dict(checks=checks, all_exact=all(checks.values()))
        report['passed'] = report['passed'] and all(checks.values())
        (out / 'native-frame-rotation.json').write_bytes(encode(report))
        need(all(checks.values()), 'Frozen native/primary/helper evidence changed')
    print(json.dumps(dict(passed=report['passed'], baseline=len(report['baseline_rows']),
                          paired_joins=len(report['paired_output_joins']), no_geometry_or_source_change=True)))


if __name__ == '__main__':
    main()
