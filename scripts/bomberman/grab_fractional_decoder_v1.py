"""Private duration-times-four instrument for the owned linear grab packets.

This never writes a resource. Pointer/value/LOOP bytes remain unchanged, and
original integer samples must match before fractional samples can be used.
"""
import struct

import figatree as FT
import jointanim as JA


def magnify(raw, scripts, protected_end):
    original = bytes(raw)
    private = bytearray(original)
    commands, occupied, durations = {}, {}, {}
    protected = [(0, protected_end)]
    if protected_end <= 0:
        raise ValueError('Explicit pointer-array protection required')
    for start in sorted(set(s for s in scripts if s is not None)):
        pc = start
        while pc not in commands:
            if pc & 1 or not protected_end <= pc <= len(original) - 2 or pc in occupied:
                raise ValueError('Invalid or overlapping script target')
            word = FT.u16(original, pc)
            op, flags, toggle = word >> 11, (word >> 1) & 0x3FF, word & 1
            end, target = pc + 2, None
            if op == FT.END:
                if flags or toggle:
                    raise ValueError('Unsupported END bits')
            elif op == FT.LOOP:
                if flags or toggle or end + 2 > len(original):
                    raise ValueError('Unsupported LOOP')
                relative = FT.s16(original, end)
                if relative >= 0 or relative & 1:
                    raise ValueError('Expected aligned backward LOOP')
                target = end + relative
                protected.append((pc, end + 2))
                end += 2
            elif op in (FT.WAIT, FT.LIN_BLOCK, FT.LIN, FT.STEP_BLOCK, FT.STEP):
                if (op == FT.WAIT and flags) or flags & (1 << 3):
                    raise ValueError('Unsupported WAIT flags or path channel')
                if toggle:
                    if end + 2 > len(original):
                        raise ValueError('Missing duration')
                    duration = FT.u16(original, end)
                    if duration > 0xFFFF // 4:
                        raise ValueError('Duration-times-four overflow')
                    durations[end] = duration
                    end += 2
                if op != FT.WAIT:
                    value_end = end + 2 * flags.bit_count()
                    protected.append((end, value_end))
                    end = value_end
            else:
                raise ValueError('Evaluator unsupported opcode: ' + str(op))
            if end > len(original) or any(b in occupied for b in range(pc, end)):
                raise ValueError('Truncated or overlapping command operands')
            blocking_wait = 0
            if op in (FT.WAIT, FT.LIN_BLOCK, FT.STEP_BLOCK) and toggle:
                blocking_wait = FT.u16(original, pc + 2)
            successor = None if op == FT.END else target if op == FT.LOOP else end
            commands[pc] = (op, successor, blocking_wait)
            occupied.update((b, pc) for b in range(pc, end))
            if op == FT.END:
                break
            pc = target if op == FT.LOOP else end
    for start in scripts:
        if start is None:
            continue
        path, pc = [], start
        while pc is not None and pc not in path:
            if pc not in commands:
                raise ValueError('Script target is not a parsed command boundary')
            path.append(pc)
            pc = commands[pc][1]
        if pc is not None and not any(commands[p][2] > 0 for p in path[path.index(pc):]):
            raise ValueError('Reachable zero-time command cycle')
    changed_allowed = set()
    for offset, duration in durations.items():
        struct.pack_into('>H', private, offset, duration * 4)
        changed_allowed.update((offset, offset + 1))
    changed = [i for i, (a, b) in enumerate(zip(original, private)) if a != b]
    if not set(changed) <= changed_allowed:
        raise AssertionError('Non-duration bytes changed')
    for lo, hi in protected:
        if private[lo:hi] != original[lo:hi]:
            raise AssertionError('Protected pointer/value/LOOP bytes changed')
    return bytes(private), dict(factor=4, commands=len(commands),
                               duration_payloads=len(durations), changed_bytes=changed,
                               candidate_resource=False)


def quarter_values(fighter, raw, flags, duration):
    original = FT.load(fighter, raw, flags=flags)
    arr, _ = FT.pointer_array(raw, FT.first_pointer_head(raw))
    if original['note'] or len(arr) != 25 or FT.joint_order(fighter, flags) != list(range(4, 29)):
        raise ValueError('Actual capture25 traversal required')
    private, proof = magnify(raw, arr, len(arr) * 4)
    joints = {f'joint_{j.index:02d}': j for j in fighter.details['hi']['joints']}
    values, comparisons = {}, 0
    for name, script in zip(original['names'], arr):
        rest = JA.rest_values(joints[name])
        rows = FT.simulate16(private, script, duration * 4 + 1)[0] if script is not None else [{}] * (duration * 4 + 1)
        values[name] = {}
        for channel in JA.EDITABLE:
            track, current, sequence = JA.NAMES.index(channel), rest[channel], []
            for row in rows:
                current = row.get(track, current)
                sequence.append(float(current))
            reference = original['values'].get(name, {}).get(channel, [rest[channel]] * (duration + 1))
            for tick in range(duration + 1):
                a, b = reference[tick], sequence[tick * 4]
                if struct.pack('>d', a) != struct.pack('>d', b):
                    raise ValueError(f'Integer sampler parity failed: {name}/{channel}/{tick}')
                comparisons += 1
            values[name][channel] = sequence
    proof['exact_integer_channel_comparisons'] = comparisons
    return values, proof
