"""Independent emitted VTX/TRI/cache/ST/indexed-pixel Dragonite32 audit.

Reads actual model/Main bytes. Does not call the writer or its tile encoder.
Source2 at defaultSize2.5, native cap262140/cache32/MIN9 remain unchanged.
"""
import argparse
from collections import Counter
import os
from pathlib import Path
import struct
import sys
import traceback

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import model_files as MF
import jointattrs as JAT
import legs
import figatree as FT
from scripts.dragonite import native_model_data_v1 as D


def cyclic(corners):
    return min(tuple(corners[i:] + corners[:i]) for i in range(3))


def expected(payload, fit, plan):
    counter, errors = Counter(), []
    worlds = [np.asarray(j['bind_world_native']) for j in fit['joints']]
    inverse = [np.linalg.inv(m) for m in worlds]
    for face in payload['faces']:
        corners = []
        for k, vertex in enumerate(face['vertices']):
            owner = face['owners'][k]; point = np.asarray(payload['source_positions_native'][vertex])
            local = (inverse[owner] @ np.r_[point, 1.])[:3]; packed = np.rint(local).astype(int)
            normal = inverse[owner][:3, :3] @ face['native_normals'][k]; normal /= np.linalg.norm(normal)
            n = np.clip(np.rint(normal * 127), -127, 127).astype(int)
            st = np.rint((np.asarray(face['native_ST_texels'][k]) + plan['native_global_ST_bias_texels']) * 32).astype(int)
            D.need(np.abs(packed).max() <= 32767 and np.abs(st).max() <= 32767, 'Independent native position/ST signed16 range failed')
            corners.append(tuple(map(int, (owner, *packed, *n, *st))))
            errors.append(float(np.linalg.norm((worlds[owner] @ np.r_[packed, 1.])[:3] - point) * D.SIZE))
        for tile in face['tile_passes']:
            counter[(','.join(map(str, tile)), cyclic(corners))] += 1
    D.need(sum(counter.values()) == 2343, 'All actual1554/2343 source whole-triangle passes required')
    return counter, errors


def emitted_tile(char, material, plan):
    matches = []
    for key, row in plan['tiles'].items():
        siz = 0 if row['format'] == 'CI4' else 1
        if material['tile'] != (2, siz) or material['size'] != (64, 32) or tuple(material['ul']) != tuple(row['native_render_tile_UL_texels']):
            continue
        image, palette = material['img'], material['pal']
        D.need(image is not None and palette is not None, 'Actual indexed image/TLUT pointers required')
        image_bytes = char[image:image + row['native_texel_bytes']]; palette_bytes = char[palette:palette + row['native_palette_bytes']]
        if image_bytes != Path(row['image']).with_suffix('.texture.bin').read_bytes() or palette_bytes != Path(row['image']).with_suffix('.palette.bin').read_bytes():
            continue
        D.need(len(image_bytes) <= 2048 and material['tlut_n'] == len(palette_bytes) // 2 and
            material['wrap'][:2] == (2, 2) and material['scale'] == (1., 1.),
            'Actual native indexed TMEM/format/palette/clamp/ST-scale fields differ')
        state = material['state']
        for command in ((0xE3001201, 0), (0xE2001E01, 1), (0xE2001300, 0x1000), (0xF9000000, 8)):
            op, sub = command[0] >> 24, (command[0] >> 8) & 255
            D.need(state.get((op, sub if op in (0xE2, 0xE3) else 0)) == command,
                'Actual native point filter/alpha comparison/coverage command differs')
        raw = np.frombuffer(image_bytes, np.uint8)
        indices = np.column_stack((raw >> 4, raw & 15)).reshape(-1) if siz == 0 else raw
        pal = np.frombuffer(palette_bytes, '>u2'); D.need(int(indices.max()) < len(pal), 'Actual native palette index out of bounds')
        words = pal[indices].reshape(32, 64)
        D.need(not np.any(words[0] & 1) and not np.any(words[-1] & 1) and
            not np.any(words[:, 0] & 1) and not np.any(words[:, -1] & 1), 'Actual native transparent clamp border changed')
        matches.append((key, row, words))
    D.need(len(matches) == 1, 'Actual emitted texture/TLUT/F2 does not identify one exact reviewed tile')
    return matches[0]


def cache_trace(char, ptrs, draws):
    """Observe actual32 slots and every load episode/last cross-owner consumer."""
    cache, episodes, events, triangles, loads = [None] * 32, {}, 0, 0, 0
    for owner, start in draws:
        at = start
        alpha_compare = coverage_alpha = 0
        for _ in range(100000):
            w0, w1 = struct.unpack_from('>2I', char, at); op = w0 >> 24; events += 1
            if op == 1:
                n = (w0 >> 12) & 255; slot = ((w0 & 4095) >> 1) - n
                D.need(n > 0 and 0 <= slot and slot + n <= 32 and at + 4 in ptrs, 'Actual VTX load violates native cache32/relocation')
                D.need(w0 == 0x01000000 | (n << 12) | ((slot + n) << 1), 'Actual VTX reserved/slot bits differ')
                address = ptrs[at + 4]
                D.need(address + n * 16 <= len(char), 'Actual VTX load escapes emitted model')
                for i in range(n):
                    episode = len(episodes); cache[slot + i] = episode
                    episodes[episode] = dict(owner=owner, slot=slot + i, born=events, last_foreign=None)
                loads += 1
            elif op in (5, 6):
                D.need(w1 == 0 if op == 5 else w1 >> 24 == 0, 'Actual TRI reserved word/bits differ')
                words = [w0] + ([w1] if op == 6 else [])
                for word in words:
                    raw_slots = [word >> shift & 255 for shift in (16, 8, 0)]
                    D.need(all(v <= 62 and not v & 1 for v in raw_slots), 'Actual TRI has malformed native doubled-slot indices')
                    slots = [v // 2 for v in raw_slots]
                    D.need(all(i < 32 and cache[i] is not None for i in slots), 'Actual TRI reads unloaded/out-of-range native slot')
                    for i in slots:
                        episode = episodes[cache[i]]
                        D.need(episode['owner'] <= owner, 'Actual TRI reaches an owner drawn later')
                        if episode['owner'] != owner: episode['last_foreign'] = events
                    triangles += 1
            elif op == 0xDF:
                D.need(alpha_compare == coverage_alpha == 0, 'Actual drawing DL leaks alpha compare/coverage state at return')
                break
            else:
                D.need(op in (0xE7,0xE8,0xE6,0xF5,0xF2,0xFD,0xF0,0xF3,0xD7,0xE3,0xE2,0xFC,0xFA,0xFB,0xF9,0xDB,0xD9),
                    'Undeclared primitive/cache/matrix/nested command in ordinary indexed model')
                if w0 == 0xE2001E01: alpha_compare = w1
                if w0 == 0xE2001300: coverage_alpha = w1
            at += 8
        else:
            raise ValueError('Actual DL has no bounded END')
    changes = Counter(); retained = [row for row in episodes.values() if row['last_foreign'] is not None]
    for row in retained:
        D.need(row['slot'] >= 9, 'Actual retained seam vertex consumes unchanged MIN9 scratch region')
        changes[row['born']] += 1; changes[row['last_foreign']] -= 1
    live = maximum = 0
    for time in sorted(changes): live += changes[time]; maximum = max(maximum, live)
    D.need(maximum <= 23 and triangles == 2343, 'Actual emitted lifetime/face cache budget differs')
    return dict(actual_VTX_load_commands=loads, actual_TRI_passes=triangles, actual_load_episodes=len(episodes),
        actual_foreign_retained_episodes=len(retained), actual_peak_live_retained=maximum, cache=32, MIN_FREE_SLOTS=9)


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing sole lease required')
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('fit', 'tiles', 'model', 'output'): p.add_argument('--' + key, type=Path, required=True)
    p.add_argument('--emission-sha256', required=True); a = p.parse_args(); a.output = a.output.resolve(); a.output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='dragonite-actual-indexed44-source32-model-cache-audit-v1', pass_all=False,
        installed=False, native_CPU_GPU_or_motion_verified=False, forms={})
    try:
        fit, plan, inputs = D.prerequisites(a.fit.resolve(), a.tiles.resolve())
        proof = D.read(a.model / 'native-model.json')
        D.need(D.sha(a.model / 'native-model.json') == a.emission_sha256 and proof['pass_emission'] and
            D.sha(a.model / 'character.bin') == proof['character_sha256'] and D.sha(a.model / 'main.bin') == proof['main_sha256'],
            'Actual source-derived emitted model/Main receipt and bytes required')
        payload = D.read(proof['source_payload']); D.need(D.sha(proof['source_payload']) == proof['source_geometry_sha256'], 'Actual source payload changed')
        expected_faces, packing_errors = expected(payload, fit, plan)
        built = MF.load(a.model / 'main.bin', a.model / 'character.bin', *proof['main_heads'], proof['character_head'])
        D.need(len(built.char) <= D.CAP and len(built.details['hi']['joints']) == 32 and len(built.details['lo']['joints']) == 32 and
            MF.f32(built.main, built.attr) == 2.5 and JAT.joint_attrs(built)['setup'] == fit['native_joint_attributes']['setup'] and
            JAT.joint_attrs(built)['hidden'] == fit['native_joint_attributes']['hidden'] and
            JAT.joint_attrs(built)['animlock'] == fit['native_joint_attributes']['animlock'] and
            len(FT.joint_order(built, 0)) == 30, 'Actual cap32/ordinary30/profile/hidden/locks/default Size differs')
        for row, joint in zip(fit['joints'], built.details['hi']['joints']):
            if row['original_carrier_index'] in (5, 14, 27):
                values = row['bind_local_values']
                D.need(np.array_equal(np.asarray([*joint.t, *joint.r, *joint.s], np.float32),
                    np.asarray([values[k] for k in ('tx','ty','tz','rx','ry','rz','sx','sy','sz')], np.float32)),
                    'Authoritative original native helper local TRS changed')
        current, expected_foot, off, note = legs.check(built)
        D.need(expected_foot is not None and not off and not note, 'Actual emitted own +X leg/slope request contract failed')
        actual_worlds = [j.world for j in built.details['hi']['joints']]
        max_error = 0.
        for face in payload['faces']:
            for k, vertex in enumerate(face['vertices']):
                owner = face['owners'][k]; point = np.asarray(payload['source_positions_native'][vertex])
                inv = np.linalg.inv(np.asarray(fit['joints'][owner]['bind_world_native']))
                local = np.rint((inv @ np.r_[point, 1.])[:3])
                max_error = max(max_error, float(np.linalg.norm((actual_worlds[owner] @ np.r_[local, 1.])[:3] - point) * 2.5))
        D.need(max_error <= 2.0, 'Actual Float32 descriptor/int16 source surface exceeds unchanged2 at Size2.5')
        forms = [(label, built.details[label]['joints'], [(j.index, j.dl) for j in built.details[label]['joints'] if j.dl is not None]) for label in ('hi', 'lo')]
        forms += [('electric' + str(sid), built.details['hi']['joints'], [(i, row['dl']) for i, row in sorted(table.items())]) for sid, table in built.skeletons.items()]
        tiles_seen = {}
        for label, joints, draws in forms:
            D.need(all(dl >= proof['appended_source_base'] for _, dl in draws), 'Active form retained a guide body display list')
            trace = cache_trace(built.char, built.char_int, draws)
            geometry, _ = MF.decode_model(built, joints, {}, draws, carry_state=True)
            actual = Counter()
            for tri in geometry.tris:
                key, row, words = emitted_tile(built.char, geometry.materials[tri.material], plan)
                D.need(tuple(tri.tile_ul) == tuple(row['native_render_tile_UL_texels']), 'Actual triangle F2 offset differs')
                tiles_seen[key] = words
                corners = [tuple(map(int, (owner, *pos, *normal, round(st[0] * 32), round(st[1] * 32)))) for owner, pos, normal, st, rgba in tri.corners]
                actual[(key, cyclic(corners))] += 1
            D.need(actual == expected_faces and len(geometry.tris) == 2343, 'Actual emitted native cache/UV/material lost, duplicated or rebound source corners')
            result['forms'][label] = dict(exact_source_whole_triangle_pass_multiset=True, **trace)
        D.need(set(tiles_seen) == set(plan['tiles']), 'All44 actual indexed tiles must be reachable')
        rgba = np.asarray(Image.open(plan['candidate_image']).convert('RGBA'), np.uint16)
        candidate = ((rgba[:, :, 0] >> 3) << 11) | ((rgba[:, :, 1] >> 3) << 6) | ((rgba[:, :, 2] >> 3) << 1) | (rgba[:, :, 3] >= 128)
        comparisons = 0
        (a.output / 'actual-native-tiles').mkdir()
        for key, words in tiles_seen.items():
            row = plan['tiles'][key]; y, x = np.nonzero(words & 1); ox, oy = row['source_virtual_origin']
            D.need(len(x) == row['source_cells'] and np.array_equal(words[y, x], candidate[(oy + y - 1) % 256, (ox + x - 1) % 256]),
                'Actual emitted reachable indexed texel differs from reviewed256 native5551 color')
            comparisons += len(x)
            pixels = np.stack((((words >> 11) & 31) * 255 // 31, ((words >> 6) & 31) * 255 // 31,
                ((words >> 1) & 31) * 255 // 31, (words & 1) * 255), axis=2).astype(np.uint8)
            Image.fromarray(pixels).save(a.output / 'actual-native-tiles' / (key.replace(',', '_') + '.png'))
        D.need(comparisons == 45719 and not built.textureparts and all(not part['flags'] and part['mobjsubs'] is None and part['scripts'] is None
            for variants in built.modelparts.values() for pair in variants for part in pair), 'Actual native tile coverage/expression/head contract differs')
        D.need(all(D.sha(path) == value for path, value in inputs.items()), 'Audit changed an immutable source input')
        result.update(pass_all=True, actual_emission_sha256=a.emission_sha256, actual_native_pixel_comparisons=comparisons,
            actual_native_tiles=44, actual_formats=plan['formats'], actual_source_faces=1554, actual_masked_passes=2343,
            actual_source_vertices=785, actual_source_references=27, actual_native_descriptors=32, actual_ordinary_parser_entries=30,
            maximum_source_int16_plus_Float32_descriptor_error_at_Size2_5=max_error, source_surface_bound=2.,
            maximum_int16_packing_error_authoritative_frames_at_Size2_5=max(packing_errors),
            default_actor_Size=2.5, actor_Size_applied_once_to_comparison=True, actual_foot=current,
            native_cap=D.CAP, actual_character_bytes=len(built.char), exact_pixel_filter_alpha_coverage_words=True,
            actual_input_RAW_sha256=inputs, helper_sha256=D.sha(__file__),
            source578_motion_constructor_own_physics_visual_GPU_and_package_adoption_pending=True)
        D.write(a.output / 'native-model-cache-audit.json', result)
    except BaseException:
        result['exception'] = traceback.format_exc(); (a.output / 'exception.txt').write_text(result['exception'], encoding='utf-8')
        D.write(a.output / 'native-model-cache-audit.json', result); raise


if __name__ == '__main__':
    main()
