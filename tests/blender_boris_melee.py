"""Offline Slapper Action, mesh/hitbox and decoded-pose checks; never save.

Run Blender on the final or candidate Boris source, with optional --baseline,
--package-dir and --report. Geometry measurements are model-local: actual
stage, fighter facing, camera, movement and collisions still need live review.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.boris.melee import HANDS, MELEE_SLOTS, action_schedule, load_melee
from scripts.boris.source_snapshot import compare, snapshot
from scripts.humanoid.animation import decode_tracks, unpack_pose
from scripts.humanoid.bindings import load_bindings
from scripts.humanoid.export_animation import export_action
from scripts.humanoid.profile import load_profile
from scripts.humanoid.rig import runtime_world_matrices


def matrix_error(a, b):
    return max(abs(a[r][c]-b[r][c]) for r in range(4) for c in range(4))


def pose_frame(rig, action, frame):
    rig.animation_data.action = action
    rig.animation_data.action_slot = action.slots[0]
    bpy.context.scene.frame_set(int(frame), subframe=frame-int(frame))
    bpy.context.view_layer.update()


def decoded_world(profile, tracks, tick):
    world = []
    for joint in profile['joints']:
        values = unpack_pose(tracks[joint['index']].sample(tick))
        local = Matrix.LocRotScale(Vector(values[3:6]), Euler(values[:3], 'XYZ').to_quaternion(),
                                   Vector(values[6:9]))
        world.append(local if joint['parent'] is None else world[joint['parent']] @ local)
    return world


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', type=Path)
    parser.add_argument('--package-dir', type=Path)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    source = Path(bpy.data.filepath)
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    original = snapshot()
    if args.baseline:
        compare(json.loads(args.baseline.read_text()), original)
    config = load_melee(ROOT/'extra_characters/Boris/melee.json')
    bindings = load_bindings(ROOT/'extra_characters/Boris/animation_sources.json')
    assert len(config['moves']) == 33
    assert set(MELEE_SLOTS) <= set(bindings)
    expected_actions = {move['action'] for move in config['moves']}
    assert len(expected_actions) == 33
    assert {a.name for a in bpy.data.actions if a.get('boris_melee')} == expected_actions
    profile, rig, scene = load_profile(), bpy.data.objects['HumanoidRig'], bpy.context.scene
    conversion = Matrix(profile['authoring_to_runtime']).to_4x4()
    to_authoring = conversion.inverted()
    bind = runtime_world_matrices(profile)
    native_unit = (to_authoring.to_3x3() @ Vector((1,0,0))).length
    saved_action, saved_slot = rig.animation_data.action, rig.animation_data.action_slot
    saved_frame = (scene.frame_current, scene.frame_subframe)
    saved_basis = {b.name:b.matrix_basis.copy() for b in rig.pose.bones}
    # Independent rest geometry is reused for both Blender FK and native tracks.
    hand_local = {}
    for size in (2,4):
        for side,joint in (('L',6),('R',12)):
            obj = bpy.data.objects[f'BorisSlapper{size}x.{side}']
            assert obj.get('boris_role') == 'hand_variant' and obj.get('boris_hand_size') == size
            hand_local[size,side] = [bind[joint].inverted() @ conversion @ v.co for v in obj.data.vertices]
    for side in ('L','R'):
        reference = list(bpy.data.objects[f'BorisSlapper2x.{side}']['boris_slapper_reference_native'])
        for index, point in enumerate(hand_local[2,side]):
            if index*3 >= len(reference):
                continue  # fixed skin joint cover is separate from palm scale
            if reference[3*index] >= 4.2:
                ratio = config['hand_scales']['smash']/config['hand_scales']['normal']
                assert (hand_local[4,side][index]-point*ratio).length < .001
    reports, tracks_by_slot, boundary_poses, warnings = {}, {}, {}, []
    maximum_world_error = 0.
    try:
        rig.animation_data.action = None
        for bone in rig.pose.bones:
            bone.matrix_basis = Matrix.Identity(4)
        for move in config['moves']:
            slot, size = move['slot'], move['size']
            action = bpy.data.actions[move['action']]
            assert action.use_fake_user and action.get('boris_melee')
            assert action.get('boris_hand_size') == size
            assert tuple(action.frame_range) == (0., float(move['duration'])), slot
            markers = [(m.name,m.frame) for m in action.pose_markers]
            assert dict(markers) == move['markers'] and len(markers) == len(move['markers']), slot
            assert bindings[slot]['action'] == action.name and bindings[slot]['loop'] is move['loop']
            binary, report = export_action(profile,rig,action,loop=move['loop'])
            tracks = decode_tracks(binary,len(profile['joints']))
            tracks_by_slot[slot] = tracks
            schedule = action_schedule(move,markers,report)
            assert report['duration_ticks'] == move['duration']
            assert report['maximum_local_rotation_error_radians'] <= .004
            assert report['maximum_local_translation_error_runtime_units'] <= .1251
            assert all(track.duration == move['duration'] and track.loop is move['loop'] for track in tracks.values())
            for joint in profile['authoring']['immutable_joints']:
                assert all(tracks[joint].sample(tick) == tracks[joint].initial
                           for tick in range(move['duration']+1)), (slot,joint)
            if move['loop']:
                assert all(track.initial == track.final for track in tracks.values()), slot
            if args.package_dir:
                assert binary == (args.package_dir/f'animations/{slot}.bin').read_bytes(), slot
            poses = {}
            for frame in (0,move['duration']):
                pose_frame(rig,action,frame)
                poses[frame] = {b.name:b.matrix.copy() for b in rig.pose.bones}
            boundary_poses[slot] = (poses[0],poses[move['duration']])
            if move['loop']:
                assert all(matrix_error(poses[0][name],poses[move['duration']][name]) < 2e-5 for name in poses[0])
            hit_reports = []
            for index,hit in enumerate(move['hits']):
                side = 'L' if hit['hand'] == 'left' else 'R'
                joint = HANDS[hit['hand']][0]
                name = 'hand.'+side
                hand = bpy.data.objects[f'BorisSlapper{size}x.{side}']
                local_points = hand_local[size,side]
                collar = set(hand.get('boris_slapper_collar_vertices', []))
                striking_indices = [i for i in range(len(local_points)) if i not in collar]
                offset = Vector(hit['offset'])
                # Collision encloses this visible palm/finger volume at every
                # active pose because both use the exact same rigid hand owner.
                farthest_local = max((local_points[i]-offset).length for i in striking_indices)
                assert farthest_local <= hit['radius']+.01, (slot,index,'hitbox misses visible hand',farthest_local)
                on,off = schedule[hit['on']],schedule[hit['off']]
                # A hit re-issued on the same hand the tick the previous window
                # ends is a held extension (sex kick): it persists instead of
                # striking anew, so it has no startup-to-contact motion.
                held = (index > 0 and hit['hand'] == move['hits'][index-1]['hand']
                        and on == schedule[move['hits'][index-1]['off']])
                wrist_motion, palm_motion = [], []
                min_z, worst_error, min_margin = math.inf,0.,math.inf
                palms = []
                for frame in range(on,off):
                    pose_frame(rig,action,frame)
                    deform = rig.pose.bones[name].matrix @ rig.data.bones[name].matrix_local.inverted()
                    points = [deform @ vertex.co for vertex in hand.data.vertices]
                    world_hand = conversion @ deform @ to_authoring @ bind[joint]
                    hit_center = to_authoring @ world_hand @ offset
                    margin = hit['radius']*native_unit-max((points[i]-hit_center).length for i in striking_indices)
                    min_margin = min(min_margin,margin/native_unit)
                    min_z = min(min_z,min(point.z for point in points))
                    native_world = decoded_world(profile,tracks,frame)[joint]
                    error = max((to_authoring @ native_world @ local_point-actual).length/native_unit
                                for local_point,actual in zip(local_points,points))
                    worst_error = max(worst_error,error)
                    assert margin >= -.0001, (slot,frame,'world hitbox misses mesh')
                    # Native signed rotations/positions accumulate quantization
                    # through the hierarchy; three native units is 9mm here.
                    assert error < 3., (slot,frame,'decoded mesh world fidelity',error)
                    last_wrist = rig.pose.bones[name].head.copy()
                    if frame == on:
                        wrists = rig.pose.bones[name].head.copy()
                        palm = deform @ to_authoring @ bind[joint] @ Vector((65*size/2,0,0))
                        palms.append(palm)
                        # Ignore the naturally intersecting sleeve/wrist seam.
                        # Report any other body triangle intersecting the hand.
                        body = bpy.data.objects['HumanoidMesh']
                        owners = [body.vertex_groups[v.groups[0].group].name for v in body.data.vertices]
                        transformed = [(rig.pose.bones[owner].matrix @ rig.data.bones[owner].matrix_local.inverted()) @ v.co
                                       for owner,v in zip(owners,body.data.vertices)]
                        body_faces = [tuple(p.vertices) for p in body.data.polygons
                                      if not owners[p.vertices[0]].startswith('hand.') and owners[p.vertices[0]] != 'forearm.'+side]
                        hand_tree = BVHTree.FromPolygons(points,[tuple(p.vertices) for p in hand.data.polygons],all_triangles=True)
                        body_tree = BVHTree.FromPolygons(transformed,body_faces,all_triangles=True)
                        intersections = len(hand_tree.overlap(body_tree))
                        if intersections:
                            warnings.append(dict(slot=slot,hit=index+1,frame=frame,body_intersection_triangle_pairs=intersections))
                        if not held:
                            # Compare the contact pose with its preceding startup.
                            wind = max(0,on-(5 if size == 4 else 3))
                            pose_frame(rig,action,wind)
                            start = rig.pose.bones[name].head.copy()
                            start_deform = rig.pose.bones[name].matrix @ rig.data.bones[name].matrix_local.inverted()
                            start_palm = start_deform @ to_authoring @ bind[joint] @ Vector((65*size/2,0,0))
                            wrist_motion.append((wrists-start).length)
                            palm_motion.append((palm-start_palm).length)
                if held:
                    held_drift = (last_wrist-wrists).length
                    assert held_drift < .35, (slot,index,'held extension retracts',held_drift)
                else:
                    assert max(palm_motion) > .06, (slot,index,'striking hand barely moves',palm_motion)
                assert min_z > -.02, (slot,index,'active hand enters floor',min_z)
                maximum_world_error = max(maximum_world_error,worst_error)
                hit_reports.append(dict(hand=side,on=on,off=off,held_extension=held,
                    minimum_hand_floor_clearance_authoring=min_z,
                    hitbox_enclosure_margin_native=min_margin,
                    maximum_decoded_vertex_error_native=worst_error,
                    startup_to_contact_palm_distance_authoring=max(palm_motion) if palm_motion else None,
                    startup_to_contact_wrist_distance_authoring=max(wrist_motion) if wrist_motion else None))
            reports[slot] = dict(action=action.name,hand_size=size,duration=move['duration'],
                                 export=report,schedule=schedule,hits=hit_reports)
            print(f'PASS {slot}: {len(hit_reports)} hand windows, {report["bytes"]} bytes',flush=True)
        for a,b in (('RAPID_START','RAPID_LOOP'),('RAPID_LOOP','RAPID_END'),
                    ('LEDGE_QUICK1','LEDGE_QUICK2'),('LEDGE_SLOW1','LEDGE_SLOW2')):
            assert all(matrix_error(boundary_poses[a][1][name],boundary_poses[b][0][name]) < 2e-5
                       for name in boundary_poses[a][1]), (a,b,'pose discontinuity')
    finally:
        rig.animation_data.action = None
        rig.animation_data.action = saved_action
        if saved_action:
            rig.animation_data.action_slot = saved_slot
        scene.frame_set(saved_frame[0],subframe=saved_frame[1])
        for name,basis in saved_basis.items():
            rig.pose.bones[name].matrix_basis = basis
        bpy.context.view_layer.update()
    compare(original,snapshot())
    compare(snapshot(),original)
    assert hashlib.sha256(source.read_bytes()).hexdigest() == source_hash
    result = dict(status='offline_melee_passed_live_gameplay_unverified',source_sha256=source_hash,
                  action_count=len(reports),maximum_decoded_hand_vertex_error_native=maximum_world_error,
                  source_preserved=True,package_matched=bool(args.package_dir),
                  geometric_review_warnings=warnings,actions=reports)
    if args.report:
        args.report.parent.mkdir(parents=True,exist_ok=True)
        args.report.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({key:value for key,value in result.items() if key != 'actions'},indent=2))


if __name__ == '__main__':
    main()
