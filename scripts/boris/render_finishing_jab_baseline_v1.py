"""Unsaved front/right contacts for the current Boris Slapper jab assessment.

Thirty static source images, not a simulated native combo or new choreography.
The selected original GoldenEye body and existing 1.25x Slapper displays are
used exactly as in the established Boris melee preview.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
import bpy
import bmesh
from mathutils import Matrix,Vector
from scripts.boris.source_snapshot import snapshot
from scripts.boris.melee import load_melee
from scripts.humanoid.bindings import load_bindings

SOURCE='b9962a7657db18da99c8ee1a82a1bfe88ea1a2aee4095432129e53bf32801286'


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def inventory(p):return {x.relative_to(p).as_posix():sha(x)for x in sorted(p.rglob('*'))if x.is_file()}


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--package',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--readiness',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);package=a.package.resolve();out=a.output.resolve()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise ValueError('Existing coordinator sole lease required')
    if out.exists()or not out.is_relative_to(ROOT/'artifacts/boris')or out.is_relative_to(package):raise ValueError('Fresh ignored output required')
    before=inventory(package)
    ready=json.loads(a.readiness.read_bytes())
    if ready['schema']!='boris-current-source-jab-baseline-readiness-v1' or before!=ready['package129_RAW']:
        raise ValueError('Exact current129 baseline readiness required')
    for name,digest in ready['code_RAW'].items():
        if sha(ROOT/name)!=digest:raise ValueError('Prepared helper changed: '+name)
    if before['boris.blend']!=SOURCE or Path(bpy.data.filepath).resolve()!=package/'boris.blend':raise ValueError('Actual current saved Boris scene required')
    bindings=load_bindings(package/'animation_sources.json');moves={m['slot']:m for m in load_melee(package/'melee.json')['moves']}
    scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];original=snapshot()
    if bpy.context.object and bpy.context.object.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
    rig.animation_data_create()
    slots=('JAB1','JAB2','JAB3','DTILT');cases=[]
    for slot in slots:
        action=bpy.data.actions[bindings[slot]['action']];marks={m.name:m.frame for m in action.pose_markers}
        frames=[0,marks['HIT_1_ON'],action.frame_range[1]]
        if slot.startswith('JAB'):frames.insert(2,marks['CHAIN_OPEN'])
        cases.extend((slot,action,float(t))for t in frames)
    if len(cases)!=15:raise ValueError('Exact15 source poses required')
    # Native melee replaces each hand display. Delete only those original hand
    # faces from temporary mesh copies, as the established melee preview does.
    for obj in list(scene.objects):
        if obj.type!='MESH'or obj.get('boris_role'):continue
        groups={g.index for g in obj.vertex_groups if g.name in('hand.L','hand.R')}
        vertices={v.index for v in obj.data.vertices if any(g.group in groups and g.weight>.5 for g in v.groups)}
        if not vertices:continue
        obj.data=obj.data.copy();bm=bmesh.new();bm.from_mesh(obj.data);bm.verts.ensure_lookup_table()
        bmesh.ops.delete(bm,geom=[f for f in bm.faces if all(v.index in vertices for v in f.verts)],context='FACES')
        bm.to_mesh(obj.data);bm.free()
    for mat in bpy.data.materials:
        if not mat.node_tree:continue
        nodes=mat.node_tree.nodes;tex=next((n for n in nodes if n.type=='TEX_IMAGE'),None);output=next((n for n in nodes if n.type=='OUTPUT_MATERIAL'),None)
        if not output:continue
        emit=nodes.new('ShaderNodeEmission')
        if tex:
            alpha=any(link.from_socket==tex.outputs['Alpha']for link in mat.node_tree.links)
            mat.node_tree.links.new(tex.outputs['Color'],emit.inputs['Color'])
            if alpha:
                transparent=nodes.new('ShaderNodeBsdfTransparent');mix=nodes.new('ShaderNodeMixShader')
                mat.node_tree.links.new(tex.outputs['Alpha'],mix.inputs[0]);mat.node_tree.links.new(transparent.outputs[0],mix.inputs[1]);mat.node_tree.links.new(emit.outputs[0],mix.inputs[2]);mat.node_tree.links.new(mix.outputs[0],output.inputs['Surface'])
            else:mat.node_tree.links.new(emit.outputs[0],output.inputs['Surface'])
        else:
            bsdf=next(n for n in nodes if n.type=='BSDF_PRINCIPLED');rgba=bsdf.inputs['Base Color'].default_value
            emit.inputs['Color'].default_value=(*(v/12.92 if v<=.04045 else((v+.055)/1.055)**2.4 for v in rgba[:3]),1)
            mat.node_tree.links.new(emit.outputs[0],output.inputs['Surface'])
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4
    scene.render.resolution_x=384;scene.render.resolution_y=384;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG';scene.view_settings.view_transform='Standard'
    scene.render.film_transparent=False
    bpy.ops.object.camera_add();camera=bpy.context.object;camera.data.type='ORTHO';camera.data.ortho_scale=2.5;scene.camera=camera
    out.mkdir(parents=True);records=[]
    for slot,action,frame in cases:
        rig.animation_data.action=None
        for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
        rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
        scene.frame_set(math.floor(frame),subframe=frame-math.floor(frame))
        for obj in scene.objects:
            role=obj.get('boris_role')
            if role=='hand_variant':obj.hide_render=obj.get('boris_hand_size')!=moves[slot]['size']
            elif role in('weapon','weapon_flash','special_prop'):obj.hide_render=True
        for view,position in(('front',(0,-6,1.55)),('right',(6,-.35,1.55))):
            camera.location=position;camera.rotation_euler=(Vector((0,0,1.0))-camera.location).to_track_quat('-Z','Y').to_euler()
            path=out/f'{slot}-{frame:05.1f}-{view}.png';scene.render.filepath=str(path);bpy.ops.render.render(write_still=True)
            records.append(dict(slot=slot,action=action.name,source_frame=frame,view=view,path=str(path),sha256=sha(path)))
    if inventory(package)!=before:raise ValueError('Source/package changed during unsaved preview')
    (out/'preview.json').write_text(json.dumps(dict(schema='boris-current-source-jab-contacts-v1',passed=True,
        source_SHA=SOURCE,source_snapshot=original,complete129_RAW=before,records=records,image_count=len(records),
        static_source_only=True,native_chain_clock_or_blend_proved=False,source_saved=False,all_inputs_unchanged=True,
        source_or_gameplay_or_kick_change=False,helper_SHA=sha(Path(__file__))),indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':main()
