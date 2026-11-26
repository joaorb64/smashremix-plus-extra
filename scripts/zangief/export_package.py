"""Read the saved Zangief scene and export a matched native baseline package."""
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
from scripts.zangief.signature_data import SLOTS,move_data
from scripts.zangief.pose_coverage import audit


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--donor-dir',type=Path,required=True)
    ap.add_argument('--output-dir',type=Path,required=True)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    package=ROOT/'extra_characters/Zangief'
    profile=load_profile(package/'profile.json')
    rig=bpy.data.objects['HumanoidRig']
    main_data,model_data,model=export_model(profile,rig,(args.donor_dir/'main.bin').read_bytes(),
                                           (args.donor_dir/'character.bin').read_bytes())
    animations={};clips={}
    for slot in ('IDLE',*SLOTS):
        action=bpy.data.actions['ZANGIEF_'+slot]
        data,detail=export_action(profile,rig,action,loop=slot in ('IDLE','FALL_SPECIAL'))
        animations[slot]=data;clips[slot]=dict(action=action.name,report=detail,markers=[(m.name,m.frame) for m in action.pose_markers])
    prior=json.loads((package/'export-manifest.json').read_text())
    if hashlib.sha256(model_data).hexdigest()!=prior['files']['character.bin']['sha256']:
        raise ValueError('Signature pass changed acquired source model geometry/textures')
    if hashlib.sha256(animations['IDLE']).hexdigest()!=prior['files']['animations/IDLE.bin']['sha256']:
        raise ValueError('Signature pass changed existing native idle')
    if len(model_data)>=0x3FFFC:raise ValueError('Zangief model exceeds resource limit')
    args.output_dir.mkdir(parents=True,exist_ok=True)
    # Preserve exact packed inputs on a failed review, permitting a cheap
    # independent coverage rerun without another Blender author/export job.
    (args.output_dir/'pose-coverage-inputs.json').write_text(json.dumps(dict(profile=profile,
        packed_triangles=model['packed_triangles'],animations={k:v.hex() for k,v in animations.items()})))
    coverage=audit(profile,model['packed_triangles'],animations)
    (args.output_dir/'pose-coverage.json').write_text(json.dumps(coverage,indent=2)+'\n')
    if not coverage['passed']:raise ValueError('Actual packed arm/fist or grab-pose coverage failed; see pose-coverage.json')
    files={'main.bin':main_data,'character.bin':model_data,**{'animations/'+k+'.bin':v for k,v in animations.items()},
           'moves_data.asm':move_data(profile,clips),'zangief.blend':Path(bpy.data.filepath).read_bytes()}
    args.output_dir.mkdir(parents=True,exist_ok=True)
    for name,data in files.items():
        path=args.output_dir/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
    report=dict(character='Zangief',status='native_spd_lariat_offline_export_gameplay_unverified',
        model_source_kind='acquired CadNav mesh, reduced and fitted',signature_spd_lariat='implemented_offline_runtime_unverified',
        source_blend_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
        model=model,animation=clips['IDLE']['report'],animations=clips,pose_coverage=coverage,files={name:dict(bytes=len(data),
        sha256=hashlib.sha256(data).hexdigest()) for name,data in files.items()})
    (args.output_dir/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(character='Zangief',model_bytes=len(model_data),
                         triangles=model['triangles'],idle_bytes=len(animations['IDLE']),pose_coverage_passed=coverage['passed'])))


if __name__=='__main__':main()
