"""Preserve actual qualified Achilles processing, including ordered dependencies.

The selected identity layer changes no Main/model/stock/config source bytes.
Its measured qualified baseline applies eight configured audio halfwords only;
the processed Main is consequently compared to that actual processed baseline,
not incorrectly to its unprocessed editable source.
"""
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import yaml
from PIL import Image
from SSB import N64, SSBtbl
from scripts.achilles.identity_build_contract import need, sha, identity_branch
from scripts.achilles.identity_layer import BASELINE83, dictionary_sha
from scripts.achilles.identity_package import inventory

BASELINE = ROOT / 'artifacts/achilles/builds/20261126-203715-210491'
BASELINE_ROM = '872b01ee5a920b691c3ac05ae75158b656f52c16f6a7b34876fae8ac3cb5c459'
BASELINE_SYMBOLS = '824166d3d2c429bc22793558756c3ad7c215f1fd6af4a1ae63a69f2e7164ce76'
PROCESSED_MAIN = '6c930610fc88b0588f01f0100decd4542e3a3b5ddb2eec6a9fa91e2b1623d99d'
MODEL = 'f315b7b4fec3b67ee05110e230e18991c0a05309b78c4559500cea52da2791c7'
AUDIO = dict(death_fgm=0xB4, death_fgm_2=0xB6, star_ko_fgm=0xB8, damaged_fgm=0xBA,
             attack_sfx_1=0xBC, attack_sfx_2=0xBE, attack_sfx_3=0xC0, heavy_lift_fgm=0xE8)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def expected_main(source):
    source = Path(source)
    config = yaml.safe_load((source / 'config.yaml').read_text())
    profile = json.loads((source / 'profile.json').read_text())
    need(set(config['attributes']) == set(AUDIO) and not config.get('sounds') and config['num_costumes'] == 6,
         'Exact own configured eight silent-audio overrides/six costumes required')
    need(not list(source.glob('stock_icon_*.png')) and not (source / 'hud.png').exists(),
         'No unreviewed stock/HUD source replacement allowed in preserved identity layer')
    data = bytearray((source / 'main.bin').read_bytes())
    offset = profile['engine']['attribute_offset']
    writes = []
    for name, relative in AUDIO.items():
        value = str(config['attributes'][name])
        need(value == '02B7', 'Preserved own silent-audio setting changed')
        struct.pack_into('>H', data, offset + relative, int(value, 16))
        writes.append(dict(name=name, offset=offset + relative, value=0x02B7))
    return bytes(data), writes


def expected_dependencies(source, filename, ids):
    rows = []
    for line in (Path(source) / filename).read_text().splitlines():
        line = line.strip()
        if not line or line.startswith('END OF'):
            continue
        if line == '${CHARACTER}':
            rows.append(ids['ACHILLES_CHARACTER'])
        else:
            need('${' not in line and re.fullmatch(r'[0-9A-Fa-f]{1,4}', line.split()[0]) is not None,
                 'Unknown own dependency token: ' + line)
            rows.append(int(line.split()[0], 16))
    return rows


def compare(source, actual_main, actual_model, actual_main_ids, actual_model_ids, ids):
    expected, writes = expected_main(source)
    need(digest(expected) == PROCESSED_MAIN and actual_main == expected,
         'Processed own Main must equal actual qualified processing; no extra byte whitelist')
    need(digest(actual_model) == MODEL and actual_model == (Path(source) / 'character.bin').read_bytes(),
         'Actual body/rig/material/texture/stock model bytes changed')
    main_ids = expected_dependencies(source, 'main_reqlist.txt', ids)
    model_ids = expected_dependencies(source, 'character_reqlist.txt', ids)
    need(list(actual_main_ids) == main_ids and list(actual_model_ids) == model_ids,
         'Complete ordered native dependency lists differ; duplicates must retain their positions')
    return dict(all_processed_Main_bytes_exact=True, processed_Main_sha256=digest(actual_main),
        expected_source_audio_halfword_writes=writes, raw_model_and_stock_bytes_exact=True,
        actual_model_sha256=digest(actual_model), ordered_Main_dependency_Files=main_ids,
        ordered_model_dependency_Files=model_ids, dependency_order_and_duplicates_preserved=True)


def baseline():
    build = json.loads((BASELINE / 'build.json').read_text())
    rom, symbols = Path(build['rom']), Path(build['symbols'])
    need(sha(rom) == BASELINE_ROM and sha(symbols) == BASELINE_SYMBOLS and
         dictionary_sha(inventory(BASELINE / 'source-inputs')) == BASELINE83,
         'Exact actual qualified83 native baseline capture required')
    definitions = re.findall(r'constant\s+(ACHILLES_[A-Z0-9_]+)\(0x([0-9A-Fa-f]+)\)', (BASELINE / 'File.asm').read_text())
    ids = {n: int(v, 16) for n, v in definitions}
    need(len(definitions) == len(ids) == 43, 'Actual old41+Main/model resource definitions required')
    table = SSBtbl.fromROM(N64(rom.read_bytes()))
    main = bytes(table[ids['ACHILLES_MAIN']].extract('data'))
    model = bytes(table[ids['ACHILLES_CHARACTER']].extract('data'))
    main_ids = [x[0] for x in struct.iter_unpack('>H', table[ids['ACHILLES_MAIN']].idx)]
    model_ids = [x[0] for x in struct.iter_unpack('>H', table[ids['ACHILLES_CHARACTER']].idx)]
    report = compare(BASELINE / 'source-inputs', main, model, main_ids, model_ids, ids)
    return report, main, model


def image_pixels(path):
    with Image.open(path) as image:
        rgba = image.convert('RGBA')
        return dict(size=list(rgba.size), RGBA_sha256=digest(rgba.tobytes()))


def verify(capture, table, ids):
    capture = Path(capture)
    source = capture / 'source-inputs'
    need(identity_branch(source), 'Complete exact captured86 identity required')
    previous, old_main, old_model = baseline()
    main = bytes(table[ids['ACHILLES_MAIN']].extract('data'))
    model = bytes(table[ids['ACHILLES_CHARACTER']].extract('data'))
    main_ids = [x[0] for x in struct.iter_unpack('>H', table[ids['ACHILLES_MAIN']].idx)]
    model_ids = [x[0] for x in struct.iter_unpack('>H', table[ids['ACHILLES_CHARACTER']].idx)]
    result = compare(source, main, model, main_ids, model_ids, ids)
    need(main == old_main and model == old_model, 'Actual native identity Main/model differs from qualified processed baseline')
    images = {}
    for name in ('stock_icon_0.png', 'hud.png'):
        old = BASELINE / 'package' / name
        if old.is_file():
            new = capture / 'package' / name
            need(new.is_file() and image_pixels(new) == image_pixels(old), 'Actual processed stock/HUD image differs: ' + name)
            images[name] = image_pixels(new)
    result.update(baseline_ROM_sha256=BASELINE_ROM, baseline_symbols_sha256=BASELINE_SYMBOLS,
        baseline_processing=previous, actual_generated_stock_HUD_pixels=images, helper_sha256=sha(__file__))
    return result
