"""Author a clearly labeled original Scorpion proxy, or export its saved scene.

The blocked Models Resource download is not represented as a source rip.
Native animations remain inherited; the signature spear is a later move pass.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import create_rig, RIG_NAME
from scripts.blitz_humanoid.export_model import export_model
from scripts.humanoid.scene import make_mesh, add_diagnostic
from scripts.blitz_humanoid.export_animation import export_action
from scripts.scorpion.spear_data import build_events,build_projectile


def material(name, color):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.diffuse_color = color
    mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = color
    return mat


def cloth_material():
    image = bpy.data.images.new('Scorpion_original_gold_fabric', width=16, height=16)
    image.colorspace_settings.name = 'sRGB'
    image.alpha_mode = 'STRAIGHT'
    image.pixels = [value for y in range(16) for x in range(16)
                    for value in ((.66, .39, .025, 1) if x in (0,15) or y in (0,15)
                                  else (.9, .62, .055, 1) if (x+y)%8 else (.79,.5,.03,1))]
    image.pack()
    mat = material('Scorpion_gold_cloth', (1,1,1,1))
    node = mat.node_tree.nodes.new('ShaderNodeTexImage')
    node.image, node.interpolation, node.extension = image, 'Closest', 'REPEAT'
    mat.node_tree.links.new(node.outputs['Color'], mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    return mat


def box(name, center, half, owner, rig, mat):
    center, half = Vector(center), Vector(half)
    points = [tuple(center+Vector((x*half.x,y*half.y,z*half.z)))
              for x,y,z in ((-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),
                             (-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1))]
    quads = ((0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))
    faces = [t for a,b,c,d in quads for t in ((a,b,c),(a,c,d))]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(points, [], faces)
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    obj.vertex_groups.new(name=owner).add(list(range(8)),1,'REPLACE')
    mod = obj.modifiers.new('Rigid_native_rig','ARMATURE');mod.object=rig
    mod.use_deform_preserve_volume = False
    add_uv(mesh)
    return obj


def add_uv(mesh):
    uv = mesh.uv_layers.new(name='ScorpionUV')
    for polygon in mesh.polygons:
        for loop in polygon.loop_indices:
            point=mesh.vertices[mesh.loops[loop].vertex_index].co
            uv.data[loop].uv=(point.x*3,point.z*3)


def author(profile):
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    rig=create_rig(profile)
    body=make_mesh(profile,rig)
    body.name='Scorpion_original_proxy_body'
    black=material('Scorpion_black_ninja_suit',(.035,.035,.045,1))
    skin=material('Scorpion_exposed_arms',(.60,.34,.17,1))
    gold=cloth_material()
    body.data.materials.clear()
    for mat in (black,skin,gold): body.data.materials.append(mat)
    for polygon in body.data.polygons:
        owner=body.vertex_groups[body.data.vertices[polygon.vertices[0]].groups[0].group].name
        polygon.material_index=2 if owner=='spine' else 1 if owner.startswith('upper_arm.') else 0
    add_uv(body.data)
    head=rig.data.bones['head'].matrix_local.translation
    # Forward is authoring -Y. Hood, exposed eye band, and gold mask remain
    # separate rigid head-owned geometry, not animated object visibility.
    box('Scorpion_eye_band',head+Vector((0,-.115,.145)),(.108,.012,.025),'head',rig,skin)
    box('Scorpion_gold_mask',head+Vector((0,-.126,.085)),(.105,.024,.045),'head',rig,gold)
    eyes=material('Scorpion_eyes',(.92,.94,.85,1))
    for side in (-1,1):
        box('Scorpion_eye_'+str(side),head+Vector((side*.052,-.13,.148)),(.022,.009,.008),'head',rig,eyes)
    # The paired shoulder panels and hanging tabard create the classic ninja
    # silhouette rather than simply recoloring the humanoid donor.
    for side in ('L','R'):
        shoulder=rig.data.bones['upper_arm.'+side].matrix_local.translation
        box('Scorpion_shoulder_'+side,shoulder+Vector((0,-.025,.015)),(.10,.14,.055),
            'upper_arm.'+side,rig,gold)
        shin=rig.data.bones['shin.'+side].matrix_local.translation
        box('Scorpion_shin_guard_'+side,shin+Vector((0,-.065,-.10)),(.065,.035,.12),
            'shin.'+side,rig,gold)
    pelvis=rig.data.bones['pelvis'].matrix_local.translation
    box('Scorpion_front_tabard',pelvis+Vector((0,-.14,-.17)),(.10,.025,.17),'pelvis',rig,gold)
    action=add_diagnostic(rig);action.name='SCORPION_ARTICULATION_CHECK'
    rig.animation_data.action=None
    for bone in rig.pose.bones: bone.matrix_basis.identity()
    scene=bpy.context.scene;scene.render.fps=60;scene.frame_set(0)
    scene['scorpion_asset_origin']='original procedural proxy; not a Models Resource rip'
    scene['scorpion_pending_signature']='Neutral B rope/spear pull and iconic callout'
    scene.unit_settings.system='METRIC'
    return rig


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--profile',type=Path,required=True)
    parser.add_argument('--donor-dir',type=Path,required=True)
    parser.add_argument('--output-dir',type=Path,required=True)
    parser.add_argument('--blend',type=Path,required=True)
    parser.add_argument('--create-proxy',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    profile=load_profile(args.profile)
    if args.create_proxy:
        if args.blend.exists(): raise FileExistsError('Preserve the existing authored Scorpion scene')
        rig=author(profile)
        args.blend.parent.mkdir(parents=True,exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(args.blend.resolve()))
    else:
        bpy.ops.wm.open_mainfile(filepath=str(args.blend.resolve()),load_ui=False)
        rig=bpy.data.objects.get(RIG_NAME)
    source_hash=hashlib.sha256(args.blend.read_bytes()).hexdigest()
    main_data,model_data,report=export_model(profile,rig,
        (args.donor_dir/'main.bin').read_bytes(),(args.donor_dir/'character.bin').read_bytes())
    args.output_dir.mkdir(parents=True,exist_ok=True)
    (args.output_dir/'main.bin').write_bytes(main_data)
    (args.output_dir/'character.bin').write_bytes(model_data)
    bindings=json.loads((ROOT/'extra_characters/Scorpion/animation_sources.json').read_text())['bindings']
    animations={}
    for slot,binding in bindings.items():
        action=bpy.data.actions.get(binding['action'])
        if action is None:raise ValueError(f'Missing saved Scorpion Action: {binding["action"]}')
        data,animation_report=export_action(profile,rig,action,loop=False)
        animation_report['markers']={marker.name:marker.frame for marker in action.pose_markers}
        destination=args.output_dir/'animations'/f'{slot}.bin';destination.parent.mkdir(exist_ok=True)
        destination.write_bytes(data);animations[slot]=animation_report
    (args.output_dir/'moves_data.asm').write_bytes(build_events(profile,animations))
    source_scene=bpy.data.scenes.get('ScorpionProjectileSource')
    if source_scene is None:raise ValueError('Missing editable projectile geometry scene')
    from mathutils import Matrix
    conversion=Matrix(profile['authoring_to_runtime']).to_4x4();geometry={}
    for obj in source_scene.objects:
        role=obj.get('scorpion_projectile_role')
        if role not in ('head','rope') or role in geometry:raise ValueError('Invalid or duplicate spear source role')
        geometry[role]=dict(vertices=[tuple(round(v) for v in conversion@vertex.co) for vertex in obj.data.vertices],
            faces=[tuple(poly.vertices) for poly in obj.data.polygons],
            color=[round(v*255) for v in obj.data.materials[0].diffuse_color])
    if set(geometry)!={'head','rope'}:raise ValueError('Both spearhead and rope source meshes required')
    (args.output_dir/'projectile_data.asm').write_bytes(build_projectile(geometry))
    (args.output_dir/'animation-report.json').write_text(json.dumps(animations,indent=2)+'\n')
    report.update(source_blend_sha256=source_hash,asset_origin='original procedural proxy',
                  custom_spear_implemented=True,live_gameplay_verified=False,animations=animations,
                  projectile_geometry=geometry)
    (args.output_dir/'model-report.json').write_text(json.dumps(report,indent=2)+'\n')
    if hashlib.sha256(args.blend.read_bytes()).hexdigest()!=source_hash:
        raise RuntimeError('Export changed the authored scene')
    print(json.dumps({k:v for k,v in report.items() if k!='packed_triangles'}))


if __name__=='__main__': main()
