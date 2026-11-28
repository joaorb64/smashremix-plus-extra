"""Read-only saved-Action charge/reflector sequences; no projectile/gameplay composite."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.render_action_preview import use_native_unlit_surfaces
from scripts.achilles.signature_data import ANGER_COLORS
from scripts.achilles.attack_data import ATTACKS
from scripts.achilles.combat_data import COMBAT
from scripts.achilles.recovery_data import RECOVERY
from scripts.achilles.identity_data import IDENTITY

SEQUENCES=('spear-ground','spear-air','shield-ground','shield-air','jab-chain','attack-contacts',
    *('attack-'+slot.lower().replace('_','-') for slot in ATTACKS),'combat-contacts','landing-contacts',
    *('combat-'+slot.lower().replace('_','-') for slot in COMBAT),'recovery-contacts','grab-chain',
    *('recovery-'+slot.lower().replace('_','-') for slot in RECOVERY),
    *('identity-'+slot.lower().replace('_','-') for slot in IDENTITY))


def timeline(sequence):
    if sequence.startswith('identity-'):
        slot=sequence[9:].replace('-','_').upper();return [(slot,f) for f in range(IDENTITY[slot]['duration']+1)]
    if sequence=='grab-chain':return [('GRAB',f) for f in range(6)]+[('GRAB_PULL',f) for f in range(12)]+[('GRAB_WAIT',f) for f in range(24)]+[('THROW_F',f) for f in range(35)]
    if sequence=='recovery-contacts':return [('USP_GROUND',10),('USP_AIR',10),('FALL_SPECIAL',0),('LANDING_SPECIAL',3),('GRAB',6),('GRAB_PULL',6),('GRAB_WAIT',0),('THROW_F',16),('THROW_B',18)]
    if sequence.startswith('recovery-'):
        slot=sequence[9:].replace('-','_').upper();return [(slot,f) for f in range(RECOVERY[slot]['duration']+1)]
    if sequence=='combat-contacts':return [(slot,(on+off)//2) for slot,row in COMBAT.items() for on,off in row['windows']]
    if sequence=='landing-contacts':return [(slot,3) for slot in COMBAT if slot.startswith('LANDING_')]
    if sequence.startswith('combat-'):
        slot=sequence[7:].replace('-','_').upper();return [(slot,f) for f in range(COMBAT[slot]['duration']+1)]
    if sequence=='jab-chain':
        return [('JAB_1',f) for f in range(ATTACKS['JAB_1']['combo'])]+[('JAB_2',f) for f in range(ATTACKS['JAB_2']['duration']+1)]
    if sequence=='attack-contacts':return [(slot,(row['on']+row['off'])//2) for slot,row in ATTACKS.items()]
    if sequence.startswith('attack-'):
        slot=sequence[7:].replace('-','_').upper();return [(slot,f) for f in range(ATTACKS[slot]['duration']+1)]
    suffix='AIR' if sequence.endswith('air') else 'GROUND'
    if sequence.startswith('spear'):
        return [('SPEAR_WIND_'+suffix,f) for f in range(12)]+[('SPEAR_HOLD_'+suffix,f%12) for f in range(60)]+[('SPEAR_RELEASE_'+suffix,f) for f in range(33)]
    return [('SHIELD_'+suffix,f) for f in range(15)]+[('SHIELD_REACT_'+suffix,f) for f in range(17)]


def tint_source_preview(materials,tier):
    """Source illustration of the owned color1 tier, no saved texture edits.

    Native color1 fog blending/VI remains a captured-native/manual gate; this
    shader illustration is clearly labeled in the preview manifest.
    """
    rgba=ANGER_COLORS[tier]
    for material in materials:
        nodes=material.node_tree.nodes;links=material.node_tree.links
        emission=next(n for n in nodes if n.type=='EMISSION');source=emission.inputs['Color']
        mix=nodes.new('ShaderNodeMixRGB');mix.blend_type='MIX';mix.inputs[0].default_value=rgba[3]/255
        mix.inputs[2].default_value=tuple(v/255 for v in rgba)
        if source.is_linked:links.new(source.links[0].from_socket,mix.inputs[1])
        else:mix.inputs[1].default_value=source.default_value
        for link in list(source.links):links.remove(link)
        links.new(mix.outputs[0],source)


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--blend',type=Path,required=True)
    ap.add_argument('--sequence',choices=SEQUENCES,required=True)
    ap.add_argument('--output-dir',type=Path,required=True);ap.add_argument('--step',type=int,default=4)
    ap.add_argument('--size',type=int,default=480);ap.add_argument('--anger-tier',type=int,choices=range(4),default=0)
    ap.add_argument('--view',choices=('front','side','three-quarter'),default='three-quarter')
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use shared heavy lease')
    if min(args.step,args.size)<1:raise ValueError('Positive source preview step and dimensions required')
    source=args.blend.resolve();sha=hashlib.sha256(source.read_bytes()).hexdigest();bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];meshes=[o for o in scene.objects if o.type=='MESH' and not o.hide_render]
    sequence=timeline(args.sequence);indices=list(range(0,len(sequence),args.step))
    if indices[-1]!=len(sequence)-1:indices.append(len(sequence)-1)
    def pose(index):
        slot,frame=sequence[index];rig.animation_data.action=None
        for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
        action=bpy.data.actions['ACHILLES_'+slot];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
        scene.frame_set(frame);bpy.context.view_layer.update();return slot,frame
    use_native_unlit_surfaces(meshes)
    if args.anger_tier:tint_source_preview({m for obj in meshes for m in obj.data.materials},args.anger_tier)
    for obj in list(scene.objects):
        if obj.type in ('CAMERA','LIGHT'):bpy.data.objects.remove(obj,do_unlink=True)
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=4;scene.cycles.use_denoising=False;scene.cycles.max_bounces=1
    scene.render.threads_mode='FIXED';scene.render.threads=2;scene.render.resolution_x=scene.render.resolution_y=args.size;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG';scene.render.film_transparent=False;scene.view_settings.view_transform='Standard'
    scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.025,.035,.055,1);scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.5
    cloud=[]
    for index in indices:
        pose(index);graph=bpy.context.evaluated_depsgraph_get()
        for obj in meshes:
            evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh();cloud.extend(evaluated.matrix_world@v.co for v in mesh.vertices);evaluated.to_mesh_clear()
    low=Vector(tuple(min(p[i] for p in cloud) for i in range(3)));high=Vector(tuple(max(p[i] for p in cloud) for i in range(3)));center=(low+high)/2
    direction=Vector({'front':(0,-6,.15),'side':(6,0,.15),'three-quarter':(3,-6,1.1)}[args.view]).normalized();rotation=(-direction).to_track_quat('-Z','Y');right=rotation@Vector((1,0,0));up=rotation@Vector((0,1,0))
    xs=[p.dot(right) for p in cloud];ys=[p.dot(up) for p in cloud];center+=right*((min(xs)+max(xs))/2-center.dot(right))+up*((min(ys)+max(ys))/2-center.dot(up))
    bpy.ops.object.camera_add(location=center+direction*max(6,(high-low).length*2));camera=bpy.context.object;camera.data.type='ORTHO'
    camera.data.ortho_scale=max(max(xs)-min(xs),max(ys)-min(ys))*1.15;camera.rotation_euler=rotation.to_euler();scene.camera=camera
    args.output_dir.mkdir(parents=True,exist_ok=True);records=[]
    for order,index in enumerate(indices):
        slot,frame=pose(index);output=(args.output_dir/f'frame-{order:03}.png').resolve();scene.render.filepath=str(output);bpy.ops.render.render(write_still=True)
        records.append(dict(sequence_tick=index,slot=slot,source_frame=frame,image=str(output),image_sha256=hashlib.sha256(output.read_bytes()).hexdigest()))
    if hashlib.sha256(source.read_bytes()).hexdigest()!=sha:raise ValueError('Read-only sequence preview changed source')
    report=dict(source=str(source),source_sha256=sha,source_saved=False,source_fps=60,sequence=args.sequence,view=args.view,step=args.step,records=records,
        anger_tier=args.anger_tier,owned_native_color1_RGBA=ANGER_COLORS[args.anger_tier],
        material_view='Native-unlit source texture/color study; optional shader illustration of color1 tier, not native fog/VI emulation',
        gameplay_or_projectile_composite=False,
        victim_and_native_world_motion_omitted=True,
        timing=('Saved wind12 +60hold ticks +release32' if args.sequence.startswith('spear') else
            'Original quiet armed guard/salute study, saved source only; native binding pending' if args.sequence.startswith('identity-') else
            'Saved jab1 through combo12 then jab2 from matching rest' if args.sequence=='jab-chain' else
            'Seven independent actual active contact poses; no interpolated motion sequence' if args.sequence=='attack-contacts' else
            'Saved finite owned spear normal' if args.sequence.startswith('attack-') else
            'Independent actual combat/landing contacts, no interpolated motion' if args.sequence in ('combat-contacts','landing-contacts') else
            'Saved finite spear combat/landing Action; actor-only native trajectory/terrain omitted' if args.sequence.startswith('combat-') else
            'Saved actor-only recovery/catch/throw clips; victim, native attachment, terrain and trajectory omitted' if args.sequence.startswith('recovery-') or args.sequence=='grab-chain' else
            'Saved brace through14 then one owned recoil; example successful reflection transition, no shot composited'))
    (args.output_dir/'preview-manifest.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(sequence=args.sequence,images=len(records),source_sha256=sha)))


if __name__=='__main__':main()
