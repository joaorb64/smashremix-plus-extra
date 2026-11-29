"""Paired-route emitted high/low front/side versus preserved source512/256 surfaces.

Uses the existing native DL decoder and software preview. No Blender scene,
source material, model/Main, texture, alpha/filter or animation is modified.
RDP lighting, subpixel coverage, depth ties and GPU execution are not proved.
"""
import argparse
from collections import Counter
import hashlib
import os
from pathlib import Path
import re
import sys
import traceback

import numpy as np
from PIL import Image, ImageChops, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import model_files as MF
import preview as PV
from scripts.dragonite import native_model_data_v1 as D
from scripts.dragonite.audit_indexed_model_v1 import emitted_tile
from scripts.dragonite.audit_prepost_model_v4 import contexts_for, validate_state_programs

MODEL_READY = 'f076010e88285072b3184912ed2e6c6f7e2daf7669d655464b65a494be5dd551'
SOURCE_EXPORT = '42b163243e7bf06e02e5f8f4df3545a4c8be19ac474c960b63216778602ccba0'
GEOMETRY = 'c83e912d67ff373e5674d87c9ddf3b73e59e2d6b74faf76b0e12221781cbf4e8'
MODEL_READY_PATH = ROOT / 'artifacts/dragonite/prepost-model-ready-v4/readiness.json'
SOURCE_EXPORT_POSITIVE = None
EMISSION_POSITIVE = None
CACHE_POSITIVE = None
VISUAL_POSITIVE = None


def rgba(word):
    return np.asarray([(word >> shift) & 255 for shift in (24, 16, 8, 0)], float) / 255


def shading(material):
    """Read emitted combiner/colors/geometry; camera light is a CPU proxy."""
    state = material['state']
    word = lambda key, default: state.get(key, (0, default))[1]
    geom = material['geom']
    return (state.get((0xFC, 0), PV.GAME_CC), rgba(word((0xFA, 0), 0xFFFFFFFF)),
        rgba(word((0xFB, 0), 0xFFFFFFFF)), bool(geom & MF.G_LIGHTING),
        rgba(word((0xDB, 0), 0xFFFFFFFF))[:3], rgba(word((0xDB, 0x18), 0x808080FF))[:3])


def source_rows(payload, image):
    """Original source corners/UVs; no corner wrapping, clipping or retopology."""
    positions = np.asarray(payload['source_positions_native']) * D.SIZE
    lit = (PV.GAME_CC, np.ones(4), np.ones(4), True, np.ones(3), np.full(3, .5))
    return [(positions[face['vertices']], np.asarray(face['source_UV']) * [1., -1.] + [0., 1.],
        image, None, dict(s='repeat', t='repeat'), False,
        (np.asarray(face['native_normals']), np.ones((3, 4))), MF.G_CULL_BACK, lit, 0x30, None)
        for face in payload['faces']]


def emitted_rows(built, detail, plan, emission):
    joints = built.details[detail]['joints']
    pairs = {int(k): v for k, v in emission['pair_tables'].items()}
    D.need(set(pairs) == set(range(32)) and all(j.dl == pairs[j.index] for j in joints),
        'Actual high/low descriptors must retain all32 owned pre/current pair targets')
    contexts = contexts_for(built, joints, pairs, emission['appended_source_base'])
    draws = [(row['owner'], row['DL']) for row in contexts if row['DL'] is not None]
    geometry, _ = MF.decode_model(built, joints, {}, draws, carry_state=True)
    D.need(len(joints) == 32 and len(geometry.tris) == 2343, 'Actual32 descriptor/2343 native pass form required')
    rows, materials, tile_formats = [], {}, {}
    for key, material in geometry.materials.items():
        tile, spec, words = emitted_tile(built.char, material, plan)
        tex = MF.decode_texture(built.char, material['img'], *material['tile'], 64, 32, material['pal'])
        D.need(np.array_equal(tex, np.asarray([MF.rgba16(int(v)) for v in words.flat], np.uint8).reshape(32, 64, 4)),
            'Actual mixed CI4/CI8/TLUT decoder pixels differ from independently audited emitted words')
        light = shading(material)
        render_mode = material['state'].get((0xE2, 0), (0xE200001C, 0xC4112078))[1]
        D.need(material['tex_on'] and render_mode & 0x30 == 0x30 and (render_mode >> 16) & 3 != 0,
            'Actual opaque/default fighter depth mode required; unsupported blending must not be forced off')
        alpha = PV.combine(light[0], tex.astype(float) / 255, np.ones(tex.shape[:2] + (3,)), light[1], light[2])[..., 3]
        D.need(np.all((alpha == 0) | (alpha == 1)), 'CPU binary-alpha preview does not cover this actual combiner')
        D.need(material['state'].get((0xE3, 0x12)) == (0xE3001201, 0) and
            material['state'].get((0xE2, 0x1E)) == (0xE2001E01, 1) and
            material['state'].get((0xF9, 0)) == (0xF9000000, 8),
            'Actual point filter/binary threshold commands changed; do not repair them for preview')
        materials[key] = (tex, light, material['geom'] & 0x600, render_mode & 0x30)
        tile_formats[tile] = spec['format']
    D.need(Counter(tile_formats.values()) == {'CI4': 11, 'CI8': 33}, 'All44 exact mixed native tiles must be reachable')
    corners = []
    for tri in geometry.tris:
        tex, light, cull, zmode = materials[tri.material]
        p, normals, colors, st = [], [], [], []
        for owner, position, normal, uv, color in tri.corners:
            matrix = joints[owner].world
            p.append((matrix @ np.r_[position, 1.])[:3] * D.SIZE)
            n = np.linalg.inv(matrix[:3, :3]).T @ np.asarray(normal, float)
            D.need(np.linalg.norm(n) > 0 and color[3] == 255, 'Actual native normal/vertex alpha unsupported by bounded preview')
            normals.append(n / np.linalg.norm(n))
            srgb = np.asarray(color[:3], float) / 255
            colors.append([*np.where(srgb <= .04045, srgb / 12.92, ((srgb + .055) / 1.055) ** 2.4), 1.])
            st.append((np.asarray(uv) - tri.tile_ul) / [64., 32.])
            corners.append((owner, tuple(position), tuple(normal), tuple(uv), tuple(color)))
        rows.append((np.asarray(p), np.asarray(st), tex, None, dict(s='clamp', t='clamp'), False,
            (np.asarray(normals), np.asarray(colors)), cull, light, zmode, None))
    return rows, dict(actual_masked_TRI_passes=len(rows), actual_tiles=44, actual_formats=dict(Counter(tile_formats.values())),
        actual_corner_SHA256=hashlib.sha256(repr(corners).encode()).hexdigest(),
        explicit_descriptor_parent_pre_current_post_flattening=True, actual_pair_contexts=contexts,
        indexed_texels_TLUT_ST_F2_normals_vertex_colors_and_culling_decoded=True)


def coverage_rows(rows):
    """Separate white silhouette using the same sampled binary alpha and cull."""
    result = []
    flat = (PV.GAME_CC, np.ones(4), np.ones(4), False, np.ones(3), np.zeros(3))
    for p, uv, tex, color, wrap, blend, (normal, vertex_color), cull, light, zmode, layer in rows:
        mask_texture = tex.copy()
        mask_texture[..., :3] = 255
        result.append((p, uv, mask_texture, color, wrap, blend, (normal, np.ones((3, 4))), cull, flat, zmode, layer))
    return result


def titled(image, text):
    out = Image.new('RGB', (image.width, image.height + 46), (18, 24, 33))
    out.paste(image, (0, 34))
    draw = ImageDraw.Draw(out)
    draw.text((6, 4), text, fill='white')
    draw.text((6, 18), 'Actual neutral source/model bytes | CPU proxy, not GPU', fill=(195, 205, 220))
    return out


def require_v3_allocations(built, emission, audit):
    """Read actual owned header/table/byte-flags/COMMON assets; no fixture repair."""
    D.need(emission['actual_donor_skeleton_ids'] == [1] and
        emission['explicit_new_own_skeleton_header_and_three32_tables'] and
        audit['actual_donor_skeleton_ids'] == [1] and audit['explicit_own_skeleton_ids'] == [1,2,3] and
        audit['fresh4_word_header_and_three32_tables_verified'] and audit['actual_auxiliary_NULL_entry_containers_verified'],
        'Actual V3 explicit own allocations are required; donor history has only one active form')
    declared = emission['model_Main_contract']; header = declared['fresh_skeleton_header']
    tables = {int(k):v for k,v in declared['own_skeleton_tables'].items()}
    pairs = {int(k):v for k,v in emission['pair_tables'].items()}
    D.need(built.ptr_main(built.attr+MF.A_SKELETON) == ('main',header) and
        header >= emission['original_main_bytes'] and header+16 <= len(built.main) and
        built.main[built.attr:built.attr+4] == bytes.fromhex('40200000') and
        MF.u32(built.main,header) == declared['actual_skeleton_selector_new'] and
        set(tables) == set(built.skeletons) == {1,2,3} and len(set(tables.values())) == 3,
        'Actual fresh4-word selector/header/three distinct own forms/defaultSize differs')
    for sid,at in tables.items():
        D.need(at >= header+16 and at+32*8 <= len(built.main) and
            built.ptr_main(header+sid*4) == ('main',at) and set(built.skeletons[sid]) == set(range(32)) and
            all(built.ptr_main(at+i*8) == ('char',pairs[i]) and built.main[at+i*8+4:at+i*8+8] == bytes((1,0,0,0)) for i in range(32)),
            'Actual electric32 entries require genuine pair targets and u8 flags01000000')
    auxiliary = emission['genuine_auxiliary_arrays']; common = built.ptr_main(built.attr+MF.A_COMMONPARTS)
    D.need(set(auxiliary) == {'mobjsubs','costume_matanim'} and len(set(auxiliary.values())) == 2 and
        emission['genuine_auxiliary_array_entries'] == 32 and emission['genuine_auxiliary_array_bytes_each'] == 128 and
        common is not None and common[0] == 'main', 'Actual COMMON source32 containers are required')
    for at in auxiliary.values():
        D.need(emission['appended_source_base'] <= at and at+128 <= len(built.char) and
            built.char[at:at+128] == bytes(128) and all(at+i*4 not in built.char_int for i in range(32)),
            'Genuine auxiliary char arrays must contain32 real unrelocated NULL entries')
    for detail in (0,1):
        at = common[1]+16*detail
        D.need(built.ptr_main(at+4) == ('char',auxiliary['mobjsubs']) and
            built.ptr_main(at+8) == ('char',auxiliary['costume_matanim']) and built.main[at+12]&15 == 1,
            'Actual high/low COMMON pointers/mode must remain source assets, never fixture replacements')


def require_v4_return_state_contract(built, emission, audit, tiles):
    """Actual45 state targets and reviewed RETURN receipts, no flat-DL assumption."""
    D.need(emission['capacity_ledger_sha256'] == audit['capacity_ledger_sha256'] ==
        'eaa2dd7a58ca8ab70935b40979eec9c220a2aee46c836b78846e0a0e93f5cccb' and
        emission['global_VTX_batch_and_DL_pooling_unchanged'] and emission['material_programs_state_only_single_return_level'] and
        audit['shared44_material_plus_one_real_header_exact_state_programs_and_bounded_RETURNs_verified'] and
        len(built.char) == emission['native_character_bytes'] == 259920 <= D.CAP,
        'Actual V4 measured-capacity/complete-File/state-only RETURN contracts required')
    programs = validate_state_programs(built,emission,tiles)
    D.need(len(programs) == 45 and Counter(p['kind']for p in programs.values()) == {'material':44,'prologue':1} and
        set(audit['forms']) == {'hi','lo','electric1','electric2','electric3'},
        'Actual45 explicit state-only targets and all five audited draw routes required')
    for form,trace in audit['forms'].items():
        D.need(trace['actual_bounded_state_only_calls'] == sum(emission['material_setup_runs'].values()) == 1470 and
            trace['actual_real_header_returns'] == len(emission['actual_contexts']) and
            trace['all2343_ordered_TRI_corners_exact'] and trace['actual_peak_retained'] == 22 and
            trace['actual_retained_load_episodes'] == 270 and trace['actual_maximum_scratch_slot_count'] <= 9,
            'Actual RETURN/source/cache counts differ from the complete source schedule')
        returns = [row for context in trace['actual_contexts']for row in context['actual_state_only_call_returns']]
        D.need(Counter(row['kind']for row in returns) == {'material':1470,'prologue':len(emission['actual_contexts'])},
            'Every material/header call must have its explicit bounded return receipt')
        for row in returns:
            field,target = row['call_field'],row['target']
            D.need(field%8 == 0 and 0 <= field < len(built.char)-7 and target in programs and
                built.char_int.get(field+4) == target and MF.u32(built.char,field) == 0xDE000000 and
                row['return_to'] == field+8 and row['kind'] == programs[target]['kind'] and
                row['material'] == programs[target]['material'] and
                row['alpha_active_on_RETURN'] == (row['kind']=='material'),
                'Actual returning G_DL target/word/caller-resume/alpha receipt differs')


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing sole lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('fit', 'tiles', 'source', 'model', 'audit', 'output'):
        parser.add_argument('--' + key, type=Path, required=True)
    for key in ('source-export-sha256', 'emission-sha256', 'cache-sha256'):
        parser.add_argument('--' + key, required=True)
    args = parser.parse_args()
    for key in ('source_export_sha256', 'emission_sha256', 'cache_sha256'):
        D.need(re.fullmatch('[0-9a-f]{64}', getattr(args, key)) is not None, 'Explicit actual positive receipt identities required')
    args.output = args.output.resolve()
    args.output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='dragonite-actual-paired44-native32-neutral-visuals-v4', pass_render=False,
        visually_accepted=False, native_CPU_GPU_motion_or_gameplay_verified=False, installed=False, views=[], comparisons=[])
    try:
        D.need(D.sha(MODEL_READY_PATH) == MODEL_READY, 'Unchanged paired62 model/motion helper readiness required')
        frozen = D.read(MODEL_READY_PATH)
        D.need(all(D.sha(ROOT / name) == value for name, value in frozen['helper_sha256'].items()) and
            all(D.sha(name) == value for name, value in frozen['actual_input_RAW_sha256'].items()),
            'A paired62/original44 helper or immutable model/motion/source input changed')
        fit, plan, inputs = D.prerequisites(args.fit.resolve(), args.tiles.resolve())
        source_path, emission_path, cache_path = args.source / 'source-export.json', args.model / 'native-model.json', args.audit / 'native-model-cache-audit.json'
        source, emission, audit = D.read(source_path), D.read(emission_path), D.read(cache_path)
        D.need(args.source_export_sha256 == SOURCE_EXPORT and D.sha(source_path) == SOURCE_EXPORT and
            source['schema'] == 'dragonite-neutral785-1554-native32-source-export-v1' and source['pass_source_export'] and
            source['helper_sha256'] == frozen['helper_sha256']['scripts/dragonite/export_neutral_geometry_v1.py'] and
            D.sha(emission_path) == args.emission_sha256 and emission['schema'] == 'dragonite-native32-parent-current-indexed44-model-v4' and
            emission['pass_emission'] and emission['native_commonparts_modelparts_electric_parent_current_lowflags'] == 1 and
            emission['source_export_sha256'] == args.source_export_sha256 and
            emission['helper_sha256'] == frozen['helper_sha256']['scripts/dragonite/emit_prepost_model_v4.py'] and
            D.sha(cache_path) == args.cache_sha256 and audit['schema'] == 'dragonite-actual-prepost32-indexed44-cache-audit-v4' and
            audit['pass_all'] and audit['paired_pre_parent_post_current_semantics_explicit'] and
            audit['actual_emission_sha256'] == args.emission_sha256 and
            audit['helper_sha256'] == frozen['helper_sha256']['scripts/dragonite/audit_prepost_model_v4.py'],
            'Actual source42b and completed paired1f97c3ce/66321169 emission/cache receipt identities required')
        D.need((audit['actual_native_tiles'], audit['actual_source_vertices'], audit['actual_source_faces'],
            audit['actual_source_references'], audit['actual_native_descriptors'], audit['actual_ordinary_parser_entries']) == (44, 785, 1554, 27, 32, 30) and
            audit['actual_formats'] == {'CI4': 11, 'CI8': 33} and audit['exact_pixel_filter_alpha_coverage_words'] and
            audit['maximum_source_int16_plus_Float32_descriptor_error_at_Size2_5'] <= 2. and
            audit['default_actor_Size'] == emission['default_actor_Size'] == 2.5 and emission['no_actor_Size_baked_in_positions'],
            'Independent mixed44/source2/Size2.5-once gates failed')
        payload_path = args.source / 'source-geometry.json'
        D.need(D.sha(payload_path) == GEOMETRY == source['source_geometry_sha256'] == emission['source_geometry_sha256'] and
            D.sha(emission['source_payload']) == D.sha(payload_path), 'Actual exported source geometry differs')
        payload = D.read(payload_path)
        D.need(payload['source_candidate_sha256'] == D.SOURCE and payload['tile_plan_sha256'] == D.TILES and
            payload['geometry_values_are_native_before_actor_Size'] and payload['actor_Size'] == D.SIZE and
            len(payload['source_positions_native']) == 785 and len(payload['faces']) == 1554 and
            len(payload['vertices785_reference']['bones']) == 27, 'Complete actual source785/1554/27 reference required')
        D.need(D.sha(args.model / 'character.bin') == emission['character_sha256'] and
            D.sha(args.model / 'main.bin') == emission['main_sha256'], 'Audited actual model/Main bytes changed')
        protected = {str(source_path.resolve()): args.source_export_sha256, str(emission_path.resolve()): args.emission_sha256,
            str(cache_path.resolve()): args.cache_sha256, str(payload_path.resolve()): D.sha(payload_path),
            str((args.model / 'character.bin').resolve()): emission['character_sha256'],
            str((args.model / 'main.bin').resolve()): emission['main_sha256'], **inputs}
        originals = [Path(p) for p, h in fit['original_supplied_files'].items() if h == plan['source_texture_sha256']]
        D.need(len(originals) == 1, 'Unique actual selected original512 texture required')
        original = np.asarray(Image.open(originals[0]).convert('RGBA'), np.uint8)
        candidate = np.asarray(Image.open(plan['candidate_image']).convert('RGBA'), np.uint8)
        D.need(original.shape == (512, 512, 4) and candidate.shape == (256, 256, 4), 'Original512/reviewed256 dimensions changed')
        built = MF.load(args.model / 'main.bin', args.model / 'character.bin', *emission['main_heads'], emission['character_head'])
        require_v3_allocations(built,emission,audit)
        require_v4_return_state_contract(built,emission,audit,plan)
        D.need(D.sha(args.model/'main_reqlist.txt') == emission['main_requests_sha256'], 'Actual V4 request bytes changed')
        rows = {'original512': source_rows(payload, original), 'source256': source_rows(payload, candidate)}
        decoded = {}
        for detail in ('hi', 'lo'):
            rows[detail], decoded[detail] = emitted_rows(built, detail, plan, emission)
        for view, yaw in (('front', 0.), ('side', -np.pi / 2)):
            bounds = [PV.bounds_of(row, yaw, 0.) for row in rows.values()]
            low = np.min([b[0] for b in bounds], axis=0); high = np.max([b[1] for b in bounds], axis=0)
            center = (low + high) / 2; half = (high - low) * .57; low, high = center - half, center + half
            raw, masks = {}, {}
            for label, triangles in rows.items():
                image = PV.render(triangles, yaw, 512, (low, high))
                mask_image = PV.render(coverage_rows(triangles), yaw, 512, (low, high))
                mask = np.asarray(mask_image)[:, :, 0] == 255
                ys, xs = np.nonzero(mask)
                D.need(len(xs) > 0 and min(xs.min(), ys.min(), image.width - 1 - xs.max(), image.height - 1 - ys.max()) >= 16,
                    'Actual source/emitted coverage clips the fixed neutral frame')
                path = args.output / (label + '-' + view + '.png')
                titled(image, label + ' / ' + view).save(path)
                result['views'].append(dict(subject=label, view=view, path=str(path), sha256=D.sha(path),
                    actual_coverage_pixels=int(len(xs)), framing_margin_pixels=int(min(xs.min(), ys.min(), image.width - 1 - xs.max(), image.height - 1 - ys.max()))))
                raw[label], masks[label] = image, mask
            reverse = PV.render(list(reversed(rows['hi'])), yaw, 512, (low, high))
            order_delta = ImageChops.difference(raw['hi'], reverse)
            diff = ImageChops.difference(raw['source256'], raw['hi'])
            high_low = ImageChops.difference(raw['hi'], raw['lo'])
            d = np.asarray(diff); od = np.asarray(order_delta)
            result['comparisons'].append(dict(view=view, source256_vs_hi_missing_CPU_coverage=int(np.sum(masks['source256'] & ~masks['hi'])),
                source256_vs_hi_extra_CPU_coverage=int(np.sum(masks['hi'] & ~masks['source256'])),
                source256_vs_hi_max_RGB_difference=int(d.max()), source256_vs_hi_RGB_RMS=float(np.sqrt(np.mean(d.astype(float) ** 2))),
                reverse_pass_order_changed_CPU_pixels=int(np.any(od, axis=2).sum()), reverse_pass_order_max_RGB_difference=int(od.max()),
                high_low_CPU_pixels_exact=high_low.getbbox() is None,
                differences_include_int16_surface_normal_ST_palette_and_preview_lighting_changes_not_a_GPU_seam_verdict=True))
            panel = [titled(raw[k], k + ' / ' + view) for k in ('original512', 'source256', 'hi', 'lo')]
            panel += [titled(diff.point(lambda x: min(x * 4, 255)), 'source256-hi RGB difference x4'),
                titled(order_delta.point(lambda x: min(x * 4, 255)), 'reversed-pass CPU difference x4')]
            board = args.output / ('comparison-' + view + '.png'); PV.hstack(panel).save(board)
            result['comparisons'][-1].update(board=str(board), board_sha256=D.sha(board), fixed_bounds=[low.tolist(), high.tolist()])
        D.need(len(result['views']) == 8 and all(D.sha(p) == h for p, h in protected.items()), 'All8 neutral views and unchanged actual inputs required')
        result.update(pass_render=True, source_export_sha256=args.source_export_sha256, actual_emission_sha256=args.emission_sha256,
            independent_cache_audit_sha256=args.cache_sha256, helper_sha256=D.sha(__file__), retained_paired62_readiness_sha256=MODEL_READY,
            genuine_V3_header_u8_tables_COMMON_asserted=True, V4_state_RETURNs_asserted=True, decoded_actual_forms=decoded, actor_Size_applied_once=2.5, actual_source_vertices=785, actual_source_faces=1554,
            actual_reference_bones=27, preserved_actual_input_RAW_sha256=protected,
            boundaries=['Descriptor-parent pre/current-post flattening is offline; native constructor/preload suppression diagnosis remains separate',
                'Four actual emitted high/low front/side and four unmodified source512/256 neutral texture views',
                'All source surfaces come from the actual Blender export, not an approximate replacement or procedural body',
                'Actual emitted VTX/TRI/ST/F2/indexed/TLUT/color/normal/cull/combiner bytes are decoded; binary alpha and point filter stay unchanged',
                'CPU orthographic shading/coverage/depth ties are approximate; reversed-pass differences are witnesses, not native RDP failures',
                'Original512 versus reduced256 is explicitly separate; difference panels include surface/normal/ST packing changes',
                'No Blender save, model/Main/source/material/texture edit; no animation578/constructor/physics/File/heap/GPU/gameplay acceptance'])
        D.write(args.output / 'neutral-visuals.json', result)
    except BaseException:
        result['exception'] = traceback.format_exc()
        (args.output / 'exception.txt').write_text(result['exception'], encoding='utf-8')
        D.write(args.output / 'neutral-visuals.json', result)
        raise


if __name__ == '__main__':
    main()
