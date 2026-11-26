"""Read the saved Sub-Zero scene and export a matched native baseline package."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import bpy

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_model import export_model
from scripts.blitz_humanoid.export_animation import export_action
from scripts.humanoid.neutral_special import append_bullet_dependency
from scripts.subzero.ice_move import SLOTS,projectile_bytes,move_data


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--donor-dir',type=Path,required=True)
    ap.add_argument('--output-dir',type=Path,required=True)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    package=ROOT/'extra_characters/SubZero'
    profile=load_profile(package/'profile.json')
    rig=bpy.data.objects['HumanoidRig']
    if 'subzero_mk4_fit_report' not in bpy.context.scene:
        raise ValueError('Export requires the reviewed actual MK4 mesh; procedural fallback is retired')
    imported=json.loads(bpy.context.scene['subzero_mk4_fit_report'])
    if imported['missing_original_faces'] or not imported['native_rest_rig_preserved']:
        raise ValueError('Actual source-face coverage or preserved native rig contract is incomplete')
    main_data,model_data,model=export_model(profile,rig,(args.donor_dir/'main.bin').read_bytes(),
                                           (args.donor_dir/'character.bin').read_bytes())
    bindings=json.loads((package/'animation_sources.json').read_text())
    animations={};actions={}
    for slot in ('IDLE',*SLOTS):
        binding=bindings[slot];action=bpy.data.actions[binding['action']]
        data,animation_report=export_action(profile,rig,action,loop=binding['loop'])
        animations['animations/'+slot+'.bin']=data
        actions[slot]=dict(action=action.name,report=animation_report,
            markers=[(marker.name,marker.frame) for marker in action.pose_markers])
    main_data,main_requests,residency=append_bullet_dependency(profile,main_data)
    character_requests=('\n'.join([f'{file_id:04X} native donor resource'
        for file_id in profile['donor']['character']['dependencies']]+['END OF REQ LIST'])+'\n').encode('ascii')
    if len(model_data)>=0x3FFFC:raise ValueError('Sub-Zero model exceeds resource limit')
    files={'main.bin':main_data,'character.bin':model_data,**animations,
        'ice_shot.bin':projectile_bytes(),'moves_data.asm':move_data(actions),
        'main_reqlist.txt':main_requests,'character_reqlist.txt':character_requests,
        'subzero.blend':Path(bpy.data.filepath).read_bytes()}
    args.output_dir.mkdir(parents=True,exist_ok=True)
    for name,data in files.items():
        path=args.output_dir/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
    report=dict(character='Sub-Zero',status='ice_shot_offline_export_runtime_unverified',
        model_source_kind=bpy.context.scene['source_status'],signature_ice_shot='implemented_offline_runtime_unverified',
        source_blend_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
        model=model,animation=actions['IDLE']['report'],animations=actions,projectile_residency=residency,
        freeze_dependency='existing extra_imports/Freeze.asm real on_damage/enter/update/thaw hooks',
        imported_mesh=imported,
        files={name:dict(bytes=len(data),
        sha256=hashlib.sha256(data).hexdigest()) for name,data in files.items()})
    (args.output_dir/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(character='Sub-Zero',model_bytes=len(model_data),
                         triangles=model['triangles'],idle_bytes=len(animations['animations/IDLE.bin']))))


if __name__=='__main__':main()
