"""Reuse independently copied actual native startups for all physical controls.

The new corrected-A0C V4 cold-start smoke must match all six
physical rows exactly. All native warmup samples still execute once per
slot/facing/Size. Full168 surface/126 intact-victim counts and all original
physical functions remain unchanged; historical helpers remain immutable.
"""
import argparse
import json
import math
import os
from pathlib import Path
import sys
import traceback

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.mises.normals_native_context_v3 import (NormalPlayer, ATTACKS, ROUTES, PINS,
    O, FP, need, sha, body_pose, fault_context)
from scripts.mises.probe_normals_contacts import book_point, victim, HIT
from tests.blitz_mips import word_float
from scripts.mises.normal41_player_v3 import startup_snapshot, snapshot_digest, clone_precontact_actor
from scripts.mises.normal_status_lifecycle import FIELD_AUDIT

INPUT_HELPER = sha(ROOT / 'scripts/mises/probe_normals_input_v5.py')
SERIAL_CONTACT_HELPER = sha(ROOT / 'scripts/mises/probe_normals_contacts_v6.py')
SNAPSHOT_HELPER = sha(ROOT / 'scripts/mises/normal41_player_v3.py')


def no_contact_status(state):
    raise RuntimeError('Unexpected native constructor during bounded startup/contact: ' + hex(state.r[5]))


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator sole existing lease required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--phase', choices=('smoke', 'full'), required=True)
    p.add_argument('--input-proof', type=Path, required=True)
    p.add_argument('--input-sha256', required=True)
    p.add_argument('--contact-smoke-proof', type=Path)
    p.add_argument('--contact-smoke-sha256')
    p.add_argument('--serial-contact-smoke-proof', type=Path, required=True)
    p.add_argument('--serial-contact-smoke-sha256', required=True)
    p.add_argument('--output-dir', type=Path, required=True)
    a = p.parse_args()
    output = a.output_dir.resolve()
    output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='mises-prospective-own-book-Size-full11-victim-group-v7-A0C-stale24-independent-startups', phase=a.phase,
        pass_all=False, complete_native_gate=False, installed=False, surface_rows=[], victim_rows=[],
        new_compiled_File_verified=False, native_fighter_or_GPU_qualified=False, startup_reuse=[])
    c, active = None, None
    def save():
        (output / 'native-normals-contacts.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    try:
        need(sha(a.input_proof) == a.input_sha256, 'Actual reviewed full V3 input proof required')
        proof = json.loads(a.input_proof.read_text())
        need(proof['pass_all'] and proof['phase'] == 'full' and
             proof['schema']=='mises-prospective-own7-native-input-constructors-v5-A0C-stale24' and
             proof['true_A0C_lifecycle_verified'] and proof['field_audit_sha256']==FIELD_AUDIT and
             proof['lifecycle_helper_sha256']==sha(ROOT/'scripts/mises/normal_status_lifecycle.py') and
             proof['typed_stale_environment_helper_sha256']==sha(ROOT/'scripts/mises/battle_stale_environment.py') and
             len(proof['actual_stale_witness_sha256'])==64 and
             [len(proof[k]) for k in ('input_rows', 'body_rows', 'combo_rows', 'end_rows')] == [18, 450, 6, 14] and
             proof['player_sha256'] == sha(ROOT / 'scripts/mises/normals_native_context_v3.py') and
             proof['helper_sha256'] == INPUT_HELPER == sha(ROOT / 'scripts/mises/probe_normals_input_v5.py'),
             'Actual exact V3 complete18/450/6/14 input/window/finite proof required')
        need(sha(ROOT / 'scripts/mises/probe_normals_contacts_v6.py') == SERIAL_CONTACT_HELPER and
             sha(ROOT / 'scripts/mises/normal41_player_v3.py') == SNAPSHOT_HELPER and
             sha(a.serial_contact_smoke_proof) == a.serial_contact_smoke_sha256,
             'Exact passed cold-start V2 smoke and immutable snapshot implementation required')
        serial = json.loads(a.serial_contact_smoke_proof.read_text(encoding='utf-8'))
        need(serial['pass_all'] and serial['phase'] == 'smoke' and serial['helper_sha256'] == SERIAL_CONTACT_HELPER and
             serial['schema']=='mises-prospective-own-book-Size-full11-victim-group-v6-A0C-stale24-cold' and
             serial['true_A0C_input_lifecycle_prerequisite'] and serial['field_audit_sha256']==FIELD_AUDIT and
             serial['lifecycle_helper_sha256']==sha(ROOT/'scripts/mises/normal_status_lifecycle.py') and
             serial['typed_stale_environment_helper_sha256']==sha(ROOT/'scripts/mises/battle_stale_environment.py') and
             serial['actual_stale_witness_sha256']==proof['actual_stale_witness_sha256'] and
             serial['input_proof_sha256'] == a.input_sha256 and
             [len(serial[k]) for k in ('surface_rows', 'victim_rows')] == [3, 3],
             'Actual serial cold-start same-input3+3 physical controls required')
        result['actual_serial_V6_smoke_sha256'] = a.serial_contact_smoke_sha256
        if a.phase == 'full':
            need(a.contact_smoke_proof is not None and a.contact_smoke_sha256 is not None and
                 sha(a.contact_smoke_proof) == a.contact_smoke_sha256, 'Actual same-helper contact smoke required')
            smoke = json.loads(a.contact_smoke_proof.read_text())
            need(smoke['pass_all'] and smoke['phase'] == 'smoke' and smoke['helper_sha256'] == sha(__file__) and
                 smoke['input_proof_sha256'] == a.input_sha256 and
                 [len(smoke[k]) for k in ('surface_rows', 'victim_rows')] == [3, 3],
                 'Actual same-input/same-helper contact smoke required')
        subject = NormalPlayer(output)
        need(sha(output / 'normal-events.bin') == proof['actual_BASS_event_sha256'], 'Exact source event assembly differs from passed input')
        idle = subject.fixture(0xA, 1, 1.)
        idle_values = np.asarray(body_pose(idle))
        need(np.array_equal(idle_values, subject.expected_pose('IDLE', 0)), 'Own native victim Idle differs')
        result.update(input_proof_sha256=a.input_sha256, actual_input_pins={str(p): h for p, h in PINS.items()},
            true_A0C_input_lifecycle_prerequisite=True,field_audit_sha256=FIELD_AUDIT,
            lifecycle_helper_sha256=sha(ROOT/'scripts/mises/normal_status_lifecycle.py'),
            typed_stale_environment_helper_sha256=sha(ROOT/'scripts/mises/battle_stale_environment.py'),
            actual_stale_witness_sha256=proof['actual_stale_witness_sha256'],
            victim_idle_native25=idle_values.tolist(), victim_attributes_sha256=__import__('hashlib').sha256(subject.attributes).hexdigest(),
            own_default_Size=subject.size, actual_book_faces=48, actual_events_sha256=proof['actual_BASS_event_sha256'])
        poison = subject.labels['Size.fix_damage_._poison']
        need([subject.rom.word(poison - off) for off in (8, 4)] == [0x3C183F33, 0x3C183FA6], 'Actual native Size coefficients changed')
        facings, factors, slots = ((1,), (1.,), ('JAB_1',)) if a.phase == 'smoke' else ((-1, 1), (.5, 1., 2.), ATTACKS)
        for facing in facings:
            for factor in factors:
                for slot in slots:
                    spec = ATTACKS[slot]
                    action = next(key for key, value in ROUTES.items() if value == slot)
                    c = subject.fixture(action, facing, factor)
                    # This bounded loop never requests a new status. Reject an
                    # unexpected constructor instead of retaining the original
                    # fixture closure's CPU reference across independent copies.
                    c.traps[0x800E6F24] = no_contact_status
                    baseline = snapshot = None
                    for tick in range(spec['off']):
                        if tick:
                            subject.advance(c, callbacks=False)
                        if tick < spec['on']:
                            continue
                        if tick == spec['on']:
                            need(not c.status_requests, 'Native startup unexpectedly changed action')
                            snapshot = startup_snapshot(c)
                            baseline = clone_precontact_actor(c, snapshot)
                            need(startup_snapshot(baseline) == snapshot, 'Actual first-active startup copy differs')
                            result['startup_reuse'].append(dict(slot=slot, facing=facing, Size=factor,
                                actual_native_samples=spec['on'] + 1, snapshot_sha256=snapshot_digest(snapshot)))
                        active = dict(slot=slot, tick=tick, facing=facing, Size=factor, gate='book-surface')
                        center, radius, outside = book_point(subject, c)
                        coefficient = 1. if factor == 1 else word_float((subject.rom.word(poison - (8 if factor < 1 else 4)) & 65535) << 16)
                        expected_damage = round(float(np.float32(spec['damage']) * np.float32(coefficient)))
                        need(c.read(HIT + 0xC) == expected_damage and
                             abs(radius - math.trunc(subject.book['hitbox_radius'] * 2 * factor) / 2) <= 1e-4,
                             'Actual native Size damage/radius differs from unchanged source/ROM coefficients')
                        result['surface_rows'].append(dict(**active, actual_center=center.tolist(), actual_radius=radius,
                            actual_damage=expected_damage, actual_book_surface_maximum_outside=outside))
                    for control in ('hit', 'miss', 'sweep'):
                        active = dict(slot=slot, facing=facing, Size=factor, control=control, gate='own-victim')
                        need(baseline is not None and snapshot is not None, 'Actual native first-active startup required')
                        c = clone_precontact_actor(baseline, snapshot)
                        center, radius, outside = book_point(subject, c)
                        result['victim_rows'].append(dict(active, **victim(subject, c, idle_values, center, radius, control)))
                        need(startup_snapshot(baseline) == snapshot, 'Victim control changed original native startup')
                        save()
        if a.phase == 'smoke':
            need(all(result[k] == serial[k] for k in ('surface_rows', 'victim_rows')),
                 'Copied-startup smoke must exactly equal all six actual serial physical rows')
            result['all_six_physical_rows_exactly_equal_actual_serial_V6'] = True
        else:
            need(len(result['startup_reuse']) == 42 and
                 sum(row['actual_native_samples'] for row in result['startup_reuse']) ==
                    6 * sum(spec['on'] + 1 for spec in ATTACKS.values()),
                 'All42 actual native slot/facing/Size startups remain required')
        result['all_control_clones_full_RAM_GPR_FPR_HI_LO_condition_metadata_independent'] = True
        result['all_original_startups_unchanged_after_each_control'] = True
        subject.unchanged()
        need([len(result[k]) for k in ('surface_rows', 'victim_rows')] ==
             ([3, 3] if a.phase == 'smoke' else [168, 126]), 'Every scoped actual book/own-victim row required')
        result.update(pass_all=True, helper_sha256=sha(__file__), player_sha256=proof['player_sha256'],
            preserved_physical_helper_sha256=sha(ROOT / 'scripts/mises/probe_normals_contacts.py'),
            physical_contact_scope_complete=a.phase == 'full', live_gameplay_verified=False,
            boundaries=['Actual passed V3 full input18/body450/combo6/finite14 required; source25/final879/body1267/DTilt145 remain exact',
                'All168 surface/126 victim controls retained; independent actual native startup copies, no supplied active pose',
                'Same unchanged physical functions: native own11 initialization/half-size copy, book48 point/Size, collision/search/damage/stale/group/log/stat',
                'Source resource/DObj, decoded matrix/inverse caches, controlled translations/sweep and independent cancel availability are declared services',
                'Only verified original announcer/audio devices serviced; no collision, damage, owner/group result trap',
                'Prospective predicate cells/resource boundary remain declared; this does not verify new compiled19 Files/heap/GPU/gameplay'])
        save()
        print(json.dumps(dict(pass_all=True, phase=a.phase, book_surfaces=len(result['surface_rows']), own_victims=len(result['victim_rows']))), flush=True)
    except BaseException:
        result.update(exception=traceback.format_exc(), active_case=active,
            error_context=None if c is None else fault_context(c, 'Mises V3-input unchanged full11 physical contact'))
        (output / 'exception.txt').write_text(result['exception'], encoding='utf-8')
        save()
        raise


if __name__ == '__main__':
    main()
