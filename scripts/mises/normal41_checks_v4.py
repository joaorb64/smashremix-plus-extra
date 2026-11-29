"""Concrete new captured19 native checks; never proposed-cell overlays."""
import math
import time
import numpy as np

from scripts.mises.attack_data import ATTACKS
from scripts.mises.normals_native_context_v3 import ROUTES, INPUTS, CONSTRUCTORS
from scripts.mises import probe_normals_contacts as CONTACT
from scripts.rodman.kit_native_fixture import O, FP, body_pose
from tests.blitz_mips import word_float
from scripts.mises.normal41_player_v3 import startup_snapshot, snapshot_digest, clone_precontact_actor
from scripts.mises.normal_status_lifecycle import require_record
from scripts.mises.constructed_normal_contacts import cold_component,construct,advance_to,stale_record,check_hit_tags,require_physical_stale_result

SCENARIOS = [('JAB_1', 0xBE, 0, 0), ('FTILT', 0xC1, 64, 60), ('FTILT', 0xC2, 64, 20),
    ('FTILT', 0xC3, 64, 0), ('FTILT', 0xC4, 64, -20), ('FTILT', 0xC5, 64, -60),
    ('UTILT', 0xC7, 0, 80), ('DTILT', 0xC9, 0, -80)]


def pose_error(player, c, slot, tick):
    return float(np.abs(np.asarray(body_pose(c)) - player.expected_pose(slot, int(tick))).max())


def check_constructor(case, c, action, slot):
    clock = c.float_at(O + 0x78)
    case.assertIn(clock, (0., 1.))
    case.assertEqual([r['action'] for r in c.status_requests], [action])
    first = c.status_requests[0]
    require_record(first)
    case.assertEqual(first['actual_File'], case.context.files['MISES_ANIM_' + slot])
    case.assertEqual(first['native_loaded_first_clock'], 0.)
    case.assertTrue(np.array_equal(np.asarray(first['native_loaded_first_pose']), case.player.expected_pose(slot, 0)))
    error = pose_error(case.player, c, slot, clock)
    case.assertLessEqual(error, 1e-4)
    case.assertEqual(tuple(c.read(FP + off) for off in (0x9D4, 0x9DC, 0x9E0, 0x9E4)),
                     case.context.normal_rows[action]['callbacks'])
    return clock, error


def constructors(case):
    for resource in case.context.resource_rows:
        case.rows.append(dict(group='actual_File', **resource))
    for facing in (-1, 1):
        for family, action, x, y in [*SCENARIOS, ('JAB_2', 0xBF, 0, 0)]:
            c = case.fixture(0x1D if family == 'DTILT' else 0xBE if family == 'JAB_2' else 0xA, facing)
            c.write(FP + 0x1C2, x * facing & 255, 1)
            c.write(FP + 0x1C3, y & 255, 1)
            c.run(CONSTRUCTORS[family], a0=O, limit=300000)
            clock, error = check_constructor(case, c, action, ROUTES[action])
            case.rows.append(dict(group='actual_native_constructor', facing=facing, action=action,
                constructor=hex(CONSTRUCTORS[family]), actual_File=c.current['file'], actual_clock=clock, maximum_native25_error=error))
    case.assertEqual(len(case.rows), 37)


def input_body_combo_end(case):
    player = case.player
    counts = dict(input=0, negative=0, body=0, combo=0, finite=0)
    for facing in (-1, 1):
        for family, action, x, y in SCENARIOS:
            c = case.fixture(0x1D if family == 'DTILT' else 0xA, facing)
            c.write(FP + 0x1BE, 0x8000, 2)
            c.write(FP + 0x1C2, x * facing & 255, 1)
            c.write(FP + 0x1C3, y & 255, 1)
            c.run(INPUTS[family], a0=O, limit=300000)
            case.assertEqual(c.r[2], 1)
            clock, error = check_constructor(case, c, action, ROUTES[action])
            case.rows.append(dict(group='actual_input', family=family, facing=facing, action=action,
                predicate=hex(INPUTS[family]), actual_clock=clock, maximum_native25_error=error, actual_request=c.status_requests[0]))
            counts['input'] += 1
        c = case.fixture(0xBE, facing)
        c.run(CONSTRUCTORS['JAB_2'], a0=O, limit=300000)
        clock, error = check_constructor(case, c, 0xBF, 'JAB_2')
        case.rows.append(dict(group='actual_followup_constructor', facing=facing, actual_clock=clock,
            maximum_native25_error=error, actual_request=c.status_requests[0]))
        counts['input'] += 1
        for family, x, y in [('JAB_1', 0, 0), ('FTILT', 64, 0), ('UTILT', 0, 80), ('DTILT', 0, -80)]:
            for control, tap, held in [('held_A_only', 0, 0x8000), ('wrong_B_tap', 0x4000, 0)]:
                c = case.fixture(0x1D if family == 'DTILT' else 0xA, facing)
                c.write(FP + 0x1BE, tap, 2)
                c.write(FP + 0x1BC, held, 2)
                c.write(FP + 0x1C2, x * facing & 255, 1)
                c.write(FP + 0x1C3, y & 255, 1)
                c.run(INPUTS[family], a0=O, limit=300000)
                case.assertEqual((c.r[2], c.status_requests), (0, []))
                case.rows.append(dict(group='actual_negative_input', facing=facing, family=family, control=control, actual_status_requests=[]))
                counts['negative'] += 1
        for slot, spec in ATTACKS.items():
            action = next(a for a, value in ROUTES.items() if value == slot)
            c = case.fixture(action, facing)
            if slot == 'DTILT':
                c.write(FP + 0x1C3, (-80) & 255, 1)
            for tick in range(spec['duration'] + 1):
                if tick:
                    player.advance(c)
                active = c.current['slot']
                error = 0.
                if tick < spec['duration']:
                    error = pose_error(player, c, slot, tick)
                    case.assertLessEqual(error, 1e-4)
                    case.assertEqual(bool(c.read(FP + 0x294)), spec['on'] <= tick < spec['off'])
                    case.assertEqual(c.read(FP + 0x180), int(slot == 'JAB_1' and tick >= 14))
                else:
                    case.assertEqual(active, 'CROUCH_WAIT' if slot == 'DTILT' else 'IDLE')
                case.rows.append(dict(group='actual_body_event', slot=slot, facing=facing, tick=tick, active_slot=active,
                    actual_hitbox=bool(c.read(FP + 0x294)), actual_ready=c.read(FP + 0x180), maximum_native25_error=error))
                counts['body'] += 1
            case.assertEqual(len(c.status_requests), 1)
            case.assertEqual(c.status_requests[0]['action'], 0x1D if slot == 'DTILT' else 0xA)
            case.rows.append(dict(group='actual_finite_endpoint', slot=slot, facing=facing, actual_transition=c.status_requests[0]))
            counts['finite'] += 1
        for tapped in (False, True):
            c = case.fixture(0xA, facing)
            c.run(CONSTRUCTORS['JAB_1'], a0=O, limit=300000)
            c.status_requests.clear()
            initial_clock = c.float_at(O + 0x78)
            for update in range(30):
                before = c.float_at(O + 0x78)
                player.advance(c, tap=0x8000 if tapped and before == 12. else 0)
                if c.status_requests:
                    break
            requested = c.status_requests[0]
            case.assertEqual((requested['action'], requested['source_clock_before']), (0xBF, 14.) if tapped else (0xA, 0.))
            case.assertEqual(update + 1, (14 if tapped else 24) - initial_clock)
            if tapped:
                case.assertTrue(np.array_equal(np.asarray(requested['source_pose_before']), player.expected_pose('IDLE', 0)))
            case.rows.append(dict(group='actual_combo', facing=facing, buffered_tap13=tapped, actual_transition=requested))
            counts['combo'] += 1
        c = case.fixture(0xA, facing)
        c.run(CONSTRUCTORS['JAB_2'], a0=O, limit=300000)
        c.status_requests.clear()
        initial_clock = c.float_at(O + 0x78)
        for update in range(31):
            active_tap = c.float_at(O + 0x78) < 29.
            player.advance(c, tap=0x8000 if active_tap else 0, release=0x8000 if active_tap else 0)
            case.assertIn(c.read(FP + 0x24), (0xBF, 0xA))
            if c.status_requests:
                break
        case.assertEqual(len(c.status_requests), 1)
        case.assertEqual((c.status_requests[0]['action'], c.status_requests[0]['source_clock_before']), (0xA, 0.))
        case.assertEqual(update + 1, 30 - initial_clock)
        case.rows.append(dict(group='actual_combo_Jab2_disabled_routes', facing=facing, actual_transition=c.status_requests[0]))
        counts['combo'] += 1
    case.assertEqual(counts, dict(input=18, negative=16, body=450, combo=6, finite=14))
    case.assertEqual(len(case.rows), 504)


def book_Size(case):
    player=case.player;poison=player.labels['Size.fix_damage_._poison']
    case.assertEqual([player.rom.word(poison-off)for off in(8,4)],[0x3C183F33,0x3C183FA6])
    for facing in(-1,1):
        for factor in(.5,1.,2.):
            for slot,spec in ATTACKS.items():
                c,record=construct(player,slot,facing,factor);case.cpu=c
                for tick in range(spec['on'],spec['off']):
                    tags=advance_to(player,c,record,tick)
                    center,radius,outside=CONTACT.book_point(player,c)
                    coefficient=1. if factor==1 else word_float((player.rom.word(poison-(8 if factor<1 else 4))&65535)<<16)
                    damage=round(float(np.float32(spec['damage'])*np.float32(coefficient)))
                    case.assertEqual(c.read(CONTACT.HIT+0xC),damage);case.assertLessEqual(outside,1e-4)
                    case.assertAlmostEqual(radius,math.trunc(player.book['hitbox_radius']*2*factor)/2,places=4)
                    case.rows.append(dict(facing=facing,Size=factor,slot=slot,tick=tick,actual_center=center.tolist(),
                        actual_radius=radius,actual_damage=damage,book48_maximum_outside=outside,
                        actual_parsed_motion_tags=tags,actual_native_constructor_requests=record['actual_constructor_requests']))
    case.assertEqual(len(case.rows),168)



def own11_victims(case):
    player=case.player;idle=case.fixture(0xA);values=np.asarray(body_pose(idle))
    case.assertTrue(np.array_equal(values,player.expected_pose('IDLE',0)))
    cold,startups=[],[]
    for facing in(-1,1):
        for factor in(.5,1.,2.):
            for slot,spec in ATTACKS.items():
                cold.append(cold_component(player,slot,facing,factor))
                original,record=construct(player,slot,facing,factor);case.cpu=original
                tags=advance_to(player,original,record,spec['on'])
                snapshot=startup_snapshot(original);hashed=snapshot_digest(snapshot)
                record['actual_first_active_snapshot_sha256']=hashed
                record['explicit_advance_calls_to_first_active']=record['explicit_postconstructor_advance_calls']
                startups.append(record)
                for control in('hit','miss','sweep'):
                    c=clone_precontact_actor(original,snapshot);case.cpu=c;before=stale_record(c)
                    center,radius,outside=CONTACT.book_point(player,c)
                    result=CONTACT.victim(player,c,values,center,radius,control)
                    after=require_physical_stale_result(c,check_hit_tags(c),control,before)
                    case.assertEqual(len(result['own_full11_descriptors']),11)
                    case.assertEqual(startup_snapshot(original),snapshot)
                    case.rows.append(dict(slot=slot,facing=facing,Size=factor,**result,
                        actual_parsed_motion_tags=tags,actual_empty_stale_before=before,actual_stale_after=after,
                        actual_native_constructor_requests=record['actual_constructor_requests'],
                        actual_startup_snapshot_sha256=hashed,independently_copied_precontact_RAM_registers_metadata=True,
                        original_startup_unchanged_after_case=True))
    case.assertEqual(len(case.rows),126)
    counts=(len(cold),sum(r['actual_native_samples']for r in cold),len(startups),
        sum(r['actual_constructor_calls']for r in startups),sum(r['explicit_advance_calls_to_first_active']for r in startups))
    case.assertEqual(counts,(42,480,42,54,396))
    case.extra=dict(actual_cold_component_startups=cold,actual_cold_native_samples=480,
        actual_native_constructed_startups=startups,actual_constructed_startups=42,
        actual_native_constructor_calls=54,actual_explicit_advances_to_first_active=396,
        actual_independent_victim_cases=126,cold_scope_not_physical_authority=True,
        actual_constructor_coupled_contact_tags_verified=True,native_case_guards_or_count_reduced=False)



def crouch(case):
    player = case.player
    case.assertEqual([player.rom.word(pc) for pc in (0x801434E0, 0x801434E4, 0x801434E8, 0x801434EC, 0x801434F4)],
        [0x2405001E, 0x24060000, 0x3C073F80, 0x0C039BC9, 0x0C03820C])
    for facing in (-1, 1):
        for initial, duration, target in [('CROUCH_START', 18, 'CROUCH_WAIT'), ('CROUCH_END', 18, 'IDLE')]:
            action = 0x1C if initial == 'CROUCH_START' else 0x1E
            c = case.fixture(action, facing)
            if initial == 'CROUCH_START':
                c.write(FP + 0x1C3, (-80) & 255, 1)
            for tick in range(duration + 1):
                if tick:
                    player.advance(c)
                slot = initial if tick < duration else target
                case.assertEqual(c.current['slot'], slot)
                clock = tick if tick < duration else c.float_at(O + 0x78)
                error = pose_error(player, c, slot, clock)
                case.assertLessEqual(error, 1e-4)
                case.assertEqual(c.read(FP + 0x294), 0)
                case.rows.append(dict(group='actual_crouch_finite', facing=facing, initial=initial, tick=tick,
                    active_slot=slot, actual_clock=clock, maximum_native25_error=error))
            case.assertEqual([r['action'] for r in c.status_requests], [0x1D if target == 'CROUCH_WAIT' else 0xA])
            if initial == 'CROUCH_END':
                player.advance(c)
                case.assertEqual(c.current['slot'], 'IDLE')
                case.assertLessEqual(pose_error(player, c, 'IDLE', c.float_at(O + 0x78)), 1e-4)
                case.rows.append(dict(group='actual_crouch_end_Idle_follow', facing=facing))
        c = case.fixture(0x1D, facing)
        c.write(FP + 0x1C3, (-80) & 255, 1)
        for tick in range(121):
            if tick:
                player.advance(c)
            case.assertEqual(c.current['slot'], 'CROUCH_WAIT')
            error = pose_error(player, c, 'CROUCH_WAIT', tick)
            case.assertLessEqual(error, 1e-4)
            case.assertEqual(c.status_requests, [])
            case.rows.append(dict(group='actual_owned_crouch_loop', facing=facing, tick=tick, maximum_native25_error=error))
        c.write(FP + 0x1C3, 0, 1)
        player.advance(c)
        case.assertEqual(c.current['slot'], 'CROUCH_END')
        case.assertEqual(c.status_requests[-1]['native_loaded_first_clock'], 0.)
        case.assertEqual(c.float_at(O + 0x78), 1.)
        case.assertLessEqual(pose_error(player, c, 'CROUCH_END', 1), 1e-4)
        case.rows.append(dict(group='actual_crouch_release_ctor_loaded0_post1', facing=facing, actual_transition=c.status_requests[-1]))
        c = case.fixture(0xC9, facing)
        c.write(FP + 0x1C3, (-80) & 255, 1)
        for tick in range(39):
            if tick:
                player.advance(c)
            slot = 'DTILT' if tick < 36 else 'CROUCH_WAIT'
            case.assertEqual(c.current['slot'], slot)
            error = pose_error(player, c, slot, tick if tick < 36 else tick - 36)
            case.assertLessEqual(error, 1e-4)
            case.rows.append(dict(group='actual_DTilt_held_down', facing=facing, tick=tick, active_slot=slot, maximum_native25_error=error))
        case.assertTrue(c.read(FP + 0x192, 1) & 0x80)
        case.assertEqual(c.read(FP + 0x174), 120)
        c.write(FP + 0x1C3, 0, 1)
        player.advance(c)
        case.assertEqual(c.current['slot'], 'CROUCH_END')
        case.assertEqual(c.float_at(O + 0x78), 1.)
        case.assertLessEqual(pose_error(player, c, 'CROUCH_END', 1), 1e-4)
        case.rows.append(dict(group='actual_DTilt_release_loaded0_post1', facing=facing, actual_transition=c.status_requests[-1]))
    case.assertEqual(len(case.rows), 402)


def physics_map(case):
    player = case.player
    for action, row in case.context.normal_rows.items():
        if row['slot'] not in ATTACKS:
            continue
        for facing in (-1, 1):
            for grounded in (False, True):
                c = case.fixture(action, facing)
                c.float_at(FP + 0x60, facing * 16.)
                c.float_at(FP + 0x48, facing * 16.)
                c.float_at(FP + 0x4C, 0.)
                before = c.float_at(FP + 0x60)
                c.run(c.current['callbacks'][2], a0=O, limit=160000)
                after = c.float_at(FP + 0x60)
                case.assertTrue(math.isfinite(after))
                case.assertLessEqual(abs(after), abs(before) + 1e-5)
                seen = []
                def terrain(state):
                    case.assertEqual(state.r[4], O)
                    seen.append(dict(native_caller=hex(state.r[31] - 8), supplied_grounded=grounded))
                    state.r[2] = int(grounded)
                c.traps[0x800DDE50] = terrain
                c.run(c.current['callbacks'][3], a0=O, limit=240000)
                case.assertEqual(len(seen), 1)
                if grounded:
                    case.assertEqual(c.status_requests, [])
                    case.assertEqual(c.read(FP + 0x14C), 0)
                else:
                    case.assertEqual(len(c.status_requests), 1)
                    case.assertIn(c.status_requests[0]['action'], (0x1A, 0x1B))
                    case.assertEqual(c.read(FP + 0x14C), 1)
                    case.assertEqual(c.read(FP + 0x148, 1), 1)
                case.rows.append(dict(action=action, facing=facing, supplied_grounded=grounded,
                    actual_velocity_before=before, actual_velocity_after=after,
                    actual_native_Fall_transitions=c.status_requests, terrain_service=seen))
    case.assertEqual(len(case.rows), 36)
