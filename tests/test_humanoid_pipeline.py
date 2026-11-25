"""Boris export boundaries: complete slot sets and derived native walk timing."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import struct
import tempfile
import unittest
from unittest.mock import patch

from scripts.humanoid.bindings import ANIMATION_SLOTS, OUTPUTS, load_bindings
from scripts.humanoid.profile import ATTR_SIZE, WALK_LENGTH_OFFSETS, set_walk_animation_length
from scripts.humanoid_pipeline import install_outputs


class BindingTests(unittest.TestCase):
    def test_exact_slots_and_playback_modes(self):
        valid = {slot: {"action": f"ACTION_{slot}", "loop": loop}
                 for slot, loop in ANIMATION_SLOTS.items()}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "animation_sources.json"
            path.write_text(json.dumps(valid))
            self.assertEqual(load_bindings(path), valid)
            malformed = [
                {slot: value for slot, value in valid.items() if slot != "WALK"},
                {**valid, "UNKNOWN": {"action": "UNKNOWN", "loop": True}},
                {**valid, "WALK": {"action": "BORIS_WALK", "loop": False}},
                {**valid, "WALK": {"action": "BORIS_WALK", "loop": 1}},
                {**valid, "WALK": {"action": " ", "loop": True}},
                {**valid, "WALK": {"action": "BORIS_WALK", "loop": True, "speed": 1}},
                {**valid, "NSP_GROUND": {"action": "BORIS_NSP_GROUND", "loop": True}},
                {slot: value for slot, value in valid.items() if slot != "NSP_AIR"},
            ]
            for value in malformed:
                with self.subTest(value=value):
                    path.write_text(json.dumps(value))
                    with self.assertRaises(ValueError):
                        load_bindings(path)

    def test_source_ranges_and_target_duration_are_explicit_and_validated(self):
        valid = {slot: {"action": f"ACTION_{slot}", "loop": loop}
                 for slot, loop in ANIMATION_SLOTS.items()}
        valid["JUMP_SQUAT"].update(start=0, end=13, duration_ticks=4)
        valid["JUMP_BACK"].update(start=14.0, end=40.0, duration_ticks=40)
        valid["RUN"].update(duration_ticks=46)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "animation_sources.json"
            path.write_text(json.dumps(valid))
            self.assertEqual(load_bindings(path), valid)
            malformed = [
                {"start": 0}, {"end": 13}, {"start": 13, "end": 13},
                {"start": 14, "end": 13}, {"start": True, "end": 13},
                {"start": 0, "end": "13"}, {"start": None, "end": 13},
                {"start": 0, "end": float("nan")}, {"start": 0, "end": float("inf")},
                *({"duration_ticks": value} for value in (0, -1, True, 4.0, None, 65536)),
            ]
            for fields in malformed:
                with self.subTest(fields=fields):
                    broken = {**valid, "JUMP_SQUAT": {"action": "JUMP", "loop": False, **fields}}
                    path.write_text(json.dumps(broken))
                    with self.assertRaises(ValueError):
                        load_bindings(path)
            # Existing weapon event schedules use source FPS, so never accept
            # visual retiming there without corresponding marker support.
            for slot in ("NSP_GROUND", "DSP_AIR", "KNIFE_GROUND"):
                path.write_text(json.dumps({**valid, slot: {**valid[slot], "duration_ticks": 10}}))
                with self.subTest(slot=slot), self.assertRaisesRegex(ValueError, "event timeline"):
                    load_bindings(path)


class WalkLengthTests(unittest.TestCase):
    def test_only_three_walk_lengths_change_at_profile_attribute_base(self):
        # Deliberately differs from Captain's donor offset to prevent a hidden
        # dependency on the current file layout. Cargo lengths remain intact.
        base = 0x24
        profile = {"engine": {"attribute_offset": base, "attribute_size": ATTR_SIZE}}
        source = bytes(index % 256 for index in range(base + ATTR_SIZE))
        fields = {base + offset + byte for offset in WALK_LENGTH_OFFSETS for byte in range(4)}
        for duration in (43, 97):
            with self.subTest(duration=duration):
                result = set_walk_animation_length(source, profile, duration)
                self.assertEqual(len(result), len(source))
                for offset in WALK_LENGTH_OFFSETS:
                    self.assertEqual(struct.unpack_from(">f", result, base + offset)[0], duration)
                self.assertTrue(all(result[index] == value for index, value in enumerate(source)
                                    if index not in fields))

    def test_invalid_duration_or_attribute_range_is_rejected(self):
        source = bytes(ATTR_SIZE)
        profile = {"engine": {"attribute_offset": 0, "attribute_size": ATTR_SIZE}}
        for duration in (0, -1, True, 1.5, None, 2**24 + 1):
            with self.subTest(duration=duration), self.assertRaises(ValueError):
                set_walk_animation_length(source, profile, duration)
        for base in (-1, True, 4):
            profile["engine"]["attribute_offset"] = base
            with self.subTest(base=base), self.assertRaises(ValueError):
                set_walk_animation_length(source, profile, 43)


class StagedOutputTests(unittest.TestCase):
    def make_stage(self, root):
        stage, package = root / "stage", root / "package"
        stage.mkdir()
        package.mkdir()
        report = {"files": {}}
        original = {}
        for relative in OUTPUTS:
            data = f"new {relative}".encode()
            old = f"old {relative}".encode()
            path = stage / relative
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(data)
            destination = package / relative
            destination.parent.mkdir(exist_ok=True)
            destination.write_bytes(old)
            original[relative] = old
            report["files"][relative] = {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        (stage / "report.json").write_text(json.dumps(report))
        return stage, package, report, original

    def test_complete_matched_asset_stage_installs(self):
        with tempfile.TemporaryDirectory() as directory:
            stage, package, report, _ = self.make_stage(Path(directory))
            hashes = install_outputs(stage, package)
            self.assertEqual(set(hashes), set(OUTPUTS))
            for relative in OUTPUTS:
                self.assertEqual((package / relative).read_bytes(), (stage / relative).read_bytes())
                self.assertEqual(hashes[relative], report["files"][relative]["sha256"])

    def test_missing_or_mismatched_asset_preserves_entire_package(self):
        for relative in OUTPUTS:
            for failure in ("missing_file", "missing_report", "wrong_hash", "wrong_size"):
                with self.subTest(relative=relative, failure=failure), tempfile.TemporaryDirectory() as directory:
                    stage, package, report, original = self.make_stage(Path(directory))
                    if failure == "missing_file":
                        (stage / relative).unlink()
                    elif failure == "missing_report":
                        del report["files"][relative]
                    elif failure == "wrong_hash":
                        report["files"][relative]["sha256"] = "0" * 64
                    else:
                        report["files"][relative]["bytes"] += 1
                    (stage / "report.json").write_text(json.dumps(report))
                    with self.assertRaises(ValueError):
                        install_outputs(stage, package)
                    self.assertEqual({relative: (package / relative).read_bytes() for relative in OUTPUTS}, original)

    def test_preparation_failure_never_replaces_package_files(self):
        with tempfile.TemporaryDirectory() as directory:
            stage, package, _, original = self.make_stage(Path(directory))
            real_copy = shutil.copyfile
            failure = OSError("injected preparation failure")

            def copy(source, destination, *args, **kwargs):
                if Path(source) == stage / OUTPUTS[-1]:
                    raise failure
                return real_copy(source, destination, *args, **kwargs)

            with patch("scripts.humanoid_pipeline.shutil.copyfile", side_effect=copy), \
                    patch("scripts.humanoid_pipeline.os.replace") as replace:
                with self.assertRaises(OSError) as caught:
                    install_outputs(stage, package)
            self.assertIs(caught.exception, failure)
            replace.assert_not_called()
            self.assertEqual({relative: (package / relative).read_bytes() for relative in OUTPUTS}, original)
            self.assertFalse(list(package.parent.glob(f".{package.name}-install-*")))

    def test_mid_install_failure_restores_existing_and_removes_new_outputs(self):
        # New DSP metadata/animations may have no previously installed file.
        # Check failures at every boundary, including after most files changed.
        for failed_index in range(1, len(OUTPUTS)):
            with self.subTest(failed_index=failed_index), tempfile.TemporaryDirectory() as directory:
                stage, package, _, original = self.make_stage(Path(directory))
                absent = {OUTPUTS[0], OUTPUTS[3], "dsp_data.asm", "weapons_data.asm",
                          "taunt_data.asm", "sounds/i_am_invincible.aifc"}
                for relative in absent:
                    (package / relative).unlink()
                    del original[relative]
                real_replace = os.replace
                failure = OSError("injected replacement failure")

                def replace(source, destination):
                    if Path(destination) == package / OUTPUTS[failed_index] and "new" in Path(source).parts:
                        raise failure
                    return real_replace(source, destination)

                with patch("scripts.humanoid_pipeline.os.replace", side_effect=replace):
                    with self.assertRaises(OSError) as caught:
                        install_outputs(stage, package)
                self.assertIs(caught.exception, failure)
                self.assertEqual({relative: (package / relative).read_bytes()
                                  for relative in OUTPUTS if (package / relative).exists()}, original)
                self.assertTrue(all(not (package / relative).exists() for relative in absent))
                self.assertFalse(list(package.parent.glob(f".{package.name}-install-*")))

    def test_failed_recovery_retains_backups_and_original_exception(self):
        with tempfile.TemporaryDirectory() as directory:
            stage, package, _, original = self.make_stage(Path(directory))
            real_replace = os.replace
            failure = OSError("injected installation failure")

            def replace(source, destination):
                if "new" in Path(source).parts and Path(destination) == package / OUTPUTS[2]:
                    raise failure
                if "original" in Path(source).parts and Path(destination) == package / OUTPUTS[0]:
                    raise OSError("injected recovery failure")
                return real_replace(source, destination)

            with patch("scripts.humanoid_pipeline.os.replace", side_effect=replace):
                with self.assertRaises(OSError) as caught:
                    install_outputs(stage, package)
            self.assertIs(caught.exception, failure)
            self.assertIn("Package rollback was incomplete", " ".join(failure.__notes__))
            recovery = list(package.parent.glob(f".{package.name}-install-*"))
            self.assertEqual(len(recovery), 1)
            self.assertEqual((recovery[0] / "original" / OUTPUTS[0]).read_bytes(), original[OUTPUTS[0]])
            self.assertEqual((package / OUTPUTS[1]).read_bytes(), original[OUTPUTS[1]])


if __name__ == "__main__":
    unittest.main()
