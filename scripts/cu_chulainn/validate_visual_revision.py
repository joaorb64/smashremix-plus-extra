"""Strict redesigned-base proof while retaining the signature kit's lineage."""
import hashlib
import json
import os
from pathlib import Path
import sys
import bpy

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))

from scripts.cu_chulainn.refine_visuals import snapshot,action_curve_state
from scripts.blitz_humanoid.export_animation import export_action
from scripts.cu_chulainn.signature_data import SLOTS

def digest(value):return hashlib.sha256(value).hexdigest()


def validate(profile,rig,base_model):
    record=json.loads(bpy.context.scene['cu_visual_redesign'])
    lock=json.loads((ROOT/'scripts/cu_chulainn/prop-source-lock.json').read_text())['preserved_warrior_baseline']
    if record['prior_base_model_sha256']!=lock['character.bin']['sha256']:
        raise ValueError('Redesign lost historical original body lineage')
    if digest(base_model)!=record['redesigned_base_model_sha256']:
        raise ValueError('Redesigned actor/shield/spear base differs from authored visual proof')
    if digest((ROOT/'extra_characters/CuChulainn/profile.json').read_bytes())!=record['profile_sha256'] or record['profile_sha256']!=lock['profile.json']['sha256']:
        raise ValueError('Redesign changed native profile')
    bones={b.name:[list(row) for row in b.matrix_local] for b in rig.data.bones}
    if digest(json.dumps(bones,sort_keys=True).encode())!=record['rest_rig_sha256']:
        raise ValueError('Redesign native rest bones differ')
    expected={'CUCHULAINN_'+slot for slot in ('IDLE',*SLOTS)}
    if set(record['action_sha256'])!=expected or set(record['action_markers'])!=expected:
        raise ValueError('Redesign must preserve all twelve signature Actions')
    for name,sha in record['action_sha256'].items():
        action=bpy.data.actions[name]
        if digest(export_action(profile,rig,action,loop=name.endswith(('IDLE','FALL_SPECIAL')))[0])!=sha:
            raise ValueError('Redesign Action bytes differ: '+name)
        if [[m.name,m.frame] for m in action.pose_markers]!=record['action_markers'][name]:
            raise ValueError('Redesign Action markers differ: '+name)
    for name,sha in record['functional_prop_sha256'].items():
        if digest(json.dumps(snapshot(bpy.data.objects[name]),sort_keys=True).encode())!=sha:
            raise ValueError('Redesign changed preserved functional prop: '+name)
    for name,sha in record['retained_prop_action_sha256'].items():
        action=bpy.data.actions[name]
        state=action_curve_state(action)
        if digest(state.encode())!=sha:raise ValueError('Redesign changed retained source prop Action: '+name)
    record.update(authored_redesign_proof_passed=True,historical_original_model_sha256=lock['character.bin']['sha256'],
        historical_original_scene_sha256=lock['cu_chulainn.blend']['sha256'],
        all_native_actions_markers_rig_profile_functional_props_exact=True)
    return record


if __name__=='__main__':
    import argparse
    from scripts.blitz_humanoid.profile import load_profile,read_donor
    from scripts.cu_chulainn.native_shading import build_model
    from scripts.cu_chulainn.export_signatures import owned_triangles
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use shared heavy lease')
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    profile=load_profile(ROOT/'extra_characters/CuChulainn/profile.json');rig=bpy.data.objects['HumanoidRig']
    _,main,model=read_donor(ROOT/'smashremix/roms/original.z64')
    _,base,_=build_model(profile,main,model,owned_triangles(profile,rig,
        ('CuChulainnOriginalWarrior','CuChulainnVisualSpear','CuChulainnVisualShield')))
    record=validate(profile,rig,base);args.output.write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps(dict(strict_visual_proof=True,all12_actions_and_markers=True,native_rig_profile=True,
        functional_props=True,retained_source_prop_actions=True,base_sha256=digest(base))))
