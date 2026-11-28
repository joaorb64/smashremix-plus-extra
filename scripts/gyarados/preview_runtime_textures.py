"""Original-versus-derived normal/shiny views on the actual full source mesh.

Texture study only: full original62/40 skin and5598 faces, rest/open-jaw and
matched front/side cameras. No editable source save or native-fit acceptance.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import traceback

ROOT=Path(__file__).resolve().parents[2]
SOURCE='92dc295b75c3e665ff9613316b525c9e7a87fd37811741c296eae619662e12df'
RECOVERY='8dc4baf86e41eeb2e07fe35b8c1143ea21d3fa4aa85f27493c07109503f5e29b'
TEXTURE_HELPER='634ebe12e4ceae6af02809e22e4d4932bca71700122c950a490223e0a2ae3ef7'
ATTEMPT_OUTPUT=None


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())


def main():
    global ATTEMPT_OUTPUT
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--recovery',type=Path,required=True)
    p.add_argument('--textures',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    base,textures,out=a.recovery.resolve(),a.textures.resolve(),a.output.resolve()
    out.mkdir(parents=True,exist_ok=False);ATTEMPT_OUTPUT=out
    import bpy
    from mathutils import Vector,Matrix
    recovered=read(base/'source-recovery.json');source=Path(recovered['candidate'])
    proof=read(textures/'runtime-textures.json')
    if (sha(base/'source-recovery.json')!=RECOVERY or sha(source)!=SOURCE or not proof['pass_all']
            or proof['helper_sha256']!=TEXTURE_HELPER or proof['source_recovery_sha256']!=RECOVERY
            or proof['editable_source_sha256']!=SOURCE or proof['per_material_image_bytes']!=2048
            or proof['total_native_image_bytes']!=8192 or proof['accepted_visual_fit']):
        raise ValueError('Actual untouched source62/40 and executed bounded four-material CI4 candidate required')
    rows={r['material']:r for r in proof['rows']}
    if set(rows)!={'BodyA1','BodyB1','Eye1','Iris1'}:raise ValueError('All four actual source material regions required')
    for row in rows.values():
        if row['runtime_dimensions']!=[64,64] or not row['normal_shiny_indices_exact']:
            raise ValueError('Actual same-index CI4 palette pair required')
        for r in row['outputs']:
            if sha(r['path'])!=r['sha256']:raise ValueError('Actual derived candidate texture changed')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    actor,rig=bpy.data.objects['GyaradosM'],bpy.data.objects['Armature']
    if len(actor.data.vertices)!=2940 or len(actor.data.polygons)!=5598 or len(rig.data.bones)!=62 or len(bpy.data.actions):
        raise ValueError('Full actual original62/40/5598 source required')
    for name,h in {**recovered['packed_original_PNGs'],**recovered['packed_shiny_PNGs']}.items():
        image=bpy.data.images.get(name)
        if image is None or image.packed_file is None or hashlib.sha256(bytes(image.packed_file.data)).hexdigest()!=h:
            raise ValueError('Actual original packed normal/shiny pixel reference changed')
    image_to_region={'Map #28':'BodyA1','Map #26':'BodyB1','Map #27':'Eye1','Map #29':'Iris1','Map #29.002':'Iris1'}
    links=[];regions=set()
    for material in actor.data.materials:
        for node in material.node_tree.nodes if material and material.use_nodes else []:
            if node.type=='TEX_IMAGE' and node.image:
                if node.image.name not in image_to_region:raise ValueError('Unattributed source texture node '+node.image.name)
                region=image_to_region[node.image.name];regions.add(region)
                links.append((node,node.image,region))
    if regions!=set(rows):raise ValueError('Actual full source shader regions do not match the derived four materials')
    images={}
    for region,row in rows.items():
        for costume,entry in zip(('normal','shiny'),row['outputs']):
            image=bpy.data.images.load(entry['path'],check_existing=False)
            if list(image.size)!=[64,64]:raise ValueError('Saved actual CI4 dimensions changed in Blender')
            images[region,costume]=image
    basis={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
    def pose(label):
        for b in rig.pose.bones:b.matrix_basis=basis[b.name]
        bpy.context.view_layer.update()
        if label=='open-jaw':
            for name,angle in(('LowerBeak',.35),('Tongue1',.08),('Tongue2',.06)):
                bone=rig.pose.bones[name];axis=rig.matrix_world.to_3x3().inverted()@Vector((1,0,0));axis.normalize()
                pivot=bone.matrix.translation.copy()
                bone.matrix=Matrix.Translation(pivot)@Matrix.Rotation(angle,4,axis)@Matrix.Translation(-pivot)@bone.matrix
                bpy.context.view_layer.update()
    def points():
        obj=actor.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=obj.to_mesh()
        try:
            if len(mesh.polygons)!=5598:raise ValueError('Texture-only preview changed full source geometry')
            return [obj.matrix_world@v.co for v in mesh.vertices]
        finally:obj.to_mesh_clear()
    actor.hide_set(False);rig.hide_set(False)
    allpoints=[]
    for label in('rest','open-jaw'):pose(label);allpoints+=points()
    scene=bpy.context.scene
    for obj in list(scene.objects):
        if obj.type in('CAMERA','LIGHT'):bpy.data.objects.remove(obj,do_unlink=True)
        elif obj.type=='MESH':obj.hide_render=True
    actor.hide_render=False
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4
    scene.cycles.use_denoising=scene.cycles.use_adaptive_sampling=False;scene.cycles.max_bounces=2
    scene.render.threads_mode='FIXED';scene.render.threads=2
    scene.render.resolution_x=scene.render.resolution_y=640;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False
    scene.view_settings.view_transform='Standard';scene.world.use_nodes=True
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.035,.045,.065,1)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.6
    low=Vector(tuple(min(p[i]for p in allpoints)for i in range(3)))
    high=Vector(tuple(max(p[i]for p in allpoints)for i in range(3)))
    center,extent=(low+high)/2,max(high-low)
    ld=bpy.data.lights.new('GyaradosTextureComparisonLight','AREA');light=bpy.data.objects.new(ld.name,ld)
    scene.collection.objects.link(light);light.location=center+Vector((2,-3,4))*extent
    light.rotation_euler=(center-light.location).to_track_quat('-Z','Y').to_euler()
    ld.energy,ld.shape,ld.size=1500*extent**2,'DISK',extent*4
    records=[]
    for view,direction in(('front',Vector((0,-1,0))),('side',Vector((1,0,0)))):
        rotation=(-direction).to_track_quat('-Z','Y');right,up=rotation@Vector((1,0,0)),rotation@Vector((0,1,0))
        xs,ys=[(p-center).dot(right)for p in allpoints],[(p-center).dot(up)for p in allpoints]
        scale=max(max(xs)-min(xs),max(ys)-min(ys))*1.18
        cd=bpy.data.cameras.new('GyaradosTextureCamera_'+view);camera=bpy.data.objects.new(cd.name,cd)
        scene.collection.objects.link(camera);camera.location=center+direction*extent*4;camera.rotation_euler=rotation.to_euler()
        cd.type,cd.ortho_scale,cd.clip_end='ORTHO',scale,extent*40;scene.camera=camera
        for label in('rest','open-jaw'):
            pose(label)
            for costume in('normal','shiny'):
                for subject in('original-source','derived-ci4'):
                    for node,original,region in links:
                        node.image=(images[region,costume] if subject=='derived-ci4' else original if costume=='normal' else
                            bpy.data.images['Gyarados_ShinySource_pm0130_00_'+region+'.png'])
                    bpy.context.view_layer.update()
                    path=out/(subject+'-'+costume+'-'+label+'-'+view+'.png')
                    scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
                    records.append(dict(subject=subject,costume=costume,pose=label,view=view,image=path.name,image_sha256=sha(path),
                        rendered_source_faces=5598,rendered_original_soft_skin=True,camera=dict(center=list(center),direction=list(direction),orthographic_scale=scale)))
    if sha(source)!=SOURCE or len(records)!=16:raise ValueError('Read-only sixteen full source texture comparisons required')
    result=dict(pass_all=True,source_sha256=SOURCE,recovery_sha256=RECOVERY,texture_receipt_sha256=sha(textures/'runtime-textures.json'),
        helper_sha256=sha(__file__),source_not_saved=True,records=records,
        geometry_or_rig_reduced=False,original_pixel_reference_untouched=True,
        fitted_texture_visual_review_pending=True,native_cache_model_resource_compatibility_accepted=False)
    (out/'preview.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps(dict(pass_all=True,source_faces=5598,actual_views=16,source_not_saved=True)))


if __name__=='__main__':
    try:main()
    except BaseException:
        if ATTEMPT_OUTPUT is not None:(ATTEMPT_OUTPUT/'exception.txt').write_text(traceback.format_exc(),encoding='utf-8',newline='\n')
        raise
