"""Render the authored Boris geometry for offline inspection; never save source."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import math
import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.humanoid.bindings import load_bindings
from scripts.boris.weapons import load_weapons
from scripts.boris.firing import slots as firing_slots

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output-dir', type=Path, required=True)
move = parser.add_mutually_exclusive_group()
move.add_argument('--neutral-special', action='store_true', help='Preview aim/fire/recovery with the selected gun always visible')
move.add_argument('--down-special', action='store_true', help='Preview Down-B motion with the selected weapon always visible')
move.add_argument('--knife-special', action='store_true', help='Dedicated throw, including release/rearm visibility')
move.add_argument('--locomotion', action='store_true', help='Run contacts and jump phases with the selected weapon')
move.add_argument('--transitions', action='store_true', help='Dash, stop and pivot poses with the selected weapon')
move.add_argument('--melee', action='store_true', help='Slapper attacks with the authored normal/smash hand presentation')
move.add_argument('--taunt', action='store_true', help='Taunt gestures with normal fists and every weapon/flash hidden')
move.add_argument('--up-special', action='store_true', help='Up-B keyboard flip poses with the special prop visible and weapons hidden')
move.add_argument('--presentation', action='store_true', help='Boris throws, entrance and results poses, with bare hands')
move.add_argument('--identity-art', action='store_true', help='Transparent head-and-shoulders source for native menu/stock art')
parser.add_argument('--melee-slots', help='Comma-separated melee slots; default is all moves')
parser.add_argument('--motion-sequence', action='store_true', help='Sequence frames for knife, locomotion, melee or taunt')
parser.add_argument('--weapon', default='rcp90', help='Weapon identity to preview (default: rcp90)')
parser.add_argument('--arsenal', action='store_true', help='All six additions across both facings, move markers and close-ups')
parser.add_argument('--complete-selection', action='store_true', help='All pose/facing samples for the --weapon selection')
parser.add_argument('--draft',action='store_true',help='Quarter samples and half resolution for resource-limited review')
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
args.output_dir = args.output_dir.resolve()
args.output_dir.mkdir(parents=True, exist_ok=True)
scene = bpy.context.scene
rig = bpy.data.objects['HumanoidRig']
bindings = load_bindings(ROOT / 'extra_characters/Boris/animation_sources.json')
melee_by_action = {}
if args.melee:
    from scripts.boris.melee import load_melee
    import bmesh
    melee_config = load_melee(ROOT / 'extra_characters/Boris/melee.json')
    from scripts.boris import public_owned130 as _owned130_preview
    _owned130_preview_subject = _owned130_preview.preflight(ROOT / 'extra_characters/Boris')
    if _owned130_preview_subject is not None:
        melee_config = _owned130_preview.active_melee_preview_config(melee_config, bindings, _owned130_preview_subject[0])
    melee_by_action = {m['action']: m for m in melee_config['moves']}
    # Native rendering replaces each hand DL. Remove those original body
    # faces in this unsaved preview scene so the preview shows the same swap.
    for obj in list(scene.objects):
        if obj.type != 'MESH' or obj.get('boris_role'):
            continue
        groups = {g.index for g in obj.vertex_groups if g.name in ('hand.L','hand.R')}
        vertices = {v.index for v in obj.data.vertices if any(g.group in groups and g.weight > .5 for g in v.groups)}
        if not vertices:
            continue
        obj.data = obj.data.copy()
        bm = bmesh.new(); bm.from_mesh(obj.data)
        bm.verts.ensure_lookup_table()
        faces = [face for face in bm.faces if all(v.index in vertices for v in face.verts)]
        bmesh.ops.delete(bm, geom=faces, context='FACES')
        bm.to_mesh(obj.data);bm.free()
weapons = {obj.get('boris_weapon_id'): obj for obj in scene.objects if obj.get('boris_role') == 'weapon'}
weapon_settings = {weapon['key']: weapon for weapon in load_weapons()}
if args.weapon not in weapons:
    parser.error(f'Unknown weapon {args.weapon!r}; choose one of {sorted(weapons)}')
# Native display lists use unlit textures. Emission previews that color,
# including the binary transparency of the glasses, without changing source.
for mat in bpy.data.materials:
    if not mat.node_tree:
        continue
    nodes = mat.node_tree.nodes
    tex = next((n for n in nodes if n.type == 'TEX_IMAGE'), None)
    output = next((n for n in nodes if n.type == 'OUTPUT_MATERIAL'), None)
    if not output:
        continue
    if not tex:
        bsdf = next(n for n in nodes if n.type == 'BSDF_PRINCIPLED')
        emission = nodes.new('ShaderNodeEmission')
        emission.inputs['Color'].default_value = bsdf.inputs['Base Color'].default_value
        if not mat.name.startswith('Muzzle_'):
            # Flat source colors are exported directly as native color bytes.
            # Convert those sRGB bytes to scene linear values for this preview.
            rgb = bsdf.inputs['Base Color'].default_value[:3]
            emission.inputs['Color'].default_value = (
                *(v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in rgb), 1)
        mat.node_tree.links.new(emission.outputs[0], output.inputs['Surface'])
        continue
    emission = nodes.new('ShaderNodeEmission')
    mat.node_tree.links.new(tex.outputs['Color'], emission.inputs['Color'])
    if any(link.from_socket == tex.outputs['Alpha'] for link in mat.node_tree.links):
        transparent = nodes.new('ShaderNodeBsdfTransparent')
        mix = nodes.new('ShaderNodeMixShader')
        mat.node_tree.links.new(tex.outputs['Alpha'], mix.inputs[0])
        mat.node_tree.links.new(transparent.outputs[0], mix.inputs[1])
        mat.node_tree.links.new(emission.outputs[0], mix.inputs[2])
        mat.node_tree.links.new(mix.outputs[0], output.inputs['Surface'])
    else:
        mat.node_tree.links.new(emission.outputs[0], output.inputs['Surface'])
scene.render.engine = 'CYCLES'
scene.cycles.samples = 16
scene.view_settings.view_transform = 'Standard'
scene.render.resolution_x = 800
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
scene.world.color = (.11,.13,.17)
bpy.ops.object.camera_add()
camera = bpy.context.object
camera.data.type = 'ORTHO'
camera.data.ortho_scale = 2.25
scene.camera = camera
poses = (
    ('front', bindings['IDLE']['action'], 0, (0,-6,1.04)),
    ('three-quarter', bindings['IDLE']['action'], 0, (3,-6,1.5)),
    ('walk', bindings['WALK']['action'], 11, (3,-6,1.5)),
    ('articulation', bindings['TAUNT']['action'], 140, (3,-6,1.5)),
)
if args.taunt:
    name = 'BORIS_TAUNT'
    action = bpy.data.actions[name]
    markers = {m.name: m.frame for m in action.pose_markers}
    samples = [('start', 0), ('fists-up', markers['FISTS_UP']),
               ('voice-peak', markers['VOICE_PEAK']), ('voice-end', markers['VOICE_END']),
               ('fists-down', markers['FISTS_DOWN']), ('finish', action.frame_range[1])]
    if args.motion_sequence:
        # Every exported pose, at native 60 Hz, gives the video an exact frame
        # count and lets its voice begin at frame 32 without rounding offsets.
        samples = [(f'frame{frame:03d}', frame) for frame in range(int(action.frame_range[1]) + 1)]
    poses = [('taunt-' + label + '-' + facing, name, frame, location)
             for label, frame in samples
             for facing, location in [('front', (0,-6,1.55)),
                                      ('right', (6,-.35,1.55)), ('left', (-6,-.35,1.55))]]
    scene.cycles.samples = 4
    scene.render.resolution_x = 384 if args.motion_sequence else 512
    scene.render.resolution_y = 384 if args.motion_sequence else 512
elif args.melee:
    scene.cycles.samples=4
    scene.render.resolution_x=512
    scene.render.resolution_y=512
    requested=set(args.melee_slots.split(',')) if args.melee_slots else None
    poses=[]
    for item in melee_config['moves']:
        if requested and item['slot'] not in requested:
            continue
        clip=bpy.data.actions[item['action']]
        marks={m.name:m.frame for m in clip.pose_markers}
        samples=[('start',0),('recovery',clip.frame_range[1]-2)]
        samples += [('hit'+str(i+1),marks[h['on']]) for i,h in enumerate(item['hits'])]
        if not item['hits']:
            samples.append(('middle',clip.frame_range[1]/2))
        if args.motion_sequence:
            samples=[('frame'+str(frame).zfill(3),frame) for frame in range(0,int(clip.frame_range[1])+1,2)]
        poses += [(item['slot']+'-'+label+'-'+facing,item['action'],frame,location)
                  for label,frame in samples
                  for facing,location in [('right',(6,-.35,1.55)),('left',(-6,-.35,1.55))]]
    if not poses:
        parser.error('No matching melee slots')
elif args.up_special:
    name = bindings['USP_GROUND']['action']
    action = bpy.data.actions[name]
    marker = {m.name: m.frame for m in action.pose_markers}
    end = action.frame_range[1]
    samples = [('start', 0), ('turn', marker['TURN']), ('launch', marker['LAUNCH']),
               ('hit-on', marker['HIT_ON']), ('mid-flip', (marker['HIT_ON'] + marker['HIT_OFF']) / 2),
               ('hit-off', marker['HIT_OFF']), ('finish', end)]
    poses = [('usp-' + label + '-' + facing, name, frame, location)
             for label, frame in samples
             for facing, location in [('right', (6,-.35,1.55)), ('left', (-6,-.35,1.55))]]
    scene.cycles.samples = 4
    scene.render.resolution_x = 640
    scene.render.resolution_y = 640
elif args.neutral_special:
    scene.render.resolution_x = 1000  # Keep the extended muzzle flash in frame.
    if args.weapon == 'throwing_knife':
        parser.error('Use --knife-special for the dedicated knife motion')
    name = bindings[firing_slots(args.weapon)[0]]['action']
    action = bpy.data.actions[name]
    start, end = action.frame_range
    marker = {m.name: m.frame for m in action.pose_markers}
    poses = (
        ('ready', name, start, (3,-6,1.5)),
        ('aim', name, marker['GUN_SHOW'], (3,-6,1.5)),
        ('fire', name, marker['SHOT_1'], (3,-6,1.5)),
        ('fire-side', name, marker['SHOT_1'], (6,-1,1.5)),
        *((f'shot-{i+1}',name,marker[f'SHOT_{i+1}'],(3,-6,1.5))
          for i in range(1,len(weapon_settings[args.weapon]['angles_degrees']))),
        ('recoil', name, marker['SHOT_1']+1, (3,-6,1.5)),
        ('recovery', name, (marker['GUN_HIDE'] + end) / 2, (3,-6,1.5)),
    )
elif args.down_special:
    name = bindings['DSP_GROUND']['action']
    action = bpy.data.actions[name]
    start, end = action.frame_range
    marker = {m.name: m.frame for m in action.pose_markers}
    poses = (
        ('switch-before', name, start, (3,-6,1.5)),
        ('switch-present', name, marker['SWITCH_WEAPON'], (3,-6,1.5)),
        ('switch-present-side', name, marker['SWITCH_WEAPON'], (6,-1,1.5)),
        ('switch-recovery', name, marker['GUN_HIDE'], (3,-6,1.5)),
        ('switch-finished', name, end, (3,-6,1.5)),
    )
elif args.knife_special:
    args.weapon = 'throwing_knife'
    name = 'BORIS_KNIFE_GROUND'
    samples = range(35) if args.motion_sequence else (0,2,5,8,10,11,12,14,18,23,27,28,34)
    poses = [(f'knife-{frame:02d}-{side}',name,frame,location) for frame in samples
             for side,location in [('right',(6,-.8,1.45)),('left',(-6,-.8,1.45))]]
    if not args.motion_sequence:
        poses += [(f'grip-close-{frame:02d}-{side}',name,frame,location) for frame in (0,8,11,28)
                  for side,location in [('right',(6,-.8,1.45)),('left',(-6,-.8,1.45))]]
    scene.cycles.samples = 4
    scene.render.resolution_x = 512
    scene.render.resolution_y = 640
elif args.locomotion:
    samples = [('run-contact-left', bindings['RUN']['action'], 0),
               ('run-passing', bindings['RUN']['action'], 11.5),
               ('run-contact-right', bindings['RUN']['action'], 23),
               ('jump-squat', bindings['JUMP_SQUAT']['action'], 7),
               ('jump-takeoff', bindings['JUMP']['action'], 14),
               ('jump-rise', bindings['JUMP']['action'], 26),
               ('jump-apex', bindings['JUMP']['action'], 40),
               ('fall-middle', bindings['FALL']['action'], 56),
               ('fall-held', bindings['FALL']['action'], bindings['FALL']['end']),
               ('landing', bindings['LANDING']['action'], 75),
               ('landing-recovered', bindings['LANDING']['action'], 84)]
    poses = [(label + '-' + side, name, frame, location)
             for label, name, frame in samples
             for side, location in [('right', (6,-.8,1.45)), ('left', (-6,-.8,1.45))]]
    scene.cycles.samples = 4
    scene.render.resolution_x = 512
    scene.render.resolution_y = 640
elif args.transitions:
    phases = [
        ('DASH', (0,4,8,12,16,17,23,29)),
        ('RUN_BRAKE', (0,8,18,30)),
        ('TURN', (0,1,2,3,4,12)),
        ('TURN_RUN', (0,5,10,15,19,28)),
    ]
    poses = []
    for slot, samples in phases:
        name = bindings[slot]['action']
        end = int(bpy.data.actions[name].frame_range[1])
        if args.motion_sequence:
            samples = sorted(set(range(0, end + 1, 2)) | {end, 4 if slot == 'TURN' else 19 if slot == 'TURN_RUN' else 16})
        sides = [('left', (-6,-.8,1.45))] if args.motion_sequence else [('left', (-6,-.8,1.45)), ('right', (6,-.8,1.45))]
        poses.extend((f'{slot.lower()}-{frame:02d}-{side}', name, frame, location)
                     for frame in samples for side, location in sides)
    scene.cycles.samples = 4
    scene.render.resolution_x = 512
    scene.render.resolution_y = 640
visibility = []
selections = [args.weapon]
if args.arsenal or args.complete_selection:
    if args.arsenal:
        selections = ['ar33', 'kf7', 'sniper', 'moonraker', 'rocket', 'golden_gun']
    scene.cycles.samples = 4
    scene.render.resolution_x = 640
    scene.render.resolution_y = 640
    slot = 'NSP_GROUND' if args.weapon == 'throwing_knife' else firing_slots(args.weapon)[0]
    nsp = bpy.data.actions[bindings[slot]['action']]
    dsp = bpy.data.actions[bindings['DSP_GROUND']['action']]
    n = {m.name: m.frame for m in nsp.pose_markers}
    d = {m.name: m.frame for m in dsp.pose_markers}
    samples = [('idle', bindings['IDLE']['action'], 0),
               ('walk', bindings['WALK']['action'], 11),
               ('switch-before', dsp.name, 0), ('switch-present', dsp.name, d['SWITCH_WEAPON']),
               ('switch-recovery', dsp.name, d['GUN_HIDE']),
               *((f'shot-{i+1}',nsp.name,n[f'SHOT_{i+1}'])
                 for i in range(len(weapon_settings[args.weapon]['angles_degrees']))),
               ('recovery', nsp.name, (n['GUN_HIDE']+nsp.frame_range[1])/2),
               ('grip-muzzle-close', nsp.name, n['SHOT_1'])]
    poses = [(label+'-'+facing, action, frame, location)
             for label, action, frame in samples
             for facing, location in [('right', (6,-1,1.5)), ('left', (-6,-1,1.5))]]
    poses += [('three-quarter-close', nsp.name, n['SHOT_1'], (4,-4,2))]
if args.draft:
    scene.cycles.samples = 4
    scene.render.resolution_percentage = 50
if args.presentation:
    samples=[('grab', 'GRAB',6),('hold','GRAB_PULL',12),
             ('forward-wind','THROW_F',7),('forward-shove','THROW_F',13),
             ('back-wind','THROW_B',9),('back-toss','THROW_B',20),
             ('entrance','ENTRY',16),('selected','SELECTED',38),
             ('victory-flex','VICTORY_1',50),('victory-glasses','VICTORY_2',25),
             ('victory-fist','VICTORY_3',45),('clap','CLAP',10)]
    poses=[(label,bindings[slot]['action'],frame,(3,-6,1.6)) for label,slot,frame in samples]
if args.identity_art:
    poses=[('portrait-source',bindings['IDLE']['action'],0,(.6,-6,1.8))]
    scene.render.film_transparent=True
    scene.render.resolution_x=512;scene.render.resolution_y=512
    scene.render.resolution_percentage=100
for selection, (label, action, frame, location) in ((selection, pose) for selection in selections for pose in poses):
    rig.animation_data.action = None
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    rig.animation_data.action = bpy.data.actions[action]
    rig.animation_data.action_slot = rig.animation_data.action.slots[0]
    scene.frame_set(math.floor(frame), subframe=frame - math.floor(frame))
    markers = {marker.name: marker.frame for marker in rig.animation_data.action.pose_markers}
    duration = weapon_settings[selection]['flash_duration'] * scene.render.fps / scene.render.fps_base / 60
    shot_count = len(weapon_settings[selection]['angles_degrees'])
    shots = [markers[name] for name in sorted(markers) if name.startswith('SHOT_')][:shot_count]
    flashing = any(shot <= frame < shot + duration for shot in shots)
    rendered = []
    melee_move=melee_by_action.get(action)
    for obj in scene.objects:
        role = obj.get('boris_role')
        if role == 'hand_variant':
            obj.hide_render = not (melee_move and obj.get('boris_hand_size') == melee_move['size'])
            if not obj.hide_render:
                rendered.append(obj.name)
        if role == 'special_prop':
            obj.hide_render = not args.up_special
            if not obj.hide_render:
                rendered.append(obj.name)
        if role in ('weapon', 'weapon_flash'):
            selected = obj.get('boris_weapon_id') == selection
            released = ('KNIFE_RELEASE' in markers and 'KNIFE_REARM' in markers and
                        markers['KNIFE_RELEASE'] <= frame < markers['KNIFE_REARM'] and
                        selection == 'throwing_knife')
            obj.hide_render = not (not args.taunt and not args.up_special and not args.presentation and not args.identity_art and not melee_move and selected and not released and (role == 'weapon' or flashing))
            if not obj.hide_render:
                rendered.append(obj.name)
    visibility.append(dict(label=label, action=action, frame=frame, weapon=selection,
                           visible_weapon_objects=sorted(rendered)))
    camera.location = location
    target = Vector((0,0,1.04))
    camera.data.ortho_scale = 2.60 if args.knife_special or args.locomotion or args.transitions else 2.25
    if args.melee:
        camera.data.ortho_scale=3.25
        target=Vector((0,0,1.25))
    if args.knife_special:
        target = Vector((0,0,1.16))
    if args.up_special:
        camera.data.ortho_scale = 3.0
        target = Vector((0,0,1.5))
    if args.presentation:
        camera.data.ortho_scale=2.6
        target=Vector((0,0,1.12))
    if args.identity_art:
        camera.data.ortho_scale=.78
        target=Vector((0,-.02,1.77))
    if 'close' in label:
        rest = rig.data.bones['hand.R'].matrix_local
        deform = rig.pose.bones['hand.R'].matrix @ rest.inverted()
        points = [deform @ v.co for v in weapons[selection].data.vertices]
        low = Vector(tuple(min(p[a] for p in points) for a in range(3)))
        high = Vector(tuple(max(p[a] for p in points) for a in range(3)))
        target = (low + high) / 2
        camera.location = target + Vector(location)
        camera.data.ortho_scale = max((high-low).length*1.45, .7)
    camera.rotation_euler = (target-camera.location).to_track_quat('-Z','Y').to_euler()
    output = args.output_dir / selection if args.arsenal else args.output_dir
    output.mkdir(exist_ok=True)
    scene.render.filepath = str(output / (label+'.png'))
    bpy.ops.render.render(write_still=True)
(args.output_dir / 'visibility.json').write_text(json.dumps(visibility, indent=2) + '\n')
(args.output_dir / 'preview-manifest.json').write_text(json.dumps(dict(
    source=str(Path(bpy.data.filepath).resolve()),
    source_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
    weapon_registry_sha256=hashlib.sha256((ROOT/'extra_characters/Boris/weapons.json').read_bytes()).hexdigest(),
    rendered_images=len(visibility), facings='right/left camera sides show opposite gameplay-facing silhouettes',
    native_particle_effects=False, source_saved=False), indent=2)+'\n')
