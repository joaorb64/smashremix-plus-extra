"""UNEXECUTED deterministic actual-head portrait/stock variants, no install.

Uses only accepted rendered pixels. Existing portrait appender and stock codec
execute on ignored copies; actual CSS/HUD runtime, GPU and final choice remain
pending. No face repainting, hue replacement, new mesh or costume colorways.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
from PIL import Image, ImageDraw, ImageFont
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from SSB import N64, SSBtbl
from smashremix_extra.image_appender import append_image, get_image_data, ImageMode, rgba5551, interleave
from smashremix_extra.character import hud_icons

BASE = ROOT / 'artifacts/subzero/presentation-next-20261127'
PACKAGE = ROOT / 'extra_characters/SubZero'
SOURCE = '5ea88e156986c0d3226640086a84a15c0ec30783f058b0fd99b0884608fbf1fd'
QUALIFICATION = 'f073dfa57d010442a9f9d431220f70d19a1c40272ff202aa78c043d24256ff00'
HEAD = 'bbcdb88ff6493327373e7484ab354f990fa2b96928e1f7bfd16e5a4e4330cd1b'
# Fixed pixel rectangles in the two accepted512px renders. Stock intentionally
# retains the actual low neck/base context; this is not a head-only matte.
PORTRAIT_CROP = (48, 48, 464, 464)
STOCK_CROP = (104, 56, 424, 456)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def native_word(pixel):
    r, g, b, a = pixel
    return ((r >> 3) << 11) | ((g >> 3) << 6) | ((b >> 3) << 1) | int(a != 0)


def decode_word(word):
    r, g, b = (word >> 11) & 31, (word >> 6) & 31, (word >> 1) & 31
    return ((r << 3) | (r >> 2), (g << 3) | (g >> 2), (b << 3) | (b >> 2), 255 if word & 1 else 0)


def decode5551(raw, size):
    image = Image.new('RGBA', size)
    image.putdata([decode_word(word) for word, in struct.iter_unpack('>H', raw)])
    return image


def validate_png(path, size, maximum_colors=None):
    with Image.open(path) as image:
        if image.format != 'PNG' or image.mode != 'RGBA' or image.size != size:
            raise ValueError('Exact native-size RGBA PNG required: ' + str(path))
        pixels = list(image.getdata())
    if not any(a for r, g, b, a in pixels) or any(a not in (0, 255) or (a == 0 and (r or g or b)) for r, g, b, a in pixels):
        raise ValueError('Nonempty binary alpha with transparent RGB0 required')
    colors = {native_word(pixel) for pixel in pixels if pixel[3]}
    if maximum_colors is not None and not 1 <= len(colors) <= maximum_colors:
        raise ValueError('Actual shared CI4 foreground color budget exceeded')
    return pixels


def reduce_pixels(source, crop, size, stock=False):
    cropped = source.crop(crop)
    # Explicit premultiplication prevents transparent-black fringe pollution.
    reduced = cropped.convert('RGBa').resize(size, Image.Resampling.LANCZOS).convert('RGBA')
    sampled = list(reduced.getdata())
    pixels = [decode_word(native_word((r, g, b, 255))) if a >= 128 else (0, 0, 0, 0) for r, g, b, a in sampled]
    before_colors = len({pixel[:3] for pixel in pixels if pixel[3]})
    if stock:
        opaque = [pixel[:3] for pixel in pixels if pixel[3]]
        if not opaque:
            raise ValueError('Crop/downsample erased all actual head pixels')
        image = Image.new('RGB', (len(opaque), 1))
        image.putdata(opaque)
        quantized = image.quantize(colors=min(15, len(set(opaque))), method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert('RGB')
        colors = iter(quantized.getdata())
        pixels = [decode_word(native_word((*next(colors), 255))) if pixel[3] else (0, 0, 0, 0) for pixel in pixels]
    out = Image.new('RGBA', size)
    out.putdata(pixels)
    return out, dict(pixel_crop=list(crop), output_dimensions=list(size), filter='Pillow LANCZOS on premultiplied RGBa', binary_alpha_cutoff=128,
        source_partial_alpha_pixels=sum(0 < a < 255 for r, g, b, a in sampled), foreground_native5551_colors_before_palette=before_colors,
        foreground_native5551_colors_after_palette=len({native_word(pixel) for pixel in pixels if pixel[3]}), palette_method='MEDIANCUT/no dither/opaque pixels only, then native5-bit decode' if stock else 'native5-bit quantization/decode only',
        transparent_RGB_is_zero=True, colors_and_resolution_lossy=True, face_pixels_repainted=False, native_shape_unchanged_across_six_costumes=True if stock else None)


def portrait_codec(folder, portrait, baseline):
    path = folder / 'portrait.png'
    pixels = validate_png(path, (32, 32))
    loaded, width, height = get_image_data(path)
    if (width, height) != (32, 32) or loaded != pixels:
        raise ValueError('Do not depend on implicit native appender resizing')
    packet = folder / 'portrait-codec-0A05.bin'
    packet.write_bytes(baseline)
    normal = append_image(packet, packet, loaded, width, height, ImageMode.RGBA5551)
    flash = append_image(packet, packet, loaded, width, height, ImageMode.RGBA5551)
    data = packet.read_bytes()
    if flash - normal != 0x860 or len(data) - len(baseline) != 2 * 0x860:
        raise ValueError('Actual native normal/same-image-flash stride differs')
    tail = len(baseline) - (0x14 if baseline[-0x14:-0x12] == b'\xff\xff' else 0xC)
    changed = [i for i, (a, b) in enumerate(zip(baseline, data)) if a != b]
    if any(i not in (tail, tail + 1) for i in changed):
        raise ValueError('Portrait append changed old resource outside prior tail link')
    expected = b''.join(struct.pack('>H', native_word(pixel)) for pixel in pixels)
    if expected != bytes(rgba5551(pixels)):
        raise ValueError('Independent source5551 words disagree with actual appender')
    decoded, headers = [], []
    for offset in (normal, flash):
        header = data[offset:offset + 88]
        if struct.unpack_from('>HH', header) != (32, 32) or header[13] != 32 or struct.unpack_from('>HH', header, 20) != (32, 32):
            raise ValueError('Actual portrait native dimensions differ')
        start = struct.unpack_from('>H', header, 10)[0] * 4
        texels = bytearray(data[start:start + 2048])
        interleave(texels, 32)
        if bytes(texels) != expected:
            raise ValueError('Actual appended portrait texels differ')
        image = decode5551(texels, (32, 32))
        if image.tobytes() != portrait.tobytes():
            raise ValueError('Actual native portrait decode differs from explicit quantized source PNG')
        decoded.append(image)
        headers.append(dict(struct_offset=offset, actual_CSS_texture_offset=offset + 16, texel_offset=start))
    if decoded[0].tobytes() != decoded[1].tobytes():
        raise ValueError('Actual normal/flash fallback pixels differ')
    target = folder / 'portrait-decoded-native32.png'
    decoded[0].save(target)
    return decoded[0], dict(packet=str(packet), sha256=sha(packet), headers=headers, native_pair_stride=0x860,
        previous_resource_tail_field=tail, previous_resource_changed_byte_indices=changed, decoded_png=str(target), decoded_png_sha256=sha(target),
        native_normal_flash_decoded_pixels_exact=True, source_matches_decoded_native_exact=True, appended_copy_only_not_installed=True)


def stock_codec(folder, baseline_main, baseline_model, reqlist, profile, textures):
    main, model = bytearray(baseline_main), bytearray(baseline_model)
    main_int, main_ext = profile['donor']['main']['table_head'], profile['donor']['main']['resource_head']
    model_int = profile['donor']['character']['table_head']
    icons = hud_icons.HudIcons(main, main_int, main_ext, reqlist)
    if not icons.ok or hud_icons._find_attr(main) != profile['engine']['attribute_offset']:
        raise ValueError('Actual own FTSprites layout must be valid: ' + icons.reason)
    sprite, bitmap = hud_icons._read_sprite(model, icons.stock_sprite), None
    if (sprite['fmt'], sprite['siz'], sprite['nbitmaps']) != (2, 0, 1):
        raise ValueError('Actual native stock must use one CI4 bitmap')
    bitmap = hud_icons._read_bitmap(model, sprite['bitmap'])
    old_tail = hud_icons._chain(model, model_int)[-1]
    old_internal = hud_icons._chain(main, main_int)
    slot, previous = icons.ftsprites + 4, old_internal[old_internal.index(icons.ftsprites + 4) - 1]
    paths = hud_icons.stock_icon_paths(str(folder), 6)
    if len(paths) != 6 or any(Path(path).resolve() != (folder / 'stock_icon_0.png').resolve() for path in paths):
        raise ValueError('Use existing six-slot same-image fallback, not new colorways')
    palettes = hud_icons.replace_stock_icon(icons, model, model_int, paths)
    array, luts = hud_icons.build_palette_array(icons, model, model_int, 6, palettes)
    hud_icons.fix_transparent_colors(model, luts)
    hud_icons.patch_main(icons, main, main_int, array)
    new_req = hud_icons.insert_reqlist_entry(icons, reqlist)
    if any(palettes[i] != palettes[0] for i in range(6)) or len(luts) != 6 or any(palette[0] != 0 for palette in palettes):
        raise ValueError('Six native same-color palettes/clean transparent entry required')
    after_sprite = hud_icons._read_sprite(model, icons.stock_sprite)
    after_bitmap = hud_icons._read_bitmap(model, after_sprite['bitmap'])
    if (after_sprite['w'], after_sprite['h'], after_bitmap['w'], after_bitmap['w_img'], after_bitmap['h']) != (8, 10, 8, 16, 10):
        raise ValueError('Actual native stock dimensions/padded row differ')
    # Independent TMEM CI4 decode, not the codec helper's decoder.
    start = after_bitmap['buf']
    raw = bytearray(model[start:start + 80])
    for y in range(1, 10, 2):
        at = y * 8
        raw[at:at + 8] = raw[at + 4:at + 8] + raw[at:at + 4]
    indices = [(raw[(y * 16 + x) // 2] >> (0 if x & 1 else 4)) & 15 for y in range(10) for x in range(8)]
    source_pixels = validate_png(folder / 'stock_icon_0.png', (8, 10), 15)
    images = []
    for costume, lut in enumerate(luts):
        pal = struct.unpack_from('>16H', model, lut)
        pixels = [decode_word(pal[index]) for index in indices]
        if pixels != source_pixels or any(word != 0 for word in pal if not word & 1):
            raise ValueError('Actual CI4/six-palette decode differs from chosen source pixels')
        image = Image.new('RGBA', (8, 10))
        image.putdata(pixels)
        path = folder / ('stock-decoded-costume-' + str(costume) + '.png')
        image.save(path)
        images.append(image)
    model_allowed = set(range(bitmap['buf'], bitmap['buf'] + bitmap['w_img'] * bitmap['h'] // 2))
    for at, length in ((icons.stock_sprite + 4, 4), (icons.stock_sprite + 0x22, 2), (icons.stock_sprite + 0x2C, 4), (sprite['bitmap'], 4), (sprite['bitmap'] + 0xA, 2), (sprite['bitmap'] + 0xC, 2), (old_tail, 2)):
        model_allowed.update(range(at, at + length))
    model_changes = [i for i, (a, b) in enumerate(zip(baseline_model, model)) if a != b]
    if any(i not in model_allowed for i in model_changes):
        raise ValueError('Native stock codec changed unrelated existing model bytes')
    main_allowed = set(range(previous, previous + 2)) | set(range(icons.ftsprites, icons.ftsprites + 2)) | set(range(slot, slot + 4))
    main_changes = [i for i, (a, b) in enumerate(zip(baseline_main, main)) if a != b]
    if len(main) != len(baseline_main) or any(i not in main_allowed for i in main_changes):
        raise ValueError('Native palette relocation changed unrelated Main bytes')
    for texture in textures:
        at, length = texture['offset'], texture['bytes']
        if model[at:at + length] != baseline_model[at:at + length]:
            raise ValueError('UI codec touched an actual selected body diffuse payload')
    original_entries = [line.strip() for line in reqlist if line.strip() and not line.startswith('END OF')]
    new_entries = [line.strip() for line in new_req if line.strip() and not line.startswith('END OF')]
    expected_entries = original_entries[:icons.new_req_index] + ['${CHARACTER}'] + original_entries[icons.new_req_index:]
    if new_entries != expected_entries or slot in hud_icons._chain(main, main_int) or slot not in hud_icons._chain(main, main_ext):
        raise ValueError('Actual new LUT external pointer/reqlist topology differs')
    (folder / 'stock-codec-main.bin').write_bytes(main)
    (folder / 'stock-codec-character.bin').write_bytes(model)
    (folder / 'stock-codec-main_reqlist.txt').write_text(''.join(new_req), encoding='utf-8')
    return images, dict(native_dimensions=[8, 10], native_padded_width=16, actual_FTSprites=icons.ftsprites, actual_stock_sprite=icons.stock_sprite, actual_bitmap=sprite['bitmap'],
        actual_palette_array=array, actual_six_palette_offsets=luts, actual_six_palettes=[list(palette) for palette in palettes], all_six_decoded_pixels_equal_source=True,
        actual_source_foreground_CI4_colors=len({native_word(pixel) for pixel in source_pixels if pixel[3]}), six_authored_colorways_claimed=False,
        existing_model_changed_byte_indices=model_changes, existing_Main_changed_byte_indices=main_changes, original_model_growth_bytes=len(model) - len(baseline_model),
        all32_selected_body_diffuse_payloads_unchanged=True, unrelated_existing_Main_model_bytes_exact=True,
        codec_Main_sha256=hashlib.sha256(main).hexdigest(), codec_model_sha256=hashlib.sha256(model).hexdigest(),
        stock_only_native_codec_and_relocation_path=True, full_character_attribute_postprocessor_or_resource_loader_not_claimed=True)


def review_board(crop, portrait, stock, path, label):
    canvas = Image.new('RGB', (1080, 560), (29, 35, 47))
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 15)
    draw.text((12, 8), label + ' | actual source-pose camera, not facial-front or game screenshot', font=font, fill=(235, 240, 250))
    for col, (title, image, native_size, zoom) in enumerate((('Source pixel crop', crop, None, (256, 256)), ('Decoded portrait', portrait, (32, 32), (256, 256)), ('Decoded stock', stock[0], (8, 10), (208, 260)))):
        x = 12 + col * 352
        draw.text((x, 42), title, font=font, fill=(235, 240, 250))
        panel = Image.new('RGBA', image.size, (220, 225, 232, 255))
        panel.alpha_composite(image)
        canvas.paste(panel.convert('RGB').resize(zoom, Image.Resampling.NEAREST), (x, 72))
        if native_size:
            tile = Image.new('RGBA', native_size, (220, 225, 232, 255))
            tile.alpha_composite(image)
            canvas.paste(tile.convert('RGB'), (x, 350))
            draw.text((x + 44, 350), 'Actual ' + str(native_size) + ' pixels', font=font, fill=(235, 240, 250))
    for index, image in enumerate(stock):
        x = 12 + index * 112
        draw.text((x, 412), 'Slot ' + str(index), font=font, fill=(235, 240, 250))
        tile = Image.new('RGBA', (8, 10), (220, 225, 232, 255))
        tile.alpha_composite(image)
        canvas.paste(tile.convert('RGB').resize((48, 60), Image.Resampling.NEAREST), (x, 440))
    draw.text((12, 528), 'All six stock slots reuse the same blue source pixels. Quantized/downsampled; no new face or authored colorways.', font=font, fill=(205, 215, 230))
    canvas.save(path)


def main():
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole lease; no worker image/codec launch')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--head-study', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    capture, study, output = args.capture.resolve(), args.head_study.resolve(), args.output_dir.resolve()
    if output.parent != BASE or not output.name.startswith('head-ui-derived-') or output.exists():
        raise ValueError('One fresh ignored head-ui-derived-* folder; never canonical output')
    proof_path, qualification = study / 'head-source-study.json', capture / 'taunt-qualification.json'
    if sha(proof_path) != HEAD or sha(qualification) != QUALIFICATION:
        raise ValueError('Exact accepted source-head and completed113 proof required')
    head, qualified, build = read(proof_path), read(qualification), read(capture / 'build.json')
    if not head['pass_all'] or not qualified['pass_all'] or head['source_sha256'] != SOURCE or sha(build['captured_rom']) != qualified['rom_sha256'] or sha(build['symbols']) != qualified['symbols_sha256'] or (qualified['unique_checks'], qualified['data_checks'], qualified['native_checks']) != (113, 40, 73):
        raise ValueError('Exact current qualified own87 source/ROM/symbols required')
    manifest, profile = read(PACKAGE / 'export-manifest.json'), read(PACKAGE / 'profile.json')
    names = set(manifest['files']) | {'export-manifest.json'}
    before = {name: sha(PACKAGE / name) for name in names}
    if len(before) != 87 or any(sha(capture / 'source-inputs' / name) != value for name, value in before.items()) or sha(PACKAGE / 'subzero.blend') != SOURCE:
        raise ValueError('Every current/captured87 RAW input must remain exact')
    config = yaml.safe_load((PACKAGE / 'config.yaml').read_text(encoding='utf-8'))
    if config['num_costumes'] != 6 or len(manifest['model']['textures']) != 32 or (PACKAGE / 'portrait_flash.png').exists():
        raise ValueError('Existing six costumes/32 blue tiles/same-image flash fallback required')
    baseline_main, baseline_model = (PACKAGE / 'main.bin').read_bytes(), (PACKAGE / 'character.bin').read_bytes()
    reqlist = (PACKAGE / 'main_reqlist.txt').read_text(encoding='utf-8').splitlines(keepends=True)
    table = SSBtbl.fromROM(N64(Path(build['captured_rom']).read_bytes()))
    baseline = bytes(table[0xA05].extract('data'))
    if len(baseline) + 2 * 0x860 >= 0x3FFFC:
        raise ValueError('Actual portrait resource cannot fit native normal/flash pair')
    output.mkdir()
    (output / 'captured-baseline-0A05.bin').write_bytes(baseline)
    rows = []
    for record in head['records']:
        source = Path(record['image'])
        if sha(source) != record['sha256']:
            raise ValueError('Accepted source image changed')
        with Image.open(source) as image:
            if image.size != (512, 512) or image.mode != 'RGBA':
                raise ValueError('Use the actual accepted512px RGBA head render')
            portrait, portrait_steps = reduce_pixels(image, PORTRAIT_CROP, (32, 32))
            stock, stock_steps = reduce_pixels(image, STOCK_CROP, (8, 10), stock=True)
            crop = image.crop(PORTRAIT_CROP)
        folder = output / record['view']
        folder.mkdir()
        portrait.save(folder / 'portrait.png')
        stock.save(folder / 'stock_icon_0.png')
        validate_png(folder / 'portrait.png', (32, 32))
        validate_png(folder / 'stock_icon_0.png', (8, 10), 15)
        portrait_native, portrait_proof = portrait_codec(folder, portrait, baseline)
        stocks_native, stock_proof = stock_codec(folder, baseline_main, baseline_model, reqlist, profile, manifest['model']['textures'])
        board = folder / 'source-native-UI-review.png'
        review_board(crop, portrait_native, stocks_native, board, record['view'])
        rows.append(dict(view_label=record['view'], source_camera_matrix=record['camera_matrix'], source_camera_label_is_not_facial_front=True,
            source_render=str(source), source_render_sha256=sha(source), portrait=str(folder / 'portrait.png'), portrait_sha256=sha(folder / 'portrait.png'),
            stock=str(folder / 'stock_icon_0.png'), stock_sha256=sha(folder / 'stock_icon_0.png'), portrait_derivation=portrait_steps, stock_derivation=stock_steps,
            native_portrait=portrait_proof, native_stock=stock_proof, review_board=str(board), review_board_sha256=sha(board)))
    if len(rows) != 2 or any(sha(PACKAGE / name) != value for name, value in before.items()) or sha(proof_path) != HEAD:
        raise ValueError('Read-only complete two-view derivation/current87 preservation failed')
    report = dict(pass_all=True, source_sha256=SOURCE, qualified113_sha256=QUALIFICATION, source_head_study_sha256=HEAD, helper_sha256=sha(__file__),
        source_UI_codec_sha256={name: sha(ROOT / name) for name in ('smashremix_extra/image_appender.py', 'smashremix_extra/character/hud_icons.py', 'smashremix_extra/character/processor.py')},
        actual_captured_0A05_sha256=hashlib.sha256(baseline).hexdigest(), actual_captured_0A05_copy=str(output / 'captured-baseline-0A05.bin'), current87_RAW_unchanged=True, all54_Actions_and_native_clips_art_profile_unchanged=True,
        records=rows, portraits_and_stock_are_lossy_actual_render_derivatives=True, shared_Appender_or_processor_changed=False,
        no_canonical_or_source_scene_write=True, no_imagegen_or_replacement_geometry_or_repainting=True, native_Menu_File_and_CSS_HUD_binding_runtime_pending=True,
        visual_acceptance_of_native_UI_variants_pending=True, actual_UI_GPU_or_audible_device_verified=False)
    write(output / 'derived-native-UI.json', report)
    print(json.dumps(dict(pass_all=True, variants=len(rows), canonical87_RAW_exact=True, output=str(output))), flush=True)


if __name__ == '__main__':
    main()
