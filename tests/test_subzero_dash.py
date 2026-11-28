"""Finite phase/source contract, exact existing kit and mixed native dash ledger."""
import json
from pathlib import Path
import tempfile
import shutil
import unittest
from scripts.subzero.dash_data import DASH, markers, content_digest
from scripts.subzero.dash_moves import move_data
from scripts.subzero.dash_stage import guard, digest

PACKAGE = Path(__file__).resolve().parents[1]/'extra_characters/SubZero'


class SubZeroDashDataTests(unittest.TestCase):
    def test_phase_marker_change_cannot_silently_retime_the_actual_hit_window(self):
        clip = dict(report=dict(loop=False, duration_ticks=40, source_fps=60, source_start=0), markers=list(markers().items()))
        geometry = dict(physical_bounds={n: dict(engine_joint=i, center_local_native=(1, 2, 3), radius_native=64)
                        for n, i in (('upper_arm.R', 14), ('forearm.R', 15))})
        reference = dict(callbacks=[0x800D94C4, 0, 0x800D8C14, 0x800DDF44], owned_flags=0x40000001)
        data = move_data(clip, geometry, reference)
        self.assertEqual(data.count(b'Moveset.HITBOX('), 2)
        self.assertEqual(data.count(b'Moveset.END_HITBOXES()'), 2)
        self.assertIn(b'Character.edit_action_parameters(SUBZERO,0xC0,', data)
        self.assertNotIn(b'Character.edit_action(', data)
        self.assertNotIn(b'LOOP(', data)
        clip['markers'] = [(name, tick+1 if name == 'HIT_OFF' else tick) for name, tick in clip['markers']]
        with self.assertRaisesRegex(ValueError, 'marker'):
            move_data(clip, geometry, reference)

    def test_text_eol_conversion_keeps_identity_but_native_and_text_content_changes_do_not(self):
        self.assertEqual(content_digest('main.asm', b'one\ntwo\n'), content_digest('main.asm', b'one\r\ntwo\r\n'))
        self.assertNotEqual(content_digest('main.asm', b'one\ntwo\n'), content_digest('main.asm', b'one\nthree\n'))
        self.assertNotEqual(content_digest('native.bin', b'\r\n'), content_digest('native.bin', b'\n'))

    def test_installed64file_set_preserves35_clips_and_rejects_old_runtime_mutation(self):
        manifest = json.loads((PACKAGE/'export-manifest.json').read_text())
        if not manifest.get('own_dash'):
            self.skipTest('Reviewed native dash not installed')
        if manifest.get('own_air_motions'):
            from scripts.subzero.air_stage import outer_guard
            outer_guard(PACKAGE)
        report = dict(manifest, files=dict(manifest['files'], **{'export-manifest.json':
                      dict(bytes=(PACKAGE/'export-manifest.json').stat().st_size, sha256=digest(PACKAGE/'export-manifest.json'))}))
        self.assertEqual(len(report['files']), 95 if report.get('own_original_menus') else 88 if report.get('own_source_head_UI') else 87 if report.get('own_taunt') else 84 if report.get('own_air_motions') else 72 if report.get('own_motions') else 64); self.assertEqual(len(report['animations']), 59 if report.get('own_original_menus') else 54 if report.get('own_taunt') else 53 if report.get('own_air_motions') else 43 if report.get('own_motions') else 36)
        self.assertEqual(len(report['dash_authoring']['original_native_clips']), 35); guard(PACKAGE, report)
        with tempfile.TemporaryDirectory() as temporary:
            stage = Path(temporary)/'package'; shutil.copytree(PACKAGE, stage)
            path = stage/'SubZeroIce.asm'; path.write_bytes(path.read_bytes()+b'\n// unrelated native mutation\n')
            with self.assertRaisesRegex(ValueError, 'Actual current95 physical file differs: SubZeroIce.asm' if report.get('own_original_menus') else 'Current physical88 file changed: SubZeroIce.asm' if report.get('own_source_head_UI') else 'Current physical taunt-managed bytes differ: SubZeroIce.asm' if report.get('own_taunt') else 'Current physical matched air file differs: SubZeroIce.asm' if report.get('own_air_motions') else 'Protected original source/runtime'):
                guard(stage, report)


if __name__ == '__main__':
    unittest.main()
