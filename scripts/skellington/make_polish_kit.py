"""Make a portable Blender animation handoff from the frozen canonical source.

Run with Blender --background --disable-autoexec SOURCE --python this.py --
--output-dir NEW_IGNORED_DIRECTORY. The source is read-only; the kit contains no
ROM, virtual environment, repository dependency or native export requirement.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import sys
import zipfile

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.skellington_humanoid.bindings import load_bindings
from scripts.skellington_humanoid.export_animation import export_action
from scripts.skellington_humanoid.profile import load_profile
from scripts.skellington.import_animation_return import action_fingerprint, asset_fingerprints
from scripts.skellington.create_scare_head import fingerprint_materials

PRIMARY = ('JUMP', 'JUMP_AERIAL', 'FALL', 'LANDING', 'FALL_SPECIAL', 'LANDING_SPECIAL')
PERSONALITY = ('ENTRY', 'CSS', 'VICTORY', 'CLAP')
DEFENSE = ('CROUCH', 'CROUCH_IDLE', 'CROUCH_END', 'SHIELD_ON', 'SHIELD',
           'SHIELD_OFF', 'SHIELD_STUN', 'ROLL_F', 'ROLL_B')
NOTES = {
    'JUMP': 'Main ground jump: expressive launch, loose limb follow-through, settle toward fall.',
    'JUMP_AERIAL': 'Distinct double jump: theatrical second impulse, then settle toward fall.',
    'FALL': 'Currently a 16-tick one-shot, then held. Make its final pose work for a sustained fall.',
    'LANDING': 'Normal landing: compress, settle and return to standing; preserve game timing.',
    'FALL_SPECIAL': 'Post-Up-B helpless fall: airy, loose limbs. Close this loop.',
    'LANDING_SPECIAL': 'Post-Up-B landing: compress, settle and return to standing. Keep source 0..24; game recovery remains 24 frames.',
    'JUMP_SQUAT': 'Optional anticipation polish. Only 4 ticks; keep that duration.',
    'ENTRY': 'Theatrical arrival/straighten-up/bow. Visible from APPEAR 0. Keep head attached.',
    'CSS': 'Confident character-select gesture. Keep head attached and close the loop.',
    'VICTORY': 'One complete victory ending in a held pose. Keep head attached.',
    'CLAP': 'Restrained losing/results clap. Keep head attached and close the loop.',
}


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_text(path, content):
    Path(path).write_text(content.strip()+'\n', encoding='utf-8')


def prepare_workspace(rig):
    """Save a useful starting UI without changing authored animation/assets."""
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT')
    rig.hide_set(False)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    rig.animation_data.action = bpy.data.actions['SKELLINGTON_JUMP']
    rig.animation_data.action_slot = rig.animation_data.action.slots[0]
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 0, 35
    scene.frame_set(0)
    rig.show_in_front = True
    for bone in rig.pose.bones:
        bone.select = False
    rig.data.bones.active = rig.data.bones['pelvis']
    rig.pose.bones['pelvis'].select = True
    bpy.ops.object.mode_set(mode='POSE')
    if bpy.context.window is None:
        raise ValueError('The saved Blender scene has no workspace/window')
    # Workspace switching is deferred in background Blender. Prepare the active
    # saved workspace instead so the fresh file really opens where requested.
    workspace = bpy.context.window.workspace
    if workspace.name != 'Animation':
        previous = bpy.data.workspaces.get('Animation')
        if previous is not None:
            previous.name = 'Animation Reference'
        workspace.name = 'Animation'
    look_at = Vector((0, 0, 1.02))
    camera_from = Vector((3, -6, 2.5))
    for screen in workspace.screens:
        for area in screen.areas:
            if area.type == 'DOPESHEET_EDITOR':
                area.spaces.active.mode = 'ACTION'
                area.spaces.active.ui_mode = 'ACTION'
                area.spaces.active.show_region_channels = True
            elif area.type == 'VIEW_3D':
                space = area.spaces.active
                space.region_3d.view_location = look_at
                space.region_3d.view_distance = 3.1
                space.region_3d.view_rotation = (look_at-camera_from).to_track_quat('-Z', 'Y')
                space.region_3d.view_perspective = 'ORTHO'
                space.clip_end = 100
                space.shading.type = 'SOLID'
                space.shading.color_type = 'TEXTURE'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--date-label', default=datetime.now(timezone.utc).strftime('%Y%m%d'))
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    output = args.output_dir.resolve()
    if output.exists():
        raise FileExistsError('Use a new output directory; preserve earlier kits')
    if len(args.date_label) != 8 or not args.date_label.isdigit():
        raise ValueError('--date-label must be YYYYMMDD')
    source = Path(bpy.data.filepath).resolve()
    before_hash = file_hash(source)
    bindings = load_bindings(ROOT/'extra_characters/Skellington/animation_sources.json')
    if len(bindings) != 63:
        raise ValueError('This polish handoff requires the explicit 63-slot source contract')
    rig = bpy.data.objects['HumanoidRig']
    profile = load_profile()
    actions = {a.name: action_fingerprint(a) for a in bpy.data.actions}
    assets, materials = asset_fingerprints(), fingerprint_materials()
    if len(assets['packed_images']) != 8:
        raise ValueError('The portable source must have all eight packed images')
    reports = {}
    for slot, binding in bindings.items():
        action = bpy.data.actions[binding['action']]
        timing = {field: binding[field] for field in ('start', 'end', 'duration_ticks') if field in binding}
        _, report = export_action(profile, rig, action, loop=binding['loop'], **timing)
        reports[slot] = dict(action=action.name, start=float(action.frame_range[0]),
                             end=float(action.frame_range[1]), duration_ticks=report['duration_ticks'],
                             loop=binding['loop'], markers={m.name: m.frame for m in action.pose_markers},
                             native_sha256=report['sha256'],
                             note=NOTES.get(slot, action.get('authoring_note', 'Existing accepted motion; leave unchanged unless intentionally editing it.')))
        if slot == 'LANDING_SPECIAL':
            if report['duration_ticks'] != 12 or tuple(action.frame_range) != (0.,24.):
                raise ValueError('Special landing must preserve 0..24 source / 12 native ticks at half-speed')
            reports[slot].update(runtime_playback_speed=.5, real_game_frames=24)
    kit = output/'Skellington-Polish-Animation-Kit'
    (kit/'reference').mkdir(parents=True)
    (kit/'tools').mkdir()
    prepare_workspace(rig)
    bpy.context.preferences.filepaths.save_version = 0
    handoff = kit/'skellington-polish.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(handoff))
    if (actions != {a.name: action_fingerprint(a) for a in bpy.data.actions}
            or assets != asset_fingerprints() or materials != fingerprint_materials()):
        raise AssertionError('Preparing the handoff UI changed authored Actions/assets')
    if file_hash(source) != before_hash:
        raise AssertionError('The canonical source changed while preparing the handoff')
    baseline = dict(schema='skellington-polish-handoff-v1',
                    canonical_source_sha256=before_hash, handoff_source_sha256=file_hash(handoff),
                    action_hashes=actions, assets=assets, materials=materials,
                    bindings=bindings, action_guide=reports,
                    user_primary=list(PRIMARY), user_personality=list(PERSONALITY),
                    optional_anticipation='JUMP_SQUAT', pc_defense_drafts=list(DEFENSE),
                    scene_fps=60, joint_count=26, bound_action_count=len(bindings))
    (kit/'reference/baseline.json').write_text(json.dumps(baseline, indent=2)+'\n')
    for name in ('profile.json', 'animation_sources.json'):
        shutil.copy2(ROOT/'extra_characters/Skellington'/name, kit/'reference'/name)
    shutil.copy2(ROOT/'scripts/skellington/render_preview.py', kit/'tools/render_preview.py')
    identity = ROOT/'artifacts/skellington/polish/identity/identity-preview.png'
    if identity.exists():
        shutil.copy2(identity, kit/'reference/identity-preview.png')
    preview_dir = ROOT/'artifacts/skellington/polish/previews-six'
    for path in sorted(preview_dir.glob('*sheet.png'))[:6]:
        shutil.copy2(path, kit/'reference'/path.name)
    ordered = list(PRIMARY)+list(PERSONALITY)+['JUMP_SQUAT']+list(DEFENSE)
    ordered += [slot for slot in bindings if slot not in ordered]
    guide = ['SKELLINGTON: ALL 63 SUPPORTED ACTIONS', '',
             'Frame ranges and markers below come from this exact .blend.',
             'Keep the current Action name, frame range, loop rule and marker times.',
             'Looping Actions must close on their first pose. One-shots hold their final pose.',
             'The game owns travel, launch physics, facing, hitboxes and effects.',
             'Native animation ticks below are not necessarily elapsed game frames:',
             'walk/run rates vary. LANDING_SPECIAL keeps source 0..24 and 24 game frames;',
             'the PC exports 12 native animation ticks played at half-speed. Do not',
             'shorten that source to 12 or double it to 48.',
             'Some Actions are reference/export starters: SHIELD frame 0 supplies',
             'the static shield posture, and SHIELD_STUN is reference-only.',
             'The shield hold does not play the full SHIELD loop; you need not edit',
             'either reference Action for your animation batches.', '']
    for slot in ordered:
        report = reports[slot]
        marker_text = ', '.join(f'{name}={frame:g}' for name,frame in report['markers'].items()) or 'none'
        group = ('YOUR FIRST BATCH' if slot in PRIMARY else 'YOUR PERSONALITY BATCH' if slot in PERSONALITY
                 else 'OPTIONAL' if slot == 'JUMP_SQUAT' else 'PC DRAFT; NOT YOUR REQUIRED WORK' if slot in DEFENSE
                 else 'ACCEPTED EXISTING MOTION')
        guide.extend([f'{report["action"]} [{group}]',
                      f'  Frames {report["start"]:g}..{report["end"]:g}; {report["duration_ticks"]} native animation ticks; '
                      f'{"LOOP: close first/last poses" if report["loop"] else "ONE-SHOT: key a good final held pose"}.',
                      f'  Markers: {marker_text}.', f'  {report["note"]}', ''])
    write_text(kit/'ACTION_GUIDE.txt', '\n'.join(guide))
    write_text(kit/'START_HERE.txt', '''SKELLINGTON - POLISH ANIMATION KIT

1. Unzip the entire folder and open skellington-polish.blend in Blender 5.2.x.
2. File > Save As: skellington-polish-work.blend. Keep the supplied file as reference.
3. The Animation workspace opens with HumanoidRig in Pose Mode, SKELLINGTON_JUMP
   selected, and the timeline at 0..35. Use the Action Editor to change Actions.
   Set Timeline End to the selected Action's last frame from ACTION_GUIDE.txt.
   Drag the Action Editor's top edge upward if you want more room for channels.
4. Read YOUR_TASKS.txt. Start with the airborne batch; any subset can be returned.

The rig, model, eight packed textures and all 63 supported Actions are included.
No add-ons, relinking, FBX export, game binaries or Mac ROM build are needed.
HumanoidRig is the intentional format name of the game skeleton.

Animate bone ROTATIONS and allowed pelvis translation at 60 FPS. Keep bone
names, parents, rest pose, object transforms and XYZ rotation modes unchanged.
Leave the hidden Runtime compatibility bones fixed. Do not scale/stretch bones,
translate limb joints, add bones, edit meshes/weights/materials/images, or use
shape keys. Bake/remove any authoring constraints before returning. Keep NLA
muted and avoid drivers. Leave every Action's fake-user/shield button enabled.

Keep Action names, current ranges and ACTION POSE markers from ACTION_GUIDE.txt.
These markers are not global Timeline markers. For loops, match the first and
last poses. Do not change the game's movement, launch or hit timing in this pass.
If you want a timing change, explain it in RETURN_NOTES.txt instead of silently
changing the contract. The optional JUMP_SQUAT remains exactly four ticks.

The body/head choreography is yours; the game owns skull removal/return,
projectile motion/bounces, scary-head substitution, flames and hitboxes.
Do not key visibility or bone scale to reproduce those effects. The new
ENTRY/CSS/VICTORY/CLAP poses keep the head attached.

Save skellington-polish-return.blend and fill out RETURN_NOTES.txt. Return both,
or zip them. Keep the full scene so I can audit the rig/assets and import only
the Actions you changed. No native export is needed on the Mac.
''')
    task_lines = ['YOUR PARTS', '', 'FIRST: AIRBORNE MOVEMENT (six master Actions)', '']
    for slot in PRIMARY:
        task_lines.append(f'{reports[slot]["action"]}: {reports[slot]["start"]:g}..{reports[slot]["end"]:g}. {NOTES[slot]}')
    task_lines += ['', 'Optional: SKELLINGTON_JUMP_SQUAT, 0..4, for anticipation polish.',
                   'Do not change jump height or travel; I keep the accepted game physics.',
                   'FALL is currently a one-shot. If you want a longer or looping fall, note',
                   'that request in RETURN_NOTES; I will assess the game binding on import.', '',
                   'SECOND: PERSONALITY (four Actions; any subset is fine)', '']
    for slot in PERSONALITY:
        task_lines.append(f'{reports[slot]["action"]}: {reports[slot]["start"]:g}..{reports[slot]["end"]:g}. {NOTES[slot]}')
    task_lines += ['', 'WHAT YOU DO NOT NEED TO ANIMATE',
                   'Backward jump/double-jump variants, the five aerial-landing variants,',
                   'and the nine PC crouch/shield/roll drafts are mine to derive/integrate.',
                   'SHIELD frame 0 supplies the static shield posture; its loop does not',
                   'play as a battle hold. SHIELD_STUN is reference-only, not an active clip.',
                   'The previously accepted attacks, idle, walk, run, specials and throw can',
                   'stay as supplied. You do not need to work through all 63 Actions.', '',
                   'AUDIO INPUT (separate from Blender)',
                   'Choose/supply a clean recording saying "Jack Skellington!" for the',
                   'announcer. WAV is preferred; do not add music/reverb or force N64 format.',
                   'I handle trimming, level, encoding and game integration. Extra voice',
                   'clips are optional. This does not block returning an animation subset.', '',
                   'RETURN',
                   'skellington-polish-return.blend + completed RETURN_NOTES.txt.',
                   'List only Actions you changed. Send any audio separately.']
    write_text(kit/'YOUR_TASKS.txt', '\n'.join(task_lines))
    write_text(kit/'RETURN_NOTES.txt', '''SKELLINGTON POLISH RETURN NOTES

Changed Actions (exact SKELLINGTON_ names):
-

What changed / intent:
-

Requested timing, range or loop changes (leave current contract intact unless agreed):
- None / describe here

Known unfinished work or items to derive on the PC:
-

Announcer/audio files included (optional with this batch):
-

Blender version:
-

Save the full scene as skellington-polish-return.blend. Return this notes file
alongside it. Any subset of the animation work is fine.
''')
    write_text(kit/'PREVIEW_OPTIONAL.txt', '''OPTIONAL PREVIEWS - NOT REQUIRED TO RETURN ANIMATIONS

Normal viewport playback is enough for the airborne and head-attached personality
work. The included tools/render_preview.py can render Actions on Blender alone;
it requires no repository, Python packages or add-ons. It never saves your .blend.

Optional Terminal command, run inside this unzipped folder on the Mac:

"/Applications/Blender.app/Contents/MacOS/Blender" --background --disable-autoexec "skellington-polish-work.blend" --python tools/render_preview.py -- --output-dir previews --slots JUMP,JUMP_AERIAL,FALL,FALL_SPECIAL,LANDING_SPECIAL --motion-sequence --frame-step 4 --sheet

For personality previews, use --slots ENTRY,CSS,VICTORY,CLAP instead.
The preview follows head pose markers for the accepted special moves, but does
not simulate game travel, projectiles, native flames, collision or opponents.
Do not save a render-preview scene over your working animation scene.
''')
    write_text(kit/'reference/SOURCE.txt', '''Skellington model: Kingdom Hearts II (PlayStation 2), Models Resource asset
284121, ripped by Roxas358. Source and rig provenance remain in the PC repository.
This kit is a self-contained animation copy, not the repository or ROM toolchain.
reference/baseline.json records the exact supplied Actions/assets for return audit.
Do not edit reference files; return the full .blend and a list of changed Actions.
''')
    files = {path.relative_to(kit).as_posix(): dict(bytes=path.stat().st_size, sha256=file_hash(path))
             for path in sorted(kit.rglob('*')) if path.is_file()}
    manifest = dict(schema='skellington-polish-kit-v1', created_utc=datetime.now(timezone.utc).isoformat(),
                    canonical_source_sha256=before_hash, handoff_source_sha256=file_hash(handoff),
                    bound_actions=len(bindings), total_actions=len(actions),
                    packed_images=len(assets['packed_images']), files=files)
    (kit/'MANIFEST.json').write_text(json.dumps(manifest, indent=2)+'\n')
    archive = output/f'Skellington-Polish-Animation-Kit-{args.date_label}.zip'
    with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zipped:
        for path in sorted(kit.rglob('*')):
            if path.is_file():
                zipped.write(path, path.relative_to(output).as_posix())
    result = dict(kit=str(kit), archive=str(archive), archive_sha256=file_hash(archive),
                  archive_bytes=archive.stat().st_size, handoff_sha256=file_hash(handoff),
                  canonical_source_sha256=before_hash, canonical_source_unchanged=file_hash(source)==before_hash,
                  bound_actions=len(bindings), total_actions=len(actions), packed_images=8)
    (output/'kit-build.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
