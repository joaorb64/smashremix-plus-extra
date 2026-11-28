"""Original-versus-local8+8 guard-tile reconstructed normal/shiny texture views.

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
TEXTURE_HELPER='9fc73e00c7efce62c2a36ebe046c120178cc07827f57bf8dbda86b6a466c7be4'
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
            or proof['editable_source_sha256']!=SOURCE or proof['schema']!='gyarados-paired-RGB-transparent-guard-study-v1'
            or proof['unchanged_per_tile_CI_limit']!=2048 or not proof['whole_triangle_masked_tile_program_not_emitted'] or proof['accepted_visual_fit']):
        raise ValueError('Actual untouched source62/40 and executed bounded four-material CI4 candidate required')
    rows={r['material']:r for r in proof['rows']}
    if set(rows)!={'BodyA1','BodyB1','Eye1','Iris1'}:raise ValueError('All four actual source material regions required')
    for row in rows.values():
        if row['atlas_dimensions']!=([256,128] if row['material'].startswith('Body') else [64,64]) or not row['normal_shiny_indices_exact']:
            raise ValueError('Actual same-index CI4 palette pair required')
        for r in row['outputs']:
            if sha(r['path'])!=r['sha256']:raise ValueError('Actual derived candidate texture changed')
        for tile in row['tiles']:
            if tile['native_image_bytes']>2048 or not tile['normal_shiny_indices_exact']:raise ValueError('Actual bounded tile/index pair changed')
            if row['material'].startswith('Body') and (tile['maximum_guard_palette_RGB_error']!=0 or tile['actual_palette_entries']>16 or tile['opaque_paired_colors']>8):raise ValueError('Actual native paired RGB-correct guard palette changed')
            for r in tile['outputs']:
                if sha(r['path'])!=r['sha256']:raise ValueError('Actual saved native tile PNG changed')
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
                if node.extension!='REPEAT':raise ValueError('Source whole-material integer periods require the actual REPEAT texture mode')
                links.append((node,node.image,region))
    if regions!=set(rows):raise ValueError('Actual full source shader regions do not match the derived four materials')
    # Independently compare every recovered FBX UV corner with the selected
    # original DAE's explicit accessor S/T columns. The third P component is
    # neither a second UV nor a reason to change any source coordinates.
    references=proof['measured_source_material_layout_budget']['original_ST_sorted_corners_by_material']
    material_regions={}
    for i,material in enumerate(actor.data.materials):
        names={image_to_region[n.image.name] for n in material.node_tree.nodes
            if n.type=='TEX_IMAGE' and n.image}
        if len(names)!=1:raise ValueError('Unattributed recovered source UV material')
        material_regions[i]=names.pop()
    actual={name:[]for name in rows};uv=actor.data.uv_layers.active
    if uv is None:raise ValueError('Recovered original source UV layer absent')
    for polygon in actor.data.polygons:
        actual[material_regions[polygon.material_index]].extend([list(uv.data[i].uv)for i in polygon.loop_indices])
    uv_comparisons=[]
    for name,points in actual.items():
        expected=references[name]
        if len(points)!=len(expected):raise ValueError('Original DAE/recovered source UV corner count differs')
        import math
        original_period=proof['measured_source_material_layout_budget']['whole_material_common_integer_ST_periods'][name]
        recovered_period=[math.floor(min(p[i]for p in points))for i in range(2)]
        expected=sorted([[p[i]-original_period[i]for i in range(2)]for p in expected])
        points=sorted([[p[i]-recovered_period[i]for i in range(2)]for p in points])
        error=max(abs(x-y)for a,b in zip(points,expected)for x,y in zip(a,b))
        if error>1e-6:raise ValueError('Original DAE S/T differs from recovered source UVs: '+name+' '+str(error))
        uv_comparisons.append(dict(region=name,actual_corners=len(points),maximum_original_ST_error=error,
            original_DAE_common_integer_period=original_period,recovered_FBX_common_integer_period=recovered_period,original_UV_arrays_unchanged=True))
    shader_filters=[dict(node=node.name,original_image=image.name,blender_interpolation=node.interpolation,extension=node.extension,source_region=region) for node,image,region in links]
    images={}
    for region,row in rows.items():
        for costume,entry in zip(('normal','shiny'),row['outputs']):
            image=bpy.data.images.load(entry['path'],check_existing=False)
            if list(image.size)!=row['atlas_dimensions']:raise ValueError('Actual tile-reconstructed atlas dimensions changed in Blender')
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
                for subject in('original-source','derived-paired-RGB-guard-ci4'):
                    for node,original,region in links:
                        node.image=(images[region,costume] if subject=='derived-paired-RGB-guard-ci4' else original if costume=='normal' else
                            bpy.data.images['Gyarados_ShinySource_pm0130_00_'+region+'.png'])
                    bpy.context.view_layer.update()
                    path=out/(subject+'-'+costume+'-'+label+'-'+view+'.png')
                    scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
                    records.append(dict(subject=subject,costume=costume,pose=label,view=view,image=path.name,image_sha256=sha(path),
                        rendered_source_faces=5598,rendered_original_soft_skin=True,camera=dict(center=list(center),direction=list(direction),orthographic_scale=scale)))
    if sha(source)!=SOURCE or len(records)!=16:raise ValueError('Read-only sixteen full source texture comparisons required')
    result=dict(pass_all=True,source_sha256=SOURCE,recovery_sha256=RECOVERY,texture_receipt_sha256=sha(textures/'runtime-textures.json'),
        helper_sha256=sha(__file__),source_not_saved=True,records=records,shader_filters=shader_filters,
        actual_DAE_ST_vs_recovered_source_UV_comparisons=uv_comparisons,
        native_filter_intent=proof['native_filter_intent'],
        geometry_or_rig_reduced=False,original_pixel_reference_untouched=True,
        actual_tile_reconstructed_atlas_used_for_source_preview=True,native_tile_mask_filter_seam_rendering_pending=True,
        fitted_texture_visual_review_pending=True,native_cache_model_resource_compatibility_accepted=False)
    (out/'preview.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps(dict(pass_all=True,source_faces=5598,actual_views=16,source_not_saved=True)))


if __name__=='__main__':
    try:main()
    except BaseException:
        if ATTEMPT_OUTPUT is not None:(ATTEMPT_OUTPUT/'exception.txt').write_text(traceback.format_exc(),encoding='utf-8',newline='\n')
        raise
