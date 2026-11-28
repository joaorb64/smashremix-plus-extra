"""Reproduce existing Cu Main HUD relocation and configured audio processing.

The original model processing and strict external-word comparator stay frozen.
Main's palette pointer moves from the internal to the external chain in the
existing appender. Reproduce that operation and its dependency insertion before
comparing actual bytes; do not mask arbitrary attribute or relocation changes.
"""
from pathlib import Path
import yaml
from scripts.cu_chulainn import hurley_processing as base
from scripts.cu_chulainn import hurley_contract as C
from smashremix_extra.character import hud_icons

expected_model = base.expected_model
verify_model = base.verify_model
equal_except_external_words = base.equal_except_external_words

SOUNDS = {'death_fgm': 0xB4, 'death_fgm_2': 0xB6, 'star_ko_fgm': 0xB8,
          'damaged_fgm': 0xBA, 'attack_sfx_1': 0xBC, 'attack_sfx_2': 0xBE,
          'attack_sfx_3': 0xC0, 'heavy_lift_fgm': 0xE8}


def expected_main(package):
    package = Path(package)
    C.guard(package)
    profile = C.read(package / 'profile.json')
    config = yaml.safe_load((package / 'config.yaml').read_text())
    if set(config.get('attributes', {})) != set(SOUNDS) or config.get('sounds'):
        raise ValueError('Only the exact reviewed eight literal Cu audio overrides are supported')
    offsets = config['offsets']
    main = bytearray((package / 'main.bin').read_bytes())
    model = bytearray((package / 'character.bin').read_bytes())
    req = (package / 'main_reqlist.txt').read_text().splitlines(keepends=True)
    icons = hud_icons.HudIcons(main, int(offsets['main'][0], 16),
                              int(offsets['main'][1], 16), req)
    if not icons.ok:
        raise ValueError(icons.reason)
    head = int(offsets['character'][0], 16)
    if (package / 'hud.png').is_file():
        hud_icons.replace_emblem(icons, model, head, str(package / 'hud.png'))
    paths = hud_icons.stock_icon_paths(str(package), config['num_costumes'])
    palettes = hud_icons.replace_stock_icon(icons, model, head, paths)
    array, luts = hud_icons.build_palette_array(icons, model, head,
                                               config['num_costumes'], palettes)
    hud_icons.fix_transparent_colors(model, luts)
    expected, _, _ = base.expected_model(package)
    if bytes(model) != expected:
        raise ValueError('Main palette-pointer derivation differs from frozen exact model processing')
    hud_icons.patch_main(icons, main, int(offsets['main'][0], 16), array)
    req = hud_icons.insert_reqlist_entry(icons, req)
    attr = profile['engine']['attribute_offset']
    for name, offset in SOUNDS.items():
        value = bytes.fromhex(config['attributes'][name])
        if len(value) != 2:
            raise ValueError('Exact two-byte configured audio ID required')
        main[attr + offset:attr + offset + 2] = value
    tokens = [line.split()[0] for line in req
              if line.strip() and not line.startswith('END OF')]
    return bytes(main), tokens, profile


def expected_reqlist(package, kind):
    if kind == 'main':
        return expected_main(package)[1]
    if kind != 'character':
        raise ValueError('Only actual Main/character dependency lists are supported')
    return [line.split()[0] for line in (Path(package) / 'character_reqlist.txt').read_text().splitlines()
            if line.strip() and not line.startswith('END OF')]


def verify_main(package, actual):
    expected, tokens, profile = expected_main(package)
    result = base.equal_except_external_words(actual, expected,
                profile['donor']['main']['resource_head'], 'Captured Cu processed Main/attributes')
    result.update(exact_existing_HUD_palette_internal_to_external_move=True,
                  exact_configured_audio_fields=list(SOUNDS),
                  expected_dependency_tokens=tokens,
                  processing_adapter_sha256=C.sha(__file__))
    return result
