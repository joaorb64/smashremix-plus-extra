"""Complete CPU movies of Bomberman's packed native animation files.

Requires the generic decoder's data-only export of the SAME main/character pair:
  python scripts/ssb64_model/export_model.py extra_characters/Bomberman \
      artifacts/bomberman/packed-preview-model --no-preview --no-animations --no-reference
  python scripts/bomberman/render_preview.py --model-export \
      artifacts/bomberman/packed-preview-model --out artifacts/bomberman/packed-preview

Run rendering through scripts/heavy_resource.py, with the repository's lease.
Every packed tick, including the terminal pose, is rendered in both views. GIFs
play at 30 frames/second by default, making native 60-tick motions half speed.
This is a software orthographic review, not native GPU or gameplay evidence.
"""
from pathlib import Path
import argparse
from dataclasses import dataclass
import hashlib
import html
import json
import math
import os
import re
import struct
import sys
import time
from types import SimpleNamespace

import numpy as np
from PIL import Image, ImageDraw
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts/ssb64_model'))
import figatree as FT
import jointanim as JA
import model_files as MF
import preview as PV

VIEWS = {'front': 0., 'side': math.pi / 2}
LIMITS = [
    'CPU orthographic rasterization; not native GPU or live gameplay.',
    'Native figatree bytes drive all body joints; no Blender Action sampling.',
    'Visual events are interpreted from the installed moves_data.asm source, not an executed moveset thread.',
    'Clips with an inherited or absent event binding use neutral starting appearance; inherited event programs are not simulated.',
    'Sprite resource DL vertices, triangles, UVs, pixels and attachment offsets are decoded from sprites.bin.',
    'Camera-facing sprites use the attachment world center and cumulative joint X scale; actor/world scale is one.',
    'No fighter physics, hitboxes, spawned bombs, opponent, scheduler, fog, cloak or electric overlays are simulated.',
    'Jet pods are the current authored approximation in the packed model, not an acquired Hero vehicle rip.',
]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def native_fighter(package):
    cfg = yaml.safe_load((package / 'config.yaml').read_text())
    off = cfg['offsets']
    mi, me = [int(str(v), 16) for v in off['main']]
    ci = int(str(off['character'][0]), 16)
    f = MF.load(package / 'main.bin', package / 'character.bin', mi, me, ci)
    if len(f.details['hi']['joints']) != 25:
        raise ValueError('This renderer qualifies the reviewed 25-descriptor Bomberman rig')
    return f


class VisualEvents:
    """Small read-only interpreter for visual events and their actual WAIT/GOTO order."""
    def __init__(self, package):
        self.program, self.labels, self.bindings = [], {}, {}
        for line in (package / 'moves_data.asm').read_text().splitlines():
            text = line.split('//', 1)[0].strip()
            m = re.fullmatch(r'(\w+):', text)
            if m:
                self.labels[m[1]] = len(self.program)
            elif text:
                self.program.append(text)
        main = (package / 'main.asm').read_text()
        self.animation_bindings = set(re.findall(r'File\.BOMBERMAN_ANIM_(\w+)', main))
        pattern = r'File\.BOMBERMAN_ANIM_(\w+),BombermanMoves\.(\w+),'
        for slot, label in re.findall(pattern, main):
            previous = self.bindings.setdefault(slot, label)
            if previous != label:
                raise ValueError(f'Ambiguous visual event binding for {slot}')

    def state(self, slot, frame):
        label = self.bindings.get(slot)
        if label is None:
            return 0, {}
        at, tick, face, parts = self.labels[label], 0, 0, {}
        for _ in range(10000):
            text = self.program[at]
            at += 1
            if text == 'Moveset.END()':
                break
            wait = re.fullmatch(r'Moveset\.WAIT\((\d+)\)', text)
            if wait:
                tick += int(wait[1])
                if tick > frame:
                    break
                continue
            goto = re.fullmatch(r'Moveset\.GO_TO\((\w+)\)', text)
            if goto:
                at = self.labels[goto[1]]
                continue
            word = re.fullmatch(r'dw\s+(0x[0-9A-Fa-f]+)', text)
            if word:
                value = int(word[1], 16)
                if value >> 24 == 0xAC:
                    face = value & 0xFF
                elif value >> 24 == 0xA0:
                    parts[((value >> 19) & 31) - MF.JOINT_COMMON_START] = value & 0xFFFF
        else:
            raise ValueError(f'Non-progressing visual event source in {label}')
        return face, parts


def poses(f, decoded):
    joints = f.details['hi']['joints']
    result = []
    for frame in range(decoded['frames']):
        world, scale_x = [], []
        for j in joints:
            rest = JA.rest_values(j)
            values = decoded['values'].get(f'joint_{j.index:02d}', {})
            v = {k: values[k][frame] if k in values else rest[k] for k in rest}
            local = np.eye(4)
            local[:3, :3] = MF.rot_zyx(v['rx'], v['ry'], v['rz']) * [v['sx'], v['sy'], v['sz']]
            local[:3, 3] = [v['tx'], v['ty'], v['tz']]
            world.append(local if j.parent is None else world[j.parent] @ local)
            scale_x.append(v['sx'] * (1 if j.parent is None else scale_x[j.parent]))
        result.append((np.array(world), np.array(scale_x)))
    return result


@dataclass
class Primitive:
    name: str
    draw_joint: int
    variant: object
    points: np.ndarray
    normals: np.ndarray
    owners: np.ndarray
    uv: np.ndarray
    colors: np.ndarray
    triangles: np.ndarray
    material: str
    appearance: tuple
    cull: int
    zmode: int


class AnimatedModel:
    def __init__(self, package, model_export, fighter, costume):
        self.model = PV.Model(str(model_export))
        self.costume = costume
        self.fighter = fighter
        # The generic data-only export saves both actual native source files.
        # Reject a stale texture/geometry decode, even if its meshes still look plausible.
        files = self.model.man['fighter_files']
        for field, filename in [('main', 'main.bin'), ('char', 'character.bin')]:
            cached = (model_export / files[field]).read_bytes()
            if cached != (package / filename).read_bytes():
                raise ValueError(f'Stale generic decode: {filename} differs from the installed package')
        joints = fighter.details['hi']['joints']
        bind = np.array([j.world for j in joints])
        inverse = np.linalg.inv(bind)
        self.primitives, self.expressions = [], {}
        for name, entry in self.model.man['materials'].items():
            if entry.get('images'):
                self.expressions[name] = [self.image(model_export / p) if p else None for p in entry['images']]
        self.face_materials = set()
        for tp in fighter.textureparts:
            order = self.model.man['mobj_order']['hi'][str(tp['joint'])]
            self.face_materials.add(order[tp['mobj_hi']])
        if not self.face_materials or any(len(self.expressions.get(m, [])) < 8 for m in self.face_materials):
            raise ValueError('The installed native face material lacks its reviewed expression list')
        for mesh in self.model.gl['meshes']:
            name = mesh['name']
            info = self.model.man['objects'][name]
            if info.get('detail') != 'hi':
                continue
            for pr in mesh['primitives']:
                a = pr['attributes']
                p = self.model.acc(a['POSITION']).astype(float)
                n = self.model.acc(a['NORMAL']).astype(float)
                owner = self.model.acc(a['JOINTS_0'])[:, 0].astype(int)
                weights = self.model.acc(a['WEIGHTS_0'])
                if not np.allclose(weights[:, 0], 1) or np.any(weights[:, 1:] != 0):
                    raise ValueError('Unexpected non-rigid weighting in packed native decode')
                if np.any(owner >= len(joints)):
                    raise ValueError('Out-of-range packed source joint')
                local = np.einsum('nij,nj->ni', inverse[owner], np.c_[p, np.ones(len(p))])[:, :3]
                normal = np.einsum('nji,nj->ni', bind[owner, :3, :3], n)
                uv = self.model.acc(a['TEXCOORD_0']).astype(float)
                if self.model.man.get('tex_flip_v'):
                    uv = np.column_stack((uv[:, 0], 1 - uv[:, 1]))
                colors = self.model.acc(a['COLOR_0']).astype(float)
                material = self.model.mats[pr['material']]
                entry = self.model.man['materials'][material]
                state = entry.get('state') or []
                cull = next((int(b, 16) & 0x600 for a, b in state if a.startswith('D9')), 0x400)
                zmode = next((int(b, 16) & 0x30 for a, b in state if a == 'E200001C'), 0x30)
                self.primitives.append(Primitive(name, info['joint'], info.get('model_part'), local, normal,
                    owner, uv, colors, self.model.acc(pr['indices']).reshape(-1, 3), material,
                    self.model.texture(material, costume), cull, zmode))

    def image(self, path):
        image = np.array(Image.open(path).convert('RGBA'), dtype=float)
        return image[::-1] if self.model.man.get('tex_flip_v') else image

    def geometry(self, pose, face, parts):
        world, _scale = pose
        out = []
        try:
            normal_matrices = np.linalg.inv(world[:, :3, :3]).transpose(0, 2, 1)
        except np.linalg.LinAlgError:
            normal_matrices = np.linalg.pinv(world[:, :3, :3]).transpose(0, 2, 1)
        for pr in self.primitives:
            chosen = parts.get(pr.draw_joint)
            if pr.variant is None:
                if chosen is not None:
                    continue
            elif chosen != pr.variant:
                continue
            p = np.einsum('nij,nj->ni', world[pr.owners], np.c_[pr.points, np.ones(len(pr.points))])[:, :3]
            n = np.einsum('nij,nj->ni', normal_matrices[pr.owners], pr.normals)
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-20)
            tex, color, wrap, blend, shading = pr.appearance
            if pr.material in self.face_materials:
                if face >= len(self.expressions[pr.material]):
                    raise ValueError(f'Expression {face} outside packed image list')
                tex = self.expressions[pr.material][face]
            for t in pr.triangles:
                out.append((p[t], pr.uv[t], tex, color, wrap, blend, (n[t], pr.colors[t]),
                            pr.cull, shading, pr.zmode, None))
        return out


class AttachedSprites:
    def __init__(self, package, fighter):
        self.raw = (package / 'sprites.bin').read_bytes()
        raw = self.raw
        if struct.unpack_from('>4I', raw) != (0x424D5350, 3, len(raw), 0x10):
            raise ValueError('Unreviewed native attached-sprite header')
        pointers = MF.chain(raw, 0x14)
        self.parts = []
        f = SimpleNamespace(char=raw, char_int=pointers)
        for index in range(3):
            row = 0x10 + index * 0x20
            game = MF.u32(raw, row)
            joint = game - MF.JOINT_COMMON_START
            center = np.array(struct.unpack_from('>3f', raw, row + 8))
            descriptor, width, height = struct.unpack_from('>3I', raw, row + 20)
            if joint != descriptor or joint not in (6, 8, 12) or (width, height) != (34, 34):
                raise ValueError('Unreviewed sprite attachment contract')
            geometry, _ = MF.decode_model(f, [], {}, [(joint, pointers[row + 4])])
            if len(geometry.tris) != 2:
                raise ValueError('Each original packed sprite must contain exactly two source triangles')
            pieces = []
            for tri in geometry.tris:
                desc = geometry.materials[tri.material]
                tex = MF.decode_texture(raw, desc['img'], *desc['tile'], width, height, desc['pal']).astype(float)
                state = desc['state']
                color = lambda v: np.array([(v >> shift) & 255 for shift in (24, 16, 8, 0)]) / 255
                cc = state.get((0xFC, 0), PV.GAME_CC)
                env = color(state.get((0xFB, 0), (0, 0xFFFFFFFF))[1])
                prim = np.array(desc['prim']) / 255
                shading = (cc, prim, env, bool(desc['geom'] & MF.G_LIGHTING), PV.LIGHT_COLOR, PV.AMBIENT)
                if shading[3]:
                    raise ValueError('Original attached sprites must stay unlit')
                positions = np.array([c[1] for c in tri.corners], dtype=float)
                uv = np.array([c[3] for c in tri.corners]) / [width, height]
                rgba = np.array([c[4] for c in tri.corners]) / 255
                rgba[:, :3] = np.array([[MF.srgb_to_linear(v) for v in rgb] for rgb in rgba[:, :3]])
                rmode = state.get((0xE2, 0), (0, 0x30))[1]
                pieces.append((positions, uv, tex, None, {'s': 'clamp', 't': 'clamp'}, False,
                    (np.tile([0., 0., 1.], (3, 1)), rgba), desc['geom'] & 0x600, shading, rmode & 0x30, None))
            self.parts.append((joint, center, pieces))

    def geometry(self, pose, yaw):
        world, scale_x = pose
        camera = PV.rotation(yaw, 0.)
        result = []
        for joint, center, pieces in self.parts:
            anchor = (world[joint] @ np.r_[center, 1.])[:3]
            for piece in pieces:
                p = piece[0] * scale_x[joint] @ camera + anchor
                result.append((p, *piece[1:]))
        return result


def clip_data(package, fighter, selected):
    inventory = json.loads((package / 'animation_sources.json').read_text())
    source = dict(inventory['owned'])
    if not selected:
        source.update(inventory['compatibility'])
    manifest = json.loads((package / 'source-manifest.json').read_text())['files']
    clips = {}
    for slot, meta in source.items():
        if selected and slot not in selected:
            continue
        path = package / 'animations' / f'{slot}.bin'
        if not path.exists() and not selected:
            continue
        meta = dict(meta)
        meta.setdefault('sha256', manifest[f'animations/{slot}.bin'])
        if digest(path) != meta['sha256']:
            raise ValueError(f'{slot}: native animation bytes differ from source manifest')
        decoded = FT.load(fighter, path.read_bytes(), flags=meta['flags'])
        if decoded.get('note') or decoded['frames'] != meta['frames']:
            raise ValueError(f'{slot}: native figatree frame/joint mismatch: {decoded.get("note")}, {decoded["frames"]}')
        meta.setdefault('loop', decoded['loop'])
        clips[slot] = (meta, poses(fighter, decoded))
    if selected and set(clips) != set(selected):
        raise ValueError(f'Unknown owned clips: {set(selected) - set(clips)}')
    return clips


def square_bounds(low, high):
    center = (low + high) / 2
    half = max(high[0] - low[0], high[1] - low[1]) * .55
    if half <= 0:
        raise ValueError('Empty packed geometry bounds')
    low, high = center.copy(), center.copy()
    low[:2] -= half
    high[:2] += half
    return low, high


def board(images, columns=8, width=120):
    height = round(images[0].height * width / images[0].width)
    sheet = Image.new('RGB', (columns * width, math.ceil(len(images) / columns) * height), (25, 25, 25))
    for frame, image in enumerate(images):
        sheet.paste(image.resize((width, height), Image.Resampling.LANCZOS),
                    (frame % columns * width, frame // columns * height))
    return sheet


def review_index(report, out):
    rows = []
    for slot, clip in report['clips'].items():
        images = []
        for view, entry in clip['views'].items():
            images.append(f'<figure><img loading="lazy" src="{html.escape(entry["gif"])}">'
                f'<figcaption>{view}: <a href="{html.escape(entry["board"])}">every-frame board</a>'
                f' · <a href="{html.escape(entry["frame_directory"].replace(chr(92), "/"))}/">PNG frames</a>'
                '</figcaption></figure>')
        rows.append(f'<section><h2>{html.escape(slot)}</h2><p>{clip["frames"]} native integer poses; '
                    f'event source: {html.escape(str(clip["visual_event_source"]))}</p>'
                    f'<div>{"".join(images)}</div></section>')
    document = ('<!doctype html><meta charset="utf-8"><title>Bomberman packed CPU review</title>'
        '<style>body{background:#191919;color:#eee;font:15px system-ui;margin:24px}'
        'section{border-top:1px solid #555;padding-top:8px}section div{display:flex;flex-wrap:wrap}'
        'figure{margin:8px}a{color:#a8d7ff}h2{font-size:18px;margin-bottom:0}</style>'
        '<h1>Bomberman packed CPU animation review</h1><p>Software orthographic preview; '
        f'not native GPU or gameplay evidence. All integer ticks; {report["gif_fps"]} fps review '
        'playback, native motion rate 60 ticks/second. ')
    document += '<a href="manifest.json">Input hashes, timing and limitations</a>.</p>' + ''.join(rows)
    (out / 'index.html').write_text(document, encoding='utf-8')


def run(args):
    if not args.audit_only and os.environ.get('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise SystemExit('Full rendering requires the existing scripts/heavy_resource.py resource lease')
    start = time.monotonic()
    package, export, out = args.package.resolve(), args.model_export.resolve(), args.out.resolve()
    fighter = native_fighter(package)
    events = VisualEvents(package)
    model = AnimatedModel(package, export, fighter, args.costume)
    sprites = AttachedSprites(package, fighter)
    clips = clip_data(package, fighter, args.clips)
    # Actual event states determine when the packed alternate body DL replaces
    # its ordinary torso DL, including the frame-35 exhaust cutoff.
    states = {slot: [events.state(slot, frame) for frame in range(len(poses_))]
              for slot, (_meta, poses_) in clips.items()}
    for clip_states in states.values():
        for _face, parts in clip_states:
            for joint, variant in parts.items():
                variants = fighter.modelparts.get(joint, [])
                if variant >= len(variants) or variants[variant][0]['dl'] is None:
                    raise ValueError(f'Visual event selects absent packed model part {joint}/{variant}')
    report = dict(schema='bomberman-packed-cpu-preview-v1', evidence='CPU preview; not GPU/gameplay',
        limits=LIMITS, inputs={name: digest(package / name) for name in
            ('main.bin', 'character.bin', 'sprites.bin', 'main.asm', 'moves_data.asm', 'animation_sources.json')},
        generic_decode_manifest_sha256=digest(export / 'manifest.json'),
        implementation_sha256={str(path.relative_to(ROOT)).replace('\\', '/'): digest(path) for path in
            (Path(__file__).resolve(), ROOT / 'scripts/ssb64_model/preview.py',
             ROOT / 'scripts/ssb64_model/figatree.py', ROOT / 'scripts/ssb64_model/model_files.py')},
        costume=args.costume, native_tick_rate=60, gif_fps=args.fps, size=args.size,
        body_descriptors=len(fighter.details['hi']['joints']), attached_sprite_triangles=6,
        clips={}, bounds={})
    # One constant framing for every tick of every motion. Bounds include the
    # real attached sprites and all selected jet variants in both cameras.
    bounds = {}
    for view, yaw in VIEWS.items():
        low, high = np.full(3, np.inf), np.full(3, -np.inf)
        for slot, (_meta, poses_) in clips.items():
            for frame, pose in enumerate(poses_):
                face, parts = states[slot][frame]
                geometry = model.geometry(pose, face, parts) + sprites.geometry(pose, yaw)
                a, b = PV.bounds_of(geometry, yaw, 0.)
                low, high = np.minimum(low, a), np.maximum(high, b)
        bounds[view] = square_bounds(low, high)
        report['bounds'][view] = [v.tolist() for v in bounds[view]]
    out.mkdir(parents=True, exist_ok=True)
    for slot, (meta, poses_) in clips.items():
        changes = []
        for frame, (face, parts) in enumerate(states[slot]):
            if frame == 0 or states[slot][frame] != states[slot][frame - 1]:
                changes.append(dict(tick=frame, face=face, model_parts=parts))
        report['clips'][slot] = dict(frames=len(poses_), animation_sha256=meta['sha256'],
            flags=meta['flags'], source_loop=meta['loop'],
            animation_bound=slot in events.animation_bindings,
            visual_event_source=events.bindings.get(slot), visual_changes=changes, views={})
    if args.audit_only:
        report['rendered_frames'] = 0
        report['elapsed_seconds'] = time.monotonic() - start
        (out / 'audit.json').write_text(json.dumps(report, indent=2) + '\n')
        print(json.dumps(dict(audit='passed', clips=len(clips), poses=sum(len(p) for _, p in clips.values()),
                              elapsed=report['elapsed_seconds'])), flush=True)
        return
    for slot, (_meta, poses_) in clips.items():
        clip_start = time.monotonic()
        for view, yaw in VIEWS.items():
            images = []
            frame_dir = out / 'frames' / slot / view
            frame_dir.mkdir(parents=True, exist_ok=True)
            for frame, pose in enumerate(poses_):
                face, parts = states[slot][frame]
                geometry = model.geometry(pose, face, parts) + sprites.geometry(pose, yaw)
                image = PV.render(geometry, yaw, args.size, bounds[view])
                if image.width != args.size:
                    # Generic preview uses int(span * scale) for its width;
                    # floating-point roundoff can remove one background column.
                    # Pad the viewport without resampling the native geometry.
                    if abs(image.width - args.size) > 1:
                        raise ValueError('The square camera produced an unexpected raster width')
                    square = Image.new('RGB', (args.size, args.size), (58, 58, 58))
                    square.paste(image, ((args.size - image.width) // 2, 0))
                    image = square
                labeled = Image.new('RGB', (args.size, args.size + 30), (20, 20, 20))
                labeled.paste(image, (0, 30))
                draw = ImageDraw.Draw(labeled)
                draw.text((4, 2), f'CPU {slot} {view} {frame:03d}/{len(poses_) - 1:03d}', fill='white')
                draw.text((args.size-28, 2), f'{frame:03d}', fill='white')
                draw.text((4, 15), f'face {face}  parts {parts or "base"}', fill=(180, 200, 200))
                labeled.save(frame_dir / f'{frame:04d}.png')
                images.append(labeled)
            gif = out / f'{slot}-{view}.gif'
            # GIF timing is in centiseconds. Accumulated rounding preserves
            # the requested average review rate without omitting any tick.
            durations = [(round((i + 1) * 100 / args.fps) - round(i * 100 / args.fps)) * 10
                         for i in range(len(images))]
            images[0].save(gif, save_all=True, append_images=images[1:], duration=durations,
                           loop=0, optimize=False, disposal=2)
            with Image.open(gif) as saved:
                if saved.n_frames != len(images):
                    raise ValueError(f'{slot}/{view}: GIF omitted an integer tick')
                gif_frames = saved.n_frames
            sheet = out / f'{slot}-{view}-allframes.png'
            board(images).save(sheet)
            report['clips'][slot]['views'][view] = dict(gif=gif.name, gif_sha256=digest(gif),
                gif_frames=gif_frames, board=sheet.name, png_frames=len(images),
                frame_directory=str(frame_dir.relative_to(out)))
        print(json.dumps(dict(clip=slot, frames=len(poses_), views=2,
                              seconds=round(time.monotonic() - clip_start, 3))), flush=True)
        (out / 'manifest.json').write_text(json.dumps(report, indent=2) + '\n')
    report['rendered_frames'] = sum(len(p) for _, p in clips.values()) * len(VIEWS)
    report['elapsed_seconds'] = time.monotonic() - start
    (out / 'manifest.json').write_text(json.dumps(report, indent=2) + '\n')
    review_index(report, out)
    (out / 'README.txt').write_text('\n'.join(['Bomberman complete packed CPU animation previews', *LIMITS,
        f'{len(clips)} clips; {report["rendered_frames"]} rendered view frames; all native integer ticks.',
        f'GIF review playback: {args.fps} fps. Native motion ticks: 60 per second.',
        'Every GIF is accompanied by every raw PNG and a contact sheet containing every frame.']) + '\n')
    print(json.dumps(dict(complete=True, clips=len(clips), frames=report['rendered_frames'],
                          seconds=report['elapsed_seconds'], out=str(out))), flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--package', type=Path, default=ROOT / 'extra_characters/Bomberman')
    ap.add_argument('--model-export', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--size', type=int, default=240)
    ap.add_argument('--fps', type=int, default=30, choices=range(1, 61))
    ap.add_argument('--costume', type=int, default=0)
    ap.add_argument('--clips', nargs='+', help='Optional bounded diagnostic subset; omit for all owned motions')
    ap.add_argument('--audit-only', action='store_true', help='Decode and verify all poses/bounds without rasterization')
    args = ap.parse_args()
    if not 64 <= args.size <= 1024:
        ap.error('--size must be between 64 and 1024')
    run(args)


if __name__ == '__main__':
    main()
