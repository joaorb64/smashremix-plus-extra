"""Render original sculpted identity/body and profile evidence, preserving source."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[2]
PACKAGE=ROOT/'extra_characters/Mises'


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--evidence-dir',type=Path,required=True)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);args.evidence_dir.mkdir(parents=True,exist_ok=True)
    source=Path(bpy.data.filepath);original=hashlib.sha256(source.read_bytes()).hexdigest()
    for obj in list(bpy.data.objects):
        if obj.type in ('CAMERA','LIGHT'):bpy.data.objects.remove(obj,do_unlink=True)
    scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=8
    scene.render.threads_mode='FIXED';scene.render.threads=2
    scene.render.film_transparent=True;scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGBA';scene.render.resolution_percentage=100
    head=bpy.data.objects['HumanoidRig'].data.bones['head'].head_local.copy()+Vector((0,-.025,.11))
    bpy.ops.object.camera_add(location=head+Vector((2.3,-5,.03)))
    camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=.57
    camera.rotation_euler=(head-camera.location).to_track_quat('-Z','Y').to_euler();scene.camera=camera
    for location,energy in (((2,-4,4),500),((-2,-1,2),300)):
        bpy.ops.object.light_add(type='AREA',location=location)
        light=bpy.context.object;light.data.energy=energy;light.data.size=3
        light.rotation_euler=(head-light.location).to_track_quat('-Z','Y').to_euler()
    scene.render.resolution_x=scene.render.resolution_y=256
    preview=args.evidence_dir/'source-head-preview.png';scene.render.filepath=str(preview)
    bpy.ops.render.render(write_still=True)
    # Side view makes the independently sculpted nose/receding hair reviewable.
    camera.location=head+Vector((5,-.2,.03))
    camera.rotation_euler=(head-camera.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=str(args.evidence_dir/'source-profile-preview.png')
    bpy.ops.render.render(write_still=True)
    body=Vector((0,0,1.0));camera.location=body+Vector((0,-5,.1))
    camera.data.ortho_scale=2.2
    camera.rotation_euler=(body-camera.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=str(args.evidence_dir/'source-body-preview.png')
    bpy.ops.render.render(write_still=True)
    # Exact native UI dimensions, derived from this source render.
    subprocess.run([str(ROOT/'.venv/Scripts/python.exe'),str(ROOT/'scripts/mises/identity.py'),
                    '--preview',str(preview),'--output-dir',str(PACKAGE)],check=True,
                   creationflags=subprocess.CREATE_NO_WINDOW if sys.platform=='win32' else 0)
    if hashlib.sha256(source.read_bytes()).hexdigest()!=original:raise ValueError('Identity render changed authored source')
    print(json.dumps(dict(source_unchanged=True,preview=str(preview),portrait=[32,32],stock=[8,10])))


if __name__=='__main__':main()
