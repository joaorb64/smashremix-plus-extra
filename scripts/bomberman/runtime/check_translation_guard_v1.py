"""Execute the compiled ground-Z translation hook with null and real carriers."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT/'tests')]
from tests.blitz_mips import Mips, symbols, float_word, word_float
from tests.test_css_preview_runtime import CssRom


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--rom', type=Path, required=True)
    parser.add_argument('--symbols', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise ValueError('Existing heavy lease required')
    rom = CssRom(args.rom)
    labels = symbols(args.symbols)
    entry = labels['Command.translation_multiplier_.apply_ground_z_']
    end = labels['Command.translation_multiplier_.apply_ground_z_._end']
    if rom.word(end) >> 21 & 31 != 3 or rom.word(end) >> 26 != 4:
        raise ValueError('Ground-Z end no longer guards the null carrier')
    rows = []
    for null in (True, False):
        cpu = Mips(rom)
        fp, top, trans = 0x81000000, 0x81001000, 0x81002000
        cpu.map(0x81000000, bytes(0x30000))
        for name in ('Command.translation_multiplier_.multiplier_table', 'Size.multiplier_table'):
            address = labels[name]
            cpu.map(address, rom.block(address, 16))
            for port in range(4):
                cpu.float_at(address+port*4, 1.)
        cpu.r[29] = 0x81028000
        cpu.r[2] = fp
        cpu.r[3] = 0 if null else trans
        cpu.r[14] = top
        cpu.float_at(top+0x48, 1.)
        cpu.float_at(trans+0x24, 123.5)
        cpu.run(entry, stop_at=0x800D8C34)
        actual = word_float(cpu.f[4])
        expected = 0. if null else 123.5
        if actual != expected or word_float(cpu.f[10]) != 1.:
            raise ValueError('Compiled translation result differs')
        rows.append(dict(null_carrier=null, f4=actual, f10=word_float(cpu.f[10]),
            stack_restored=cpu.r[29] == 0x81028000))
    report = dict(schema='bomberman-compiled-ground-Z-null-carrier-guard-v1', passed=True,
        rom_sha256=hashlib.sha256(args.rom.read_bytes()).hexdigest(),
        symbols_sha256=hashlib.sha256(args.symbols.read_bytes()).hexdigest(), rows=rows,
        normal_nonnull_translation_preserved=True, no_null_0x24_read=True)
    args.output.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report, indent=2), flush=True)


if __name__ == '__main__':
    main()
