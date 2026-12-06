"""Mundo-only typed16 TransN carrier derivation; no runtime/package binding.

Ordinary source26 is25 body programs plus unused heavy compatibility. Entry26
is neutral TransN followed by those same25 body programs. No body code is
rewritten and the source compatibility program remains an immutable input.
"""
import argparse
import hashlib
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.drmundo import arrival_resource_contract_v1 as F
from scripts.blitz_humanoid.animation import encode_track, serialize_tracks

ENTRY_FLAGS = 0x40000001
ENTRY_ORDER = [1, *range(4, 29)]
IDENTITY = (0, 0, 0, 0, 0, 0, 4096, 4096, 4096)


def body_programs(body, duration):
    pointers, tracks = F.packet(body, duration)
    programs = {i: body[start:pointers[i + 1] if i < 25 else len(body)]
                for i, start in enumerate(pointers)}
    F.need(serialize_tracks(programs, 26) == body,
           'Every original typed16 source program/header must reconstruct RAW')
    return programs, tracks


def neutral_transn(duration):
    F.need(duration in (90, 30), 'Only actual Mundo source61 finite90/30 clocks')
    return encode_track([IDENTITY] * (duration + 1), loop=False)


def derive(body, duration):
    programs, tracks = body_programs(body, duration)
    carrier = serialize_tracks({0: neutral_transn(duration),
                                **{i + 1: programs[i] for i in range(25)}}, 26)
    pointers, converted = F.packet(carrier, duration)
    F.need(carrier[pointers[0]:pointers[1]] == neutral_transn(duration),
           'Only explicit neutral16 TransN may precede the body')
    recovered = {i: carrier[pointers[i + 1]:pointers[i + 2] if i < 24 else len(carrier)]
                 for i in range(25)}
    recovered[25] = programs[25]
    F.need(serialize_tracks(recovered, 26) == body,
           'Recover exact ordinary26 using unchanged25 body and retained heavy program')
    for quarter in range(duration * 4 + 1):
        tick = quarter / 4
        F.need(converted[0].sample(tick) == IDENTITY,
               'Neutral TransN must stay identity at every quarter including finite END')
        F.need(all(converted[i + 1].sample(tick) == tracks[i].sample(tick)
                   for i in range(25)), 'No shifted or changed source body channel')
    return carrier


def independent_reader(fighter, body, carrier, duration):
    # This is an independent BYTE reader only. It is not native playback,
    # hidden-node construction, an END callback or an entry lifecycle result.
    source = F.FT.load(fighter, body, 0, 1)
    actual = F.FT.load(fighter, carrier, 0, ENTRY_FLAGS)
    F.need(actual['entries'] == 26 and actual['frames'] == duration + 1 and
           not actual['loop'], 'Own Main flags40000001 parser contract')
    keys = ('rx', 'ry', 'rz', 'tx', 'ty', 'tz', 'sx', 'sy', 'sz')
    identity = (0., 0., 0., 0., 0., 0., 1., 1., 1.)
    maxima = []
    for tick in range(duration + 1):
        F.need(tuple(actual['values']['TransN'][key][tick] for key in keys) == identity,
               'Independent reader must observe true neutral TransN')
        maximum = max(abs(actual['values'][f'joint_{i:02d}'][key][tick] -
                          source['values'][f'joint_{i:02d}'][key][tick])
                      for i in range(25) for key in keys)
        F.need(maximum == 0., 'Independent reader must preserve all225 body scalars exactly')
        maxima.append(maximum)
    return dict(integer_rows=len(maxima), maximum_body_scalar_difference=max(maxima),
                native_execution=False)


def main():
    F.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Root existing resource helper only')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    baseline, author, audit, profile = F.authority()
    output = args.output_dir.resolve()
    F.need(output.is_relative_to(F.BASE) and not output.exists() and
           not output.is_relative_to(F.SOURCE), 'Fresh disjoint Mundo artifact output only')
    fighter = F.MF.load(F.S.PACKAGE / 'main.bin', F.S.PACKAGE / 'character.bin',
        profile['donor']['main']['table_head'], profile['donor']['main']['resource_head'],
        profile['donor']['character']['table_head'])
    F.need(F.FT.joint_order(fighter, 1) == list(range(4, 29)) and
           F.FT.joint_order(fighter, ENTRY_FLAGS) == ENTRY_ORDER,
           'Actual unchanged own Main must prove ordinary25 and entry26 orders')
    output.mkdir(parents=True)
    receipt = dict(schema='drmundo-source61-typed16-neutral-TransN-carrier-v1',
        completed=False, source_sha256=F.SOURCE_SHA, authoring_sha256=F.AUTHOR_SHA,
        actual_strict482_sha256=F.AUDIT_SHA, actual_strict_root_sha256=F.AUDIT_ROOT_SHA,
        entry_flags=ENTRY_FLAGS, native_entry_order=ENTRY_ORDER,
        source_ordinary_order=[*range(4, 29), 'unused_heavy_compatibility'], resources={},
        actual_native_playback_or_hidden_create_or_natural_END_Wait=None,
        actual_full_visual_review=None, actual_File_or_package_or_GPU_accepted=False)
    for slot, spec in F.SLOTS.items():
        body_path = F.SOURCE / 'animations' / (slot + '.bin')
        body = body_path.read_bytes()
        carrier, repeated = derive(body, spec['duration']), derive(body, spec['duration'])
        F.need(carrier == repeated, 'Two deterministic source-program serializations required')
        reader = independent_reader(fighter, body, carrier, spec['duration'])
        path = output / (slot + '.bin')
        path.write_bytes(carrier)
        programs, unused = body_programs(body, spec['duration'])
        receipt['resources'][slot] = dict(source_path=str(body_path), source_sha256=F.sha(body_path),
            path=str(path), sha256=F.sha(path), bytes=len(carrier), duration=spec['duration'],
            loop=False, all25_body_programs_RAW_exact=True, repeated_serialization_RAW_exact=True,
            omitted_heavy_compatibility_sha256=hashlib.sha256(programs[25]).hexdigest(),
            original_source_compatibility_untouched=True, independent_reader=reader)
    F.need(F.S.baseline265() == baseline and F.sha(F.SOURCE / 'authoring.json') == F.AUTHOR_SHA,
           'Canonical265/source61/ordinary2 must remain immutable')
    receipt.update(completed=True, helper_sha256=F.sha(__file__),
                   pass_source_program_transport_only=True)
    F.write(output / 'entry-carrier.json', receipt)
    print(str(output / 'entry-carrier.json'))


if __name__ == '__main__':
    main()
