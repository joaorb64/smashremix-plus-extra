"""Exercise actual CSS File loading/caching; actor inputs are an explicit fixture boundary."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'tests')]
from tests.blitz_mips import symbols
from tests.test_css_preview_runtime import CssRom
from tests.css_native_files import NativePreviewFiles


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('capture', 'output'):
        p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Sole shared lease and fresh output required')
    build = json.loads((a.capture/'build.json').read_bytes())
    rom = CssRom(a.capture/'ssb64asm_extra.z64')
    if hashlib.sha256(rom.data).hexdigest() != build['rom_sha256']:
        raise ValueError('Exact immutable ROM required')
    labels = symbols(a.capture/'symbols.log')
    own = rom.fighter_id(labels['Character.BOMBERMAN_character_struct'])
    report = dict(schema='bomberman-native-CSS-File-cache-budget-v1', passed=False,
        rom_sha256=build['rom_sha256'], rows=[], actor_or_scene_startup_or_GPU_or_gameplay_accepted=False,
        boundaries=['ROM DMA', 'VPK decompression', 'particle registration', 'explicit kind/port descriptor input, no graphics actor'])
    def save():
        a.output.parent.mkdir(parents=True, exist_ok=True)
        a.output.write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    try:
        for screen in (0x10, 0x11, 0x14):
            f = NativePreviewFiles(rom, labels, screen)
            f.initialize()
            q = f.cpu
            cached_count = q.read(0x800D62F8)
            dk = f.load(2, 1)
            main = f.load(own, 0)
            data = q.read(0x80116E10+own*4)
            model = q.read(q.read(data+0x34))
            q.run(labels['CharacterSelect.get_heap_slot_for_char_id_'], a0=own, limit=30000)
            slot = q.r[2]
            if slot not in range(6):
                raise ValueError('Actual Bomberman CSS heap slot absent')
            hp = q.read(labels['CharacterSelect.dynamic_css.heap_slot_0']+slot*16)
            floor, ceiling, used = [q.read(hp+off) for off in (4, 8, 12)]
            if not floor <= main < ceiling or not floor <= model < ceiling or used > ceiling:
                raise ValueError('Actual native CSS model/root exceeds its allocated slot')
            before = (main, model, used, q.read(0x800D62F8), len(f.dma_reads), len(f.decompressions))
            for costume in (0, 4, 0):
                # Native dynamic File loader does not accept costume; these
                # repeat the same kind across the separately tested material sequence.
                f.load(own, 0)
                now = (f.main(own), q.read(q.read(data+0x34)), q.read(hp+12), q.read(0x800D62F8), len(f.dma_reads), len(f.decompressions))
                if now != before or f.main(2) != dk:
                    raise ValueError('Repeated same-kind CSS loading duplicated/evicted residency')
            if q.read(0x800D62F8) != cached_count or q.read(labels['CharacterSelect.dynamic_css.alt_heap_pointer']):
                raise ValueError('CSS temporary cache/heap scope was not restored')
            report['rows'].append(dict(screen=hex(screen), slot=slot, Main=hex(main), model=hex(model),
                heap_floor=hex(floor), heap_ceiling=hex(ceiling), heap_used_end=hex(used),
                used_bytes=used-floor, capacity=ceiling-floor, remaining_bytes=ceiling-used,
                persistent_status_count=cached_count, same_kind_reloads_no_allocation_or_IO=True,
                dk_retained=True, costumes_tested_in_material_fixture_separately=True))
            save()
        report['passed'] = True
        save()
        print(json.dumps(report), flush=True)
    except BaseException:
        report['exception'] = traceback.format_exc()
        save()
        raise


if __name__ == '__main__':
    main()
