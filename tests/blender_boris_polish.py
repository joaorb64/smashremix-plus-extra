"""Regression checks for Boris's low attacks and restored standing gun pose.

Run in Blender on boris.blend, optionally with --package-dir and --report.
Melee contact bands protect the low A strikes; shooting separately requires
standing aim. These checks do not simulate hurtboxes or establish live hits.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'tests')]
from scripts.boris.create_melee_actions import sample
from scripts.boris.melee import HANDS, load_melee
from scripts.boris.source_snapshot import compare, snapshot
from scripts.boris.weapons import load_weapons
from scripts.humanoid.export_animation import export_action
from scripts.humanoid.profile import load_profile
from scripts.humanoid.rig import runtime_world_matrices
from scripts.humanoid.animation import decode_tracks
from blender_boris_melee import decoded_world


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package-dir',type=Path)
    parser.add_argument('--revision-report',type=Path)
    parser.add_argument('--report',type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    rig = bpy.data.objects['HumanoidRig']
    profile = load_profile()
    conversion = Matrix(profile['authoring_to_runtime']).to_4x4()
    bind = runtime_world_matrices(profile)
    original = snapshot()
    source_hash = hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()
    if args.revision_report:
        revision = json.loads(args.revision_report.read_text())
        compare(revision['preserved'],original)
        for change in revision['mesh_changes']:
            actual = bpy.data.objects['HumanoidMesh'].data.vertices[change['vertex']].co
            assert (actual-Vector(change['after'])).length < 1e-6
    saved_action = rig.animation_data.action
    saved_frame = (bpy.context.scene.frame_current,bpy.context.scene.frame_subframe)
    saved_basis = {b.name:b.matrix_basis.copy() for b in rig.pose.bones}
    def world(joint):
        bone = profile['joints'][joint]['name']
        return conversion @ rig.pose.bones[bone].matrix @ rig.data.bones[bone].matrix_local.inverted() @ conversion.inverted() @ bind[joint]
    reports = {}
    targets = {'JAB1','JAB2','JAB3','RAPID_LOOP','FTILT','FTILT_MIDLOW','FTILT_LOW'}
    try:
        for move in load_melee(ROOT/'extra_characters/Boris/melee.json')['moves']:
            if move['slot'] not in targets:
                continue
            action = bpy.data.actions[move['action']]
            binary, _ = export_action(profile,rig,action,loop=move['loop'])
            if args.package_dir:
                assert binary == (args.package_dir/'animations'/f"{move['slot']}.bin").read_bytes()
            tracks = decode_tracks(binary,len(profile['joints']))
            markers = {m.name:m.frame for m in action.pose_markers}
            bottoms = []
            for hit in move['hits']:
                joint = HANDS[hit['hand']][0]
                for frame in range(markers[hit['on']],markers[hit['off']]):
                    sample(rig,action,frame)
                    center = world(joint) @ Vector(hit['offset'])
                    decoded = decoded_world(profile,tracks,frame)[joint] @ Vector(hit['offset'])
                    assert (center-decoded).length < 3.,(move['slot'],frame,'decoded hit-center mismatch')
                    bottom = center.y-hit['radius']
                    assert 100 < bottom < 205,(move['slot'],frame,'low-contact band',bottom)
                    bottoms.append(bottom)
            reports[move['slot']] = dict(minimum_bottom=min(bottoms),maximum_bottom=max(bottoms))
        weapons = {w['key']:w for w in load_weapons()}
        muzzle = Vector(bpy.data.objects[weapons['moonraker']['mesh']]['boris_muzzle_local'])
        for slot in ('NSP_GROUND','NSP_AIR'):
            action = bpy.data.actions['BORIS_'+slot]
            binary, _ = export_action(profile,rig,action,loop=False)
            if args.package_dir:
                assert binary == (args.package_dir/'animations'/f'{slot}.bin').read_bytes()
            tracks = decode_tracks(binary,len(profile['joints']))
            markers = {m.name:m.frame for m in action.pose_markers}
            sample(rig,action,0)
            feet = {s:rig.pose.bones['foot.'+s].head.copy() for s in ('L','R')}
            heights = []
            for marker in ('SHOT_1','SHOT_2','SHOT_3'):
                frame = markers[marker]
                sample(rig,action,frame)
                posed = world(12) @ muzzle
                decoded = decoded_world(profile,tracks,frame)[12] @ muzzle
                assert (posed-decoded).length < 3.,(slot,marker,'decoded muzzle mismatch')
                assert 470 < posed.y < 520,(slot,marker,'Moonraker is not at standing firing height',posed.y)
                for s in feet:
                    assert (feet[s]-rig.pose.bones['foot.'+s].head).length < .02,(slot,marker,'foot drift')
                heights.append(posed.y)
            # Both boundaries still join the same ordinary source idle.
            start = sample(rig,action,0)
            end = sample(rig,action,int(action.frame_range[1]))
            idle = sample(rig,bpy.data.actions['USER_IDLE'],0)
            for name in idle:
                for pose in (start,end):
                    assert max(abs(pose[name][r][c]-idle[name][r][c]) for r in range(4) for c in range(4)) < 2e-5,(slot,name,'idle join')
            reports[slot] = dict(moonraker_muzzle_heights=heights)
    finally:
        rig.animation_data.action = saved_action
        if saved_action:
            rig.animation_data.action_slot = saved_action.slots[0]
        bpy.context.scene.frame_set(saved_frame[0],subframe=saved_frame[1])
        for name,matrix in saved_basis.items():
            rig.pose.bones[name].matrix_basis = matrix
        bpy.context.view_layer.update()
    compare(original,snapshot())
    assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest() == source_hash
    result = dict(status='offline_polish_passed_live_gameplay_unverified',source_sha256=source_hash,
                  package_matched=bool(args.package_dir),checks=reports)
    if args.report:
        args.report.parent.mkdir(parents=True,exist_ok=True)
        args.report.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__ == '__main__':
    main()
