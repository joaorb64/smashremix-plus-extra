"""Compile real recolor dispatch snippets with and without the optional fighter."""
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
import unittest

from smashremix_extra.smashremix.charenvcolor import (
    omit_unselected_gengar_hooks, omit_unselected_gengar_integrations,
)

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

    def test_all_pinned_integrations_are_handled_and_selected_files_unchanged(self):
        sources = {path.relative_to(ROOT/'smashremix/src'): path.read_bytes()
                   for path in (ROOT/'smashremix/src').rglob('*.asm')
                   if b'Character.id.GENGAR' in path.read_bytes()}
        with tempfile.TemporaryDirectory() as directory:
            temporary = Path(directory)
            for relative, data in sources.items():
                path = temporary / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                text = data.decode('utf-8').replace('\r\n', '\n')
                if relative.as_posix() == 'CharEnvColor.asm':
                    text = omit_unselected_gengar_hooks(text, ['Scorpion'])
                path.write_text(text, encoding='utf-8')
            snapshots = {p: p.read_bytes() for p in temporary.rglob('*.asm')}
            self.assertEqual(omit_unselected_gengar_integrations(temporary, ['Gengar']), [])
            self.assertEqual({p: p.read_bytes() for p in snapshots}, snapshots)
            omit_unselected_gengar_integrations(temporary, ['Scorpion'])
            for path in snapshots:
                generated = path.read_text(encoding='utf-8')
                self.assertNotIn('Character.id.GENGAR', generated)
                self.assertFalse(any('Gengar.' in line.split('//', 1)[0]
                                     for line in generated.splitlines()))
            self.assertEqual(omit_unselected_gengar_integrations(temporary, ['SubZero']), [])

    def test_disabled_selector_keeps_native_patch_instruction_positions(self):
        source = 'lli at, Character.id.MTWO\nbeq t1, at, pc() + 12\nlli at, Character.id.GENGAR\nbne t1, at, end\nnop\nend:\nnop\n'
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            path = directory/'selectors.asm'
            path.write_text(source)
            omit_unselected_gengar_integrations(directory, ['Scorpion'])
            disabled = path.read_text()
            shutil.copyfile(ROOT/'smashremix/assembler/N64.inc', directory/'N64.inc')
            compiled = []
            for index, body in enumerate((source, disabled)):
                fixture = directory/f'variant{index}.asm'
                binary = directory/f'variant{index}.bin'
                fixture.write_text('arch n64.cpu\nendian msb\ninclude "N64.inc"\n'
                    'origin 0\nbase 0x80400000\n'
                    'scope Character {\n scope id {\n constant MTWO(0x10)\n constant GENGAR(0x4D)\n }\n}\n'
                    + body, encoding='utf-8')
                result = subprocess.run([str(ROOT/'smashremix/assembler/bass.exe'),
                    '-o', str(binary), str(fixture)], capture_output=True, text=True, timeout=20)
                self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
                data = binary.read_bytes()
                compiled.append(struct.unpack('>'+'I'*(len(data)//4), data))
            original, omitted = compiled
            self.assertEqual(original[:2], omitted[:2])
            self.assertEqual(original[3:], omitted[3:])
            self.assertEqual(original[2] >> 16, omitted[2] >> 16)
            self.assertEqual((original[2] & 0xFFFF, omitted[2] & 0xFFFF), (0x4D, 0xFFFF))
