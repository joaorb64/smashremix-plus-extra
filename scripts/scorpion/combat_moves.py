"""Owned finite normal-hit combat and native optional charge/landing bindings."""
from scripts.scorpion.combat_data import COMBAT,AERIALS,markers


def move_data(reports,geometry):
    lines=['// Original Scorpion power/flying attacks. Actual saved limb geometry.','scope ScorpionCombatData {']
    for slot,row in COMBAT.items():
        report=reports[slot]
        if report['loop']or report['duration_ticks']!=row['duration']or report['markers']!=markers(slot):raise ValueError('Combat saved timing differs: '+slot)
        lines.extend((f'    {slot.lower()}:','    Moveset.END_HITBOXES()'));events={}
        if slot in AERIALS:
            lines.append('    dw 0x58000000 // native early autocancel')
            events.setdefault(row['lag_on'],[]).append('    dw 0x58000064 // native100: own finite landing')
            events.setdefault(row['lag_off'],[]).append('    dw 0x58000000 // native late autocancel')
        for phase,(on,off)in enumerate(row['windows']):
            limbs=(row['limbs'][phase],)if slot=='DSMASH'else row['limbs'];angle=row.get('phase_angles',(row['angle'],)*len(row['windows']))[phase]
            events.setdefault(on,[]).append('    Moveset.SFX(0x002B)')
            for i,limb in enumerate(limbs):
                box=geometry['physical_bounds'][limb]
                if box['minimum_native_margin']<4 or not box['default_actor_size_baked_into_radius_once']:raise ValueError('Combat physical/default-size coverage differs')
                x,y,z=map(int,box['center_local_native']);radius=box['radius_native'];bone=box['engine_joint']
                # All simultaneous hitboxes share native group0. Sequential
                # sweeps end every box before the second phase, which resets
                # native records and permits one additional hit in that phase.
                events[on].append(f"    Moveset.HITBOX({bone},{i},0,{x},{y},{z},{radius},1,1,{row['damage']},0,0,1,{row['bkb']},0,{row['kbg']},{angle},{1 if limb.startswith('foot.')else 0},{2 if 'charge'in row else 1})")
            events.setdefault(off,[]).append('    Moveset.END_HITBOXES()')
        tick=0
        for frame,commands in sorted(events.items()):
            if frame>tick:lines.append(f'    Moveset.WAIT({frame-tick})')
            lines.extend(commands);tick=frame
        lines.append('    Moveset.END()')
    lines.append('}');return ('\n'.join(lines)+'\n').encode()


def integration_source():
    lines=['// Existing native optional charge, common air physics/landing and finite own poses.','include "./combat_data.asm"',
        'scope ScorpionCombat {','    OS.align(4)','    charge_frames:','    db 10,8,8,0',
        '    ChargeSmashAttacks.set_charged_smash_attacks(Character.id.SCORPION,charge_frames)','}']
    actions={'FSMASH':('Action.FSmashHigh','Action.FSmashMidHigh','Action.FSmash','Action.FSmashMidLow','Action.FSmashLow'),
        'USMASH':('Action.USmash',),'DSMASH':('Action.DSmash',)}
    for slot,letter in zip(AERIALS,('N','F','B','U','D')):
        actions[slot]=(f'Action.AttackAir{letter}',);actions['LANDING_'+slot]=(f'Action.LandingAir{letter}',)
    for slot,states in actions.items():
        for state in states:lines.append(f'Character.edit_action_parameters(SCORPION,{state},File.SCORPION_ANIM_{slot},ScorpionCombatData.{slot.lower()},0x1)')
    return ('\n'.join(lines)+'\n').encode()
