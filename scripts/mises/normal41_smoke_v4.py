"""Short actual19-File smoke before the complete captured6 native suite.

Nine native constructors,40 held/released DTilt frames, three book points and
three intact-own11 victim controls. This is explicitly not full qualification.
"""
import argparse
import os
from pathlib import Path
import sys
import traceback

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
from scripts.mises import normal41_contract as C
from scripts.mises.normal41_compiled import CapturedNormals
from scripts.mises.normal41_player_v3 import CapturedNormalPlayer, startup_snapshot, snapshot_digest, clone_precontact_actor
from scripts.mises.normal41_checks_v4 import SCENARIOS, pose_error
from scripts.mises.normals_native_context_v3 import CONSTRUCTORS, ROUTES
from scripts.mises import probe_normals_contacts as CONTACT
from scripts.rodman.kit_native_fixture import O, FP, body_pose, fault_context
from scripts.mises.normal_status_lifecycle import FIELD_AUDIT,require_record
from scripts.mises.constructed_normal_contacts import cold_component,construct,advance_to,stale_record,check_hit_tags,require_physical_stale_result


def main():
    C.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing sole lease required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--capture', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    a.output = a.output.resolve()
    a.output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='mises-actual19-short-captured-normal-smoke-v4-constructed-tags', pass_bounded_smoke=False,
        full_six_native_qualified=False, GPU_or_live_gameplay_verified=False,
        constructor_rows=[], body_rows=[], surface_rows=[], victim_rows=[])
    c = None
    def save():
        (a.output / 'native-normal41-smoke.json').write_bytes(C.encode(result))
    try:
        context = CapturedNormals(a.capture)
        player = CapturedNormalPlayer(context)
        result.update(rom_sha256=context.build['rom_sha256'], symbols_sha256=context.build['symbols_sha256'],
            source41_RAW=context.raw, all19_resources=context.resource_rows,
            compiled_reader_sha256=C.sha(ROOT / 'scripts/mises/normal41_compiled.py'),
            compiled_player_sha256=C.sha(ROOT / 'scripts/mises/normal41_player_v3.py'),
            checks_sha256=C.sha(ROOT / 'scripts/mises/normal41_checks_v4.py'))
        for family, action, x, y in [*SCENARIOS, ('JAB_2', 0xBF, 0, 0)]:
            c = player.fixture(0x1D if family == 'DTILT' else 0xBE if family == 'JAB_2' else 0xA)
            c.write(FP + 0x1C2, x & 255, 1)
            c.write(FP + 0x1C3, y & 255, 1)
            c.run(CONSTRUCTORS[family], a0=O, limit=300000)
            clock = c.float_at(O + 0x78)
            require_record(c.status_requests[0])
            C.need([r['action'] for r in c.status_requests] == [action] and clock in (0., 1.) and
                c.status_requests[0]['native_loaded_first_clock'] == 0. and
                np.array_equal(np.asarray(c.status_requests[0]['native_loaded_first_pose']), player.expected_pose(ROUTES[action], 0)) and
                pose_error(player, c, ROUTES[action], clock) <= 1e-4,
                'Actual short compiled constructor/File/loaded0/post-clock smoke failed')
            result['constructor_rows'].append(dict(action=action, slot=ROUTES[action], actual_File=c.current['file'],
                actual_loaded_clock=0., actual_post_constructor_clock=clock, actual_request=c.status_requests[0]))
        c = player.fixture(0xC9)
        c.write(FP + 0x1C3, (-80) & 255, 1)
        for tick in range(39):
            if tick:
                player.advance(c)
            slot = 'DTILT' if tick < 36 else 'CROUCH_WAIT'
            error = pose_error(player, c, slot, tick if tick < 36 else tick - 36)
            C.need(c.current['slot'] == slot and error <= 1e-4 and
                bool(c.read(FP + 0x294)) == (12 <= tick < 17), 'Actual short held DTilt/File/window smoke failed')
            result['body_rows'].append(dict(tick=tick, actual_stick_y=-80, active_slot=slot, maximum_native25_error=error))
        c.write(FP + 0x1C3, 0, 1)
        player.advance(c)
        C.need(c.current['slot'] == 'CROUCH_END' and c.float_at(O + 0x78) == 1. and
            c.status_requests[-1]['native_loaded_first_clock'] == 0. and pose_error(player, c, 'CROUCH_END', 1) <= 1e-4,
            'Actual short released DTilt/CrouchEnd loaded0/post1 smoke failed')
        result['body_rows'].append(dict(tick=39, actual_stick_y=0, active_slot='CROUCH_END', actual_transition=c.status_requests[-1]))
        result['cold_component_startups']=[cold_component(player,'JAB_1',1,1.)]
        c,constructed=construct(player,'JAB_1',1,1.)
        advance_to(player,c,constructed,8)
        snapshot=startup_snapshot(c)
        original=clone_precontact_actor(c,snapshot)
        constructed['explicit_advance_calls_to_first_active']=constructed['explicit_postconstructor_advance_calls']
        for tick in range(8,11):
            tags=advance_to(player,c,constructed,tick)
            center,radius,outside=CONTACT.book_point(player,c)
            C.need(c.read(CONTACT.HIT+0xC)==3 and outside<=1e-4,'Actual constructed short book48 point/damage differs')
            result['surface_rows'].append(dict(tick=tick,actual_center=center.tolist(),radius=radius,maximum_outside=outside,actual_parsed_motion_tags=tags))
        idle=player.fixture(0xA);values=np.asarray(body_pose(idle))
        record=constructed
        result['actual_constructed_contact_startup']=record
        for control in('hit','miss','sweep'):
            c=clone_precontact_actor(original,snapshot);before=stale_record(c)
            center,radius,outside=CONTACT.book_point(player,c)
            actual=CONTACT.victim(player,c,values,center,radius,control)
            tags=check_hit_tags(c);after=require_physical_stale_result(c,tags,control,before)
            C.need(startup_snapshot(original)==snapshot,'Actual constructed startup changed through a copied contact')
            result['victim_rows'].append(dict(actual,actual_native_startup_snapshot_sha256=snapshot_digest(snapshot),
                actual_parsed_motion_tags=tags,actual_empty_stale_before=before,actual_stale_after=after,
                actual_native_constructor_requests=record['actual_constructor_requests'],
                independently_copied_RAM_registers_metadata=True,original_startup_unchanged_after_case=True))
            save()
        C.need([len(result[k]) for k in ('constructor_rows', 'body_rows', 'surface_rows', 'victim_rows')] == [9, 40, 3, 3],
            'All actual bounded9/40/3/3 smoke rows required')
        player.unchanged()
        result.update(pass_bounded_smoke=True, helper_sha256=C.sha(__file__),
            typed_stale_environment_helper_sha256=C.sha(ROOT/'scripts/mises/battle_stale_environment.py'),
            true_A0C_lifecycle_verified=True,field_audit_sha256=FIELD_AUDIT,
            lifecycle_helper_sha256=C.sha(ROOT/'scripts/mises/normal_status_lifecycle.py'),
            actual_unique_contact_startups=1, actual_independent_native_contact_clones=3,
            actual_constructor_coupled_contact_tags_verified=True,cold_component_only_not_physical_authority=True,
            constructed_helper_sha256=C.sha(ROOT/'scripts/mises/constructed_normal_contacts.py'),
            boundary='Actual same-ROM/current19 short native control only; no all29 qualification/heap/boot/GPU/manual claim')
        save()
        print(C.encode(dict(pass_bounded_smoke=True, constructors=9, body=40, points=3, own11_victims=3,
            full_six_native_qualified=False)).decode(), flush=True)
    except BaseException:
        result.update(exception=traceback.format_exc(), native_context=None if c is None else fault_context(c, 'short actual captured19 smoke'))
        (a.output / 'exception.txt').write_text(result['exception'], encoding='utf-8')
        save()
        raise


if __name__ == '__main__':
    main()
