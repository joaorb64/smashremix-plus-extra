"""Portable explicit/canonical/historical source selection and fail-closed IO."""
from pathlib import Path
import tempfile
import unittest

from scripts.scorpion.source_path import select_source


class ScorpionSourcePathTests(unittest.TestCase):
    def test_committed_canonical_wins_without_ignored_candidate(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);study=root/'extra_characters/Scorpion';study.mkdir(parents=True);canonical=study/'scorpion.blend';canonical.write_bytes(b'committed scene')
            missing=root/'artifacts/absent-study/source.blend'
            self.assertEqual(select_source(study,study/'special-source.json',str(missing),cwd=root),canonical.resolve())

    def test_explicit_repo_relative_override_uses_cwd_and_missing_override_fails(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);study=root/'extra_characters/Scorpion';study.mkdir(parents=True);(study/'scorpion.blend').write_bytes(b'canonical')
            override=root/'proposals/candidate.blend';override.parent.mkdir();override.write_bytes(b'explicit candidate')
            self.assertEqual(select_source(study,study/'special-source.json','absent.blend',explicit=Path('proposals/candidate.blend'),cwd=root),override.resolve())
            with self.assertRaises(FileNotFoundError):select_source(study,study/'special-source.json','scorpion.blend',explicit='proposals/missing.blend',cwd=root)

    def test_historical_relative_candidate_uses_metadata_directory_only_as_fallback(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);study=root/'study';study.mkdir();metadata=root/'history/records/authoring.json';metadata.parent.mkdir(parents=True)
            source=root/'history/copies/legacy.blend';source.parent.mkdir();source.write_bytes(b'historical source')
            self.assertEqual(select_source(study,metadata,'../copies/legacy.blend',cwd=root),source.resolve())


if __name__=='__main__':unittest.main()
