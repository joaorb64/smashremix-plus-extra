"""Replace the rejected hip-fire bank with the preserved standing gun Actions.

One-time authoring. Append only the pre-crouch firing Actions from a verified
local reference, retime them to the current gun schedules, and save a fresh
candidate. Keep all unrelated authored blocks and the immutable rig intact.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.boris.author_gun_cadence import bake,source_frame
from scripts.boris.create_melee_actions import sample
from scripts.boris.firing import GUN_KEYS,declared_schedule,slots
from scripts.boris.source_snapshot import snapshot,compare
from scripts.boris.weapons import load_weapons
from scripts.humanoid.profile import load_profile

STYLE = 'upright-one-handed'
REFERENCE_NAMES = {side:'BORIS_NSP_'+side+'_UPRIGHT_REFERENCE' for side in ('GROUND','AIR')}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reference-blend',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--evidence-dir',type=Path,required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    source = Path(bpy.data.filepath).resolve()
    reference = args.reference_blend.resolve()
    if args.output.exists() or args.output.resolve() == source or reference == source:
        raise FileExistsError('Use a separate preserved reference and a fresh output')
    before = snapshot()
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    reference_hash = hashlib.sha256(reference.read_bytes()).hexdigest()
    rig,profile = bpy.data.objects['HumanoidRig'],load_profile()
    saved_name = rig.animation_data.action.name if rig.animation_data.action else None
    saved_frame = (bpy.context.scene.frame_current,bpy.context.scene.frame_subframe)
    saved_basis = {b.name:b.matrix_basis.copy() for b in rig.pose.bones}
    preserved = json.loads(json.dumps(before))
    reports = {}
    try:
        with bpy.data.libraries.load(str(reference),link=False) as (available,loaded):
            names = ['BORIS_NSP_GROUND','BORIS_NSP_AIR']
            if not set(names) <= set(available.actions):
                raise ValueError('Reference lacks the original standing firing pair')
            loaded.actions = names
        originals = {}
        for side,action in zip(('GROUND','AIR'),loaded.actions):
            if action.get('boris_polish_revision') or action.get('boris_weapon_cadence'):
                raise ValueError('Reference must predate hip-fire and weapon cadence authoring')
            if bpy.data.actions.get(REFERENCE_NAMES[side]):
                raise ValueError('Upright restoration has already been applied')
            action.name = REFERENCE_NAMES[side]
            action.use_fake_user = True
            action['boris_firing_reference'] = STYLE
            markers = {m.name:m.frame for m in action.pose_markers}
            markers['DURATION'] = int(action.frame_range[1])
            if markers != dict(GUN_SHOW=5,SHOT_1=12,SHOT_2=17,SHOT_3=22,GUN_HIDE=33,DURATION=42):
                raise ValueError('Unexpected preserved firing reference timeline')
            contact = [sample(rig,action,markers[n]) for n in ('SHOT_1','SHOT_2','SHOT_3')]
            assert all(max(abs(pose[n][r][c]-contact[0][n][r][c])
                           for n in pose for r in range(4) for c in range(4)) < 2e-5
                       for pose in contact[1:]),'Reference shot contacts differ'
            assert rig.pose.bones['hand.R'].head.z > 1.3,'Reference is not standing aim'
            originals[side] = (action,markers)
        for weapon in load_weapons():
            if weapon['key'] not in GUN_KEYS:
                continue
            schedule = declared_schedule(weapon)
            for side,slot in zip(('GROUND','AIR'),slots(weapon['key'])):
                name = 'BORIS_'+slot
                old = bpy.data.actions[name]
                if old.get('boris_weapon_cadence') != weapon['key']:
                    raise ValueError('Unexpected firing Action owner: '+name)
                original,markers = originals[side]
                poses = [sample(rig,original,source_frame(f,schedule,markers))
                         for f in range(schedule['DURATION']+1)]
                rig.animation_data.action = None
                bpy.data.actions.remove(old)
                preserved['actions'].pop(name)
                bake(rig,profile,name,poses,schedule,weapon['key'])
                action = bpy.data.actions[name]
                action['boris_firing_style'] = STYLE
                action['authoring_note'] = ('Standing one-handed aim restored from the preserved '
                    'pre-crouch firing Action. No pelvis/leg thrust; weapon cadence remains unchanged.')
                reports[slot] = dict(schedule=schedule,style=STYLE,reference=original.name)
        # The rejected bank remains in artifacts/upright-fire/before/boris.blend.
        # Do not leave it as the source for future cadence edits in this file.
        for side in ('GROUND','AIR'):
            name = 'BORIS_NSP_'+side+'_CADENCE_ORIGINAL'
            old = bpy.data.actions.get(name)
            if old is None:
                raise ValueError('Missing rejected cadence reference: '+name)
            rig.animation_data.action = None
            bpy.data.actions.remove(old)
            preserved['actions'].pop(name)
    finally:
        rig.animation_data.action = bpy.data.actions.get(saved_name) if saved_name else None
        if rig.animation_data.action:
            rig.animation_data.action_slot = rig.animation_data.action.slots[0]
        bpy.context.scene.frame_set(saved_frame[0],subframe=saved_frame[1])
        for name,matrix in saved_basis.items():
            rig.pose.bones[name].matrix_basis = matrix
        bpy.context.view_layer.update()
    compare(preserved,snapshot())
    assert hashlib.sha256(source.read_bytes()).hexdigest() == source_hash
    assert hashlib.sha256(reference.read_bytes()).hexdigest() == reference_hash
    args.evidence_dir.mkdir(parents=True,exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    args.output.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    result = dict(source=str(source),source_sha256=source_hash,reference=str(reference),
                  reference_sha256=reference_hash,candidate=str(args.output.resolve()),
                  actions=reports,preserved=preserved)
    (args.evidence_dir/'authoring.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(candidate=str(args.output),standing_actions=len(reports),unrelated_assets_preserved=True)))


if __name__ == '__main__':
    main()
