"""Prospective source29/20 tilt+crouch gate in the actual qualified63 engine.

Run only in the coordinator's existing sole heavy lease. This is not a new
compiled75/resource23/heap/boot qualification and never installs a package.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import sys
import traceback
import unittest

import numpy as np

ROOT=next(p for p in Path(__file__).resolve().parents if (p/'Pipfile').is_file() and (p/'scripts/rodman').is_dir())
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from scripts.rodman import crouch33_contract_v1 as C
import importlib.util as _local_import
LOCAL_DIR=Path(__file__).resolve().parent
def _local_module(name):
    spec=_local_import.spec_from_file_location('_rodman_v15_'+name,LOCAL_DIR/(name+'.py'))
    module=_local_import.module_from_spec(spec);spec.loader.exec_module(module)
    return module
CHECK=_local_module('crouch33_native_checks_v2')
OLD=_local_module('tilt_capture_checks_v2')
SOURCE=_local_module('crouch_native_player_av_v15')
CrouchPlayback=SOURCE.CrouchPlayback
from scripts.rodman.kit_native_fixture import fault_context
ENTRY=_local_module('probe_crouch_entry20_v15')
require_entry_witness=ENTRY.require_entry_witness
from scripts.ssb64_model import model_files as MF

NEW_HELPERS = ('crouch_native_lookup_v10.py','crouch_battle_stale_v3.py','probe_crouch_stale_witness.py','probe_crouch_entry20_v11.py','crouch_av_service_v11.py','crouch_native_lifecycle.py', 'crouch_native_player_av_v11.py',
               'crouch_own_victim.py', 'crouch_native_checks_v2.py',
               'probe_crouch_native75_v11.py')
HELPERS = tuple('scripts/rodman/' + name for name in NEW_HELPERS) + (
    'scripts/rodman/tilt_capture_checks.py', 'scripts/rodman/probe_tilt_contacts.py',
    'scripts/rodman/tilt_native_player.py', 'scripts/rodman/kit_compiled_resources.py',
    'scripts/rodman/kit_compiled_fixture.py', 'scripts/rodman/kit_native_fixture.py',
    'scripts/rodman/crouch_contract.py', 'scripts/rodman/crouch_moves.py',
    'scripts/rodman/crouch_motion_data.py', 'scripts/rodman/tilt_contract.py',
    'scripts/rodman/tilt_data.py', 'scripts/rodman/tilt_moves.py',
    'tests/blitz_mips.py', 'src/Moveset.asm', 'src/InputDelay.asm',
    'smashremix/assembler/N64.inc', 'smashremix/assembler/bass.exe')


def helper_map():
    value={name: C.sha(ROOT / name) for name in HELPERS}
    for name in ('crouch_native_lifecycle_v12.py','crouch_native_player_av_v15.py',
                 'probe_crouch_entry20_v15.py','probe_crouch_native75_v16.py','tilt_capture_checks_v2.py','crouch33_native_checks_v2.py'):
        p=LOCAL_DIR/name;value[p.relative_to(ROOT).as_posix()]=C.sha(p)
    for name in('scripts/rodman/crouch33_contract_v1.py','scripts/rodman/export_crouch33_kit_v1.py'):
        value[name]=C.sha(ROOT/name)
    return value


class GateCase(unittest.TestCase):
    def __init__(self, player, receipt, clouds):
        super().__init__()
        self.player, self.context = player, player.context
        self.receipt, self.clouds = receipt, clouds
        self.AV_diagnostics=[]
        self.rows = []
        self.cpu = None

    def fixture(self, action=0xA, facing=1, factor=1.):
        try:
            self.cpu = self.player.fixture(action, facing, factor)
            return self.cpu
        except BaseException:
            # Construction can fail before assignment: retain this actual new
            # actor rather than a misleading previous successfully made CPU.
            self.cpu=getattr(self.player,'last_fixture_cpu',None)
            raise
        finally:
            current=getattr(self.player,'last_fixture_cpu',None)
            if current is not None:
                self.AV_diagnostics.append(dict(
                    subject=getattr(self.player,'last_fixture_subject',None),
                    calls=getattr(current,'original_AV_device_calls',[]),
                    effect_context=getattr(current,'effect_context_report',None),
                    actual_effect_requests=getattr(current,'effect_requests',[]),
                    actual_effect_native_counts=dict(getattr(current,'effect_native_counts',{}))))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('capture', 'export', 'reference', 'output'):
        p.add_argument('--' + name, type=Path, required=True)
    p.add_argument('--source-export-sha256', required=True)
    p.add_argument('--phase', choices=('smoke', 'full'), required=True)
    p.add_argument('--smoke', type=Path)
    p.add_argument('--smoke-sha256')
    p.add_argument('--entry-witness',type=Path,required=True)
    p.add_argument('--entry-witness-sha256',required=True)
    a = p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole outer heavy lease required')
    out = a.output.resolve()
    out.mkdir(parents=True, exist_ok=False)
    frozen = helper_map()
    result = dict(schema='rodman-source33-prospective-native75-AV-effect13-floor-map-v2', pass_all=False,
                  phase=a.phase, prospective_only=True, groups={}, complete_native_gate=False,
                  physical_victim_contact_complete=False, all_new_tilt_and_crouch_bindings_executed=False,
                  actual_new_compiled23_Files_verified=False, heap_boot_verified=False,
                  GPU_verified=False, live_gameplay_verified=False, helper_sha256=C.sha(__file__),
                  frozen_helpers=frozen)
    case, active = None, None

    def save():
        (out / 'native-crouch75.json').write_bytes(C.encode(result))

    try:
        require_entry_witness(a.entry_witness,a.entry_witness_sha256,a.source_export_sha256)
        result['actual_stale_witness_sha256']=a.entry_witness_sha256
        result['actual_entry20_AV_witness_sha256']=a.entry_witness_sha256
        exported = a.export.resolve()
        before = C.inventory(ROOT / 'extra_characters/Rodman')
        receipt = C.read(exported / 'crouch-export.json')
        proof = C.read(exported / 'crouch-proof-base.json')
        C.validate_base(proof)
        if (before != proof['predecessor63_RAW'] or len(before) != 63 or
                a.source_export_sha256 != C.sha(exported / 'crouch-export.json')):
            raise ValueError('Actual source20 export RAW and unchanged canonical63 required')
        qualified = a.capture.resolve() / 'visual-qualification.json'
        if C.sha(qualified) != C.T.QUALIFIED63:
            raise ValueError('Actual qualified34/current63 predecessor capture required')
        old = C.read(qualified)
        old_ids = old['data_ids'] + old['native_ids']
        if len(old_ids) != 34 or len(set(old_ids)) != 34:
            raise ValueError('Original34 qualified case IDs must remain complete and distinct')
        result.update(source_sha256=C.SOURCE, source_export_sha256=a.source_export_sha256,
                      source_base_proof_sha256=C.sha(exported / 'crouch-proof-base.json'),
                      source_export_helper_sha256=receipt['helper_sha256'],
                      original34_case_ids=old_ids, qualified63_sha256=C.sha(qualified),
                      current63_RAW=before, source33=True, source_native_clips=20,
                      actual_owned_source_payloads=23, new_compiled_payloads_pending=True)
        if a.phase == 'full':
            if a.smoke is None or a.smoke_sha256 is None or C.sha(a.smoke) != a.smoke_sha256:
                raise ValueError('Actual same-helper/source native smoke required before full gate')
            smoke = C.read(a.smoke)
            if (not smoke['pass_all'] or smoke['phase'] != 'smoke' or
                    smoke['frozen_helpers'] != frozen or smoke['source_export_sha256'] != a.source_export_sha256 or
                    smoke['current63_RAW'] != before or smoke['qualified63_sha256'] != C.sha(qualified) or
                    smoke['source_base_proof_sha256'] != result['source_base_proof_sha256'] or
                    smoke['source_sha256'] != C.SOURCE or smoke['original34_case_ids'] != old_ids or
                    smoke['actual_stale_witness_sha256']!=a.entry_witness_sha256):
                raise ValueError('Smoke cannot be inherited across changed helper/source/capture subjects')
            result['actual_smoke_RAW'] = a.smoke.read_bytes().decode()
            result['actual_smoke_sha256'] = a.smoke_sha256
        x = CrouchPlayback(a.capture.resolve(), exported, proof, a.reference.resolve(), out,
                           a.source_export_sha256)
        # Retain the full actual15-File predecessor context. Prospective20
        # source clips are not projected into invented compiled resource IDs.
        x.context.tilt_records = x.tilt_proof
        if (len(x.context.files), x.context.source_input_count) != (15, 63):
            raise ValueError('Full actual captured63/15-File context is mandatory')
        f = MF.load(exported / 'main.bin', exported / 'character.bin',
                    main_int_head=x.profile['donor']['main']['table_head'],
                    main_ext_head=x.profile['donor']['main']['resource_head'],
                    char_int_head=x.profile['donor']['character']['table_head'])
        hi = f.details['hi']
        geometry, _ = MF.decode_model(f, hi['joints'], hi['mobjs'],
                                      [(j.index, j.dl) for j in hi['joints']])
        clouds = {}
        for triangle in geometry.tris:
            for corner in triangle.corners:
                clouds.setdefault(corner[0], set()).add(tuple(corner[1]))
        if len(geometry.tris) != 1992 or not set(clouds) <= set(range(25)):
            raise ValueError('Actual photographed1992 actor faces/25 active actor owners required')
        clouds = {j: np.asarray(sorted(v), float) for j, v in clouds.items()}
        case = GateCase(x, receipt, clouds)
        result['actual_AV_calls_by_fixture']=case.AV_diagnostics
        groups = [('crouch_native_constructor_input_body_end_Wait',
                   lambda c: CHECK.crouch_constructor_input_body_end(c, a.phase == 'smoke')),
                  ('source_hand_Size_and_own11',
                   lambda c: CHECK.source_hand_and_own11(c, a.phase == 'smoke'))]
        if a.phase == 'full':
            groups = [('all20_actual_source_resources', CHECK.all_source_resources),
                      ('retained_six_tilt_constructors', CHECK.old_tilt_constructors),
                      ('retained_tilt_body_input_endpoints', OLD.body_input_endpoints),
                      ('retained_tilt_hand_Size', OLD.hand_Size),
                      ('retained_tilt_stock_victim_group', OLD.victims), *groups,
                      ('all10_actual_display_and_hook', CHECK.all_display_and_hook),
                      ('all10_native_physics_map', CHECK.all_physics_map)]
        for name, check in groups:
            active = name
            case.rows = []
            result['groups'][name] = case.rows
            check(case)
            result.setdefault('completed_groups', []).append(name)
            save()
            print(json.dumps(dict(completed_group=name, rows=len(case.rows))), flush=True)
        expected_crouch = dict(crouch_constructor=5, crouch_input=7,
                               crouch_native_body_parser=213, crouch_finite_endpoint=3,
                               true_unwrapped_Wait_loop=5, fresh_scrambled_repeated_Wait_check=3)
        expected_contact = dict(actual_source_hand_Size_point=4, own11_native_contact=3)
        if a.phase == 'full':
            expected_crouch = {k: v * 2 for k, v in expected_crouch.items()}
            expected_crouch.update(true_unwrapped_Wait_loop=16, fresh_scrambled_repeated_Wait_check=10)
            expected_contact = dict(actual_source_hand_Size_point=168, own11_native_contact=90)
            exact = dict(all20_actual_source_resources=60, retained_six_tilt_constructors=12,
                         retained_tilt_body_input_endpoints=476, retained_tilt_hand_Size=144,
                         retained_tilt_stock_victim_group=78, all10_actual_display_and_hook=140,
                         all10_native_physics_map=40)
            if any(len(result['groups'][k]) != count for k, count in exact.items()):
                raise ValueError('Every retained and extended concrete native row must be present')
        if (dict(Counter(r['group'] for r in result['groups']['crouch_native_constructor_input_body_end_Wait'])) != expected_crouch or
                dict(Counter(r['group'] for r in result['groups']['source_hand_Size_and_own11'])) != expected_contact):
            raise ValueError('Actual source20/crouch/own11 row inventory incomplete')
        if C.inventory(ROOT / 'extra_characters/Rodman') != before or helper_map() != frozen:
            raise ValueError('Read-only gate changed or consumed changed canonical/helper bytes')
        result.update(pass_all=True, complete_native_gate=a.phase == 'full',
                      physical_victim_contact_complete=a.phase == 'full',
                      all_new_tilt_and_crouch_bindings_executed=a.phase == 'full',
                      native_row_counts={k: len(v) for k, v in result['groups'].items()},
                      source_resources=x.source_resources, assembled_sha256=x.assembled_sha256,
                      boundaries=[
                          'Qualified63 engine, actual constructor/input/callback/parser and real A0C lifecycle fragments; source20 payload resource service is declared.',
                          'Full own11 hurtboxes use native copy/halving/collision/search/damage/stat/group; controlled translation and decoded actual-body world/inverse cache are declared.',
                          'FTParts/cache, exact original landing FGM73 device, terrain classification and GPU draw sink are services; actual native stale24/get/damage/update execute with no input/collision/status-result sink.',
                          'No actual new compiled75/23-File/22-binding capture, 98-fighter allocation, heap, boot, RCP/GPU, knockback or live gameplay acceptance.'])
        save()
        print(json.dumps(dict(pass_all=True, phase=a.phase, complete_native_gate=a.phase == 'full')), flush=True)
    except BaseException:
        result.update(exception=traceback.format_exc(), active_group=active)
        if case is not None and case.cpu is not None:
            result['native_error_context'] = getattr(case.cpu, 'actual_fault_context',
                fault_context(case.cpu, 'source29 combined prospective native75'))
        save()
        (out / 'exception.txt').write_text(result['exception'], encoding='utf-8', newline='\n')
        raise


if __name__ == '__main__':
    main()
