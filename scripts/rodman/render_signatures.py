"""Use the shared read-only Action renderer with Rodman's real held-ball phase."""
import json
import hashlib
import math
from pathlib import Path
import sys
import struct
import bpy
from bpy.app.handlers import persistent
from mathutils import Matrix

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))


def held(action,frame):
    markers={m.name:m.frame for m in action.pose_markers}
    return markers.get('BALL_SHOW',math.inf)<=frame<markers.get('BALL_RELEASE',-math.inf)


@persistent
def sync_ball(scene,*unused):
    rig=bpy.data.objects.get('HumanoidRig')
    action=rig.animation_data.action if rig and rig.animation_data else None
    if action is None:return
    for obj in scene.objects:
        if obj.get('rodman_role')=='basketball':obj.hide_render=not held(action,scene.frame_current+scene.frame_subframe)


def annotate_preview(path,step=2):
    """Validate existing PNGs against matched source/runtime muzzle, without rendering."""
    from scripts.blitz.render_preview import measure_pose
    from scripts.blitz_humanoid.profile import load_profile
    from scripts.rodman.signature_data import artifact_digest
    import re
    source=Path(bpy.data.filepath).resolve();source_sha=hashlib.sha256(source.read_bytes()).hexdigest()
    manifest=json.loads(path.read_text());package=ROOT/'extra_characters/Rodman'
    exported=json.loads((package/'source-manifest.json').read_text())
    if manifest['source_sha256']!=source_sha or exported['blend_sha256']!=source_sha:
        raise ValueError('Preview, canonical source and installed runtime export differ')
    if Path(manifest['source']).resolve()!=source or manifest['source_saved'] is not False:
        raise ValueError('Preview source identity/save contract differs')
    moves=(package/'moves_data.asm').read_bytes()
    if artifact_digest('moves_data.asm',moves)!=exported['generated_files']['moves_data.asm']:
        raise ValueError('Installed native muzzle data hash differs from matched export')
    match=re.search(r'ball_grip:\s*float32\s+([^\r\n]+)',moves.decode())
    grip=[float(v) for v in match[1].split(',')] if match else []
    if grip!=exported['basketball']['hand_grip_native']:raise ValueError('Manifest grip differs from actual native move data')
    rig=bpy.data.objects['HumanoidRig'];ball=bpy.data.objects['Rodman_basketball']
    saved=list(ball['native_hand_grip']) if 'native_hand_grip' in ball else None
    ball['native_hand_grip']=grip
    rows=manifest['records'];names={r['action'] for r in rows}
    if len(names)!=1:raise ValueError('One saved Action per preview manifest required')
    action=bpy.data.actions[next(iter(names))];rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    rig.animation_data.action=action
    if action.slots:rig.animation_data.action_slot=action.slots[0]
    start,end=action.frame_range
    expected=[float(v) for v in range(math.ceil(start),math.floor(end)+1,step)]
    if expected[-1]!=end:expected.append(float(end))
    if [r['frame'] for r in rows]!=expected:raise ValueError('Preview PNG timeline differs from saved Action/source step')
    profile=load_profile(package/'profile.json');maximum=0.;identities={}
    for i,record in enumerate(rows):
        image=Path(record['image']).resolve()
        if image!=path.parent.resolve()/f'frame-{i:03}.png':raise ValueError('Preview image naming/path differs from render sequence')
        data=image.read_bytes()
        if data[:8]!=b'\x89PNG\r\n\x1a\n' or min(struct.unpack_from('>2I',data,16))<128:
            raise ValueError('Preview image is not the expected full-size PNG')
        identities[str(image)]=hashlib.sha256(data).hexdigest();record['image_sha256']=identities[str(image)]
        frame=record['frame'];bpy.context.scene.frame_set(math.floor(frame),subframe=frame%1);bpy.context.view_layer.update()
        measured=measure_pose(rig,profile);error=measured['grip_to_mesh_center_error_runtime'];maximum=max(maximum,error)
        if error>2:raise ValueError('Actual exported native muzzle differs from deformed held basketball')
        record['presentation']=dict(held_basketball=held(action,frame));record['native_ball_grip']=measured
    for name,identity in identities.items():
        if hashlib.sha256(Path(name).read_bytes()).hexdigest()!=identity:raise ValueError('PNG changed during read-only pose audit')
    if hashlib.sha256(source.read_bytes()).hexdigest()!=source_sha:raise ValueError('Pose audit changed authored source')
    manifest['held_ball_timing']='actual BALL_SHOW <= frame < BALL_RELEASE; no flying ball or world travel composited'
    manifest['preview_validation']=dict(native_grip_from='matched installed moves_data.asm and source-manifest.json',
        grip_native=grip,in_memory_property_before_validation=saved,maximum_muzzle_to_mesh_center_error_native=maximum,
        source_unchanged=True,images_unchanged=True,frame_count=len(rows),frame_step=step)
    path.write_text(json.dumps(manifest,indent=2)+'\n');return manifest['preview_validation']


def main():
    from scripts.render_action_preview import main as render
    arguments=sys.argv[sys.argv.index('--')+1:]
    output=Path(arguments[arguments.index('--output-dir')+1])
    bpy.app.handlers.frame_change_post.append(sync_ball)
    try:
        render()
        step=int(arguments[arguments.index('--step')+1]) if '--step' in arguments else 2
        annotate_preview(output/'preview-manifest.json',step)
    finally:bpy.app.handlers.frame_change_post.remove(sync_ball)


if __name__=='__main__':main()
