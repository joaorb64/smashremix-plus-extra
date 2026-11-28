"""UNBOUND actual own native stock codec/layout and decoded pixel support.

No copied character offsets/model lengths/palette count assertion. Full compiled
resource external-ID resolution and native draw execution remain separate gates.
"""
import struct
from pathlib import Path
import yaml
from smashremix_extra.character import hud_icons
from scripts.subzero.head_ui_contract import outer_guard, image_pixels, digest


def stock_codec_resources(package):
    """Existing own-source codec on isolated buffers; never canonical mutation."""
    package = Path(package)
    view = outer_guard(package)
    profile = __import__('json').loads((package / 'profile.json').read_text(encoding='utf-8'))
    config = yaml.safe_load((package / 'config.yaml').read_text(encoding='utf-8'))
    if config['num_costumes'] != 6:
        raise ValueError('Exact six configured stock references required')
    source_main, source_model = (package / 'main.bin').read_bytes(), (package / 'character.bin').read_bytes()
    main, model = bytearray(source_main), bytearray(source_model)
    req = (package / 'main_reqlist.txt').read_text(encoding='utf-8').splitlines(keepends=True)
    main_int, main_ext = profile['donor']['main']['table_head'], profile['donor']['main']['resource_head']
    model_int = profile['donor']['character']['table_head']
    icons = hud_icons.HudIcons(main, main_int, main_ext, req)
    if not icons.ok or hud_icons._find_attr(main) != profile['engine']['attribute_offset']:
        raise ValueError('Exact own FTSprites constructor required: ' + icons.reason)
    pixels = image_pixels('stock_icon_0.png', (package / 'stock_icon_0.png').read_bytes())
    palettes = hud_icons.replace_stock_icon(icons, model, model_int, hud_icons.stock_icon_paths(str(package), 6))
    array, luts = hud_icons.build_palette_array(icons, model, model_int, 6, palettes)
    hud_icons.fix_transparent_colors(model, luts)
    hud_icons.patch_main(icons, main, main_int, array)
    new_req = hud_icons.insert_reqlist_entry(icons, req)
    if len(luts) != 6 or any(palette != palettes[0] for palette in palettes) or any(palette[0] for palette in palettes):
        raise ValueError('Actual six same-blue palettes/clean transparency required')
    sprite = hud_icons._read_sprite(model, icons.stock_sprite)
    bitmap = hud_icons._read_bitmap(model, sprite['bitmap'])
    if (sprite['fmt'], sprite['siz'], sprite['nbitmaps'], sprite['w'], sprite['h'], bitmap['w'], bitmap['w_img'], bitmap['h']) != (2, 0, 1, 8, 10, 8, 16, 10):
        raise ValueError('Actual native8x10 CI4/padded16 layout differs')
    for texture in view['current_manifest']['model']['textures']:
        start, count = texture['offset'], texture['bytes']
        if model[start:start + count] != source_model[start:start + count]:
            raise ValueError('Stock path changed a selected actual body diffuse payload')
    layout = dict(FTSprites=icons.ftsprites, stock_sprite=icons.stock_sprite,
        bitmap=sprite['bitmap'], stock_buffer=bitmap['buf'], stock_palette_array=array,
        palette_offsets=luts, source_Main_sha256=digest(source_main), source_model_sha256=digest(source_model),
        codec_Main_sha256=digest(main), codec_model_sha256=digest(model),
        source_stock_RGBA=pixels, expected_six_palettes=palettes,
        complete_codec_model_bytes=len(model), original_model_growth_bytes=len(model) - len(source_model),
        native_stock_dimensions=[8, 10], native_CI4_padded_width=16,
        source_main_model_changed=False, six_authored_colorways_claimed=False,
        actual_resource_loader_or_native_UI_execution_claimed=False)
    return bytes(main), bytes(model), new_req, layout


def validate_compiled_pixel_resources(processed_model, layout, actual_palette_offsets):
    """Independent decode from ACTUAL loaded resource bytes/actual LUT pointers."""
    model = bytes(processed_model)
    u16 = lambda at: struct.unpack_from('>H', model, at)[0]
    target = lambda at: u16(at + 2) * 4
    sprite = layout['stock_sprite']
    bitmap = target(sprite + 0x34)
    if (u16(sprite + 4), u16(sprite + 6), model[sprite + 0x30], model[sprite + 0x31], u16(bitmap), u16(bitmap + 2), u16(bitmap + 0xC)) != (8, 10, 2, 0, 8, 16, 10):
        raise ValueError('Actual compiled CI4 sprite/bitmap dimensions differ')
    start = target(bitmap + 8)
    raw = bytearray(model[start:start + 80])
    if len(raw) != 80 or len(actual_palette_offsets) != 6:
        raise ValueError('Actual complete stock texels/six palettes required')
    for y in range(1, 10, 2):
        at = y * 8
        raw[at:at + 8] = raw[at + 4:at + 8] + raw[at:at + 4]
    indices = [(raw[(y * 16 + x) // 2] >> (0 if x & 1 else 4)) & 15 for y in range(10) for x in range(8)]
    rows = []
    for costume, offset in enumerate(actual_palette_offsets):
        words = struct.unpack_from('>16H', model, offset)
        rgba = []
        for index in indices:
            word = words[index]
            r, g, b = word >> 11 & 31, word >> 6 & 31, word >> 1 & 31
            rgba.append(((r << 3) | (r >> 2), (g << 3) | (g >> 2), (b << 3) | (b >> 2), 255 if word & 1 else 0))
        if rgba != [tuple(pixel) for pixel in layout['source_stock_RGBA']] or list(words) != layout['expected_six_palettes'][costume] or any(word != 0 for word in words if not word & 1):
            raise ValueError('Actual compiled stock pixels/LUT/transparency differ')
        rows.append(dict(costume=costume, actual_palette_offset=offset, actual_dimensions=[8, 10],
            decoded_RGBA_sha256=digest(bytes(value for pixel in rgba for value in pixel)), clean_transparency=True))
    return rows


def validate_actual_native_draw_rows(rows, null_control):
    """Accept only complete REAL future native stock construction receipts.

    This validates a native fixture's output; it does not create rows or claim
    native execution. The dedicated own-ROM SObj driver remains to be measured.
    """
    expected = {(port, costume, count) for port in range(4) for costume in range(6) for count in (1, 3, 6)}
    if len(rows) != 72 or {(row['port'], row['costume'], row['stock_count']) for row in rows} != expected:
        raise ValueError('Actual four ports/six costumes/three stock-count native coverage required')
    for row in rows:
        if not row['actual_native_constructor_executed'] or row['actual_SObj_dimensions'] != [8, 10] or row['actual_native_SObj_scale'] != [1., 1.] or not row['actual_compiled_own_palette_pointer_verified']:
            raise ValueError('Actual own native sprite constructor/pointer proof missing')
    if not null_control['actual_native_NULL_guard'] or null_control['native_constructor_calls'] != 0:
        raise ValueError('Actual NULL-sprites negative control required')
    return dict(actual_native_draw_rows=72, all_four_ports_and_six_same_shape_stock_slots=True,
        NULL_negative=True, actual_UI_GPU_verified=False)


def validate_actual_compiled_portrait(resource_0A05, actual_fresh_CSS_offset, source_png):
    """Offset MUST come from the fresh compiled own CSS table, not prototype.

    Decode actual compiled normal+flash texels independently. This is a pixel
    resource check, not a display scheduler/GPU or roster placement claim.
    """
    pixels = image_pixels('portrait.png', source_png)
    data, result = bytes(resource_0A05), []
    for role, css in (('normal', actual_fresh_CSS_offset), ('same-image-flash', actual_fresh_CSS_offset + 0x860)):
        offset = css - 0x10
        if not 0 <= offset <= len(data) - 88:
            raise ValueError('Actual fresh own CSS sprite pointer outside current File0A05')
        if struct.unpack_from('>HH', data, offset) != (32, 32) or data[offset + 13] != 32 or struct.unpack_from('>HH', data, offset + 20) != (32, 32):
            raise ValueError('Actual fresh32x32 portrait/flash header differs')
        start = struct.unpack_from('>H', data, offset + 10)[0] * 4
        raw = bytearray(data[start:start + 2048])
        if len(raw) != 2048:
            raise ValueError('Actual compiled portrait texels truncated')
        for y in range(1, 32, 2):
            for at in range(y * 64, (y + 1) * 64, 8):
                raw[at:at + 8] = raw[at + 4:at + 8] + raw[at:at + 4]
        rgba = []
        for word, in struct.iter_unpack('>H', raw):
            r, g, b = word >> 11 & 31, word >> 6 & 31, word >> 1 & 31
            rgba.append(((r << 3) | (r >> 2), (g << 3) | (g >> 2), (b << 3) | (b >> 2), 255 if word & 1 else 0))
        if rgba != pixels:
            raise ValueError('Actual fresh compiled portrait/flash differs from selected pixels')
        result.append(dict(role=role, actual_fresh_CSS_table_offset=css,
            actual_sprite_struct_offset=offset, actual_texel_offset=start,
            decoded_RGBA_sha256=digest(bytes(value for pixel in rgba for value in pixel))))
    return result


def expected_processed_resources(package):
    """Exact actual stock path PLUS the existing eight muted source attributes.

    No mutable region mask. Current config must retain its existing mute-only
    attributes; dependencies remain separately paired against actual File IDs.
    """
    package = Path(package)
    main, model, req, layout = stock_codec_resources(package)
    config = yaml.safe_load((package / 'config.yaml').read_text(encoding='utf-8'))
    profile = __import__('json').loads((package / 'profile.json').read_text(encoding='utf-8'))
    fields = dict(death_fgm=0xB4, death_fgm_2=0xB6, star_ko_fgm=0xB8,
        damaged_fgm=0xBA, attack_sfx_1=0xBC, attack_sfx_2=0xBE, attack_sfx_3=0xC0, heavy_lift_fgm=0xE8)
    if set(config['attributes']) != set(fields) or any(config['attributes'][name] != '02B7' for name in fields) or (package / 'hud.png').exists():
        raise ValueError('Preserve exact existing mute-only attributes and original emblem')
    main = bytearray(main)
    for name, offset in fields.items():
        struct.pack_into('>H', main, profile['engine']['attribute_offset'] + offset, int(config['attributes'][name], 16))
    layout.update(FTAttributes=profile['engine']['attribute_offset'], original_mute_attributes_exact=True,
        full_expected_processed_Main_sha256=digest(main), full_expected_processed_model_sha256=digest(model))
    return bytes(main), model, req, layout
