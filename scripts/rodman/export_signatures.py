"""Export saved Rodman body/head, owned Actions and editable basketball together."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_model import collect_triangles,collect_material
from scripts.blitz_humanoid.model import build_model
from scripts.blitz_humanoid.export_animation import export_action
from scripts.humanoid.neutral_special import append_bullet_dependency
from scripts.rodman.signature_data import SLOTS,basketball_bytes,move_data,artifact_digest


def main():
    p=argparse.ArgumentParser();p.add_argument('--donor',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);package=ROOT/'extra_characters/Rodman'
    source=Path(bpy.data.filepath);before=hashlib.sha256(source.read_bytes()).hexdigest()
    profile=load_profile(package/'profile.json');rig=bpy.data.objects['HumanoidRig'];triangles=collect_triangles(profile,rig)
    native_main=(args.donor/'main.bin').read_bytes();native_model=(args.donor/'character.bin').read_bytes()
    _,original_body,original_report=build_model(profile,native_main,native_model,[t for t in triangles if not t.get('role')])
    original_sha=hashlib.sha256(original_body).hexdigest()
    if original_sha!=bpy.context.scene['rodman_original_body_sha256']:
        raise ValueError('Original Rodman body/head geometry or texture bytes changed')
    main,model,report=build_model(profile,native_main,native_model,triangles)
    main,requests,residency=append_bullet_dependency(profile,main)
    animations={};clips={}
    for slot in ('IDLE',*SLOTS):
        action=bpy.data.actions['RODMAN_'+slot]
        payload,detail=export_action(profile,rig,action,loop=slot in ('IDLE','FALL_SPECIAL'))
        animations['animations/'+slot+'.bin']=payload
        clips[slot]=dict(action=action.name,report=detail,markers=[(m.name,m.frame) for m in action.pose_markers])
    ball=bpy.data.objects['Rodman_basketball'];mesh=ball.data
    conversion=Matrix(profile['authoring_to_runtime']).to_4x4()
    points=[conversion@v.co for v in mesh.vertices]
    low=Vector(tuple(min(v[i] for v in points) for i in range(3)));high=Vector(tuple(max(v[i] for v in points) for i in range(3)))
    center=(low+high)/2;ball_triangles=[]
    for poly in mesh.polygons:
        ball_triangles.append([(tuple(round(v) for v in points[index]-center),tuple(mesh.uv_layers.active.data[loop].uv))
                              for index,loop in zip(poly.vertices,poly.loop_indices)])
    texture=collect_material(mesh.materials[0])['texture']
    ball_data=basketball_bytes(dict(triangles=ball_triangles,texture=texture))
    character_requests=('\n'.join(f'{v:04X} native donor resource' for v in profile['donor']['character']['dependencies'])+'\nEND OF REQ LIST\n').encode('ascii')
    files={'main.bin':main,'character.bin':model,**animations,'basketball.bin':ball_data,'moves_data.asm':move_data(clips,report),
           'main_reqlist.txt':requests,'character_reqlist.txt':character_requests,'rodman.blend':source.read_bytes()}
    if len(model)>256000:raise ValueError('Rodman model exceeds working budget')
    manifest=dict(schema='rodman-source-export-v2',source='genuine Hangtime head textures with original preserved athlete and owned basketball',
        source_lock_sha256=hashlib.sha256((ROOT/'scripts/rodman/source-lock.json').read_bytes()).hexdigest(),
        blend_sha256=before,profile_sha256=hashlib.sha256((package/'profile.json').read_bytes()).hexdigest(),
        main_sha256=hashlib.sha256(main).hexdigest(),character_sha256=hashlib.sha256(model).hexdigest(),
        original_body_head_model_sha256=original_sha,original_body_head_triangles=original_report['triangles'],
        triangles=report['triangles'],model_bytes=len(model),custom_basketball_moves_implemented=True,
        live_gameplay_verified=False,source_game_motion_imported=False,animations=clips,projectile_residency=residency,
        basketball=dict(source_mesh=ball.name,source_triangles=len(ball_triangles),texture_sha256=hashlib.sha256(texture['rgba16']).hexdigest(),
                        world_center_before_subtraction=list(center),hand_grip_native=report['variants']['football']['grip'],
                        held_display=report['held_football_display'],native_attribute_offsets=dict(pass_ball=0,dunk_ball=64)),
        generated_text_hash_mode='lf_normalized',generated_files={name:artifact_digest(name,data) for name,data in files.items()})
    files['source-manifest.json']=(json.dumps(manifest,indent=2)+'\n').encode()
    args.output.mkdir(parents=True,exist_ok=True)
    for name,data in files.items():
        target=args.output/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
    detail=dict(**manifest,model_report={k:v for k,v in report.items() if k!='packed_triangles'},
                files={name:dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest()) for name,data in files.items()})
    (args.output/'report.json').write_text(json.dumps(detail,indent=2)+'\n')
    if hashlib.sha256(source.read_bytes()).hexdigest()!=before:raise ValueError('Export changed Rodman authored source')
    print(json.dumps(dict(model_bytes=len(model),triangles=report['triangles'],original_body_sha256=original_sha,
                         basketball_triangles=len(ball_triangles))))


if __name__=='__main__':main()
