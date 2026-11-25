"""One-time GoldenEye N64 arsenal authoring; never called by routine builds.

AR33 uses the supplied original OBJ with normalized UVs preserved, including
repeat coordinates. The other five are editable low-poly approximations of
the original watch-menu references (recorded in the local provenance report).
Existing mesh/material/Action/rig blocks are fingerprinted and never rewritten.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.boris.create_pp7 import attach
from scripts.boris.source_snapshot import snapshot, compare
from scripts.humanoid.profile import load_profile
from scripts.humanoid.rig import runtime_world_matrices
from scripts.humanoid.export_model import export_model

NEW = [('ar33', 'BorisAR33'), ('kf7', 'BorisKF7'), ('sniper', 'BorisSniper'),
       ('moonraker', 'BorisMoonraker'), ('rocket', 'BorisRocketLauncher'), ('golden_gun', 'BorisGoldenGun')]


def flat_material(name, rgb):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    bsdf = mat.node_tree.nodes.new('ShaderNodeBsdfPrincipled')
    output = mat.node_tree.nodes.new('ShaderNodeOutputMaterial')
    mat.node_tree.links.new(bsdf.outputs['BSDF'], output.inputs['Surface'])
    bsdf.inputs['Base Color'].default_value = (*[v / 255 for v in rgb], 1)
    bsdf.inputs['Roughness'].default_value = 1
    bsdf.inputs['Specular IOR Level'].default_value = 0
    return mat


class Geometry:
    def __init__(self):
        self.vertices, self.triangles, self.colors = [], [], []

    def face(self, indices, material):
        for i in range(1, len(indices) - 1):
            self.triangles.append((indices[0], indices[i], indices[i + 1]))
            self.colors.append(material)

    def prism(self, outline, half_width, side=0, edge=None):
        edge = side if edge is None else edge
        start, count = len(self.vertices), len(outline)
        for width in (-half_width, half_width):
            self.vertices.extend((forward, width, up) for forward, up in outline)
        self.face(list(range(start, start + count)), side)
        self.face(list(reversed(range(start + count, start + count * 2))), side)
        for i in range(count):
            j = (i + 1) % count
            self.face((start + i, start + count + i, start + count + j, start + j), edge)

    def tube(self, rings, up, material=0, edge=None, sides=6, axis='forward'):
        """Closed polygonal cylinder/frustum with radius variations."""
        start = len(self.vertices)
        for along, radius in rings:
            for i in range(sides):
                a = (i + .5) * math.tau / sides
                p = (along, math.cos(a) * radius, up + math.sin(a) * radius)
                if axis == 'up':
                    p = (up + math.sin(a) * radius, math.cos(a) * radius, along)
                self.vertices.append(p)
        self.face(list(reversed(range(start, start + sides))), material)
        for ring in range(len(rings) - 1):
            for i in range(sides):
                j = (i + 1) % sides
                self.face((start + ring*sides+i, start + ring*sides+j,
                           start+(ring+1)*sides+j, start+(ring+1)*sides+i),
                          edge if edge is not None and i < sides // 2 else material)
        self.face(list(range(start + (len(rings)-1)*sides, start + len(rings)*sides)), material)

    def object(self, name, fitted, rig, materials, role, key, recalc=True):
        data = bpy.data.meshes.new(name + 'Mesh')
        data.from_pydata([fitted(v) for v in self.vertices], [], self.triangles)
        data.update()
        obj = bpy.data.objects.new(name, data)
        bpy.context.scene.collection.objects.link(obj)
        for mat in materials:
            data.materials.append(mat)
        for poly, color in zip(data.polygons, self.colors):
            poly.material_index = color
        if recalc:
            bm = bmesh.new()
            bm.from_mesh(data)
            bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
            bm.to_mesh(data)
            bm.free()
        obj['boris_role'], obj['boris_weapon_id'] = role, key
        attach(obj, rig)
        return obj


def approximate(key):
    g = Geometry()
    # Colors are authored as native unlit sRGB bytes, without the watch tint.
    palettes = {
        'kf7': [('Metal', (45, 48, 47)), ('MetalEdge', (80, 84, 81)), ('Wood', (153, 111, 52)), ('Magazine', (115, 123, 122))],
        'sniper': [('Wood', (151, 102, 50)), ('Silver', (175, 184, 186)), ('Dark', (40, 45, 48)), ('Light', (219, 225, 223))],
        'moonraker': [('Silver', (146, 154, 158)), ('Light', (205, 214, 216)), ('Dark', (47, 54, 59)), ('Grip', (68, 74, 76))],
        'rocket': [('Tube', (122, 132, 130)), ('Edge', (162, 169, 166)), ('Dark', (52, 59, 57)), ('Bore', (20, 24, 23))],
        'golden_gun': [('Gold', (214, 174, 52)), ('LightGold', (255, 224, 101)), ('ShadowGold', (142, 108, 24))],
    }
    if key == 'kf7':
        g.prism([(-22, 17), (-22, 35), (87, 35), (91, 22), (35, 17)], 8, 0, 1)
        g.prism([(-17, 18), (8, 18), (-3, -34), (-24, -34)], 7, 2, 0)
        g.prism([(72, 23), (72, 39), (115, 39), (120, 26)], 10, 2, 0)
        g.prism([(29, 19), (48, 19), (48, -7), (62, -38), (43, -48), (24, -13)], 6, 3, 1)
        g.tube([(112, 4.5), (174, 4.5)], 29, 0, 1)
        g.tube([(112, 2.5), (151, 2.5)], 38, 1)
        g.prism([(151, 32), (151, 49), (156, 49), (160, 32)], 3, 0, 1)
        # A short rectangular lower trigger rail leaves an open guard.
        g.prism([(8, -8), (27, -8), (29, -5), (8, -5)], 3.5, 0)
        g.prism([(25, -7), (28, -7), (31, 18), (28, 18)], 3.5, 0)
        muzzle = (174, 0, 29)
    elif key == 'sniper':
        g.prism([(-89, -4), (-89, 32), (-49, 32), (-31, 24), (53, 24), (62, 17), (45, 12), (-24, 12), (-41, -4)], 9, 0, 2)
        g.prism([(-11, 15), (9, 15), (2, -28), (-14, -28)], 6, 0, 2)
        g.tube([(40, 3.5), (158, 3.5)], 26, 1, 3)
        g.tube([(156, 8), (210, 8)], 26, 1, 3, sides=8)
        g.prism([(-22, 25), (-22, 38), (29, 38), (29, 25)], 4, 2)
        g.tube([(-39, 9), (-24, 9), (-22, 7), (40, 7), (42, 12), (60, 12)], 45, 2)
        g.tube([(-21, 9), (-15, 9)], 45, 1, 3)
        g.tube([(28, 9), (34, 9)], 45, 1, 3)
        muzzle = (210, 0, 26)
    elif key == 'moonraker':
        g.prism([(-22, 9), (-22, 38), (77, 38), (93, 31), (84, 11), (31, 4)], 14, 0, 1)
        g.prism([(-17, 9), (9, 9), (-4, -37), (-29, -37)], 10, 3, 2)
        g.prism([(-34, 42), (-34, 58), (77, 58), (80, 42)], 8, 0, 1)
        # Dark polygonal vent holes recessed visually into the broad upper rail.
        for f in (-18, 1, 20, 39, 58):
            for side in (-8.2, 8.2):
                start = len(g.vertices)
                g.vertices.extend((f+math.cos(i*math.tau/6)*4.1, side, 50+math.sin(i*math.tau/6)*4.1) for i in range(6))
                ring = list(range(start,start+6))
                g.face(ring if side < 0 else list(reversed(ring)),2)
        for f in (4, 17, 30, 43, 56, 69):
            g.prism([(f, 8), (f, 36), (f+2.5, 36), (f+2.5, 8)], 14.8, 1, 0)
        g.tube([(87, 11), (111, 11), (114, 19), (130, 19), (137, 13), (151, 10)], 27, 0, 1, sides=8)
        g.prism([(75, 42), (80, 42), (80, 71), (75, 71)], 2.5, 1)
        muzzle = (151, 0, 27)
    elif key == 'rocket':
        g.tube([(-123, 25), (-111, 21), (87, 18), (102, 15), (158, 15)], 29, 0, 1, sides=8)
        g.prism([(-11, 13), (13, 13), (3, -31), (-20, -31)], 8, 2, 0)
        g.tube([(-55, 22), (-47, 22)], 29, 0, 1, sides=8)
        g.tube([(104, 16), (112, 16)], 29, 0, 1, sides=8)
        g.prism([(66, 43), (66, 57), (72, 57), (76, 43)], 3, 2)
        g.prism([(-44, 45), (-44, 56), (-35, 56), (-35, 45)], 4, 2)
        # Recessed muzzle bore, with a pale rim and dark inset.
        g.tube([(158, 11), (160, 11)], 29, 3, sides=8)
        muzzle = (160, 0, 29)
    else:
        g.prism([(-18, 16), (-18, 42), (36, 42), (36, 16)], 10, 0, 1)
        g.tube([(-39, 9), (18, 9)], 1, 0, 1, sides=8, axis='up')
        g.tube([(35, 4.5), (115, 4.5), (115, 7), (143, 7)], 35, 0, 1, sides=8)
        g.prism([(124, 41), (139, 41), (135, 44), (125, 44)], 2, 1, 2)
        muzzle = (143, 0, 35)
    return g, palettes[key], muzzle


def make_flash(key, name, muzzle, fitted, rig):
    g = Geometry()
    if key == 'rocket':
        g.vertices = [muzzle]
        for i in range(6):
            a = i * math.tau / 6
            g.vertices.append((muzzle[0]+11, math.cos(a)*13, muzzle[2]+math.sin(a)*13))
        g.vertices.append((muzzle[0]+25, 0, muzzle[2]))
        for i in range(6):
            g.face((0, i+1, (i+1)%6+1), 0)
            g.face((7, (i+1)%6+1, i+1), 1)
        palette = [('Smoke', (180, 188, 190)), ('SmokeLight', (224, 228, 230))]
    else:
        sizes = {'ar33': (48, 18), 'kf7': (48, 24), 'sniper': (22, 9), 'moonraker': (24, 13), 'golden_gun': (26, 11)}
        length, radius = sizes[key]
        outer = (55, 155, 255) if key == 'moonraker' else ((255, 215, 58) if key == 'golden_gun' else (255, 179, 39))
        palette = [('FlashEdge', outer), ('FlashCore', (221, 249, 255) if key == 'moonraker' else (255, 253, 222))]
        for color, scale, rotation in ((0, 1, 0), (1, .66, math.pi/4)):
            for plane in (0, math.pi/2):
                a, start = plane+rotation, len(g.vertices)
                for forward, radial in ((0,0), (length*.3*scale,radius*scale), (length*scale,0), (length*.42*scale,-radius*scale)):
                    g.vertices.append((muzzle[0]+forward, math.sin(a)*radial, muzzle[2]+math.cos(a)*radial))
                for triangle in ((0,1,2), (0,2,3)):
                    g.face([start+i for i in triangle], color)
                    g.face([start+i for i in reversed(triangle)], color)
    return g.object(name+'MuzzleFlash', fitted, rig,
        [flat_material(key+'_'+label, rgb) for label,rgb in palette], 'weapon_flash', key, recalc=key=='rocket')


def import_ar33(folder, fitted, rig):
    positions, uvs, faces, maps, material = [], [], [], {}, None
    for line in (folder/'Model.mtl').read_text().splitlines():
        f = line.split()
        if f and f[0]=='newmtl': material=f[1]
        elif f and f[0]=='map_Kd': maps[material]=folder/f[1]
    for line in (folder/'Model.obj').read_text().splitlines():
        f=line.split()
        if not f: continue
        if f[0]=='v': positions.append(tuple(map(float,f[1:4])))
        elif f[0]=='vt': uvs.append(tuple(map(float,f[1:3])))
        elif f[0]=='usemtl': material=f[1]
        elif f[0]=='f': faces.append((material,[tuple(int(v)-1 for v in corner.split('/')[:2]) for corner in f[1:]]))
    assert len(faces)==172 and len(positions)==138
    source_grip=(-.85,-5.,18.5)
    source_muzzle=(-1.35,6.73,-63.96)
    scale=165/(source_grip[2]-source_muzzle[2])
    points=[((source_grip[2]-p[2])*scale,(p[0]-source_grip[0])*scale,(p[1]-source_grip[1])*scale) for p in positions]
    materials, textures=[],[]
    for name,path in maps.items():
        if path.name=='2F69A05D_c.png':
            materials.append(flat_material('AR33_'+name,(40,40,40)))
            textures.append(dict(source=path.name,flat_color=[40,40,40,255],bytes=0))
            continue
        mat=flat_material('AR33_'+name,(255,255,255))
        source=bpy.data.images.load(str(path),check_existing=False)
        if path.name=='9C2E523_c.png':
            rgba=list(source.pixels)
            packed=bpy.data.images.new('AR33_Sight32',width=32,height=32,alpha=True)
            packed.pixels=[rgba[((2*y)*64+2*x)*4+c] for y in range(32) for x in range(32) for c in range(4)]
            packed.filepath_raw=str(folder.parent/'9C2E523_sight32.png')
            packed.file_format='PNG'
            packed.save()
            bpy.data.images.remove(source)
            image=packed
        else: image=source
        image.colorspace_settings.name='sRGB'
        image.pack()
        tex=mat.node_tree.nodes.new('ShaderNodeTexImage')
        tex.image=image
        tex.interpolation='Closest'
        tex.extension='REPEAT'
        bsdf=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
        mat.node_tree.links.new(tex.outputs['Color'],bsdf.inputs['Base Color'])
        if path.name=='9C2E523_c.png': mat.node_tree.links.new(tex.outputs['Alpha'],bsdf.inputs['Alpha'])
        materials.append(mat)
        textures.append(dict(source=path.name,size=list(image.size),bytes=image.size[0]*image.size[1]*2,
                             packed=bool(image.packed_file),extension='REPEAT'))
    g=Geometry()
    # Preserve OBJ corner topology and normalized UVs; native vertex packing
    # handles seams according to their complete packed corner representation.
    g.vertices=points
    g.triangles=[tuple(p for p,uv in corners) for _,corners in faces]
    g.colors=[list(maps).index(mat) for mat,_ in faces]
    obj=g.object('BorisAR33',fitted,rig,materials,'weapon','ar33',recalc=False)
    layer=obj.data.uv_layers.new(name='UVMap')
    for poly,(_,corners) in zip(obj.data.polygons,faces):
        for loop,(_,uv) in zip(poly.loop_indices,corners): layer.data[loop].uv=uvs[uv]
    muzzle=((source_grip[2]-source_muzzle[2])*scale,0,(source_muzzle[1]-source_grip[1])*scale)
    return obj,muzzle,dict(source_scale=scale,source_grip=source_grip,source_muzzle=source_muzzle,
        textures=textures,normalized_uvs_preserved=True,triangle_order_and_winding_preserved=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--evidence-dir',type=Path,required=True)
    parser.add_argument('--native-dir',type=Path,required=True)
    parser.add_argument('--ar33-dir',type=Path,default=ROOT/'artifacts/boris/arsenal-plan/ar33-source/AR34')
    parser.add_argument('--replace-source',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.output.exists() and not args.replace_source: raise FileExistsError('Use --replace-source for intentional authored save')
    if any(bpy.data.objects.get(name) for _,name in NEW): raise ValueError('Arsenal already exists; edit its authored meshes instead')
    before=snapshot()
    source_sha=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()
    profile=load_profile()
    rig=bpy.data.objects['HumanoidRig']
    scene=bpy.context.scene
    prior_action,prior_slot=rig.animation_data.action,rig.animation_data.action_slot
    prior_frame,prior_subframe=scene.frame_current,scene.frame_subframe
    basis={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
    action=bpy.data.actions['BORIS_NSP_GROUND']
    rig.animation_data.action=action
    rig.animation_data.action_slot=action.slots[0]
    scene.frame_set(action.pose_markers['SHOT_1'].frame)
    bpy.context.view_layer.update()
    hand=rig.pose.bones['hand.R'].matrix.copy()
    to_rest=rig.data.bones['hand.R'].matrix_local@hand.inverted()
    conversion=Matrix(profile['authoring_to_runtime']).to_4x4()
    native_hand=runtime_world_matrices(profile)[12]
    units=(conversion@Vector((1,0,0))).length
    def fitted(point):
        forward,side,up=point
        return to_rest@(hand.translation+Vector((side,-forward,up))/units)
    current=[dict(key=obj.get('boris_weapon_id'),mesh=obj.name,
        flash_mesh=next(f.name for f in scene.objects if f.get('boris_role')=='weapon_flash' and f.get('boris_weapon_id')==obj.get('boris_weapon_id')))
        for obj in scene.objects if obj.get('boris_role')=='weapon']
    current.sort(key=lambda w:['rcp90','klobb','pp7'].index(w['key']))
    native_main=(args.native_dir/'main.bin').read_bytes()
    native_model=(args.native_dir/'character.bin').read_bytes()
    args.evidence_dir.mkdir(parents=True,exist_ok=True)
    stages=[]
    for key,name in NEW:
        if key=='ar33': gun,muzzle,details=import_ar33(args.ar33_dir,fitted,rig)
        else:
            geometry,palette,muzzle=approximate(key)
            gun=geometry.object(name,fitted,rig,[flat_material(key+'_'+n,rgb) for n,rgb in palette],'weapon',key)
            details={'provenance':'Editable low-poly approximation of original 1997 N64 watch-menu reference'}
        gun['boris_muzzle_local']=list(native_hand.inverted()@conversion@fitted(muzzle))
        gun['authoring_note']='GoldenEye N64 arsenal; rigid hand.R attachment fitted at BORIS_NSP_GROUND SHOT_1. '+details.get('provenance','Supplied original AR33 OBJ with TMEM adaptations.')
        flash=make_flash(key,name,muzzle,fitted,rig)
        flash['authoring_note']='Economical distinct effect mesh at authored muzzle. Runtime owns visibility.'
        current.append(dict(key=key,mesh=name,flash_mesh=flash.name))
        main_bytes,model_bytes,report=export_model(profile,rig,native_main,native_model,current)
        assert len(model_bytes)<=256000, f'{key} exceeds conservative model budget: {len(model_bytes)}'
        stage=args.evidence_dir/key
        stage.mkdir(exist_ok=True)
        (stage/'main.bin').write_bytes(main_bytes)
        (stage/'character.bin').write_bytes(model_bytes)
        (stage/'model-report.json').write_text(json.dumps(report,indent=2)+'\n')
        stage_report=dict(key=key,mesh=name,vertices=len(gun.data.vertices),triangles=len(gun.data.polygons),
            flash_triangles=len(flash.data.polygons),muzzle_pose_forward_side_up=muzzle,
            muzzle_local=list(gun['boris_muzzle_local']),model_bytes=len(model_bytes),**details)
        stages.append(stage_report)
        print(json.dumps(stage_report),flush=True)
    rig.animation_data.action,rig.animation_data.action_slot=prior_action,prior_slot
    scene.frame_set(prior_frame,subframe=prior_subframe)
    for name,matrix in basis.items(): rig.pose.bones[name].matrix_basis=matrix
    bpy.context.view_layer.update()
    compare(before,snapshot())
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    report=dict(source_before_sha256=source_sha,source_after_sha256=hashlib.sha256(args.output.read_bytes()).hexdigest(),
        preserved_original_blocks={k:len(v) for k,v in before.items()},stages=stages)
    (args.evidence_dir/'asset-authoring.json').write_text(json.dumps(report,indent=2)+'\n')
    (args.evidence_dir/'source-baseline.json').write_text(json.dumps(before,indent=2)+'\n')


if __name__=='__main__': main()
