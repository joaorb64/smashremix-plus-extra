"""Complete decoded COMPAT movies on the current Bomberman presentation pair."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.bomberman import render_preview as R

SLOTS = tuple('COMPAT_'+str(i).zfill(3) for i in (33, 52, 57, 61, 71, 79, 84, 86))
FLAGS = dict(zip(SLOTS, (1, 1, 1, 0x40000001, 0xA0000001,
                        0x80000001, 0x80000001, 0x40000001)))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def inventory(package):
    return {p.relative_to(package).as_posix(): sha(p)
            for p in package.rglob('*') if p.is_file()}


def compatibility_poses(fighter, decoded):
    """Body hierarchy plus each decoded common ancestor exactly once.

    TransN is displayed as its absolute decoded track. Native world-motion
    extraction/cancellation is a different actor/physics subject.
    YRotN is the shield sibling, so it is not a body ancestor.
    """
    poses = R.poses(fighter, decoded)
    rest = dict(rx=0., ry=0., rz=0., tx=0., ty=0., tz=0., sx=1., sy=1., sz=1.)
    result = []
    for tick, (world, scales) in enumerate(poses):
        prefix, scale_x = np.eye(4), 1.
        for name in ('TransN', 'XRotN'):
            tracks = decoded['values'].get(name, {})
            values = {k: tracks[k][tick] if k in tracks else v for k, v in rest.items()}
            local = np.eye(4)
            local[:3, :3] = R.MF.rot_zyx(values['rx'], values['ry'], values['rz'])*[
                values['sx'], values['sy'], values['sz']]
            local[:3, 3] = [values['tx'], values['ty'], values['tz']]
            prefix = prefix@local
            scale_x *= values['sx']
        result.append((prefix@world, scales*scale_x))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('package', 'model-export', 'binding-inventory', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    a = parser.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise ValueError('Existing sole heavy lease required')
    if a.output.exists():
        raise ValueError('Fresh complete preview output required')
    package = a.package.resolve()
    before = inventory(package)
    bindings = json.loads(a.binding_inventory.read_bytes())
    if (bindings['source_Main_asm_sha256'] != sha(package/'main.asm') or
            bindings['action_constants_sha256'] != sha(ROOT/'src/Action.asm') or
            bindings['remaining_unique_source_bound_compatibility_packets'] != 80):
        raise ValueError('Exact resolved source bindings required')
    sources = json.loads((package/'animation_sources.json').read_bytes())['compatibility']
    manifest = json.loads((package/'source-manifest.json').read_bytes())['files']
    fighter = R.native_fighter(package)
    model = R.AnimatedModel(package, a.model_export, fighter, 0)
    sprites = R.AttachedSprites(package, fighter)
    clips = {}
    for slot in SLOTS:
        role_rows = [row for row in bindings['remaining'] if row['slot'] == slot]
        metadata = sources[slot]
        packet = package/'animations'/(slot+'.bin')
        if (not role_rows or any(row['flags'] != FLAGS[slot] for row in role_rows) or
                metadata['flags'] != FLAGS[slot] or packet.stat().st_size != metadata['bytes'] or
                sha(packet) != manifest['animations/'+slot+'.bin']):
            raise ValueError('Actual packet/binding/flags differs: '+slot)
        decoded = R.FT.load(fighter, packet.read_bytes(), flags=FLAGS[slot])
        if decoded.get('note') or decoded['frames'] != metadata['frames']:
            raise ValueError('Unsupported exact COMPAT packet: '+slot+' '+str(decoded.get('note')))
        poses = compatibility_poses(fighter, decoded)
        if not poses or any(not np.isfinite(x).all() for pose in poses for x in pose):
            raise ValueError('Empty or nonfinite decoded motion: '+slot)
        clips[slot] = dict(metadata=metadata, roles=role_rows, decoded=decoded, poses=poses)
    # One immutable framing for the whole selected domain keeps root drift visible.
    views = dict(front=0., side=math.pi/2)
    bounds = {}
    for view, yaw in views.items():
        low, high = np.full(3, np.inf), np.full(3, -np.inf)
        for clip in clips.values():
            for pose in clip['poses']:
                geometry = model.geometry(pose, 0, {})+sprites.geometry(pose, yaw)
                lo, hi = R.PV.bounds_of(geometry, yaw, 0.)
                low, high = np.minimum(low, lo), np.maximum(high, hi)
        bounds[view] = R.square_bounds(low, high)
    a.output.mkdir(parents=True, exist_ok=False)
    report = dict(schema='bomberman-decoded-compatibility8-complete-preview-v1',
        complete=False, packet_coverage=dict(selected=8, resolved_unique=80, physical=143),
        source_inventory=before, binding_inventory_sha256=sha(a.binding_inventory),
        model_decode_sha256=sha(a.model_export/'manifest.json'),
        helpers={str(p.relative_to(ROOT)): sha(p) for p in (Path(__file__),
            ROOT/'scripts/bomberman/render_preview.py', ROOT/'scripts/ssb64_model/figatree.py',
            ROOT/'scripts/ssb64_model/preview.py', ROOT/'scripts/ssb64_model/model_files.py')},
        bounds={view:[x.tolist() for x in span] for view,span in bounds.items()},
        costume=0, face=0, model_parts='default', gif_fps=30, native_ticks_per_second=60,
        inherited_events_or_actor_context_simulated=False, native_or_GPU_or_gameplay_accepted=False,
        limitations=['Decoded compatibility motion on current packed Bomberman geometry.',
            'All integer poses; half-speed review with fixed world framing.',
            'Decoded TransN/XRotN ancestors applied once; absolute root tracks, no native extraction/cancellation.',
            'Neutral starting pose, face0 and default body parts; inherited events are not simulated.',
            'No native actor, opponent, shield, stage, cliff attachment, physics or GPU pixels.'], clips={})
    started = time.monotonic()
    for slot, clip in clips.items():
        row = dict(packet_sha256=sha(package/'animations'/(slot+'.bin')),
            flags=FLAGS[slot], frames=len(clip['poses']), packet_loop=clip['decoded']['loop'],
            source_bound_roles=clip['roles'], common_root_tracks={k:v for k,v in
                clip['decoded']['values'].items() if not k.startswith('joint_')}, views={})
        report['clips'][slot] = row
        clip_bounds={}
        for view,yaw in views.items():
            spans=[R.PV.bounds_of(model.geometry(pose,0,{})+sprites.geometry(pose,yaw),yaw,0.)for pose in clip['poses']]
            clip_bounds[view]=R.square_bounds(np.min([x[0]for x in spans],axis=0),np.max([x[1]for x in spans],axis=0))
        row['fixed_per_clip_bounds']={v:[x.tolist()for x in span]for v,span in clip_bounds.items()}
        for view,yaw,frame_bounds,size in [(v+'-overview',y,bounds[v],192)for v,y in views.items()]+[(v+'-inspection',y,clip_bounds[v],256)for v,y in views.items()]:
            frames = []
            folder = a.output/'frames'/slot/view
            folder.mkdir(parents=True)
            for tick, pose in enumerate(clip['poses']):
                geometry = model.geometry(pose, 0, {})+sprites.geometry(pose, yaw)
                frame = R.PV.render(geometry, yaw, size, frame_bounds)
                if abs(frame.width-size) > 1 or frame.height != size:
                    raise ValueError('Unexpected fixed raster dimensions')
                labeled = Image.new('RGB', (size, size+24), (24, 24, 24))
                labeled.paste(frame, ((size-frame.width)//2, 24))
                ImageDraw.Draw(labeled).text((3, 4), f'{slot} {view} {tick}/{len(clip["poses"])-1}', fill='white')
                labeled.save(folder/f'{tick:04d}.png')
                frames.append(labeled)
            gif = a.output/(slot+'-'+view+'.gif')
            durations = [(round((i+1)*100/30)-round(i*100/30))*10 for i in range(len(frames))]
            frames[0].save(gif, save_all=True, append_images=frames[1:], duration=durations,
                loop=0, optimize=False, disposal=2)
            with Image.open(gif) as saved:
                total = 0
                for index in range(saved.n_frames):
                    saved.seek(index)
                    total += saved.info['duration']
                if saved.n_frames != len(frames) or total != sum(durations):
                    raise ValueError('Saved GIF omitted a tick or changed timing')
            board = a.output/(slot+'-'+view+'-allframes.png')
            R.board(frames, columns=8, width=144).save(board)
            row['views'][view] = dict(gif=gif.name, gif_sha256=sha(gif),
                board=board.name, board_sha256=sha(board), frames=len(frames), duration_ms=total)
        (a.output/'preview.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
        print(json.dumps(dict(slot=slot, frames=row['frames'], views=4)), flush=True)
    if inventory(package) != before:
        raise ValueError('Read-only preview changed its complete source package')
    report.update(complete=True, elapsed_seconds=time.monotonic()-started,
                  rendered_view_frames=4*sum(len(c['poses']) for c in clips.values()))
    (a.output/'preview.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(dict(complete=True, rendered_view_frames=report['rendered_view_frames'])), flush=True)


if __name__ == '__main__':
    main()
