"""Six new real captured41/19-File methods, preserving all original23 IDs."""
import argparse
import json
import os
from pathlib import Path
import sys
import traceback
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
from scripts.mises import normal41_contract as C
from scripts.mises.normal41_compiled import CapturedNormals
from scripts.mises.normal41_player_v3 import CapturedNormalPlayer
from scripts.mises import normal41_checks_v4 as CHECK
from scripts.rodman.kit_native_fixture import fault_context
from scripts.mises.normal_status_lifecycle import FIELD_AUDIT

CONFIG = None
RESULT = dict(pass_all=False, rows={}, extra={})


class CapturedNormalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if CONFIG is None:
            raise RuntimeError('Actual fresh matched41 capture required; no discovery acceptance')
        cls.context = CapturedNormals(CONFIG.capture)
        cls.player = CapturedNormalPlayer(cls.context)
        RESULT.update(rom_sha256=cls.context.build['rom_sha256'], symbols_sha256=cls.context.build['symbols_sha256'],
            fighter_id=hex(cls.context.own_id), source41_RAW=cls.context.raw, all19_resources=cls.context.resource_rows,
            source_Actions=25, native_clips=17, original23_cases_required_separately=True)

    def setUp(self):
        self.cpu, self.rows, self.extra = None, [], {}

    def tearDown(self):
        RESULT['rows'][self.id()] = self.rows
        if self.extra:
            RESULT['extra'][self.id()] = self.extra
        if self.cpu is not None:
            RESULT['last_native_context'] = getattr(self.cpu, 'actual_fault_context', None) or fault_context(self.cpu, 'last actual Mises normal state; not necessarily a fault')
        (CONFIG.output / 'native-normal41-capture.json').write_bytes(C.encode(RESULT))

    def fixture(self, *args, **kwargs):
        self.cpu = self.player.fixture(*args, **kwargs)
        return self.cpu

    def test_01_actual19_Files_and18_native_constructor_states(self): CHECK.constructors(self)
    def test_02_actual18_inputs16_negative450_body6_combo14_finite(self): CHECK.input_body_combo_end(self)
    def test_03_actual168_book48_Size_point_damage_rows(self): CHECK.book_Size(self)
    def test_04_actual126_intact_own11_victim_sweep_group_damage_rows(self): CHECK.own11_victims(self)
    def test_05_actual402_owned_crouch_and_loaded0_post1_endpoint_rows(self): CHECK.crouch(self)
    def test_06_actual36_native_ground_physics_map_Fall_rows(self): CHECK.physics_map(self)


def main():
    global CONFIG
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole lease required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--capture', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--smoke-proof', type=Path, required=True)
    p.add_argument('--smoke-sha256', required=True)
    CONFIG = p.parse_args()
    CONFIG.output = CONFIG.output.resolve()
    CONFIG.output.mkdir(parents=True, exist_ok=False)
    smoke = C.read(CONFIG.smoke_proof)
    C.need(C.sha(CONFIG.smoke_proof) == CONFIG.smoke_sha256 and smoke['pass_bounded_smoke'] and
        smoke['schema']=='mises-actual19-short-captured-normal-smoke-v4-constructed-tags' and
        smoke['actual_constructor_coupled_contact_tags_verified'] and smoke['cold_component_only_not_physical_authority'] and
        smoke['constructed_helper_sha256']==C.sha(ROOT/'scripts/mises/constructed_normal_contacts.py') and
        smoke['true_A0C_lifecycle_verified'] and smoke['field_audit_sha256']==FIELD_AUDIT and
        smoke['lifecycle_helper_sha256']==C.sha(ROOT/'scripts/mises/normal_status_lifecycle.py') and
        smoke['typed_stale_environment_helper_sha256']==C.sha(ROOT/'scripts/mises/battle_stale_environment.py') and
        smoke['full_six_native_qualified'] is False and
        (smoke['actual_unique_contact_startups'], smoke['actual_independent_native_contact_clones']) == (1, 3) and
        [len(smoke[k]) for k in ('constructor_rows', 'body_rows', 'surface_rows', 'victim_rows')] == [9, 40, 3, 3] and
        smoke['helper_sha256'] == C.sha(ROOT / 'scripts/mises/normal41_smoke_v4.py') and
        smoke['compiled_reader_sha256'] == C.sha(ROOT / 'scripts/mises/normal41_compiled.py') and
        smoke['compiled_player_sha256'] == C.sha(ROOT / 'scripts/mises/normal41_player_v3.py') and
        smoke['checks_sha256'] == C.sha(ROOT / 'scripts/mises/normal41_checks_v4.py'),
        'Actual same-helper captured19 short9/40/3/3 smoke required before full six suite')
    build = C.read(CONFIG.capture / 'build.json')
    C.need(smoke['rom_sha256'] == build['rom_sha256'] and smoke['symbols_sha256'] == build['symbols_sha256'] and
        smoke['source41_RAW'] == build['source41_RAW'], 'Actual short smoke must belong to this exact new capture')
    RESULT['actual_short_smoke_sha256'] = CONFIG.smoke_sha256
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(CapturedNormalTests)
    ids = [t.id() for t in suite]
    try:
        run = unittest.TextTestRunner(verbosity=2).run(suite)
        RESULT.update(pass_all=run.wasSuccessful() and run.testsRun == 6 and not run.skipped,
            actual_case_ids=ids, actual_cases=run.testsRun, actual_skips=len(run.skipped),
            actual_errors=len(run.errors), actual_failures=len(run.failures), helper_sha256=C.sha(__file__),
            all_six_new_captured_native_methods_complete=run.wasSuccessful() and run.testsRun == 6 and not run.skipped,
            GPU_or_live_gameplay_verified=False,
            boundaries=['Actual current41/source25/native17/File19 compiled predicates/events/callbacks and six complete native gates only',
                'Original12 B/UpB tests remain separate and retain the actual full19 context with named unchanged7 subset',
                'Resource/DObj construction, decoded forward/inverse caches, independent cancel availability, terrain classification and verified AV devices are supplied services',
                'Intact own11/defaultSize victim, book48, native hurtbox initialization/point/sweep/search/damage/stale/group/stat execute',
                'No private event/parameter/predicate table overlays, graphics pipeline, full battle/knockback or manual gameplay claim'])
        if not RESULT['pass_all']:
            raise RuntimeError('New captured41 native6 failed/incomplete; preserve result')
    except BaseException:
        RESULT['exception'] = traceback.format_exc()
        (CONFIG.output / 'exception.txt').write_text(RESULT['exception'], encoding='utf-8')
        raise
    finally:
        (CONFIG.output / 'native-normal41-capture.json').write_bytes(C.encode(RESULT))


if __name__ == '__main__':
    try:
        main()
    except BaseException:
        if CONFIG is not None and CONFIG.output.is_dir():
            RESULT['exception'] = traceback.format_exc()
            (CONFIG.output / 'exception.txt').write_text(RESULT['exception'], encoding='utf-8')
            (CONFIG.output / 'native-normal41-capture.json').write_bytes(C.encode(RESULT))
        raise
