"""Build an uninstalled own-source Native28 model study and decode every face.

Uses existing build_joints(max_triangle_joints=3), materials and relocation
writers. Every active body/LOD/head/electric route uses own source DLs. The
original character bytes remain as an unused prefix and retained sprite data;
the exporter never treats their presence as a visible-form qualification.
"""
import argparse
from collections import Counter
import copy
import hashlib
import json
import os
from pathlib import Path
import struct
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
from SSB import N64, SSBtbl
import model_files as MF
import materials as MAT
import gbi_writer as GW
import import_fighter as IF
import jointmap as JM
import jointattrs as JAT
import gamedata as GD
import legs
import shieldpose as SP


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class OwnMaterials:
    flip_v = False

    def __init__(self, records):
        self.materials = {}
        MAT.FLIP_V = False
        for name, row in records.items():
            if sha(row['image']) != row['image_sha256']:
                raise ValueError('Exact source-derived palette image changed')
            material = MAT.Material(name, None, b'', str(Path(row['image']).parent),
                                    [MAT.load_indexed(row['image'])], row['props'], 1)
            if material.warnings or material.uses_mobj() or len(material.images[0]) != 2048:
                raise ValueError('Exact inline native material contract failed')
            self.materials[name] = material

    def get(self, name):
        return self.materials[name]

    def has(self, name):
        return name in self.materials

    def order(self, names):
        return sorted(names)


def cyclic(corners):
    return min(tuple(corners[i:] + corners[:i]) for i in range(3))


def fit_hurtboxes(payload, worlds):
    # Eleven native slots cover every actual own surface owner, including both
    # tail sections. Arm chains share one physical box each in this first pass.
    groups = [('pelvis', 1, [1], 1), ('torso', 2, [2], 1), ('head-jaw', 3, [3, 4], 2),
        ('left-arm-hand', 7, [6, 7, 8, 9], 1), ('right-arm-hand', 11, [10, 11, 12, 13], 1),
        ('tail-base', 15, [15], 0), ('tail-tip', 16, [16], 0),
        ('left-thigh', 18, [18], 0), ('left-calf-foot', 19, [19, 21], 0),
        ('right-thigh', 23, [23], 0), ('right-calf-foot', 24, [24, 26], 0)]
    if set(payload['joint']) != {j for _, _, members, _ in groups for j in members}:
        raise ValueError('Every actual own surface owner must have an explicit hurtbox region')
    boxes = []
    for name, anchor, members, placement in groups:
        inverse = np.linalg.inv(worlds[anchor])
        vertices = [(inverse @ np.array([*p, 1.]))[:3]
                    for p, owner in zip(payload['pos'], payload['joint']) if owner in members]
        lower, upper = np.min(vertices, axis=0) - 2., np.max(vertices, axis=0) + 2.
        boxes.append(dict(name=name, joint=anchor, placement=placement, grabbable=True,
            own_surface_owners=members, offset=((lower + upper) / 2).tolist(),
            size=(upper - lower).tolist(), padding_each_side_native=2.))
    return boxes


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing heavy lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--donor-dir', type=Path, required=True)
    parser.add_argument('--source-dir', type=Path, required=True)
    parser.add_argument('--retarget-dir', type=Path, required=True)
    parser.add_argument('--shield-dir', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    donor, source, retarget, shield, output = (p.resolve() for p in
        (args.donor_dir, args.source_dir, args.retarget_dir, args.shield_dir, args.output_dir))
    if output.exists():
        raise FileExistsError('Preserve actual source-cache export attempts')
    payload = json.loads((source / 'source-geometry.json').read_text())
    source_proof = json.loads((source / 'source-export.json').read_text())
    motion_proof = json.loads((retarget / 'native-axis-bank.json').read_text())
    shield_proof = json.loads((shield / 'native-axis-shield.json').read_text())
    if not all(p['pass_all'] for p in (source_proof, motion_proof, shield_proof)) or \
            payload['native_fit_sha256'] != motion_proof['native_fit_sha256'] or \
            shield_proof['native_axis_bank_sha256'] != sha(retarget / 'native-axis-bank.json') or \
            source_proof['source_geometry_sha256'] != sha(source / 'source-geometry.json'):
        raise ValueError('Complete matched own fit/material/motion/shield studies required')
    if payload['native_fit_schema'] != 'godzilla-bowser-native28-axis-fit-study-v2':
        raise ValueError('Actual axis-correct source fit required before own native model export')
    if sha(source_proof['candidate']) != source_proof['candidate_sha256'] or \
            sha(shield / 'shield_pose.bin') != shield_proof['shield_pose_sha256']:
        raise ValueError('Matched editable source or own-axis shield bytes changed')
    manifest = json.loads((donor / 'manifest.json').read_text())
    files = manifest['fighter_files']
    native = MF.load(donor / files['main'], donor / files['char'], files['main_int_head'],
                     files['main_ext_head'], files['char_int_head'])
    fitted = copy.deepcopy(native)
    for detail in fitted.details.values():
        for joint, row in zip(detail['joints'], payload['joints']):
            values = row['bind_local_values']
            joint.t[:] = [values[key] for key in ('tx', 'ty', 'tz')]
            joint.r[:] = [values[key] for key in ('rx', 'ry', 'rz')]
            joint.s[:] = [values[key] for key in ('sx', 'sy', 'sz')]
            joint.world[:] = row['bind_world_native']
    worlds = [j.world for j in fitted.details['hi']['joints']]
    obj = dict(payload)
    for key in ('pos', 'nrm', 'uv', 'col', 'joint'):
        obj[key] = np.asarray(obj[key])
    obj['tris'] = [(name, np.asarray(corners, int)) for name, corners in payload['tris']]
    textures = OwnMaterials(payload['materials'])
    base = len(native.char) + (-len(native.char)) % 8
    blob, stored = GW.Blob(base), {}

    def store(data):
        if data not in stored:
            stored[data] = blob.add(data, 8)
        return stored[data]

    joints = native.details['hi']['joints']
    prologue = next((p for p in (IF.prologue_of(native, j.dl) for j in joints if j.dl is not None)
                     if len(p) >= 16), b'')
    prologue = b''.join(prologue[i:i + 8] for i in range(0, len(prologue), 8)
                        if struct.unpack_from('>I', prologue, i)[0] != 0xE200001C)
    if len(prologue) < 16:
        raise ValueError('Actual native giant lighting prologue required')
    dls, mats = IF.build_joints([obj], worlds, textures, blob, prologue, store, max_triangle_joints=3)
    if any(mats.values()) or set(dls) != set(payload['joint']):
        raise ValueError('Every exact owner must get its own VTX/DL; no stock material routes')
    arr = bytearray()
    for joint in fitted.details['hi']['joints']:
        arr += struct.pack('>II9f', joint.depth, 0, *joint.t, *joint.r, *joint.s)
    arr += struct.pack('>I', MF.DOBJDESC_END)
    dobj = blob.add(arr, 8)
    for joint, dl in dls.items():
        blob.ptr(dobj + MF.DOBJDESC_SIZE * joint + 4, dl)
    char = GW.append_blob(native.char + b'\0' * (base - len(native.char)), blob,
                          files['char_int_head'], MF.chain)
    if len(char) > 0x3FFFC:
        raise ValueError('Own full-source model exceeds native relocatable file range')

    # Resource identities come from the actual original main external list.
    table = SSBtbl.fromROM(N64(Path(manifest['source']['rom']).read_bytes()))
    entry = table[0xA80]
    if bytes(entry.extract('data')) != native.main or bytes(table[0xA81].extract('data')) != native.char:
        raise ValueError('Actual original matched giant pair changed')
    ids = [int.from_bytes(entry.idx[i:i + 2], 'big') for i in range(0, len(entry.idx), 2)]
    if len(ids) != len(native.main_ext):
        raise ValueError('Exact main external dependency list required')
    resource_for = dict(zip(native.main_ext, ids))
    lines = ['${CHARACTER}' if fid == 0xA81 else '${SHIELD_POSE}' if fid == 0xA77
             else f'{fid:04X} original native resource' for fid in ids]
    reloc = JM.Relocator(native.main, files['main_int_head'], files['main_ext_head'], lines)
    changed_fields, cleared_fields = {}, []
    for field, target in [(native.attr + SP.A_LOOKUP, shield_proof['lookup'])] + \
            [(native.attr + SP.A_SECTORS + k * 4, target) for k, target in enumerate(shield_proof['sectors'])]:
        if resource_for.get(field) != 0xA77:
            raise ValueError('Own shield data must preserve the actual separate shield resource role')
        reloc.ext = [(p, target if p == field else value) for p, value in reloc.ext]

    def clear(field):
        if field in reloc.int or field in native.main_ext:
            reloc.fmap[field] = None
        struct.pack_into('>I', reloc.d, field, 0)
        cleared_fields.append(field)

    def point(field, target):
        if field in native.main_ext:
            if resource_for[field] != 0xA81:
                raise ValueError('Own body route cannot overwrite another native resource role')
            reloc.ext = [(p, target if p == field else value) for p, value in reloc.ext]
        else:
            if MF.u32(reloc.d, field) != 0:
                raise ValueError('New own body pointer requires an actual empty field')
            reloc.add_ext(field, target, '${CHARACTER}')
        changed_fields[field] = target

    cp = native.ptr_main(native.attr + MF.A_COMMONPARTS)[1]
    for k in range(2):
        point(cp + 0x10 * k, dobj)
        clear(cp + 0x10 * k + 4)
        clear(cp + 0x10 * k + 8)
    for joint, variants in native.modelparts.items():
        if joint not in dls:
            raise ValueError('Visible native variant has no own source surface')
        for pair in variants:
            for part in pair:
                point(part['field'], dls[joint])
                for delta in (4, 8, 12):
                    clear(part['field'] + delta)
    sk = native.ptr_main(native.attr + MF.A_SKELETON)
    for sid in native.skeletons:
        tab = native.ptr_main(sk[1] + sid * 4)
        if tab is None or tab[0] != 'main':
            raise ValueError('Actual giant skeleton table required')
        for joint in range(28):
            field = tab[1] + 8 * joint
            if joint in dls:
                point(field, dls[joint])
            else:
                clear(field)
            struct.pack_into('>I', reloc.d, field + 4, 0)
    attrs = copy.deepcopy(payload['native_joint_attributes'])
    attrs['texture_parts'] = [[0, 0, 0], [0, 0, 0]]
    attr_plan = JAT.plan(native, attrs, manifest['joint_attrs'])
    if attr_plan.new or attr_plan.unlink:
        raise ValueError('Expression clearing must fit the actual existing table')
    for field, data in attr_plan.writes:
        reloc.d[field:field + len(data)] = data

    boxes = fit_hurtboxes(payload, worlds)
    for i, box in enumerate(boxes):
        struct.pack_into('>iii6f', reloc.d, native.attr + GD.HURTBOX_OFF + i * GD.HURTBOX_SIZE,
            box['joint'] + 4, box['placement'], int(box['grabbable']), *box['offset'], *box['size'])
    all_positions = np.asarray(payload['pos'])
    lower, upper = all_positions.min(axis=0), all_positions.max(axis=0)
    core = np.array([p for p, owner in zip(payload['pos'], payload['joint'])
                     if owner in (1, 2, 18, 19, 21, 23, 24, 26)])
    width = float(np.max(np.abs(core[:, 0])))
    fitted_attributes = dict(ecb_upper_y=(0x9C, float(upper[1])),
        ecb_center_y=(0xA0, float((upper[1] + lower[1]) / 2)), ecb_bottom_y=(0xA4, float(lower[1])),
        ecb_width=(0xA8, width), push_range_width=(0x80, width), shadow_size=(0x7C, width))
    for field, value in fitted_attributes.values():
        struct.pack_into('>f', reloc.d, native.attr + field, value)
    main, mi, me, req = reloc.finish()
    output.mkdir(parents=True)
    (output / 'main.bin').write_bytes(main)
    (output / 'character.bin').write_bytes(char)
    (output / 'shield_pose.bin').write_bytes((shield / 'shield_pose.bin').read_bytes())
    (output / 'main_reqlist.txt').write_text('\n'.join(req + ['END OF REQ LIST']) + '\n')
    built = MF.load(output / 'main.bin', output / 'character.bin', mi, me, files['char_int_head'])
    current_foot, expected_foot, off_foot, foot_note = legs.check(built)
    if foot_note or off_foot or expected_foot is None:
        raise ValueError('Actual built own axis/foot attributes fail native leg contract: ' + str((foot_note, off_foot)))
    texture_names = {stored[material.inline_data('image')]: name for name, material in textures.materials.items()}
    expected = Counter()
    for name, indices in obj['tris']:
        corners = []
        material = textures.get(name)
        for index in indices:
            joint = int(obj['joint'][index])
            inv = np.linalg.inv(worlds[joint])
            local = (inv @ [*obj['pos'][index], 1.])[:3]
            normal = inv[:3, :3] @ obj['nrm'][index]
            normal /= np.linalg.norm(normal) or 1.
            packed = GW.vertex(local, normal, obj['uv'][index] * [material.w, material.h])
            x, y, z, _, s, t, nx, ny, nz, _ = struct.unpack('>hhhHhhbbbB', packed)
            corners.append((joint, x, y, z, nx, ny, nz, s, t))
        expected[(name, cyclic(corners))] += 1
    form_records = {}
    forms = [(detail, built.details[detail]['joints'], [(j.index, j.dl) for j in built.details[detail]['joints']])
             for detail in ('hi', 'lo')]
    forms.append(('electric1', built.details['hi']['joints'],
                   [(j, row['dl']) for j, row in sorted(built.skeletons[1].items())]))
    for name, own_joints, draws in forms:
        geometry, _ = MF.decode_model(built, own_joints, {}, draws)
        actual, owner_counts = Counter(), Counter()
        for triangle in geometry.tris:
            if triangle.material[0] != 'tex' or triangle.material[1] not in texture_names:
                raise ValueError('An actual face uses a non-owned texture/material')
            material_name = texture_names[triangle.material[1]]
            corners = [(int(joint), *map(int, position), *map(int, normal),
                        round(st[0] * 32), round(st[1] * 32))
                       for joint, position, normal, st, rgba in triangle.corners]
            actual[(material_name, cyclic(corners))] += 1
            owner_counts[len({c[0] for c in corners})] += 1
        if actual != expected or len(geometry.tris) != 600:
            raise ValueError('Actual GBI32 cache lost, duplicated, rebound or retextured a source face: ' + name)
        form_records[name] = dict(actual_decoded_faces=600, exact_source_packed_corner_multiset=True,
            actual_face_owner_counts=dict(owner_counts), every_active_DL_is_own=all(dl >= base for _, dl in draws if dl is not None))
    for variants in built.modelparts.values():
        for pair in variants:
            if any(p['dl'] != dls[3] or p['mobjsubs'] is not None or p['scripts'] is not None for p in pair):
                raise ValueError('Active head variant retained an original native body/material route')
    if built.details['hi']['joints'][5].dl is not None or built.textureparts:
        raise ValueError('Hidden helper or expressions still expose a stock visible form')
    report = dict(pass_all=True, installed=False, native_fighter=False, source_faces=600,
        source_geometry_sha256=sha(source / 'source-geometry.json'), matched_source_scene=source_proof['candidate'],
        native_axis_bank_sha256=sha(retarget / 'native-axis-bank.json'),
        native_axis_shield_sha256=sha(shield / 'native-axis-shield.json'),
        main_sha256=sha(output / 'main.bin'), character_sha256=sha(output / 'character.bin'),
        offsets=dict(main=[mi, me], character=[files['char_int_head'], 0x3FFFC]),
        shield_offsets=[shield_proof['internal_head'], shield_proof['external_head']],
        actual_forms=form_records, owned_head_variant_entries=4, owned_electric_slots=sorted(dls),
        cleared_original_fields=sorted(set(cleared_fields)), own_repointed_fields=changed_fields,
        fitted_hurtboxes=boxes, fitted_attributes={k: v for k, (_, v) in fitted_attributes.items()},
        source_actor_size=2.5, fitted_values_are_native_before_actor_size=True,
        original_character_prefix_retained_for_resources_and_unreachable_data=True,
        original_sprite_presentation_still_pending=True,
        actual_native_foot_attributes=current_foot, actual_native_foot_expected=expected_foot,
        slope_IK_source_axis_mismatch_pending=False, full_animation_vertex_playback_pending=True,
        native_package_callbacks_build_and_gameplay_pending=True)
    (output / 'native-model.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(dict(pass_all=True, forms=3, decoded_faces_per_form=600,
                          native_fighter=False, installed=False, slope_IK_pending=False)))


if __name__ == '__main__':
    main()
