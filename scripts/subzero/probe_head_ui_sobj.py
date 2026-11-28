"""UNEXECUTED own6874 native stock SObj prototype using selected temporary UI.

Real single-stock initializer and multi-stock field updater execute separately.
GC allocation, display registration,44-byte Sprite cloning and GPU drawing are
explicit ABI services. Extra five SObjs are declared display-unit setup, not a
claimed native multi-interface initializer or screen scheduler execution.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
from tests.blitz_mips import CompiledRom, Mips, symbols
from smashremix_extra.character import hud_icons as H

BASE = ROOT / 'artifacts/subzero/presentation-next-20261127'
CAPTURE = ROOT / 'artifacts/subzero/builds/20261127-225356-018341'
QUAL = 'f073dfa57d010442a9f9d431220f70d19a1c40272ff202aa78c043d24256ff00'
DERIVED = 'fb7ab7d221122c01a4ac5d1b140358b6d219de27a29886ff41b4edbc245b5e32'
REVIEW = '5510d80cd64876a925d9bff9a48d7f9e0df646166a02a81dbaa8187f19547c15'
PRIMARY = '6fa41c3a2eafd1bb044654857641d6853e20d71c5772ae6805e5cf7193100436'
# Primary https://raw.githubusercontent.com/VetriTheRetri/ssb-decomp-re/main/src/if/ifcommon.c
# These complete own-ROM text witnesses are not a new broad memory mapping.
TEXT = ((0x8010FFA8, 0x80110138, '024f9d55dcbcca403ff09ce7990e816d106098365b4ba3c22e8c7ea11f09a10b'),
        (0x8010F878, 0x8010FD2C, 'f303f507d36432e456d9184bd4a397ac5e9ba6e4ee699309c02993e27cf5ea4a'))
MAIN, MODEL = 0x82000000, 0x82100000
GOBJ, FIGHTER, FP = 0x81700000, 0x81700200, 0x81701000
BATTLE, SOBJS = 0x81703000, 0x81710000
INTERFACE, COUNTS, STOCK_GOBJS = 0x80131580, 0x801317CC, 0x801317D0


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def relocate(raw, head, base):
    data = bytearray(raw)
    for field in H._chain(raw, head):
        struct.pack_into('>I', data, field, base + H._target(raw, field))
    return data


class StockProbe:
    def __init__(self, build, selected, profile, req):
        self.build, self.selected, self.profile = build, selected, profile
        self.rom, self.labels = CompiledRom(build['captured_rom']), symbols(build['symbols'])
        self.raw_main = (BASE / 'head-ui-derived-v1/three-quarter/stock-codec-main.bin').read_bytes()
        self.raw_model = (BASE / 'head-ui-derived-v1/three-quarter/stock-codec-character.bin').read_bytes()
        stock = selected['native_stock']
        if hashlib.sha256(self.raw_main).hexdigest() != stock['codec_Main_sha256'] or hashlib.sha256(self.raw_model).hexdigest() != stock['codec_model_sha256']:
            raise ValueError('Actual selected closed stock-codec buffers changed')
        self.main = relocate(self.raw_main, profile['donor']['main']['table_head'], MAIN)
        self.model = relocate(self.raw_model, profile['donor']['character']['table_head'], MODEL)
        entries = [line.strip() for line in req if line.strip() and not line.startswith('END OF')]
        fields = H._chain(self.raw_main, profile['donor']['main']['resource_head'])
        if len(entries) != len(fields):
            raise ValueError('Actual own temporary Main/reqlist pairing differs')
        for field, entry in zip(fields, entries):
            struct.pack_into('>I', self.main, field,
                MODEL + H._target(self.raw_main, field) if entry == '${CHARACTER}' else 0xDEAD0000 + field)
        self.attr = MAIN + profile['engine']['attribute_offset']
        self.sprites = MAIN + stock['actual_FTSprites']
        self.sprite = MODEL + stock['actual_stock_sprite']
        self.luts = stock['actual_six_palette_offsets']
        if int.from_bytes(self.main[profile['engine']['attribute_offset'] + 0x340:profile['engine']['attribute_offset'] + 0x344], 'big') != self.sprites:
            raise ValueError('Actual own FTSprites internal relocation differs')
        if int.from_bytes(self.main[stock['actual_FTSprites']:stock['actual_FTSprites'] + 4], 'big') != self.sprite:
            raise ValueError('Actual own stock external relocation differs')
        for lo, hi, expected in TEXT:
            if hashlib.sha256(self.rom.block(lo, hi - lo)).hexdigest() != expected:
                raise ValueError('Actual own native stock function text changed')
        if self.rom.fighter_id(self.labels['Character.SUBZERO_character_struct']) != int(build['fighter_id'], 16):
            raise ValueError('Actual own native fighter ID differs')
        self.get_falls = self.labels['TagTeam.show_all_icons_._get_falls']
        self.set_icon = self.labels['TagTeam.show_all_icons_._set_icon']
        for pc, expected in ((0x8010F8B0, 0x0C000000 | ((self.get_falls >> 2) & 0x3FFFFFF)),
                             (0x8010F990, 0x0C000000 | ((self.set_icon >> 2) & 0x3FFFFFF)),
                             (0x80110004, 0x0C00265A), (0x80110040, 0x0C00277D), (0x80110058, 0x0C0333F7), (0x8010FD10, 0x0C0333C0)):
            if self.rom.word(pc) != expected:
                raise ValueError('Exact native constructor/hook/service caller changed')
        self.last = None

    def fixture(self, port, costume, count):
        c = Mips(self.rom)
        c.map(MAIN, self.main)
        c.map(MODEL, self.model)
        c.map(GOBJ, bytes(0x88))
        c.map(FIGHTER, bytes(0x88))
        c.map(FP + 0x10, bytes([costume]))
        c.map(FP + 0x9C8, self.attr.to_bytes(4, 'big'))
        c.map(BATTLE, bytes(0x1F0))
        c.map(INTERFACE, bytes(16))
        c.map(COUNTS, bytes([0x7F]) * 4)
        c.map(STOCK_GOBJS, bytes(16))
        c.map(0x800A50E8, BATTLE.to_bytes(4, 'big'))
        c.write(INTERFACE + 8, 0x8012EC38)
        c.write(INTERFACE + 0xC, 210, 2)
        c.write(FIGHTER + 0x84, FP)
        c.write(BATTLE + port * 0x74 + 0x78, FIGHTER)
        c.write(BATTLE + port * 0x74 + 0x2B, count - 1, 1)
        c.write(BATTLE + port * 0x74 + 0x28, port, 1)
        for index in range(6):
            c.map(SOBJS + index * 0x100, bytes(0x6C))
        toggle = self.labels['VsRemixMenu.vs_mode_flag']
        c.map(toggle, self.rom.block(toggle, 4))
        c.write(toggle, 0)
        c.services, c.hooks = [], []

        def make_gobj(cpu):
            if (cpu.r[4], cpu.r[5], cpu.r[6], cpu.r[7], cpu.r[31]) != (0x3F8, 0, 0xB, 0x80000000, 0x8011000C):
                raise ValueError('Unexpected reached native interface-GObj allocation ABI')
            cpu.write(GOBJ, 0x3F8)
            cpu.r[2] = GOBJ
            cpu.services.append(dict(service='GObj allocation', caller=hex(cpu.r[31])))

        def register(cpu):
            if (cpu.r[4], cpu.r[5], cpu.r[6], cpu.r[7], cpu.r[31], cpu.read(cpu.r[29] + 0x10)) != (GOBJ, 0x8010FF24, 23, 0x80000000, 0x80110048, 0xFFFFFFFF):
                raise ValueError('Unexpected native display-registration ABI')
            cpu.services.append(dict(service='display callback registration', callback='0x8010FF24'))

        def clone(cpu):
            if (cpu.r[4], cpu.r[5], cpu.r[31]) != (GOBJ, self.sprite, 0x80110060):
                raise ValueError('Unexpected actual own Sprite/SObj-clone ABI')
            region, offset = cpu.region(SOBJS + 0x10, 0x44)
            start = self.selected['native_stock']['actual_stock_sprite']
            region[offset:offset + 0x44] = self.model[start:start + 0x44]
            cpu.write(GOBJ + 0x74, SOBJS)
            cpu.r[2] = SOBJS
            cpu.services.append(dict(service='44-byte native Sprite clone/GC SObj allocation', actual_own_sprite=hex(self.sprite)))

        def draw(cpu):
            if (cpu.r[4], cpu.r[31]) != (GOBJ, 0x8010FD18):
                raise ValueError('Unexpected native multi-stock GPU IO caller')
            cpu.services.append(dict(service='GPU draw IO', caller=hex(cpu.r[31])))

        c.traps.update({0x80009968: make_gobj, 0x80009DF4: register, 0x800CCFDC: clone, 0x800CCF00: draw})
        ordinary = c.ordinary

        def traced(pc):
            if pc in (self.get_falls, self.set_icon):
                c.hooks.append(pc)
            return ordinary(pc)
        c.ordinary = traced
        self.last = c
        return c

    def stock(self, port, costume, count):
        c = self.fixture(port, costume, count)
        c.run(0x8010FFA8, a0=port, limit=30000)
        if len(c.services) != 3 or c.read(STOCK_GOBJS + port * 4) != GOBJ or c.read(GOBJ + 0x84) != port or c.read(SOBJS + 0x30) != MODEL + self.luts[costume]:
            raise ValueError('Actual single-stock initializer/SObj/costume pointer stores missing')
        # Explicit direct multi-display unit setup, not native multi-interface
        # construction or an actual single->multi mode transition.
        for index in range(6):
            c.write(SOBJS + index * 0x100 + 8, SOBJS + (index + 1) * 0x100 if index < 5 else 0)
        c.run(0x8010F878, a0=GOBJ, limit=30000)
        if len(c.services) != 4 or c.hooks.count(self.get_falls) != 1 or c.hooks.count(self.set_icon) != count or c.read(COUNTS + port, 1) != count:
            raise ValueError('Actual native stock count/cache/TagTeam/GPU boundary proof missing')
        xbase = struct.unpack('>i', self.rom.block(0x8012EC38 + port * 4, 4))[0]
        xoff = struct.unpack('>i', self.rom.block(0x8012EC88 + port * 4, 4))[0]
        scale = list(struct.unpack_from('>ff', self.raw_model, self.selected['native_stock']['actual_stock_sprite'] + 8))
        shown = []
        for index in range(6):
            node, visible = SOBJS + index * 0x100, index < count
            if bool(c.read(node + 0x24, 2) & 4) == visible:
                raise ValueError('Actual native hidden/shown stock SObj flags differ')
            if visible:
                actual_scale = [c.float_at(node + 0x18), c.float_at(node + 0x1C)]
                dimensions = [c.read(node + 0x14, 2), c.read(node + 0x16, 2)]
                if dimensions != [8, 10] or actual_scale != scale or scale != [1., 1.] or c.read(node + 0x30) != MODEL + self.luts[costume] or [c.float_at(node + 0x58), c.float_at(node + 0x5C)] != [float(xbase + xoff + index * 10 - 4), 185.]:
                    raise ValueError('Actual own width/height/scale/LUT/native position differs')
                shown.append(dict(index=index, actual_dimensions=dimensions, actual_scale=actual_scale, palette_pointer=hex(c.read(node + 0x30))))
        return dict(port=port, costume=costume, stock_count=count, actual_native_constructor_executed=True,
            constructor='actual single-stock initializer8010FFA8; allocation/clone CPU services',
            display='direct actual multi-stock field unit8010F878, five extra declared SObj records',
            actual_SObj_dimensions=[8, 10], actual_native_SObj_scale=scale,
            actual_compiled_own_palette_pointer_verified=False, actual_temporary_own_palette_pointer_verified=True,
            shown=shown, hidden_count=6 - count, service_calls=c.services,
            actual_screen_mode_or_scheduler_transition_claimed=False)

    def null(self, which):
        c = self.fixture(0, 0, 1)
        c.write(self.attr + 0x340 if which == 'sprites' else self.sprites, 0)
        c.run(0x8010FFA8, a0=0, limit=30000)
        if c.services or c.read(STOCK_GOBJS) != 0:
            raise ValueError('Actual native initializer NULL guard reached allocation/clone')
        return dict(control=which, actual_native_NULL_guard=True, native_constructor_calls=0)


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole lease only')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    output = args.output_dir.resolve()
    if output.parent != BASE or not output.name.startswith('native-head-UI-') or output.exists():
        raise ValueError('Fresh ignored native-head-UI-* output only')
    output.mkdir()
    result = dict(pass_all=False, stock_rows=[], NULL_controls=[], temporary_resources_only=True,
        actual_UI_GPU_verified=False, actual_fresh_UI_File_or_CSS_binding_claimed=False)
    probe = None

    def save():
        (output / 'native-head-UI-draw.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    try:
        if sha(CAPTURE / 'taunt-qualification.json') != QUAL or sha(BASE / 'head-ui-derived-v1/derived-native-UI.json') != DERIVED or sha(BASE / 'head-ui-derived-v1/root-selected-native-UI-review-v1.json') != REVIEW or sha(BASE / 'native-head-UI-source-v1/ifcommon.c') != PRIMARY:
            raise ValueError('Exact own113/selected/source-primary evidence required')
        build = read(CAPTURE / 'build.json')
        if sha(build['captured_rom']) != build['rom_sha256'] or sha(build['symbols']) != build['symbols_sha256'] or not build['taunt_qualified_offline']:
            raise ValueError('Actual own qualified113 ROM/symbols required')
        ready_path = BASE / 'menu-source-readiness-v1.json'
        if sha(ready_path) != '84c016d3363ba9b08d28173909fc78483e8070fad6d210c5aa48f2faddb25047':
            raise ValueError('Exact sealed current87 subject required')
        before = read(ready_path)['current87_RAW']
        if len(before) != 87 or any(sha(ROOT / 'extra_characters/SubZero' / name) != value for name, value in before.items()):
            raise ValueError('Current qualified87 changed')
        derived = read(BASE / 'head-ui-derived-v1/derived-native-UI.json')
        selected = next(row for row in derived['records'] if row['view_label'] == 'three-quarter')
        if selected['stock_sha256'] != '6fc345402de8754f6b9f6f6fb011676daacf9786a197f5eb91963c363182169e' or sha(selected['stock']) != selected['stock_sha256']:
            raise ValueError('Exact selected heavily reduced actual-source stock required')
        profile = read(CAPTURE / 'source-inputs/profile.json')
        req = (BASE / 'head-ui-derived-v1/three-quarter/stock-codec-main_reqlist.txt').read_text(encoding='utf-8').splitlines(keepends=True)
        source_req = (CAPTURE / 'source-inputs/main_reqlist.txt').read_text(encoding='utf-8').splitlines(keepends=True)
        source_main = (CAPTURE / 'source-inputs/main.bin').read_bytes()
        icons = H.HudIcons(source_main, profile['donor']['main']['table_head'], profile['donor']['main']['resource_head'], source_req)
        if not icons.ok or req != H.insert_reqlist_entry(icons, source_req):
            raise ValueError('Actual selected temporary reqlist must be the exact own source insert')
        probe = StockProbe(build, selected, profile, req)
        for port in range(4):
            for costume in range(6):
                for count in (1, 3, 6):
                    result['stock_rows'].append(probe.stock(port, costume, count))
                    save()
        result['NULL_controls'] = [probe.null(name) for name in ('sprites', 'stock_sprite')]
        if len(result['stock_rows']) != 72 or any(sha(ROOT / 'extra_characters/SubZero' / name) != value for name, value in before.items()):
            raise ValueError('Complete actual72/source87 preservation required')
        result.update(pass_all=True, actual_native_sprite_construction_executed=True,
            actual_native_single_stock_initializers=72, actual_direct_multi_stock_field_updates=72,
            canonical87_RAW_unchanged=True, all54_source_and_native_inputs_unchanged=True,
            helper_sha256=sha(__file__), primary_source_sha256=PRIMARY,
            source_qualification_sha256=QUAL, selected_native_UI_review_sha256=REVIEW,
            derived_UI_sha256=DERIVED, rom_sha256=build['rom_sha256'], symbols_sha256=build['symbols_sha256'],
            selected_actual_stock_sha256=selected['stock_sha256'], selected_native_eye_detail_or_six_colorways_claimed=False,
            actual_native_functions=[dict(start=hex(lo), end=hex(hi), sha256=pin) for lo, hi, pin in TEXT],
            boundaries=['Selected temporary Main/model/LUT resource substitution, relocations and match/player/UI setup declared; actual source87/ROM stay unchanged',
                'Actual single-stock initializer executes; GC GObj allocation, display registration and44-byte Sprite clone are exact-caller services',
                'Direct native multi-stock field bank uses five additional initialized SObj records; no real mode transition/multi-interface constructor/screen scheduler claim',
                'Native TagTeam, count cache, hidden/shown, width/height/scale/LUT/positions and two actual initializer NULL paths execute',
                'GPU output, fresh candidate File/CSS pointers, live device and manual gameplay remain pending'])
        save()
        print(json.dumps(dict(pass_all=True, stock_rows=72, NULL_controls=2)), flush=True)
    except BaseException:
        result.update(error=traceback.format_exc(), actual_failure_context=None if probe is None or probe.last is None else dict(pc=hex(probe.last.pc), ra=hex(probe.last.r[31]), args=[hex(v) for v in probe.last.r[4:8]]))
        save()
        raise


if __name__ == '__main__':
    main()
