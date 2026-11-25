"""Actual-source multiweapon/Down-B contract checks; never save the open scene."""
from pathlib import Path
import argparse
import hashlib
import math
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tests'))
from scripts.boris.weapons import load_weapons, build_weapon_data
from scripts.boris.projectile import attribute_offsets
from boris_model_fixture import export_model, collect_triangles
from scripts.humanoid.export_animation import export_action
from scripts.humanoid.bindings import load_bindings
from scripts.humanoid.neutral_special import action_schedule, SWITCH_MARKERS, build_switch_data
from scripts.humanoid.profile import load_profile, target, SENTINEL
from scripts.humanoid.rig import RIG_NAME, runtime_world_matrices
from blender_humanoid_model import skeleton_snapshot, rejected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--native-dir', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    source = Path(bpy.data.filepath)
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    profile, weapons = load_profile(), load_weapons()
    rig = bpy.data.objects[RIG_NAME]
    snapshot = skeleton_snapshot(rig)
    native_main = (args.native_dir / 'main.bin').read_bytes()
    native_model = (args.native_dir / 'character.bin').read_bytes()
    export = lambda: export_model(profile, rig, native_main, native_model, weapons)
    initial_main, initial_model, report = export()
    assert len(initial_model) <= 256000 < SENTINEL
    assert report['max_local_quantization_error'] < .866026
    assert all(t['bytes'] <= 4096 for t in report['textures'])
    normal = report['display_offsets'][12]
    displays = {normal}
    conversion = Matrix(profile['authoring_to_runtime']).to_4x4()
    native_hand = runtime_world_matrices(profile)[12]
    flashes, muzzles = {}, {}
    for weapon in weapons:
        key = weapon['key']
        attachment = report['attachments'][key]
        assert attachment['normal_display_offset'] == normal
        assert attachment['joint'] == 12
        display_fields = ('display_offset', 'flash_display_offset') if weapon['flash_mesh'] else ('display_offset',)
        for field in display_fields:
            assert attachment[field] not in displays
            displays.add(attachment[field])
        if weapon['flash_mesh'] is None:
            assert 'flash_display_offset' not in attachment
            assert 'flash_geometry_display_offset' not in attachment
            assert weapon['flash_duration'] == 0
        for field, role in (('mesh', 'weapon'), ('flash_mesh', 'weapon_flash')):
            if weapon[field] is None:
                continue
            obj = bpy.data.objects[weapon[field]]
            assert obj.get('boris_role') == role and obj.get('boris_weapon_id') == key
            assert obj.matrix_world == Matrix.Identity(4)
            assert all(tuple((obj.vertex_groups[g.group].name, g.weight) for g in v.groups) == (('hand.R', 1.),)
                       for v in obj.data.vertices)
        gun = bpy.data.objects[weapon['mesh']]
        muzzles[key] = conversion.inverted() @ native_hand @ Vector(gun['boris_muzzle_local'])
        if weapon['flash_mesh']:
            flash = bpy.data.objects[weapon['flash_mesh']]
            flashes[key] = [v.co - muzzles[key] for v in flash.data.vertices]
            assert min(v.length for v in flashes[key]) < 1e-6
    assert (muzzles['klobb'] - muzzles['rcp90']).length > .01
    assert len(flashes['klobb']) == len(flashes['rcp90'])
    assert max((small - large * .6).length for small, large in zip(flashes['klobb'], flashes['rcp90'])) < 1e-6
    assert len(flashes['pp7']) == len(flashes['klobb'])
    assert max((pp7 - klobb).length for pp7, klobb in zip(flashes['pp7'], flashes['klobb'])) < 1e-6
    assert (muzzles['pp7'] - muzzles['klobb']).length > .001
    # The PP7 keeps one shot, aimed four degrees downward like the other guns.
    assert next(weapon for weapon in weapons if weapon['key'] == 'pp7')['angles_degrees'] == [-4]
    assert [w['key'] for w in weapons] == ['rcp90', 'klobb', 'pp7', 'ar33', 'kf7',
                                          'sniper', 'moonraker', 'rocket', 'golden_gun', 'throwing_knife']
    assert [w['id'] for w in weapons] == list(range(10))
    for weapon in weapons[3:9]:
        gun = bpy.data.objects[weapon['mesh']]
        flash = bpy.data.objects[weapon['flash_mesh']]
        assert 8 <= len(flash.data.polygons) <= 16
        assert gun.data.polygons and len(gun.data.materials) >= 3
        assert len(gun.vertex_groups) == len(flash.vertex_groups) == 1
    # Source colors distinguish energy/smoke flashes from ordinary ballistics.
    def base_colors(obj):
        return [tuple(round(v * 255) for v in next(n for n in m.node_tree.nodes
                if n.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value[:3])
                for m in obj.data.materials]
    assert base_colors(bpy.data.objects['BorisMoonrakerMuzzleFlash']) == [(55, 155, 255), (221, 249, 255)]
    assert all(max(rgb)-min(rgb) <= 12 for rgb in base_colors(bpy.data.objects['BorisRocketLauncherMuzzleFlash']))
    ar33 = bpy.data.objects['BorisAR33']
    assert len(ar33.data.vertices) == 138 and len(ar33.data.polygons) == 172
    sight = next(n for m in ar33.data.materials for n in m.node_tree.nodes
                 if n.type == 'TEX_IMAGE' and n.image.name == 'AR33_Sight32')
    assert tuple(sight.image.size) == (32, 32) and sight.image.packed_file
    assert sight.extension == 'REPEAT' and sight.interpolation == 'Closest'
    assert all(v in (0., 1.) for v in list(sight.image.pixels)[3::4])
    # Match the guns' exposed barrel reach from the shared grip while retaining
    # their different stock proportions and Klobb's smaller flash dimensions.
    prior_action, prior_slot = rig.animation_data.action, rig.animation_data.action_slot
    scene = bpy.context.scene
    prior_frame, prior_subframe = scene.frame_current, scene.frame_subframe
    basis = {bone.name: bone.matrix_basis.copy() for bone in rig.pose.bones}
    try:
        action = bpy.data.actions['BORIS_NSP_GROUND']
        rig.animation_data.action = action
        rig.animation_data.action_slot = action.slots[0]
        scene.frame_set(action.pose_markers['SHOT_1'].frame)
        bpy.context.view_layer.update()
        rest = rig.data.bones['hand.R'].matrix_local
        deform = rig.pose.bones['hand.R'].matrix @ rest.inverted()
        grip = deform @ rest.translation
        reach = {key: -(deform @ muzzle - grip).y for key, muzzle in muzzles.items()}
        assert .9 < reach['klobb'] / reach['rcp90'] < 1.15
        assert .9 < reach['pp7'] / reach['rcp90'] < 1.15
        assert 1.15 < reach['sniper'] / reach['rcp90'] < 1.45
        for key in ('ar33', 'kf7', 'moonraker', 'rocket', 'golden_gun'):
            assert .8 < reach[key] / reach['rcp90'] < 1.2
        # Five dark vent polygons on each side must survive native backface
        # culling. A double-sided offline renderer alone cannot prove this.
        vent_count = 0
        moon = bpy.data.objects['BorisMoonraker'].data
        for polygon in moon.polygons:
            points = [deform @ moon.vertices[i].co for i in polygon.vertices]
            if polygon.material_index == 2 and len({round(p.x, 6) for p in points}) == 1:
                side = sum(p.x for p in points) / 3 - grip.x
                assert side * (deform.to_3x3() @ polygon.normal).x > 0
                vent_count += 1
        assert vent_count == 40
        knife = bpy.data.objects['BorisThrowingKnife']
        units = (conversion @ Vector((1,0,0))).length
        knife_release = deform @ muzzles['throwing_knife']
        posed = [(deform @ v.co - knife_release) * units for v in knife.data.vertices]
        assert knife['boris_held_cant_degrees'] == -40
        cant = math.radians(knife['boris_held_cant_degrees'])
        along = [p.y*math.sin(cant)+p.z*math.cos(cant) for p in posed]
        assert 175 < max(along)-min(along) < 185
        assert 127 < max(along) < 133
        assert -52 < min(along) < -46
        # The fist grasps the silver blade; handle and guard extend up/forward.
        blade = {i for p in knife.data.polygons if p.material_index in (4,5) for i in p.vertices}
        handle = {i for p in knife.data.polygons if p.material_index in (0,1) for i in p.vertices}
        assert 39 < max(along[i] for i in blade) < 45
        assert min(along[i] for i in blade) < -46
        assert min(along[i] for i in handle) > 48
        assert knife['boris_grip_part'] == 'blade'
        assert max(posed[i].z for i in handle) > 95
        assert max(posed[i].y for i in handle) < -25
        assert max(posed[i].y for i in blade) > 25
        # The actual fist center is23native units below hand.R's wrist origin.
        release_offset = (knife_release - grip) * units
        assert max(abs(release_offset.x), abs(release_offset.y), abs(release_offset.z+23)) < .001
        assert not any(o.get('boris_role') == 'weapon_flash' and o.get('boris_weapon_id') == 'throwing_knife'
                       for o in bpy.context.scene.objects)
    finally:
        rig.animation_data.action = prior_action
        rig.animation_data.action_slot = prior_slot
        scene.frame_set(prior_frame, subframe=prior_subframe)
        for name, matrix in basis.items():
            rig.pose.bones[name].matrix_basis = matrix
        bpy.context.view_layer.update()
    for visual in profile['visuals']['model_variants']:
        if visual['joint'] == 12:
            assert target(initial_main, visual['field']) == normal
    generated, metadata = build_weapon_data(weapons, report['attachments'], attribute_offsets(weapons))
    assert len(metadata) == len(weapons) == 10 and generated

    # A whole-native-unit translation edits the selected model and avoids
    # turning a narrow edge into an unrelated quantization failure.
    to_local = native_hand.inverted() @ conversion
    for weapon, previous in ((weapons[i]['key'], weapons[i-1]['key']) for i in range(1, len(weapons))):
        gun = bpy.data.objects[next(w['mesh'] for w in weapons if w['key'] == weapon)]
        original = [v.co.copy() for v in gun.data.vertices]
        try:
            for vertex in gun.data.vertices:
                vertex.co = to_local.inverted() @ (to_local @ vertex.co + Vector((0, 0, 3)))
            changed_main, changed_model, changed = export()
            assert changed_main == initial_main and changed_model != initial_model
            assert changed['attachments'] == report['attachments']
            earlier_end = report['attachments'][previous]['flash_display_offset'] + 32
            assert changed_model[:earlier_end] == initial_model[:earlier_end]
        finally:
            for vertex, point in zip(gun.data.vertices, original):
                vertex.co = point

    for property_name, bad, expected in (
            ('boris_weapon_id', 'unknown', 'differs from registry'),
            ('boris_role', 'weapon_flash', 'differs from registry'),
            ('boris_muzzle_local', [0, float('nan'), 0], 'finite native hand-local')):
        value = gun[property_name]
        saved = list(value) if hasattr(value, 'to_list') else value
        try:
            gun[property_name] = bad
            rejected(lambda: collect_triangles(profile, rig, weapons), expected)
        finally:
            gun[property_name] = saved
    duplicate = gun.copy()
    try:
        bpy.context.scene.collection.objects.link(duplicate)
        rejected(lambda: collect_triangles(profile, rig, weapons), 'differs from registry')
    finally:
        bpy.data.objects.remove(duplicate, do_unlink=True)
    flash = bpy.data.objects['BorisPP7MuzzleFlash']
    old_name = flash.name
    try:
        flash.name = 'UnregisteredFlash'
        rejected(lambda: collect_triangles(profile, rig, weapons), 'Missing registered')
    finally:
        flash.name = old_name
    right = gun.vertex_groups['hand.R']
    left = gun.vertex_groups.new(name='hand.L')
    try:
        right.remove(list(range(len(gun.data.vertices))))
        left.add(list(range(len(gun.data.vertices))), 1., 'REPLACE')
        rejected(export, 'rigidly owned by hand.R')
    finally:
        gun.vertex_groups.remove(left)
        right.add(list(range(len(gun.data.vertices))), 1., 'REPLACE')

    bindings = load_bindings(ROOT / 'extra_characters/Boris/animation_sources.json')
    schedules, binaries = {}, {}
    for slot in ('DSP_GROUND', 'DSP_AIR'):
        action = bpy.data.actions[bindings[slot]['action']]
        assert action.get('boris_placeholder') and not bindings[slot]['loop']
        assert {m.name for m in action.pose_markers} == set(SWITCH_MARKERS)
        binary, animation = export_action(profile, rig, action, loop=False)
        binaries[slot] = binary
        schedules[slot] = action_schedule([(m.name, m.frame) for m in action.pose_markers], animation, SWITCH_MARKERS)
    assert schedules['DSP_GROUND'] == schedules['DSP_AIR'] == {'SWITCH_WEAPON': 6, 'GUN_HIDE': 14, 'DURATION': 20}
    switch_data, _ = build_switch_data(schedules)
    action = bpy.data.actions[bindings['DSP_GROUND']['action']]
    marker = action.pose_markers['SWITCH_WEAPON']
    original_frame = marker.frame
    try:
        marker.frame += 1
        binary, animation = export_action(profile, rig, action, loop=False)
        assert binary == binaries['DSP_GROUND']
        changed = action_schedule([(m.name, m.frame) for m in action.pose_markers], animation, SWITCH_MARKERS)
        rejected(lambda: build_switch_data({**schedules, 'DSP_GROUND': changed}), 'must match')
        retimed, _ = build_switch_data({slot: changed for slot in schedules})
        assert retimed != switch_data
    finally:
        marker.frame = original_frame
    assert export()[:2] == (initial_main, initial_model)
    for before, after in zip(snapshot, skeleton_snapshot(rig)):
        assert before[:3] == after[:3]
        assert max(abs(a - b) for row_a, row_b in zip(before[3], after[3])
                   for a, b in zip(row_a, row_b)) < 5e-6
    assert hashlib.sha256(source.read_bytes()).hexdigest() == source_hash
    print('Blender weapon contract passed: registry identity/missing/duplicate/muzzle/owner rejection; '
          'normal forms preserved; selected geometry edits; 60% flash at separate muzzle; '
          'native quantization and texture bounds; editable matched nonlooping Down-B timelines; '
          'immutable source and skeleton; deterministic restoration')


if __name__ == '__main__':
    main()
