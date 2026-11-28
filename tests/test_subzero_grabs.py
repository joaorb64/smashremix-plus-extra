"""Native grab events, source preservation and explicit runtime pin rejection."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from scripts.subzero.grab_data import GRABS,markers,move_data
from scripts.subzero.grabs_stage import select_runtime,guard,digest
from scripts.subzero.attack_data import artifact_digest

PACKAGE=Path(__file__).resolve().parents[1]/'extra_characters/SubZero'


class SubZeroGrabDataTests(unittest.TestCase):
    def test_finite_native_search_and_real_release_descriptor_events(self):
        clips={s:dict(report=dict(duration_ticks=r['duration'],source_fps=60,source_start=0,loop=False),markers=list(markers(s).items()))for s,r in GRABS.items()}
        g=dict(maximum_contact_outside_native=-2,**{'hand.R':dict(engine_joint=16,actual_native_faces=54,center=(18,-4,4),radius=34)});data=move_data(clips,g)
        self.assertEqual(data.count(b'Moveset.HITBOX('),1);self.assertEqual(data.count(b'0x5C00000'),2);self.assertNotIn(b'LOOP(',data);self.assertNotIn(b'GO_TO(',data);self.assertNotIn(b'Freeze',data)
        clips['THROW_B']['markers']=[('END',40),('RELEASE',17)]
        with self.assertRaisesRegex(ValueError,'marker'):move_data(clips,g)

    def test_explicit_changed_draft_cannot_launder_an_installed_runtime_identity(self):
        raw=b'// reviewed native runtime\n';record=dict(path='SubZeroGrabs.asm',artifact_sha256=artifact_digest('SubZeroGrabs.asm',raw),first_explicit_reference='retained-initial-reference')
        with tempfile.TemporaryDirectory()as temporary:
            package=Path(temporary)/'package';package.mkdir();canonical=package/'SubZeroGrabs.asm';canonical.write_bytes(raw);(package/'export-manifest.json').write_text(json.dumps(dict(own_grabs=True,grab_runtime_identity=record)))
            draft=Path(temporary)/'draft.asm';draft.write_bytes(raw);self.assertEqual(select_runtime(package,draft),(raw,record))
            draft.write_bytes(raw+b'// unreviewed change\n')
            with self.assertRaisesRegex(ValueError,'refuse automatic rebase'):select_runtime(package,draft)
            draft.write_bytes(raw);canonical.write_bytes(raw+b'// changed canonical\n')
            for selected in (None,draft):
                with self.assertRaisesRegex(ValueError,'refuse automatic rebase'):select_runtime(package,selected)

    def test_installed_full62set_preserves31clips_and_explicit_runtime(self):
        m=json.loads((PACKAGE/'export-manifest.json').read_text())
        if not m.get('own_grabs'):self.skipTest('Reviewed native grab set not installed')
        if m.get('own_air_motions'):
            from scripts.subzero.air_stage import outer_guard
            outer_guard(PACKAGE)
        r=dict(m);r['files']=dict(m['files'],**{'export-manifest.json':dict(bytes=(PACKAGE/'export-manifest.json').stat().st_size,sha256=digest(PACKAGE/'export-manifest.json'))})
        self.assertEqual(len(r['files']),95 if r.get('own_original_menus') else 88 if r.get('own_source_head_UI') else 87 if r.get('own_taunt') else 84 if r.get('own_air_motions')else 72 if r.get('own_motions')else 64 if r.get('own_dash')else 62);self.assertEqual(len(r['animations']),59 if r.get('own_original_menus') else 54 if r.get('own_taunt') else 53 if r.get('own_air_motions')else 43 if r.get('own_motions')else 36 if r.get('own_dash')else 35);self.assertEqual(len(r['grab_authoring']['original_native_clips']),31);guard(PACKAGE,r)


if __name__=='__main__':unittest.main()
