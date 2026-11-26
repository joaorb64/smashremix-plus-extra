"""Render existing Slapper contacts and uninstalled kick proposal Actions."""
from __future__ import annotations
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import bpy
import bmesh
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.boris.create_melee_actions import sample


def prepare():
    # Match the accepted native A-action hand swap in this unsaved scene.
    for obj in bpy.context.scene.objects:
        if obj.type!='MESH':continue
        role=obj.get('boris_role')
        if role=='hand_variant':obj.hide_render=obj.get('boris_hand_size')!=2
        elif role:obj.hide_render=True
        else:
            obj.hide_render=False;obj.data=obj.data.copy()
            groups={group.index for group in obj.vertex_groups if group.name in ('hand.L','hand.R')}
            vertices={v.index for v in obj.data.vertices if any(g.group in groups and g.weight>.5 for g in v.groups)}
            bm=bmesh.new();bm.from_mesh(obj.data);bm.verts.ensure_lookup_table()
            bmesh.ops.delete(bm,geom=[face for face in bm.faces if all(v.index in vertices for v in face.verts)],context='FACES')
            bm.to_mesh(obj.data);bm.free()
    for material in bpy.data.materials:
        if not material.node_tree:continue
        nodes=material.node_tree.nodes
        output=next((n for n in nodes if n.type=='OUTPUT_MATERIAL'),None)
        texture=next((n for n in nodes if n.type=='TEX_IMAGE'),None)
        surface=next((n for n in nodes if n.type=='BSDF_PRINCIPLED'),None)
        if output is None:continue
        emission=nodes.new('ShaderNodeEmission')
        if texture:
            alpha=any(link.from_socket==texture.outputs['Alpha'] for link in material.node_tree.links)
            material.node_tree.links.new(texture.outputs['Color'],emission.inputs['Color'])
            if alpha:
                transparent=nodes.new('ShaderNodeBsdfTransparent');mix=nodes.new('ShaderNodeMixShader')
                material.node_tree.links.new(texture.outputs['Alpha'],mix.inputs[0])
                material.node_tree.links.new(transparent.outputs[0],mix.inputs[1])
                material.node_tree.links.new(emission.outputs[0],mix.inputs[2])
                material.node_tree.links.new(mix.outputs[0],output.inputs['Surface']);continue
        elif surface:
            rgb=surface.inputs['Base Color'].default_value[:3]
            emission.inputs['Color'].default_value=(*(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb),1)
        material.node_tree.links.new(emission.outputs[0],output.inputs['Surface'])


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir',type=Path,required=True)
    parser.add_argument('--proposals-only',action='store_true')
    parser.add_argument('--frame-step',type=int,default=2)
    parser.add_argument('--contact-only',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]);args.output_dir=args.output_dir.resolve()
    source=Path(bpy.data.filepath).resolve();digest=hashlib.sha256(source.read_bytes()).hexdigest()
    proposal=json.loads((source.parent/'proposal-manifest.json').read_text())
    if digest!=proposal['candidate_sha256']:raise ValueError('Candidate source differs from proposal audit')
    canonical=Path(proposal['source']);canonical_hash=hashlib.sha256(canonical.read_bytes()).hexdigest()
    if canonical_hash!=proposal['source_sha256']:raise ValueError('Canonical Boris source changed')
    args.output_dir.mkdir(parents=True,exist_ok=True);prepare()
    scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig']
    for track in rig.animation_data.nla_tracks:track.mute=True
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4
    scene.render.threads_mode='FIXED';scene.render.threads=2
    scene.render.resolution_x=scene.render.resolution_y=320;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False
    scene.view_settings.view_transform='Standard';scene.world.use_nodes=True
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.025,.035,.05,1)
    bpy.ops.object.camera_add();camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=2.55;scene.camera=camera
    records=[]
    actions=('BORIS_JAB1','PROPOSAL_BORIS_FRONT_KICK','BORIS_DTILT','PROPOSAL_BORIS_LOW_SWEEP')
    if args.proposals_only:actions=tuple(name for name in actions if name.startswith('PROPOSAL_'))
    for name in actions:
        action=bpy.data.actions[name];markers={m.name:m.frame for m in action.pose_markers}
        duration=int(action.frame_range[1]);proposed=name.startswith('PROPOSAL_')
        frames=sorted({0,duration,markers['HIT_1_ON'],markers['HIT_1_OFF'],*range(0,duration+1,args.frame_step)}) if proposed else sorted({0,markers['HIT_1_ON'],markers['HIT_1_OFF'],duration})
        for view in ('three-quarter','side'):
            location=(3,-6,1.45) if view=='three-quarter' else (6,-.5,1.1)
            camera.location=location;camera.rotation_euler=(Vector((0,-.12,.97))-camera.location).to_track_quat('-Z','Y').to_euler()
            selected=frames if view=='three-quarter' and not args.contact_only else [markers['HIT_1_ON']]
            for frame in selected:
                sample(rig,action,frame)
                path=args.output_dir/f'{name.lower()}-{view}-{frame:03}.png';scene.render.filepath=str(path)
                bpy.ops.render.render(write_still=True)
                records.append(dict(stem=name,action=name,frame=frame,view=view,path=str(path),
                    sha256=hashlib.sha256(path.read_bytes()).hexdigest(),proposal_only=proposed,native_installed=not proposed,
                    presentation='Accepted1.25x Slapper hands, weapons hidden; preview only',
                    feet={side:list(rig.pose.bones['foot.'+side].head) for side in ('L','R')},
                    gameplay_evidence=False))
    if hashlib.sha256(source.read_bytes()).hexdigest()!=digest or hashlib.sha256(canonical.read_bytes()).hexdigest()!=canonical_hash:
        raise ValueError('Preview changed a saved source')
    for view in ('three-quarter','side'):
        (args.output_dir/f'preview-{view}.json').write_text(json.dumps(dict(source=str(source),
            source_sha256=digest,source_saved=False,gameplay_evidence=False,
            records=[row for row in records if row['view']==view]),indent=2)+'\n')
    print('Rendered existing contacts and both uninstalled kick proposals; sources unchanged')


if __name__=='__main__':main()
