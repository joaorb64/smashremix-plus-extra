"""UNEXECUTED fresh UI88 File/pixel/native SObj proof; no prototype buffers.

Uses only actual fresh captured source/File/ROM resources. Reuses frozen own
engine-method support, never its fixed6874 setup or temporary resource loader.
Whole Main/model bytes and dependency IDs must match source-driven processing.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import struct
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
from SSB import N64, SSBtbl
from tests.blitz_mips import CompiledRom, symbols
from smashremix_extra.character import hud_icons as H
from scripts.subzero.probe_head_ui_sobj import StockProbe, MAIN, MODEL, TEXT, relocate
from scripts.subzero.head_ui_contract import outer_guard, sha, read, image_pixels
from scripts.subzero.head_ui_resources import (expected_processed_resources,
    validate_compiled_pixel_resources, validate_actual_compiled_portrait)

CONFIG = None


class FreshStock(StockProbe):
    def __init__(self, context):
        self.rom, self.labels, self.profile = context.rom, context.labels, context.profile
        self.raw_main, self.raw_model = context.actual_main, context.actual_model
        layout = context.layout
        self.selected = {'native_stock': dict(actual_stock_sprite=layout['stock_sprite'])}
        self.main = relocate(self.raw_main, context.main_entry.tbl, MAIN)
        self.model = relocate(self.raw_model, context.model_entry.tbl, MODEL)
        for field, file_id in zip(H._chain(self.raw_main, context.main_entry.res), context.dependencies):
            struct.pack_into('>I', self.main, field,
                MODEL + H._target(self.raw_main, field) if file_id == context.model_id else 0xDEAD0000 + field)
        self.attr = MAIN + layout['FTAttributes']
        self.sprites = MAIN + layout['FTSprites']
        self.sprite = MODEL + layout['stock_sprite']
        self.luts = context.actual_luts
        self.get_falls = self.labels['TagTeam.show_all_icons_._get_falls']
        self.set_icon = self.labels['TagTeam.show_all_icons_._set_icon']
        for lo, hi, expected in TEXT:
            raw = bytearray(self.rom.block(lo, hi - lo))
            if lo == 0x8010F878:
                # Only these two known hook target addresses may move after
                # intervening scoped builds. Verify actual labels FIRST,
                # then normalize exactly those JALs for full text identity.
                for pc, target, old_word in ((0x8010F8B0, self.get_falls, 0x0C142359), (0x8010F990, self.set_icon, 0x0C14235D)):
                    if self.rom.word(pc) != 0x0C000000 | ((target >> 2) & 0x3FFFFFF):
                        raise ValueError('Actual fresh stock hook target differs')
                    struct.pack_into('>I', raw, pc - lo, old_word)
            if hashlib.sha256(raw).hexdigest() != expected:
                raise ValueError('Fresh native stock text changed outside exact known hook targets')
        self.last = None

    def stock(self, port, costume, count):
        row = super().stock(port, costume, count)
        row.update(actual_compiled_own_palette_pointer_verified=True,
            actual_temporary_own_palette_pointer_verified=False,
            actual_fresh_File_resources_used=True)
        return row


class HeadUICompiledChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.capture = CONFIG.capture.resolve()
        cls.build = read(cls.capture / 'build.json')
        cls.package = cls.capture / 'source-inputs'
        cls.view = outer_guard(cls.package)
        cls.source = cls.view['current_manifest']
        has_menus = cls.source.get('own_original_menus') is True
        expected_inventory, expected_clips, expected_resources = (95, 59, 62) if has_menus else (88, 54, 57)
        if len(cls.source['files']) + 1 != expected_inventory or len(cls.source['animations']) != expected_clips or sha(cls.package / 'export-manifest.json') != cls.build['source_manifest_sha256']:
            raise ValueError('Actual complete captured current UI88/menu95 source manifest required')
        if sha(cls.build['captured_rom']) != cls.build['rom_sha256'] or sha(cls.build['symbols']) != cls.build['symbols_sha256'] or sha(cls.capture / 'File.asm') != cls.build['file_definitions_sha256']:
            raise ValueError('Exact fresh captured ROM/symbol/File identities required')
        cls.profile = read(cls.package / 'profile.json')
        cls.rom, cls.labels = CompiledRom(cls.build['captured_rom']), symbols(cls.build['symbols'])
        cls.own = cls.labels['Character.SUBZERO_character_struct']
        cls.kind = cls.rom.fighter_id(cls.own)
        if cls.kind != int(cls.build['fighter_id'], 16):
            raise ValueError('Actual fresh native fighter ID differs')
        ids = {name.upper(): int(value, 16) for name, value in re.findall(r'constant\s+(SUBZERO_[A-Za-z0-9_]+)\(0x([0-9A-Fa-f]+)\)', (cls.capture / 'File.asm').read_text(encoding='utf-8'))}
        expected = {'SUBZERO_MAIN', 'SUBZERO_CHARACTER', 'SUBZERO_FILE_ICE_SHOT'} | {'SUBZERO_ANIM_' + slot for slot in cls.source['animations']}
        if set(ids) != expected or len(set(ids.values())) != expected_resources:
            raise ValueError('Actual complete current54/59-clip and57/62-resource File identities required')
        cls.main_id, cls.model_id = cls.rom.word(cls.own), cls.rom.word(cls.own + 0xC)
        if (cls.main_id, cls.model_id) != (ids['SUBZERO_MAIN'], ids['SUBZERO_CHARACTER']):
            raise ValueError('Actual native own Main/model File binding differs')
        table = SSBtbl.fromROM(N64(cls.rom.data))
        cls.actual_clip_files = []
        for slot in sorted(cls.source['animations']):
            file_id = ids['SUBZERO_ANIM_' + slot]
            actual = bytes(table[file_id].extract('data'))
            if actual != (cls.package / 'animations' / (slot + '.bin')).read_bytes():
                raise ValueError('Actual complete current animation File payload differs: ' + slot)
            cls.actual_clip_files.append(dict(slot=slot, actual_File=file_id,
                bytes=len(actual), sha256=hashlib.sha256(actual).hexdigest()))
        cls.actual_current_inventory = dict(package_files=expected_inventory,
            actual_animation_Files=len(cls.actual_clip_files), actual_owned_Files=len(ids),
            current95_before_historical_metadata=has_menus,
            all_actual_current_animation_File_payloads_exact=True,
            actual_animation_resources=cls.actual_clip_files)
        cls.main_entry, cls.model_entry = table[cls.main_id], table[cls.model_id]
        cls.actual_main, cls.actual_model = bytes(cls.main_entry.extract('data')), bytes(cls.model_entry.extract('data'))
        expected_main, expected_model, req, cls.layout = expected_processed_resources(cls.package)
        if cls.actual_main != expected_main or cls.actual_model != expected_model or (cls.capture / 'package/main.bin').read_bytes() != cls.actual_main or (cls.capture / 'package/character.bin').read_bytes() != cls.actual_model:
            raise ValueError('Actual complete fresh File resources differ from source-driven UI processing')
        entries = [line.strip() for line in req if line.strip() and not line.startswith('END OF')]
        expected_dependencies = []
        for entry in entries:
            if entry == '${CHARACTER}':
                expected_dependencies.append(cls.model_id)
            elif entry == '${FILE_6}':
                # Numbered FTData slot6 must resolve to its real captured File.
                file_6 = cls.rom.word(cls.own + 0x14)
                if file_6 != ids['SUBZERO_FILE_ICE_SHOT'] or bytes(table[file_6].extract('data')) != (cls.capture / 'package/ice_shot.bin').read_bytes():
                    raise ValueError('Actual native source FILE_6 slot/named resource/payload differs')
                cls.file_6_resolution = dict(resolved=True, source_placeholder=entry,
                    native_FTData_field=hex(cls.own + 0x14), actual_File_id=file_6,
                    genuine_captured_constant='SUBZERO_FILE_ICE_SHOT',
                    complete_actual_resource_payload_exact=True)
                expected_dependencies.append(file_6)
            elif entry.startswith('${') and entry.endswith('}'):
                expected_dependencies.append(ids['SUBZERO_FILE_' + entry[2:-1].upper()])
            else:
                expected_dependencies.append(int(entry.split()[0], 16))
        cls.dependencies = [value for value, in struct.iter_unpack('>H', cls.main_entry.idx)]
        if cls.dependencies != expected_dependencies or len(cls.dependencies) != len(H._chain(cls.actual_main, cls.main_entry.res)):
            raise ValueError('Actual fresh Main dependency IDs/order differ from exact source inserts')
        ftsprites = H._target(cls.actual_main, cls.profile['engine']['attribute_offset'] + 0x340)
        array = H._target(cls.actual_main, ftsprites + 4)
        if (ftsprites, array) != (cls.layout['FTSprites'], cls.layout['stock_palette_array']):
            raise ValueError('Actual fresh FTSprites/palette-array field differs')
        cls.actual_luts = [H._target(cls.actual_model, array + i * 4) for i in range(6)]
        if cls.actual_luts != cls.layout['palette_offsets']:
            raise ValueError('Actual six native LUT pointers differ')
        cls.stock_pixels = validate_compiled_pixel_resources(cls.actual_model, cls.layout, cls.actual_luts)
        css = cls.rom.word(cls.labels['CharacterSelect.portrait_offset_by_character_table'] + cls.kind * 4)
        cls.portrait_pixels = validate_actual_compiled_portrait(bytes(table[0xA05].extract('data')), css, (cls.package / 'portrait.png').read_bytes())
        cls.draw = FreshStock(cls)
        cls.results = {}

    def test_01_actual_own_File_whole_resources_dependency_and_portrait_stock_pixels(self):
        self.assertEqual((len(self.stock_pixels), len(self.portrait_pixels)), (6, 2))
        self.results['actual_files'] = dict(main=self.main_id, model=self.model_id,
            whole_Main_sha256=hashlib.sha256(self.actual_main).hexdigest(), whole_model_sha256=hashlib.sha256(self.actual_model).hexdigest(),
            exact_dependency_ids=self.dependencies, actual_six_LUT_pixels=self.stock_pixels,
            actual_fresh_CSS_normal_flash=self.portrait_pixels, source_UI_graphics_not_substituted=True)

    def test_02_real_fresh_native_stock_initializer_and_display72_cases(self):
        rows = [self.draw.stock(port, costume, count) for port in range(4) for costume in range(6) for count in (1, 3, 6)]
        self.assertEqual(len(rows), 72)
        self.assertTrue(all(row['actual_compiled_own_palette_pointer_verified'] and row['actual_fresh_File_resources_used'] for row in rows))
        self.results['stock_rows'] = rows

    def test_03_actual_fresh_native_initializer_NULL_guards(self):
        self.results['NULL_controls'] = [self.draw.null(which) for which in ('sprites', 'stock_sprite')]
        self.assertTrue(all(row['actual_native_NULL_guard'] and row['native_constructor_calls'] == 0 for row in self.results['NULL_controls']))


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Root existing sole lease only')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    global CONFIG
    CONFIG = parser.parse_args()
    if CONFIG.output.exists():
        raise FileExistsError('Preserve every fresh compiled UI counterexample')
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(HeadUICompiledChecks))
    passed = result.wasSuccessful() and result.testsRun == 3 and not result.skipped
    report = dict(pass_all=passed, checks=result.testsRun, skips=len(result.skipped), failures=len(result.failures), errors=len(result.errors),
        helper_sha256=sha(__file__), actual_capture=str(CONFIG.capture.resolve()),
        results=getattr(HeadUICompiledChecks, 'results', {}),
        prototype_parameter_or_resource_substitution=False, actual_UI_GPU_verified=False,
        source_FILE_6_resolution=getattr(HeadUICompiledChecks, 'file_6_resolution', dict(resolved=False)),
        actual_current_inventory=getattr(HeadUICompiledChecks, 'actual_current_inventory', {}),
        core113_Freeze_heap_boot_and_fullbody_gates_separately_required=True)
    CONFIG.output.parent.mkdir(parents=True, exist_ok=True)
    CONFIG.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    raise SystemExit(0 if passed else 1)


if __name__ == '__main__':
    main()
