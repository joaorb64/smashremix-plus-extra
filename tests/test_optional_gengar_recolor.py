"""Compile real recolor dispatch snippets with and without the optional fighter."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from smashremix_extra.smashremix.charenvcolor import omit_unselected_gengar_hooks

ROOT = Path(__file__).resolve().parents[1]
CANONICAL = ROOT / 'smashremix/src/CharEnvColor.asm'


class OptionalGengarRecolorTests(unittest.TestCase):
    def test_selected_gengar_keeps_the_entire_canonical_source_exactly(self):
        source = CANONICAL.read_text()
        self.assertEqual(omit_unselected_gengar_hooks(source, ['Gengar', 'Scorpion']), source)

    def test_unselected_dispatch_compiles_without_a_gengar_id(self):
        source = CANONICAL.read_text()
        fixed = omit_unselected_gengar_hooks(source, ['SubZero'])
        self.assertEqual(omit_unselected_gengar_hooks(fixed, ['Scorpion']), fixed)
        for with_gengar in (False, True):
            text = source if with_gengar else fixed
            begin = text.index('        lli     t9, Character.id.MTWO')
            end = text.index('        lli     t9, Character.id.MARINA', begin)
            fix = text[begin:end]
            begin = text.index('        li      a1, custom_display_lists_struct_mewtwo', end)
            end = text.index('        li      a1, custom_display_lists_struct_marina', begin)
            clear = text[begin:end]
            optional = 'constant GENGAR(0x4D)' if with_gengar else ''
            fixture = f'''arch n64.cpu
endian msb
include "N64.inc"
origin 0
base 0x80400000
scope Character {{
 scope id {{
  constant MTWO(0x10)
  constant MARINA(0x11)
  {optional}
 }}
}}
constant custom_display_lists_struct_mewtwo(0x80500000)
{fix}
nop
_fix_mtwo:
nop
{clear}
_clear:
nop
'''
            with self.subTest(with_gengar=with_gengar), tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / 'fixture.asm'
                output = Path(directory) / 'fixture.bin'
                shutil.copyfile(ROOT / 'smashremix/assembler/N64.inc', Path(directory) / 'N64.inc')
                path.write_text(fixture)
                result = subprocess.run([str(ROOT / 'smashremix/assembler/bass.exe'),
                    '-o', str(output), str(path)], capture_output=True, text=True, timeout=20)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertGreater(output.stat().st_size, 0)

    def test_new_unrecognized_optional_reference_fails_before_assembly(self):
        with self.assertRaisesRegex(ValueError, 'Unrecognized Gengar'):
            omit_unselected_gengar_hooks('dw Character.id.GENGAR\n', ['Scorpion'])
