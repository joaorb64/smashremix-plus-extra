"""Compare full held/thrown native classic cleaver surfaces, without fitting.

Reads actual emitted model display vertices and actual86-face weapon bytes.
Saved source face attribution selects the held cleaver after UV tessellation.
"""
from collections import Counter
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import bpy
import numpy as np
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile,target
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.drmundo.preview_bonesaw import native_triangles


def display_triangles(model,display):
    cache=[];result=[]
    for address in range(display,len(model)-7,8):
        first,second=struct.unpack_from('>II',model,address);opcode=first>>24
        if opcode==1:
            count=first>>12&255;start=target(model,address+4)
            if not 0<count<=30 or start+count*16>len(model):raise ValueError('Held native vertex cache exceeds resource')
            cache=[struct.unpack_from('>hhh',model,start+i*16) for i in range(count)]
        elif opcode==5:
            indices=[(first>>shift&255)//2 for shift in (16,8,0)]
            if any(i>=len(cache) for i in indices):raise ValueError('Held native triangle outside cache')
            result.append([cache[i] for i in indices])
        elif opcode==0xDF:return result
        elif opcode==0xDE:raise ValueError('Unexpected nested display in ordinary held source hand')
    raise ValueError('Unterminated native hand display')


def samples(triangles):
    result=[]
    for a,b,c in np.asarray(triangles,dtype=float):result.extend((a,b,c,(a+b)/2,(b+c)/2,(c+a)/2,(a+b+c)/3))
    return result


def maximum_surface_distance(points,triangles):
    triangles=np.asarray(triangles,dtype=float);a,b,c=triangles[:,0],triangles[:,1],triangles[:,2]
    ab=b-a;ac=c-a;normal=np.cross(ab,ac);n2=np.sum(normal*normal,axis=1);worst=0
    for point in points:
        signed=np.sum((point-a)*normal,axis=1);projected=point-normal*(signed/np.maximum(n2,1e-20))[:,None]
        inside=(n2>1e-12)
        for u,v in ((a,b),(b,c),(c,a)):
            inside&=np.sum(np.cross(v-u,projected-u)*normal,axis=1)>=-1e-7
        squared=np.where(inside,signed*signed/np.maximum(n2,1e-20),np.inf)
        for u,v in ((a,b),(b,c),(c,a)):
            edge=v-u;amount=np.sum((point-u)*edge,axis=1)/np.maximum(np.sum(edge*edge,axis=1),1e-20)
            nearest=u+np.clip(amount,0,1)[:,None]*edge;squared=np.minimum(squared,np.sum((point-nearest)**2,axis=1))
        worst=max(worst,float(np.sqrt(np.min(squared))))
    return worst


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('blend','profile','stage','output'):p.add_argument('--'+name,type=Path,required=True)
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);source=args.blend.resolve();before=hashlib.sha256(source.read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);profile=load_profile(args.profile)
    manifest=json.loads((args.stage/'source-manifest.json').read_text());model=(args.stage/'character.bin').read_bytes();weapon=(args.stage/'bonesaw.bin').read_bytes()
    if before!=manifest['blend_sha256'] or hashlib.sha256(args.profile.read_bytes()).hexdigest()!=manifest['profile_sha256']:
        raise ValueError('Cloud audit scene/profile do not match actual exported pair')
    hand=next(j['index'] for j in profile['joints'] if j['name']=='hand.R');world=runtime_world_matrices(profile)[hand]
    conversion=Matrix(profile['authoring_to_runtime']).to_4x4();to_hand=world.inverted()@conversion
    obj=bpy.data.objects['DrMundo_Riot_import'];attribute=obj.data.attributes.get('ClassicSourceWeapon')
    if attribute is None:raise ValueError('Use attributed saved candidate; never guess held prop from bounding box')
    expected=[]
    for polygon in obj.data.polygons:
        if not attribute.data[polygon.index].value:continue
        for i in polygon.vertices:
            groups=[obj.vertex_groups[g.group].name for g in obj.data.vertices[i].groups if g.weight>.99]
            if groups!=['hand.R']:raise ValueError('Held source cleaver has inconsistent joint ownership')
        expected.append([tuple(round(v) for v in to_hand@obj.data.vertices[i].co) for i in polygon.vertices])
    field=profile['descriptor']['high_offset']+hand*profile['descriptor']['stride_bytes']+4
    actual=display_triangles(model,target(model,field));available=Counter(tuple(sorted(triangle)) for triangle in actual)
    for triangle in expected:
        key=tuple(sorted(triangle))
        if not available[key]:raise ValueError('Attributed saved held face is absent from actual native display')
        available[key]-=1
    actor_size=manifest['projectile_source'].get('default_fighter_size',1.0)
    held=[[(world.to_3x3()@Vector(point)*actor_size)[:] for point in triangle] for triangle in expected]
    wp=native_triangles(weapon)
    if len(wp)!=86:raise ValueError('Classic thrown prop must retain all86 actual source faces')
    info=manifest['projectile_source'];rotation=Matrix(info['model_to_projectile_rotation']);center=Vector(info['source_grip_center_native'])
    thrown=[[(rotation.inverted()@(Vector(point)+center))[:] for point,color in triangle] for triangle in wp]
    forward=maximum_surface_distance(samples(held),thrown);reverse=maximum_surface_distance(samples(thrown),held)
    tolerance=2.0
    if max(forward,reverse)>tolerance:raise ValueError(f'Held/thrown source surface mismatch {forward}/{reverse} native units')
    if hashlib.sha256(source.read_bytes()).hexdigest()!=before:raise ValueError('Cloud audit changed source')
    result=dict(status='full_native_held_thrown_cloud_match',scene_sha256=before,profile_sha256=manifest['profile_sha256'],
        native_model_sha256=hashlib.sha256(model).hexdigest(),native_weapon_sha256=hashlib.sha256(weapon).hexdigest(),
        held_uv_tessellated_triangles=len(expected),original_thrown_source_triangles=len(wp),samples_per_triangle=7,
        held_to_thrown_surface_error_native=forward,thrown_to_held_surface_error_native=reverse,
        quantization_tolerance_native=tolerance,quantization_note='Independent local/model integer packing each at most sqrt(3)/2 units;2-unit bound includes transform roundoff.',
        fighter_topn_scale=actor_size,weapon_dobj_scale=info.get('weapon_dobj_scale',[1,1,1]),
        comparison='actual held native cloud multiplied by default fighter TopN size versus baked WP cloud; no extra fit or scale',
        rigid_scale=1,rotation=info['model_to_projectile_rotation'],centering=info['source_grip_center_native'],
        both_facing_rotations_rigid_and_distance_preserving=True,all_attributed_held_faces_found_in_actual_native_bytes=True,
        source_preserved=True,live_gameplay_verified=False)
    args.output=args.output.resolve();args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))


if __name__=='__main__':main()
