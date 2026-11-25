"""All saved firing variants: event/pose fidelity and installed-resource parity.

Run in Blender on the candidate/source, optionally with --package-dir,
--authoring-report and --report. Offline only; no emulator is operated.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Matrix,Vector

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'tests')]
from scripts.boris.create_melee_actions import sample
from scripts.boris.firing import GUN_KEYS,slots,declared_schedule,action_schedule_for
from scripts.boris.weapons import load_weapons
from scripts.boris.source_snapshot import snapshot,compare
from scripts.humanoid.profile import load_profile
from scripts.humanoid.rig import runtime_world_matrices
from scripts.humanoid.export_animation import export_action
from scripts.humanoid.animation import decode_tracks
from blender_boris_melee import decoded_world


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package-dir',type=Path)
    parser.add_argument('--authoring-report',type=Path)
    parser.add_argument('--report',type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    rig,profile = bpy.data.objects['HumanoidRig'],load_profile()
    before = snapshot()
    source_hash = hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()
    if args.authoring_report:
        compare(json.loads(args.authoring_report.read_text())['preserved'],before)
    saved_action = rig.animation_data.action
    saved_frame = (bpy.context.scene.frame_current,bpy.context.scene.frame_subframe)
    saved_basis = {b.name:b.matrix_basis.copy() for b in rig.pose.bones}
    conversion = Matrix(profile['authoring_to_runtime']).to_4x4()
    rest = rig.data.bones['hand.R'].matrix_local.inverted()
    bind = runtime_world_matrices(profile)[12]
    reports = {}
    try:
        idle = sample(rig,bpy.data.actions['USER_IDLE'],0)
        for weapon in load_weapons():
            if weapon['key'] not in GUN_KEYS:
                continue
            schedule = declared_schedule(weapon)
            muzzle = Vector(bpy.data.objects[weapon['mesh']]['boris_muzzle_local'])
            local_to_authoring = conversion.inverted() @ bind
            pairs = []
            for side,slot in zip(('GROUND','AIR'),slots(weapon['key'])):
                action = bpy.data.actions['BORIS_'+slot]
                assert action.use_fake_user and action['boris_weapon_cadence'] == weapon['key']
                assert action['boris_firing_style'] == 'upright-one-handed'
                binary,report = export_action(profile,rig,action,loop=False)
                actual = action_schedule_for(weapon,[(m.name,m.frame) for m in action.pose_markers],report)
                if args.package_dir:
                    assert binary == (args.package_dir/'animations'/f'{slot}.bin').read_bytes(),slot
                tracks = decode_tracks(binary,len(profile['joints']))
                original = bpy.data.actions['BORIS_NSP_'+side+'_UPRIGHT_REFERENCE']
                sample(rig,original,original.pose_markers['SHOT_1'].frame)
                reference = rig.pose.bones['hand.R'].matrix @ rest @ local_to_authoring @ muzzle
                shot_heights = []
                for tick in weapon['firing']['shots']:
                    sample(rig,action,tick)
                    posed = rig.pose.bones['hand.R'].matrix @ rest @ local_to_authoring @ muzzle
                    assert (posed-reference).length < 1e-5,(slot,tick,'muzzle moved from standing aim')
                    assert rig.pose.bones['hand.R'].head.z > 1.3,(slot,tick,'gun is below standing aim')
                    decoded = conversion.inverted() @ decoded_world(profile,tracks,tick)[12] @ muzzle
                    assert (decoded-posed).length/.003 < 3.,(slot,tick,'decoded muzzle error')
                    shot_heights.append((conversion @ posed).y)
                # Regression for the rejected hip-fire: the pelvis, torso and
                # legs must stay at the standing idle pose for the whole move.
                static = ('pelvis','spine','neck','head','thigh.L','thigh.R',
                          'shin.L','shin.R','foot.L','foot.R')
                max_body_drift = 0.
                for tick in range(schedule['DURATION']+1):
                    pose = sample(rig,action,tick)
                    drift = max(abs(pose[n][r][c]-idle[n][r][c])
                                for n in static for r in range(4) for c in range(4))
                    max_body_drift = max(max_body_drift,drift)
                assert max_body_drift < 2e-5,(slot,'pelvis/torso/leg movement',max_body_drift)
                for tick in (0,schedule['DURATION']):
                    pose = sample(rig,action,tick)
                    assert all(max(abs(pose[n][r][c]-idle[n][r][c]) for r in range(4) for c in range(4)) < 2e-5
                               for n in idle),(slot,tick,'idle join')
                pairs.append(binary)
                reports[slot] = dict(schedule=actual,animation_sha256=report['sha256'],
                                     muzzle_heights=shot_heights,maximum_body_drift=max_body_drift)
            assert pairs[0] == pairs[1],(weapon['key'],'ground/air phase mismatch')
    finally:
        rig.animation_data.action = saved_action
        if saved_action:
            rig.animation_data.action_slot = saved_action.slots[0]
        bpy.context.scene.frame_set(saved_frame[0],subframe=saved_frame[1])
        for name,matrix in saved_basis.items():
            rig.pose.bones[name].matrix_basis = matrix
        bpy.context.view_layer.update()
    compare(before,snapshot())
    assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest() == source_hash
    result = dict(status='offline_firing_passed_live_gameplay_unverified',source_sha256=source_hash,
                  actions=reports,package_matched=bool(args.package_dir))
    if args.report:
        args.report.parent.mkdir(parents=True,exist_ok=True)
        args.report.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(status=result['status'],actions=len(reports),package_matched=result['package_matched'])))


if __name__ == '__main__':
    main()
