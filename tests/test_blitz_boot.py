"""Synthetic compiled boot fixtures; no copyrighted ROM or emulator required."""
from __future__ import annotations

import hashlib
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from SSB import N64
from scripts.blitz import boot_check


class BlitzBootTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Sparse ROM with a literal, independently specified native instruction
        # sequence, plus a synthetic bootcode trust anchor. It is not an SSB ROM.
        cls.prefix = bytearray(0x101000)
        cls.prefix[:4] = bytes.fromhex("80371240")
        struct.pack_into(">I", cls.prefix, 8, 0x80100400)
        cls.prefix[0x3E] = 0x45
        cls.prefix[0x1038:0x1058] = bytes.fromhex(
            "0c000b28 24060100 3c0402c0 3c058040 "
            "0c000b28 3c06001b 0811c0da 00000000")
        cls.prefix[0x1234:0x123C] = bytes.fromhex("0800010e 00000000")
        cls.crc = N64(cls.prefix).calccrc("6103")
        struct.pack_into(">2I", cls.prefix, 0x10, *cls.crc)
        cls.trust_hash = hashlib.sha256(cls.prefix[0x40:0x1000]).hexdigest()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)
        self.rom = self.folder / "synthetic.z64"
        with self.rom.open("wb") as stream:
            stream.write(self.prefix)
            stream.truncate(0x02DB0000)
            stream.seek(0x02DA6700)
            stream.write(struct.pack(">I", 0x805A6704))
        self.symbols = self.folder / "symbols.log"
        self.symbols.write_text("80470368 Boot.load_\n805a6700 custom_heap_address\n805a6704 custom_heap\n")
        anchor = patch.object(boot_check, "BOOTCODE_SHA256", self.trust_hash)
        anchor.start()
        self.addCleanup(anchor.stop)

    def change(self, offset, data):
        with self.rom.open("r+b") as stream:
            stream.seek(offset)
            stream.write(data)

    def test_compiled_loader_and_exact_crc_pass(self):
        result = boot_check.audit(self.rom, self.symbols)
        self.assertTrue(result["offline_boot_checks_passed"])
        self.assertFalse(result["live_boot_observed"])
        self.assertEqual(result["crc1"], f"{self.crc[0]:08X}")
        self.assertEqual(result["boot_dma"]["length"], 0x1B0000)
        self.assertEqual(result["boot_dma"]["custom_heap"], "0x805A6704")

    def test_changed_payload_rejects_stale_header_crc(self):
        self.change(0x90000, b"\x01\x23\x45\x67")
        with self.assertRaisesRegex(ValueError, "header CRC mismatch"):
            boot_check.audit(self.rom, self.symbols)

    def test_changed_header_crc_rejected(self):
        self.change(0x10, b"\x00\x00\x00\x00")
        with self.assertRaisesRegex(ValueError, "header CRC mismatch"):
            boot_check.audit(self.rom, self.symbols)

    def test_wrong_byte_order_rejected(self):
        self.change(0, bytes.fromhex("37804012"))
        with self.assertRaisesRegex(ValueError, "byte-swapped"):
            boot_check.audit(self.rom, self.symbols)

    def test_changed_bootcode_rejected(self):
        self.change(0x40, b"\xFF")
        with self.assertRaisesRegex(ValueError, "bootcode differs"):
            boot_check.audit(self.rom, self.symbols)

    def test_truncated_dma_source_rejected(self):
        with self.rom.open("r+b") as stream:
            stream.truncate(0x02DB0000 - 4)
        with self.assertRaisesRegex(ValueError, "complete boot DMA source"):
            boot_check.audit(self.rom, self.symbols)

    def test_heap_not_covered_by_compiled_dma_rejected(self):
        self.symbols.write_text("80470368 Boot.load_\n805b6700 custom_heap_address\n805b6704 custom_heap\n")
        with self.rom.open("r+b") as stream:
            stream.truncate(0x02DC0000)
        with self.assertRaisesRegex(ValueError, "DMA instructions do not match"):
            boot_check.audit(self.rom, self.symbols)

    def test_mismatched_compiled_heap_pointer_rejected(self):
        self.change(0x02DA6700, struct.pack(">I", 0x805A6604))
        with self.assertRaisesRegex(ValueError, "custom_heap pointer disagrees"):
            boot_check.audit(self.rom, self.symbols)

    def test_profile_uses_exact_crc_without_installing(self):
        report = dict(offline_boot_checks_passed=True, country="45",
                      crc1=f"{self.crc[0]:08X}", crc2=f"{self.crc[1]:08X}")
        target = boot_check.write_profile(report, self.folder / "profile")
        text = target.read_text()
        self.assertEqual(target.name, "Project64.rdb")
        self.assertTrue(text.startswith(f"[{self.crc[0]:08X}-{self.crc[1]:08X}-C:45]\n"))
        self.assertIn("RDRAM Size=8\nUse TLB=No", text)
        self.assertEqual(text.count("["), 1)


if __name__ == "__main__":
    unittest.main()
