import os
import shutil
import stat
import unittest
from pathlib import Path
from tempfile import mkdtemp
from unittest import mock

from smashremix_extra.build_cleanup import (
    GENERATED_BUILD_ROOT,
    cleanup_generated_build_path,
)


class BuildCleanupTests(unittest.TestCase):
    def setUp(self):
        GENERATED_BUILD_ROOT.mkdir(exist_ok=True)
        self.test_root = Path(mkdtemp(prefix="cleanup-test-", dir=GENERATED_BUILD_ROOT))

    def tearDown(self):
        if self.test_root.exists():
            for path in self.test_root.rglob("*"):
                if path.exists():
                    os.chmod(path, path.stat().st_mode | stat.S_IWRITE)
            shutil.rmtree(self.test_root)

    def test_removes_generated_tree_containing_readonly_file(self):
        readonly_file = self.test_root / "readonly.idx"
        readonly_file.write_bytes(b"generated")
        os.chmod(readonly_file, stat.S_IREAD)

        cleanup_generated_build_path(self.test_root)

        self.assertFalse(self.test_root.exists())

    def test_refuses_path_outside_generated_build_root(self):
        outside = GENERATED_BUILD_ROOT.parent / "character_appender.py"

        with self.assertRaises(ValueError):
            cleanup_generated_build_path(outside)

        self.assertTrue(outside.exists())

    def test_does_not_suppress_unrelated_deletion_error(self):
        unrelated = OSError("synthetic unrelated deletion failure")

        def fail_rmtree(_target, onerror):
            onerror(os.unlink, str(self.test_root / "missing"), (OSError, unrelated, None))

        with mock.patch("smashremix_extra.build_cleanup.shutil.rmtree", side_effect=fail_rmtree):
            with self.assertRaisesRegex(OSError, "synthetic unrelated"):
                cleanup_generated_build_path(self.test_root)


if __name__ == "__main__":
    unittest.main()
