"""Uninstalled Dragonite32 model/Main study using existing native cache writer.

All original whole1554 triangles remain;44 exact reviewed indexed tiles draw
2343 masked passes. No new source vertices, palette reduction or cache/cap waiver.
"""
import argparse
import copy
import os
from pathlib import Path
import struct
import sys
import traceback

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import gbi_writer as GW
import import_fighter as IF
import materials as MAT
import model_files as MF
import jointmap as JM
import jointattrs as JAT
import gamedata as GD
import legs
from SSB import N64, SSBtbl
from scripts.dragonite import native_model_data_v1 as D


class Tile(MAT.Material):
    def __init__(self, name, row):
        self.row = row
        super().__init__(name, None, b'', str(Path(row['image']).parent), [MAT.load_indexed(row['image'])],
            dict(row['props'], n64_format=row['format']), 1)
        D.need(not self.warnings and not self.uses_mobj() and self.cutout and self.ci and
            (self.w, self.h) == (64, 32) and len(self.images[0]) == row['native_texel_bytes'] and
            len(self.palettes[0]) == row['native_palette_bytes'] and
            self.images[0] == Path(row['image']).with_suffix('.texture.bin').read_bytes() and
            self.palettes[0] == Path(row['image']).with_suffix('.palette.bin').read_bytes(),
            'Exact reviewed native indexed tile/encoder bytes required')

    def block(self, mobj_index):
        data, fix = super().block(mobj_index)
        data = bytearray(data)
        offsets = [i for i in range(0, len(data), 8) if data[i] == 0xF2]
        D.need(len(offsets) == 1, 'Exactly one native render tile origin required')
        x, y = self.row['native_render_tile_UL_texels']
        D.need(0 <= x and x + 63 <= 1023 and 0 <= y and y + 31 <= 1023, 'Native F2 origin/extent exceeds10.2')
        struct.pack_into('>2I', data, offsets[0], 0xF2000000 | ((x * 4) << 12) | (y * 4),
            (((x + 63) * 4) << 12) | ((y + 31) * 4))
        return bytes(data), fix


class Tiles:
    flip_v = False

    def __init__(self, plan):
        MAT.FLIP_V = False
        self.materials = {name(key): Tile(name(key), row) for key, row in plan['tiles'].items()}

    def get(self, key): return self.materials[key]
    def has(self, key): return key in self.materials
    def order(self, keys): return sorted(keys)


def name(key):
    return 'DragoniteTile_' + key.replace(',', '_')


def source_object(payload, plan):
    positions, normals, uv, owners, triangles, seen = [], [], [], [], [], {}
    bias = np.asarray(plan['native_global_ST_bias_texels'])
    for face in payload['faces']:
        for tile in face['tile_passes']:
            material = name(','.join(map(str, tile))); indices = []
            for k, vertex in enumerate(face['vertices']):
                st = np.asarray(face['native_ST_texels'][k]) + bias
                D.need(np.array_equal(np.rint(st * 32), st * 32) and np.abs(st * 32).max() <= 32767,
                    'Exact source-global signed16 ST required; no writer clipping')
                key = (material, vertex, face['owners'][k], tuple(face['native_normals'][k]), tuple(st))
                if key not in seen:
                    seen[key] = len(positions); positions.append(payload['source_positions_native'][vertex])
                    normals.append(face['native_normals'][k]); owners.append(face['owners'][k]); uv.append(st / [64, 32])
                indices.append(seen[key])
            triangles.append((material, np.asarray(indices, int)))
    D.need(len(triangles) == 2343 and len(set(owners)) == 24, 'Full1554 faces/2343 original whole-triangle passes/all24 owners required')
    return dict(name='DragoniteOwn785Native32', pos=np.asarray(positions), nrm=np.asarray(normals),
        uv=np.asarray(uv), joint=np.asarray(owners), col=np.ones((len(positions), 4)), tris=triangles)


def mapping(native, fit):
    layout = copy.deepcopy(native)
    for i in (7, 11): layout.details['hi']['joints'][i].parent = 2
    for joint in layout.details['hi']['joints']:
        joint.depth = 0 if joint.parent is None else layout.details['hi']['joints'][joint.parent].depth + 1
    order = fit['native_order_old_or_temporary']
    added = {old: dict(parent=order[row['parent']], head=np.asarray(row['bind_world_native'])[:3, 3].tolist(), setup=True, animlock=False)
        for old, row in zip(order, fit['joints']) if old >= 28}
    return JM.make_order(layout, order, added, parents={3: 28})


def matched_main(native, manifest, fit, descriptor, dls):
    files = manifest['fighter_files']; table = SSBtbl.fromROM(N64(Path(manifest['source']['rom']).read_bytes()))
    def unpacked_length(entry):
        return struct.unpack_from('>I', entry.data, 4)[0] if entry.data[:4] == b'vpk0' else len(entry.data)
    matches = [i for i, entry in enumerate(table) if unpacked_length(entry) == len(native.main) and bytes(entry.extract('data')) == native.main]
    D.need(len(matches) == 1, 'Actual native Main resource identity must be unique')
    ids = [v[0] for v in struct.iter_unpack('>H', table[matches[0]].idx)]
    D.need(len(ids) == len(native.main_ext), 'Actual Main external dependency order required')
    char_ids = {fid for field, fid in zip(native.main_ext, ids) if bytes(table[fid].extract('data')) == native.char}
    D.need(len(char_ids) == 1, 'Actual native character dependency identity required')
    character_id = next(iter(char_ids)); lines = ['${CHARACTER}' if fid == character_id else f'{fid:04X} retained guide resource' for fid in ids]
    reloc = JM.Relocator(native.main, files['main_int_head'], files['main_ext_head'], lines)
    jm = mapping(native, fit); notes, where = JM.main_tables(native, jm, reloc)
    changed, cleared = {}, []
    def point(field, target):
        found = [i for i, (old, _) in enumerate(reloc.ext) if reloc.fmap.get(old, old) == field]
        if found:
            D.need(len(found) == 1 and reloc.ext_lines[found[0]] == '${CHARACTER}', 'Body route crosses a different resource')
            old, _ = reloc.ext[found[0]]; reloc.ext[found[0]] = (old, target)
        else:
            D.need(MF.u32(reloc.d, field) == 0, 'New own body route must occupy a real empty field')
            reloc.add_ext(field, target, '${CHARACTER}')
        changed[field] = target
    def clear(field):
        for old, _ in reloc.ext:
            if reloc.fmap.get(old, old) == field: reloc.fmap[old] = None
        for old in reloc.int:
            if reloc.fmap.get(old, old) == field: reloc.fmap[old] = None
        struct.pack_into('>I', reloc.d, field, 0); cleared.append(field)
    common = native.ptr_main(native.attr + MF.A_COMMONPARTS)
    D.need(common is not None and common[0] == 'main', 'Actual high/low commonpart container required')
    for detail in (0, 1):
        field = common[1] + detail * 16; point(field, descriptor); clear(field + 4); clear(field + 8)
        reloc.d[field + 12] = 0  # Actual ordinary single-DL descriptor contract, not paired lowflag1.
    for old, variants in native.modelparts.items():
        owner = jm.idx(old); D.need(owner in dls, 'Actual head variant has no own source surface')
        for pair in variants:
            for part in pair:
                D.need(part['field'] is not None, 'Only actual Main-resident guide variants supported')
                field = part['field']; point(field, dls[owner])
                for delta in (4, 8, 12): clear(field + delta)
                reloc.d[field + 16] = 0
    outer = native.ptr_main(native.attr + MF.A_SKELETON)
    D.need(outer is not None and outer[0] == 'main', 'Actual native electric table container required')
    selector = MF.u32(native.main, outer[1]); mapped_selector = jm.game(selector)
    D.need(mapped_selector is not None, 'Actual skeleton selector references a removed carrier')
    struct.pack_into('>I', reloc.d, outer[1], mapped_selector)
    for sid in native.skeletons:
        at = reloc.int[outer[1] + sid * 4]
        for i in range(32):
            field = at + 8 * i
            if i in dls: point(field, dls[i])
            else: clear(field)
            struct.pack_into('>I', reloc.d, field + 4, 0)
    attrs = copy.deepcopy(fit['native_joint_attributes']); attrs['texture_parts'] = [[0, 0, 0], [0, 0, 0]]
    attr_plan = JAT.plan(native, attrs, manifest['joint_attrs'])
    D.need(not attr_plan.new and not attr_plan.unlink, 'Actual32 attributes require an undeclared extra resource')
    for field, data in attr_plan.writes: reloc.d[field:field + len(data)] = data
    hurt = []
    for i in range(11):
        field = native.attr + GD.HURTBOX_OFF + i * GD.HURTBOX_SIZE; old = struct.unpack_from('>i', native.main, field)[0]
        new = jm.game(old); D.need(new is not None, 'Guide hurtbox anchor was removed; own collision pass required first')
        struct.pack_into('>i', reloc.d, field, new); hurt.append(dict(slot=i, guide_old_joint=old, mapped_own_joint=new))
    main, ih, eh, request = reloc.finish()
    D.need(MF.f32(main, native.attr) == 2.5, 'Default Size must stay exact and be applied once by the engine')
    return main, ih, eh, request, dict(modelpart_and_skeleton_remap=notes, changed_body_fields=changed,
        cleared_inline_material_expression_fields=cleared, fitted32_joint_attributes=attrs,
        actual_skeleton_selector_old=selector, actual_skeleton_selector_new=mapped_selector,
        guide_hurtbox_anchor_remap=hurt, guide_hurtbox_extents_stats_physics_unaccepted=True,
        original_shield_resource_motion_callbacks_unaccepted=True)


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing sole lease required')
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('fit', 'tiles', 'source', 'donor', 'output'): p.add_argument('--' + key, type=Path, required=True)
    p.add_argument('--source-export-sha256', required=True); a = p.parse_args(); a.output = a.output.resolve(); a.output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='dragonite-native32-indexed44-model-Main-study-v1', pass_emission=False, installed=False, native_fighter=False)
    try:
        fit, plan, inputs = D.prerequisites(a.fit.resolve(), a.tiles.resolve())
        source = D.read(a.source / 'source-export.json'); payload = D.read(a.source / 'source-geometry.json')
        D.need(D.sha(a.source / 'source-export.json') == a.source_export_sha256 and source['pass_source_export'] and
            D.sha(a.source / 'source-geometry.json') == source['source_geometry_sha256'] and payload['source_candidate_sha256'] == D.SOURCE,
            'Actual unchanged Blender785/1554 source export receipt required')
        manifest = D.read(a.donor / 'manifest.json'); files = manifest['fighter_files']
        native = MF.load(a.donor / files['main'], a.donor / files['char'], files['main_int_head'], files['main_ext_head'], files['char_int_head'])
        obj, textures = source_object(payload, plan), Tiles(plan)
        worlds = [np.asarray(row['bind_world_native']) for row in fit['joints']]
        base = (len(native.char) + 7) & ~7; blob = GW.Blob(base); stored = {}
        def store(data):
            if data not in stored: stored[data] = blob.add(data, 8)
            return stored[data]
        prologue = next((s for s in (IF.prologue_of(native, j.dl) for j in native.details['hi']['joints'] if j.dl is not None) if len(s) >= 16), b'')
        prologue = b''.join(prologue[i:i + 8] for i in range(0, len(prologue), 8) if struct.unpack_from('>I', prologue, i)[0] != 0xE200001C)
        D.need(len(prologue) >= 16 and IF.MIN_FREE_SLOTS == 9, 'Actual guide lighting and unchanged cache32/MIN9 required')
        dls, mats = IF.build_joints([obj], worlds, textures, blob, prologue, store, max_triangle_joints=3)
        D.need(set(dls) == set(obj['joint']) and not any(mats.values()), 'All24 exact source owners require own inline DLs')
        array = bytearray()
        for row in fit['joints']:
            v = row['bind_local_values']; depth = 0 if row['parent'] is None else struct.unpack_from('>I', array, row['parent'] * 44)[0] + 1
            array.extend(struct.pack('>II9f', depth, 0, *[v[k] for k in ('tx','ty','tz','rx','ry','rz','sx','sy','sz')]))
        array.extend(struct.pack('>I', MF.DOBJDESC_END)); descriptor = blob.add(array, 8)
        for owner, dl in dls.items(): blob.ptr(descriptor + owner * 44 + 4, dl)
        char = bytes(GW.append_blob(native.char + bytes(base - len(native.char)), blob, files['char_int_head'], MF.chain))
        D.need(len(char) <= D.CAP, 'Complete original-prefix/source785/indexed44 character exceeds unchanged native cap')
        main_bytes, ih, eh, request, main_contract = matched_main(native, manifest, fit, descriptor, dls)
        (a.output / 'character.bin').write_bytes(char); (a.output / 'main.bin').write_bytes(main_bytes)
        (a.output / 'main_reqlist.txt').write_text('\n'.join(request + ['END OF REQ LIST']) + '\n', encoding='utf-8')
        D.need(all(D.sha(path) == value for path, value in inputs.items()), 'Emission changed an immutable source input')
        result.update(pass_emission=True, source_export_sha256=a.source_export_sha256,
            source_geometry_sha256=D.sha(a.source / 'source-geometry.json'), source_payload=str((a.source / 'source-geometry.json').resolve()),
            character_sha256=D.sha(a.output / 'character.bin'), main_sha256=D.sha(a.output / 'main.bin'),
            native_character_bytes=len(char), original_character_prefix_bytes=len(native.char), appended_source_base=base,
            descriptor=descriptor, main_heads=[ih, eh], character_head=files['char_int_head'],
            source_faces=1554, masked_whole_triangle_passes=2343, source_vertices=785, source_references=27,
            descriptors=32, ordinary_parser_entries=30, distinct_owners=24, mixed_native_formats=plan['formats'],
            exact_tile_texel_palette_bytes=83168, model_Main_contract=main_contract,
            actual_input_RAW_sha256=inputs, actual_model_writer='Unchanged import_fighter.build_joints(max_triangle_joints=3)',
            default_actor_Size=2.5, no_actor_Size_baked_in_positions=True,
            cache_decode_visual_motion578_constructor_physics_GPU_pending=True, helper_sha256=D.sha(__file__))
        D.write(a.output / 'native-model.json', result)
    except BaseException:
        result['exception'] = traceback.format_exc(); (a.output / 'exception.txt').write_text(result['exception'], encoding='utf-8')
        D.write(a.output / 'native-model.json', result); raise


if __name__ == '__main__':
    main()
