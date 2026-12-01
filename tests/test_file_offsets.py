import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from smashremix_extra import ge_bin
from smashremix_extra.character.file_offsets import generate_character_file_offsets
from smashremix_extra.stage.processor import StageProcessor


def _effect_binary(animation=0x50, end=0x54):
    data = bytearray(0x80)
    data[0x40:0x44] = b"\xE7\x00\x00\x00"
    data[0x44:0x48] = (animation // 4).to_bytes(2, "big") + (0x18).to_bytes(2, "big")
    data[animation:animation + 4] = (
        (end // 4).to_bytes(2, "big") + (0x11).to_bytes(2, "big")
    )
    data[end:end + 4] = b"\xFF\xFF" + (animation // 4).to_bytes(2, "big")
    return bytes(data)


class FileOffsetsTests(unittest.TestCase):
    def test_shared_describer_finds_effect_offsets_for_stage_files(self):
        offsets = ge_bin.describe_offsets(_effect_binary(), table_offset=0x44)

        self.assertEqual(offsets["gfx_offset"], 0x40)
        self.assertEqual(offsets["anim_offset"], 0x50)
        self.assertEqual(offsets["file_offset"], 0)
        self.assertEqual(offsets["end_offset"], 0x54)

    def test_stage_file_offsets_use_the_configured_table_offset(self):
        with TemporaryDirectory() as temp_dir:
            Path(temp_dir, "effect.bin").write_bytes(_effect_binary())

            offsets = StageProcessor._model_offsets(
                temp_dir, "effect", None, "0044")

        self.assertEqual(offsets["anim_offset"], 0x50)

    def test_invalid_optional_footer_does_not_block_file_offsets(self):
        with TemporaryDirectory() as temp_dir:
            output = Path(temp_dir)
            (output / "effect.bin").write_bytes(_effect_binary())
            (output / "hitbox.bin").write_bytes(bytes(0x20))
            config = {
                "files": [
                    ["effect", "0044", "3FFFC", {"footer": "hitbox"}],
                ],
            }

            self.assertTrue(generate_character_file_offsets(
                config, temp_dir, {}, []))
            generated = (output / "file_offsets.asm").read_text(encoding="utf-8")

        self.assertIn("constant gfx_offset(0x40)", generated)
        self.assertNotIn("constant footer_dobjdesc", generated)

    def test_generates_scoped_offsets_for_all_files_and_merged_members(self):
        with TemporaryDirectory() as temp_dir:
            output = Path(temp_dir)
            for name in ("effect", "first", "second"):
                (output / f"{name}.bin").write_bytes(_effect_binary())
            (output / "appended.bin").write_bytes(b"plain file")
            merged = bytearray((output / "first.bin").read_bytes()
                               + (output / "second.bin").read_bytes())
            for field, target in ((0x54, 0xC4), (0xC4, 0xD0), (0xD0, 0xD4)):
                merged[field:field + 2] = (target // 4).to_bytes(2, "big")
            (output / "merged_file_1.bin").write_bytes(merged)
            config = {
                "files": [
                    ["effect", "0044", "3FFFC"],
                    [
                        ["first", "0044", "3FFFC"],
                        ["second", "0044", "3FFFC"],
                    ],
                ],
                "append_files": [["appended", "3FFFC", "3FFFC"]],
            }

            self.assertTrue(generate_character_file_offsets(
                config,
                temp_dir,
                {},
                ["constant MERGED_FILESTART_7_0(0x0)"],
            ))
            generated = (output / "file_offsets.asm").read_text(encoding="utf-8")

            self.assertIn("scope EFFECT {", generated)
            self.assertIn("scope APPENDED {", generated)
            self.assertIn("scope MERGED_FILE_7 {", generated)
            self.assertIn("scope MERGED_FILE_7_1_SECOND {", generated)
            self.assertIn("constant file_size(0x100)", generated)
            self.assertIn("constant gfx_offset(0xC0)", generated)
            self.assertIn("constant anim_offset(0xD0)", generated)
            self.assertIn("constant MERGED_FILESTART_7_0(0x0)", generated)

            (output / "effect.bin").write_bytes(
                _effect_binary(animation=0x60, end=0x64))
            generate_character_file_offsets(config, temp_dir, {}, [])
            regenerated = (output / "file_offsets.asm").read_text(encoding="utf-8")
            self.assertIn("constant gfx_offset(0x40)", regenerated)
            self.assertIn("constant anim_offset(0x60)", regenerated)
