"""Native presentation constraints and read-only audio metadata safety checks."""
from __future__ import annotations

from pathlib import Path
import struct
import sys
import tempfile
import unittest

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.blitz.inventory_audio import inventory_bank
from scripts.blitz.prepare_identity import NATIVE_SIZES, helmet_icon, native_rgba, prepare
from scripts.blitz.validate_rom import native_portrait
from smashremix_extra.image_appender import build_header, interleave, rgba5551


def minimal_bank():
    # One metadata record, its two-order/four-predictor book, then three tables.
    pointer = bytearray(220)
    pointer[:15] = b"N64 PtrTablesV2"
    struct.pack_into(">4I", pointer, 0x20, 1, 212, 216, 208)
    struct.pack_into(">IIBBHII", pointer, 48, 16, 9, 0, 0, 0, 0, 72)
    struct.pack_into(">II", pointer, 72, 2, 4)
    struct.pack_into(">I", pointer, 208, 48)
    wave = bytearray(25)
    wave[:15] = b"N64 WaveTables "
    return pointer, wave


class PresentationTests(unittest.TestCase):
    def test_native_palette_and_binary_alpha(self):
        image = Image.new("RGBA", (2, 1))
        image.putdata([(200, 70, 10, 127), (200, 70, 10, 128)])
        self.assertEqual(list(native_rgba(image).get_flattened_data()),
                         [(0, 0, 0, 0), (205, 65, 8, 255)])
        icon = helmet_icon()
        self.assertEqual(icon.size, (8, 10))
        self.assertLessEqual(len(icon.getcolors()), 16)
        self.assertEqual(set(icon.getchannel("A").get_flattened_data()), {0, 255})

    def test_complete_asset_generation_native_sizes_and_reproducibility(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            render = root/"portrait-render.png"
            image = Image.new("RGBA", (128, 128))
            ImageDraw.Draw(image).ellipse((8, 8, 120, 120), fill=(16, 28, 49, 255))
            image.save(render)
            reports = [prepare(render, root/f"package-{index}", root/f"output-{index}")
                       for index in range(2)]
            self.assertEqual(reports[0]["assets"], reports[1]["assets"])
            self.assertTrue(reports[0]['identity']['custom_costume_variants'])
            self.assertEqual(len(reports[0]['identity']['team_costumes']),4)
            package = root/"package-0"
            for name, size in NATIVE_SIZES.items():
                with Image.open(package/name) as output:
                    self.assertEqual(output.size, size, name)
            with Image.open(package/"nameplate_singleplayer.png") as single:
                self.assertEqual(single.height, 12)
                self.assertEqual(single.width % 8, 0)
                self.assertGreater(single.getextrema()[1], 240)
            with Image.open(package/"portrait.png") as portrait, Image.open(package/"portrait_flash.png") as flash:
                self.assertEqual(portrait.getchannel("A").tobytes(), flash.getchannel("A").tobytes())
                self.assertNotEqual(portrait.tobytes(), flash.tobytes())
            self.assertGreater(reports[0]["logo"]["bytes"], 0)

    def test_audio_inventory_accepts_valid_bounds(self):
        pointer, wave = minimal_bank()
        report = inventory_bank(pointer, wave)
        self.assertEqual(report["sample_count"], 1)
        self.assertEqual(report["samples"][0]["decoded_sample_capacity"], 16)
        self.assertIsNone(report["samples"][0]["sample_rate_hz"])

    def test_compiled_portrait_native_pixel_roundtrip(self):
        source = Image.new("RGBA", (32, 32))
        ImageDraw.Draw(source).ellipse((3, 2, 29, 30), fill=(24, 41, 66, 255))
        encoded = rgba5551(source.get_flattened_data())
        interleave(encoded, 32)
        bank = b"\xDF\0\0\0\0\0\0\0"+encoded
        header = len(bank)
        bank += build_header(32, 32, 2, header//4, (header+68)//4, b"\0\2")
        decoded, pixel_offset = native_portrait(bank, header+16)
        self.assertEqual(pixel_offset, 8)
        self.assertEqual(decoded.tobytes(), native_rgba(source).tobytes())
        with self.assertRaisesRegex(ValueError, "header escapes"):
            native_portrait(bank, len(bank)+32)

    def test_audio_inventory_rejects_invalid_wave_bounds_and_predictors(self):
        pointer, wave = minimal_bank()
        struct.pack_into(">I", pointer, 52, 18)
        with self.assertRaisesRegex(ValueError, "wave range"):
            inventory_bank(pointer, wave)
        pointer, wave = minimal_bank()
        wave[16] = 4
        with self.assertRaisesRegex(ValueError, "predictor/scale"):
            inventory_bank(pointer, wave)


if __name__ == "__main__":
    unittest.main()
