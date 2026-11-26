"""Extract actual packed classic body clouds, excluding attributed held cleaver."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys
import bpy
from mathutils import Matrix

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile,target
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.drmundo.audit_cleaver_cloud import display_triangles


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('blend','profile','stage','output'):p.add_argument('--'+name,type=Path,required=True)
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);source=args.blend.resolve();before=hashlib.sha256(source.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);profile=load_profile(args.profile)
    manifest=json.loads((args.stage/'source-manifest.json').read_text());model=(args.stage/'character.bin').read_bytes()
    if before!=manifest['blend_sha256'] or hashlib.sha256(args.profile.read_bytes()).hexdigest()!=manifest['profile_sha256']:
        raise ValueError('Body coverage must use matched saved/native source')
    bind=runtime_world_matrices(profile);conversion=Matrix(profile['authoring_to_runtime']).to_4x4()
    obj=bpy.data.objects['DrMundo_Riot_import'];attribute=obj.data.attributes['ClassicSourceWeapon'];weapon=Counter()
    hand=next(j['index'] for j in profile['joints'] if j['name']=='hand.R');to_hand=bind[hand].inverted()@conversion
    for poly in obj.data.polygons:
        if attribute.data[poly.index].value:
            weapon[tuple(sorted(tuple(round(v) for v in to_hand@obj.data.vertices[i].co) for i in poly.vertices))]+=1
    cloud={};counts={}
    for joint in profile['joints']:
        field=profile['descriptor']['high_offset']+joint['index']*profile['descriptor']['stride_bytes']+4
        if model[field:field+4]==bytes(4):continue
        tris=display_triangles(model,target(model,field));points=set();excluded=0
        for tri in tris:
            key=tuple(sorted(tri))
            if joint['index']==hand and weapon[key]:weapon[key]-=1;excluded+=1;continue
            points.update(tri)
        if points:cloud[str(joint['engine_id'])]=sorted(points)
        counts[joint['name']]=dict(native_triangles=len(tris),excluded_weapon_triangles=excluded,unique_body_vertices=len(points))
    if any(weapon.values()):raise ValueError('Some saved source weapon faces missing from native hand display')
    if hashlib.sha256(source.read_bytes()).hexdigest()!=before:raise ValueError('Coverage extraction changed source')
    result=dict(source_sha256=before,profile_sha256=manifest['profile_sha256'],native_model_sha256=hashlib.sha256(model).hexdigest(),
        clouds=cloud,counts=counts,weapon_excluded_by_saved_face_attribution=True,source_preserved=True)
    args.output=args.output.resolve();args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(joints=len(cloud),body_vertices=sum(len(v) for v in cloud.values()),weapon_excluded=True,output=str(args.output))))


if __name__=='__main__':main()
