"""Drive a native battle actor through consecutive full-stick reversals."""
from tests.blitz_mips import MipsMemoryFault, signed


PHYSICS = 0x800D8C14
FAULT_PC = 0x800D8C58
DASH, RUN, TURN_RUN = 0x0F, 0x10, 0x13


def audit_carriers(rom, labels, own):
    fighter = labels['Character.BOMBERMAN_character_struct']
    private = labels['Character.BOMBERMAN_action_array']
    if rom.word(labels['Character.ACTION_ARRAY_TABLE'] + 4 * own) != private:
        raise ValueError('Wrong native fighter status table')
    # The aligned menu table directly follows the private 20-byte records.
    end = rom.word(fighter + 0x68)
    count, padding = divmod(end - private, 20)
    if padding >= 16 or any(rom.block(end - padding, padding)):
        raise ValueError('Unrecognized end of fighter status records')
    params = rom.word(fighter + 0x64)
    rows = []
    for status in range(0xDC + count):
        address = 0x80128DD8 + 20 * status if status < 0xDC else private + 20 * (status - 0xDC)
        if rom.word(address + 12) != PHYSICS:
            continue
        index = rom.word(address) >> 22
        if index >= rom.word(fighter + 0x6C):
            raise ValueError('Translation physics has no corresponding motion descriptor')
        rows.append(dict(status=status, animation_id=rom.word(params + index * 12),
                         flags=rom.word(params + index * 12 + 8)))
    return dict(scanned_statuses=0xDC + count, consumers=rows)


def run_reversals(cpu, rom, labels, own, actor, fp, run, direction, expect_fault, report):
    """Use only port-one device input after native grounding and entry completion."""
    audit = audit_carriers(rom, labels, own)
    missing = [r['status'] for r in audit['consumers'] if not r['flags'] & 0x40000000]
    if not any(r['status'] == TURN_RUN for r in audit['consumers']) or missing != ([TURN_RUN] if expect_fault else []):
        raise ValueError(f'Unexpected native ground-translation consumers without TransN: {missing}')
    if rom.word(0x800D8C24) != 0x8C4308EC or rom.word(FAULT_PC) != 0xC472001C:
        raise ValueError('The reported fighter joint pointer or exact X-load instruction changed')
    first = 1 if direction == 'right' else -1
    controller = 0x80045228
    states, loads, requests = [], [], []
    trace = dict(initial_direction=direction, states=states, ground_x_loads=loads,
                 native_status_requests=requests, carrier_audit=audit)
    report['direct_reversal'] = trace
    current_stick = 0
    status = lambda: cpu.read(fp + 0x24)
    facing = lambda: signed(cpu.read(fp + 0x44))

    def observe(pc):
        if pc == 0x800E6F24 and cpu.r[4] == actor:
            requests.append(dict(tick=len(states), previous=status(), requested=cpu.r[5]))
        if pc == FAULT_PC and status() == TURN_RUN:
            carrier = cpu.read(fp + 0x8EC)
            if cpu.r[3] != carrier:
                raise ValueError('Ground physics did not consume the actual TransN joint')
            loads.append(dict(tick=len(states), status=status(), stick=current_stick, facing=facing(),
                              carrier=carrier, address=carrier+0x1C,
                              z=cpu.float_at(carrier+0x24) if carrier else None))

    cpu.native_entry_observer = observe

    def advance(value):
        nonlocal current_stick
        current_stick = value
        cpu.write(controller + 8, value & 0xFF, 1)
        run(0x8000A5E4, limit=12000000)
        states.append(dict(tick=len(states), stick=value, status=status(), facing=facing(),
                           ground=cpu.read(fp + 0x14C), carrier=cpu.read(fp + 0x8EC),
                           velocity_x=cpu.float_at(fp + 0x48),
                           position_x=cpu.float_at(cpu.read(actor + 0x74) + 0x1C)))

    for _ in range(40):
        advance(first * 80)
        if status() == RUN and facing() == first:
            break
    else:
        raise ValueError('Initial full-stick input did not reach native Run')
    if DASH not in [s['status'] for s in states]:
        raise ValueError('Native Dash did not precede initial Run')

    for target in (-first, first):
        begin, load_begin = len(states), len(loads)
        advance(-target * 80)
        if status() != RUN or facing() != -target or cpu.read(fp + 0x14C) != 0:
            raise ValueError('Expected a grounded forward Run immediately before reversal')
        try:
            for _ in range(45):
                advance(target * 80)
                if status() == RUN and facing() == target:
                    break
            else:
                raise ValueError('Reverse stick did not exit TurnRun into the requested Run')
        except MipsMemoryFault as exc:
            if not (expect_fault and exc.pc == FAULT_PC and exc.address == 0x1C and
                    status() == TURN_RUN and facing() == -target and len(loads) > load_begin and
                    loads[-1]['carrier'] == 0 and loads[-1]['stick'] == target * 80 and
                    any(r['previous'] == RUN and r['requested'] == TURN_RUN for r in requests)):
                raise
            trace.update(outcome='reported-fault', fault_pc=exc.pc, fault_address=exc.address)
            return
        segment = states[begin:]
        pivots = [s for s in segment if s['status'] == TURN_RUN]
        if not pivots or len(loads) == load_begin or any(not r['carrier'] for r in loads[load_begin:]):
            raise ValueError('TurnRun did not execute physics with a valid TransN through the pivot')
        if any(s['ground'] != 0 or s['status'] not in (RUN, TURN_RUN) for s in segment):
            raise ValueError('Direct reversal left the ground or traversed an unexpected status')
        if not {s['facing'] for s in pivots} == {-1, 1}:
            raise ValueError('RunTurn failed to flip facing before returning to Run')
        travel = [r['z'] for r in loads[load_begin:]]
        if max(travel) - min(travel) <= 1:
            raise ValueError('TurnRun did not consume an authored ground displacement curve')
        advance(target * 80)
        if status() != RUN or target * (states[-1]['position_x'] - states[-2]['position_x']) <= 0:
            raise ValueError('Resumed Run failed to move in the requested stage direction')
    if expect_fault:
        raise ValueError('The control ROM failed to reproduce the reported crash')
    trace['outcome'] = 'turned-both-ways'
