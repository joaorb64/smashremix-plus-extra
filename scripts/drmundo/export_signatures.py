"""Read the preserved actual-source scene and export the complete signature set."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_model import export_model
from scripts.blitz_humanoid.export_animation import export_action
from scripts.humanoid.neutral_special import append_bullet_dependency
from scripts.drmundo.signature_data import SLOTS,move_data,projectile_bytes,artifact_digest,align_projectile_source


def main():
    p=argparse.ArgumentParser();p.add_argument('--donor',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--profile',type=Path,default=ROOT/'extra_characters/DrMundo/profile.json')
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);package=ROOT/'extra_characters/DrMundo'
    source=Path(bpy.data.filepath);before=hashlib.sha256(source.read_bytes()).hexdigest()
    if args.profile.resolve()!=(package/'profile.json').resolve() and not args.output.resolve().is_relative_to((ROOT/'artifacts/drmundo').resolve()):
        raise ValueError('Noncanonical-profile feasibility exports must remain ignored')
    profile=load_profile(args.profile);rig=bpy.data.objects['HumanoidRig']
    imported=json.loads(bpy.context.scene['mundo_import_report'])
    classic=imported.get('source_variant')=='classic-11.11'
    main,model,report=export_model(profile,rig,(args.donor/'main.bin').read_bytes(),(args.donor/'character.bin').read_bytes())
    main,requests,residency=append_bullet_dependency(profile,main)
    actor_size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0] if classic else 1.0
    if not math.isfinite(actor_size) or not .25<=actor_size<=4:raise ValueError('Invalid actual fighter-size factor')
    animations={};clips={}
    for slot in ('IDLE',*SLOTS):
        action=bpy.data.actions['DRMUNDO_'+slot]
        payload,detail=export_action(profile,rig,action,loop=slot=='IDLE')
        animations['animations/'+slot+'.bin']=payload
        clips[slot]=dict(action=action.name,report=detail,markers=[(m.name,m.frame) for m in action.pose_markers])
    projectile=bpy.data.objects['DrMundoBonesawSource'];mesh=projectile.data
    colors=mesh.color_attributes['SourceDiffuse']
    triangles=[]
    for poly in mesh.polygons:
        triangles.append([(tuple(round(v*333.333333333*actor_size) for v in mesh.vertices[i].co),
                           tuple(round(v*255) for v in colors.data[i].color_srgb)) for i in poly.vertices])
    triangles,projectile_alignment=align_projectile_source(triangles)
    if classic:
        rotation=Matrix(projectile_alignment['model_to_projectile_rotation'])
        unscaled_center=rotation.inverted()@Vector(projectile_alignment['source_grip_center_native'])/actor_size
        from scripts.blitz_humanoid.rig import runtime_world_matrices
        hand=next(j['index'] for j in profile['joints'] if j['name']=='hand.R')
        local_center=runtime_world_matrices(profile)[hand].to_3x3().inverted()@unscaled_center
        words=[struct.unpack('>I',struct.pack('>f',v))[0] for v in local_center]
        visual=('// Generated actual classic held/throw synchronization; native hand-local units.\n'
            'scope DrMundoCleaverVisual {\n'+''.join(f'    constant LOCAL_{axis}_BITS(0x{word:08X})\n' for axis,word in zip('XYZ',words))+
            f'    constant DEFAULT_FIGHTER_SIZE_BITS(0x{struct.unpack(">I",struct.pack(">f",actor_size))[0]:08X})\n'+'}\n').encode('ascii')
        projectile_alignment.update(default_fighter_size=actor_size,weapon_dobj_scale=[1,1,1],
            source_model_geometry_scaled_by_default_fighter_size=True,
            unscaled_hand_center_model_native=list(unscaled_center),native_hand_local_muzzle=list(local_center))
    character_requests=('\n'.join(f'{v:04X} native donor resource' for v in profile['donor']['character']['dependencies'])+'\nEND OF REQ LIST\n').encode('ascii')
    files={'main.bin':main,'character.bin':model,**animations,'bonesaw.bin':projectile_bytes(dict(triangles=triangles)),
           'moves_data.asm':move_data(clips),'main_reqlist.txt':requests,'character_reqlist.txt':character_requests,
           'drmundo.blend':source.read_bytes()}
    if classic:files['cleaver_visual.asm']=visual
    if len(model)>256000:raise ValueError('Mundo actual-source model exceeds working budget')
    lock=ROOT/'scripts/drmundo'/('classic-source-lock.json' if classic else 'source-lock.json')
    manifest=dict(schema='drmundo-source-export-v2',source='Riot League of Legends patch'+('11.11 classic pre-rework' if classic else '15.8')+' SKN geometry and diffuse textures',
        source_variant='classic-11.11' if classic else 'modern-15.8',
        source_lock_sha256=hashlib.sha256(lock.read_bytes()).hexdigest(),
        blend_sha256=before,profile_sha256=hashlib.sha256(args.profile.read_bytes()).hexdigest(),
        main_sha256=hashlib.sha256(main).hexdigest(),character_sha256=hashlib.sha256(model).hexdigest(),
        triangles=report['triangles'],model_bytes=len(model),import_report=imported,
        custom_cleaver_implemented=True,custom_regeneration_implemented=True,live_gameplay_verified=False,
        projectile_source=dict(actual_fitted_weapon_faces=len(triangles),diffuse_mode='sampled source vertex colors',
                               **projectile_alignment),
        animations=clips,projectile_residency=residency,
        generated_text_hash_mode='lf_normalized',
        generated_files={name:artifact_digest(name,data) for name,data in files.items()})
    files['source-manifest.json']=(json.dumps(manifest,indent=2)+'\n').encode()
    args.output.mkdir(parents=True,exist_ok=True)
    for name,data in files.items():
        target=args.output/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
    detail=dict(**manifest,files={name:dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest()) for name,data in files.items()})
    (args.output/'report.json').write_text(json.dumps(detail,indent=2)+'\n')
    if hashlib.sha256(source.read_bytes()).hexdigest()!=before:raise ValueError('Signature export changed authored source')
    print(json.dumps(dict(model_bytes=len(model),triangles=report['triangles'],bonesaw_source_faces=len(triangles))))


if __name__=='__main__':main()
