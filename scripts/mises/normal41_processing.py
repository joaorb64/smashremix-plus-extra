"""Exact existing Mises HUD/stock/palette and eight mute processing operands.

All19 resources remain in the reader. Only actual external relocation words
may be masked after rebuilding the source's real appender processing in memory.
"""
from pathlib import Path
import struct
import yaml

from scripts.mises import normal41_contract as C
from scripts.blitz_humanoid.profile import chain
from smashremix_extra.character import hud_icons


def expected(package, production=True, prerequisite_path=None):
    package = Path(package)
    record, _ = C.guard(package, prerequisite_path) if production else C.template(package)
    config, profile = yaml.safe_load((package / 'config.yaml').read_text()), C.read(package / 'profile.json')
    C.need(set(config['attributes']) == {'death_fgm', 'death_fgm_2', 'star_ko_fgm', 'damaged_fgm',
        'attack_sfx_1', 'attack_sfx_2', 'attack_sfx_3', 'heavy_lift_fgm'} and not config.get('extend_main_reqlist') and
        not config.get('hud') and not config.get('series_logo') and not config.get('kirby_hat'),
        'Exact original eight-mute-only/no-extra-geometry processing policy required')
    main, model = bytearray((package / 'main.bin').read_bytes()), bytearray((package / 'character.bin').read_bytes())
    C.need(C.digest(model) == C.MODEL and len(main) == 2000, 'Exact raw original model and own2000B Main required')
    offsets = config['offsets']
    reqlist = (package / 'main_reqlist.txt').read_text().splitlines(keepends=True)
    icons = hud_icons.HudIcons(bytes(main), int(offsets['main'][0], 16), int(offsets['main'][1], 16), reqlist)
    C.need(icons.ok, 'Actual original HUD metadata must remain usable: ' + str(icons.reason))
    char_head = int(offsets['character'][0], 16)
    if (package / 'hud.png').is_file():
        hud_icons.replace_emblem(icons, model, char_head, str(package / 'hud.png'))
    stock = hud_icons.stock_icon_paths(str(package), config['num_costumes'])
    palettes = hud_icons.replace_stock_icon(icons, model, char_head, stock) if stock else None
    luts = icons.luts
    if palettes is not None or config['num_costumes'] > len(icons.luts):
        array, luts = hud_icons.build_palette_array(icons, model, char_head, config['num_costumes'], palettes)
        reqlist = hud_icons.insert_reqlist_entry(icons, reqlist)
        hud_icons.patch_main(icons, main, int(offsets['main'][0], 16), array)
    hud_icons.fix_transparent_colors(model, luts)
    attr = profile['engine']['attribute_offset']
    sounds = {'death_fgm': 0xB4, 'death_fgm_2': 0xB6, 'star_ko_fgm': 0xB8, 'damaged_fgm': 0xBA,
        'attack_sfx_1': 0xBC, 'attack_sfx_2': 0xBE, 'attack_sfx_3': 0xC0, 'heavy_lift_fgm': 0xE8}
    for name, offset in sounds.items():
        value = int(config['attributes'][name], 16)
        C.need(value == 0x2B7, 'Exact pre-existing configured mute required')
        struct.pack_into('>H', main, attr + offset, value)
    C.need(len(main) == 2000 and len(model) <= 0x3FFFC, 'Actual processing cannot relax native Main/model size caps')
    report = dict(raw_main_sha256=C.sha(package / 'main.bin'), raw_model_sha256=C.MODEL,
        processed_main_sha256=C.digest(main), processed_model_sha256=C.digest(model),
        processed_main_bytes=len(main), processed_model_bytes=len(model),
        stock_source_images={str(Path(p).name): C.sha(p) for p in stock}, num_costumes=config['num_costumes'],
        exact_existing_processor_operation_order=True)
    return bytes(main), bytes(model), reqlist, report


def equal_except_external(actual, expected, head, label):
    actual, expected = bytes(actual), bytes(expected)
    C.need(len(actual) == len(expected), label + ' exact processed length changed')
    fields = chain(expected, head)
    C.need(fields == chain(actual, head), label + ' external relocation chain changed')
    left, right = bytearray(actual), bytearray(expected)
    for field in fields:
        left[field:field + 4] = right[field:field + 4] = bytes(4)
    C.need(left == right, label + ' differs outside actual external relocation words')
    return dict(actual_bytes=len(actual), expected_processing_sha256=C.digest(expected),
        actual_payload_sha256=C.digest(actual), external_relocation_fields=fields, all_other_bytes_exact=True)
