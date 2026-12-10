"""Render actual Jack bindings from the declared legacy105/owned107 scene.

New named wrapper only: the legacy split/material/head/sheet helpers remain
unchanged. The published107 role opens its owned70 scene and refuses stale
Action fallback; original105 remains available as an explicit legacy subject.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
import bpy
from mathutils import Matrix, Vector
from scripts.skellington import preview_binding_selection_v1 as S
from scripts.skellington import movement_source70_preview_context_v2 as C
from scripts.skellington.import_animation_return import action_fingerprint
from scripts.skellington.render_preview import (split_preview_heads,prepare_materials,
    head_presentation,write_sheet)


def sample_bound_frames(slot, action, sequence=False, frames=None, step=3):
    start, end = (int(v) for v in action.frame_range)
    if frames:
        return [float(v) for v in frames.split(',')]
    if sequence:
        return sorted(set(range(start, end + 1, step)) | {end})
    markers = {m.name: m.frame for m in action.pose_markers}
    if slot.startswith('NSP'):
        take, release, returned = (markers[name] for name in ('HEAD_TAKE', 'HEAD_RELEASE', 'HEAD_RETURN'))
        return [start, take, (take + release) / 2, release, returned, end]
    if slot == 'TAUNT' and 'HEAD_TAKE' in markers:
        take, returned = markers['HEAD_TAKE'], markers['HEAD_RETURN']
        return [start, take, markers.get('GESTURE', (take + returned) / 2),
                (take + returned) / 2, returned, end]
    if slot.startswith('USP'):
        launch, on, off = (markers[name] for name in ('LAUNCH', 'HIT_1_ON', 'HIT_1_OFF'))
        return [start, max(start, launch-3), launch, (on+off)/2, off, end]
    if slot.startswith('DSP'):
        scare, off, normal = (markers[name] for name in ('SCARE_ON', 'HIT_1_OFF', 'SCARE_OFF'))
        return [start, max(start, scare-7), scare, off, normal, end]
    if slot == 'THROW_F':
        release = markers['THROW_RELEASE']
        return [start, release*.25, release*.5, release*.75, release, end]
    if 'HIT_1_ON' in markers:
        return sorted(set([start, max(1, markers['HIT_1_ON'] - 3), markers['HIT_1_ON'],
                           markers['HIT_1_OFF'], (markers['HIT_1_OFF'] + end) // 2, end]))
    return [start + (end - start) * i / 5 for i in range(6)]


def main(default_package=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package',type=Path,default=default_package or ROOT/'extra_characters/Skellington')
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--slots', default='IDLE,WALK,RUN,NSP_GROUND,USP_GROUND,DSP_GROUND,THROW_F,JAB1,FTILT,FSMASH,FAIR,DAIR')
    parser.add_argument('--facings', default='three-quarter', help='Comma-separated three-quarter,right,left,front')
    parser.add_argument('--frames', help='Explicit comma-separated sample frames')
    parser.add_argument('--motion-sequence', action='store_true')
    parser.add_argument('--frame-step', type=int, default=3)
    parser.add_argument('--contact-only', action='store_true', help='First hit-contact pose per Action; use --slots MELEE for all A attacks')
    parser.add_argument('--width', type=int, default=256)
    parser.add_argument('--height', type=int, default=320)
    parser.add_argument('--samples', type=int, default=4)
    parser.add_argument('--sheet', action='store_true', help='One contact sheet for each sampled slot/facing')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise ValueError('Use the existing coordinator resource lease for preview')
    selection = S.select_source(args.package)
    source = selection['source']
    output = C.safe(args.output_dir)
    C.need(not os.path.lexists(output) and '..' not in output.parts
           and output.is_relative_to(ROOT/'artifacts/skellington'),
           'Fresh preview output under ignored artifacts/skellington required')
    C.need(not output.is_relative_to(selection['package'])
           and not selection['package'].is_relative_to(output),'Preview output overlaps its owned input')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    C.need(Path(bpy.data.filepath).resolve() == source.resolve(),'Loaded source differs from declared role')
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    args.output_dir = output
    args.output_dir.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    rig = bpy.data.objects['HumanoidRig']
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    normal_heads = split_preview_heads()
    prepare_materials()
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = args.samples
    scene.render.resolution_x, scene.render.resolution_y = args.width, args.height
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'Standard'
    scene.render.film_transparent = False
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (.025, .035, .055, 1)
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = .6
    bpy.ops.object.camera_add()
    camera = bpy.context.object
    camera.data.type, camera.data.ortho_scale = 'ORTHO', 2.75
    scene.camera = camera
    angles = {'three-quarter': (3, -6, 1.8), 'right': (6, -.5, 1.3),
              'left': (-6, -.5, 1.3), 'front': (0, -6, 1.3)}
    if args.frame_step < 1:
        raise ValueError('--frame-step must be positive')
    selected = S.resolve_actions(selection['bindings'],bpy.data.actions,args.slots)
    records = []
    for slot, action in selected:
        name = action.name
        C.need(action_fingerprint(action) == selection['expected_actions'][name],
               'Bound Action fingerprint differs: '+slot+' -> '+name)
        rig.animation_data.action = None
        for bone in rig.pose.bones:
            bone.matrix_basis = Matrix.Identity(4)
        rig.animation_data.action = action
        rig.animation_data.action_slot = action.slots[0]
        for facing in args.facings.split(','):
            camera.location = angles[facing]
            target = Vector((0, -.05, 1.03))
            camera.rotation_euler = (target - camera.location).to_track_quat('-Z', 'Y').to_euler()
            group = []
            frames = sample_bound_frames(slot, action, args.motion_sequence, args.frames, args.frame_step)
            if args.contact_only:
                marker = next((m for m in action.pose_markers if m.name == 'HIT_1_ON'), None)
                if marker is None:
                    raise ValueError('--contact-only needs HIT_1_ON: ' + name)
                frames = [marker.frame]
            for frame in frames:
                scene.frame_set(math.floor(frame), subframe=frame - math.floor(frame))
                presentation = head_presentation(action, frame)
                for obj in normal_heads:
                    obj.hide_set(False)
                    obj.hide_render = not presentation['ordinary_head']
                for obj in scene.objects:
                    role = obj.get('skellington_role')
                    if role:
                        obj.hide_set(False)
                        obj.hide_render = not presentation.get(role, False)
                image_path = args.output_dir / f'{slot.lower()}-{facing}-{frame:05.1f}.png'
                scene.render.filepath = str(image_path)
                bpy.ops.render.render(write_still=True)
                record = dict(slot=slot, action=name, frame=frame, facing=facing,
                              presentation=presentation, image=str(image_path),
                              image_sha256=hashlib.sha256(image_path.read_bytes()).hexdigest())
                records.append(record)
                group.append(record)
            if args.sheet and not args.contact_only:
                write_sheet(group, args.output_dir / f'{slot.lower()}-{facing}-sheet.png')
    if args.sheet and args.contact_only:
        write_sheet(records, args.output_dir / 'all-contact-poses.png')
    if hashlib.sha256(source.read_bytes()).hexdigest() != source_hash:
        raise AssertionError('Preview changed the canonical source')
    C.need(C.inventory(selection['package']) == selection['RAW'],'Preview changed an owned package input')
    (args.output_dir / 'preview-manifest.json').write_text(json.dumps(dict(
        source=str(source), source_sha256=source_hash, source_saved=False,
        schema='skellington-actual-binding-preview-v1',source_role=selection['source_role'],
        source_author_sha256=selection['source_author_sha256'],
        binding_sha256=C.sha(selection['package']/'animation_sources.json'),
        selected_bindings={slot:selection['bindings'][slot]for slot,_ in selected},
        all_source_inputs_unchanged=True,helper_sha256=C.sha(Path(__file__)),
        renderer_helpers_sha256=C.sha(ROOT/'scripts/skellington/render_preview.py'),
        native_particle_effects=False, records=records), indent=2) + '\n')


if __name__ == '__main__':
    main()
