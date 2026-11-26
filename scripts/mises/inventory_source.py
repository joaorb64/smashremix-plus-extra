"""Read-only exact Mises source inventory and full front/side evidence."""
import argparse
import json
import os
from pathlib import Path
import struct
import sys
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.mises.source_contract import PACKAGE,sha,action_fingerprint,scene_fingerprint,actual_book_contract
from scripts.blitz_humanoid.profile import load_profile


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use existing shared heavy lease')
    output=a.output_dir.resolve();output.mkdir(parents=True,exist_ok=True);source=PACKAGE/'mises.blend';before=sha(source)
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];profile=load_profile(PACKAGE/'profile.json')
    if before!='8d07d7914f84b87a23de3d1600ef26c3a91c441e97640b71b53c1d4037489bb8':raise ValueError('Use the reviewed corrected Mises scene')
    inventory=dict(source_sha256=before,scene_fingerprint=scene_fingerprint(),actions={a.name:dict(hash=action_fingerprint(a),range=tuple(a.frame_range),markers=[(m.name,m.frame) for m in a.pose_markers]) for a in bpy.data.actions},
        bone_heads={b.name:tuple(b.head_local) for b in rig.data.bones},profile_sha256=sha(PACKAGE/'profile.json'),
        actual_book=actual_book_contract(profile,(PACKAGE/'character.bin').read_bytes()),
        preserve_files={name:sha(PACKAGE/name) for name in ('mises.blend','profile.json','character.bin','main.bin','animations/IDLE.bin','portrait.png','stock_icon_0.png','source-provenance.json')})
    attrs=profile['engine']['attribute_offset'];inventory['default_size_attribute']=struct.unpack_from('>f',(PACKAGE/'main.bin').read_bytes(),attrs)[0]
    (output/'inventory.json').write_text(json.dumps(inventory,indent=2)+'\n')
    scene=bpy.context.scene;rig.animation_data.action=bpy.data.actions['MISES_IDLE'];rig.animation_data.action_slot=rig.animation_data.action.slots[0];scene.frame_set(0)
    for obj in list(scene.objects):
        if obj.type in ('CAMERA','LIGHT'):bpy.data.objects.remove(obj,do_unlink=True)
    # Pure palette reference; original materials/scene are never saved.
    for material in bpy.data.materials:
        surface=material.node_tree.nodes['Principled BSDF'];color=surface.inputs['Base Color'].default_value[:]
        nodes=material.node_tree.nodes;emission=nodes.new('ShaderNodeEmission');emission.inputs['Color'].default_value=color
        material.node_tree.links.new(emission.outputs[0],nodes.get('Material Output').inputs['Surface'])
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4;scene.render.threads_mode='FIXED';scene.render.threads=2
    scene.render.resolution_x=320;scene.render.resolution_y=400;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False
    scene.view_settings.view_transform='Standard';scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.025,.035,.055,1)
    camera=bpy.data.objects.new('MisesSourceCamera',bpy.data.cameras.new('MisesSourceCamera'));scene.collection.objects.link(camera);camera.data.type='ORTHO';camera.data.ortho_scale=2.25;scene.camera=camera;center=Vector((0,0,1.03))
    for view,direction in (('front',(0,-6,.08)),('side',(6,-.2,.08))):
        camera.location=center+Vector(direction);camera.rotation_euler=(center-camera.location).to_track_quat('-Z','Y').to_euler();scene.render.filepath=str(output/f'source-{view}.png');bpy.ops.render.render(write_still=True)
    if sha(source)!=before:raise ValueError('Read-only inventory changed canonical scene')
    print(json.dumps(dict(source_sha256=before,original_actions=list(inventory['actions']),book=inventory['actual_book'],default_size=inventory['default_size_attribute'],source_unchanged=True)))


if __name__=='__main__':main()
