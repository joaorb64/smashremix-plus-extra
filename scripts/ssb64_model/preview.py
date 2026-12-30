#!/usr/bin/env python3
"""Preview sheets of an export_model.py folder (EXPORT_DIR/previews/):
  body.png         every costume from the front, left, back, right, top, bottom
  expressions.png  every image of materials that have several (facial expressions,
                   alternate textures), shown on the model
  parts.png        every model part from the six sides, in every costume when its
                   colors change per costume
  skeleton.png     the electric-shock skeleton model(s)
  stage.png        stages: the whole stage from the six sides
  camera.png       stages: the whole stage through the game camera (perspective, 38 degrees,
                   framing the camera bounds, tilted by light_angle z; build_blend's Game Camera)
  layers.png       stages: each geometry layer alone

    python3 preview.py EXPORT_DIR [--out DIR] [--size 200]

Software render (no Blender needed): textures per costume with their wrap
modes (repeat / mirror / clamp per axis), alpha (cut out below 50%, or
blended for materials with a blending render mode; intensity textures tinted
by their prim color), smooth per-vertex lighting from the model's normals
(light fixed to the camera, like a front light), back / front face culling per
material. Materials with several
images (facial expressions) get a row with every image. Writes EXPORT_DIR/previews/sheet.png by default.
"""
import argparse
import json
import os
import re

import numpy as np
from PIL import Image, ImageDraw

LIGHT = np.array([0.3, 0.5, 0.8]) / np.linalg.norm([0.3, 0.5, 0.8])
LIGHT_COLOR = np.ones(3)            # the model's (set per folder from manifest.json 'lights')
# light / shadow of a fighter material that gets none set (approximation of what the console shows)
UNSET_LIGHT, UNSET_SHADOW = 0x40404000, 0x33333300
AMBIENT = np.full(3, 0.5)


class Model:
    def __init__(self, folder):
        self.dir = folder
        self.gl = json.load(open(os.path.join(folder, 'model.gltf')))
        self.buf = open(os.path.join(folder, self.gl['buffers'][0]['uri']), 'rb').read()
        self.man = json.load(open(os.path.join(folder, 'manifest.json')))
        global LIGHT_COLOR, AMBIENT
        lights = self.man.get('lights') or {}
        LIGHT_COLOR = np.array([int(lights.get('light', 'FFFFFF')[i:i + 2], 16) / 255 for i in (0, 2, 4)])
        AMBIENT = np.array([int(lights.get('shadow', '808080')[i:i + 2], 16) / 255 for i in (0, 2, 4)])
        self.mats = [m['name'] for m in self.gl['materials']]
        self.tex_cache = {}
        self.inherit = self.inherited_lights()

    def inherited_lights(self):
        """A fighter material that sets no light colors is lit by whatever was set last. -> {material:
        the earlier material (in the game's joint order) whose colors it gets, or None: none did}"""
        if 'fighter_files' not in self.man or self.man.get('lights'):
            return {}
        objs = self.man.get('objects') or []
        objs = objs if isinstance(objs, list) else [dict(name=k, **v) for k, v in objs.items()]
        out = {}
        for detail in ('hi', 'lo'):
            drawn = {o['joint']: o for o in objs if o['name'].startswith(f'part0_{detail}_j')}
            drawn.update({o['joint']: o for o in objs if o['name'].startswith(f'{detail}_j')})
            last = None
            for joint in sorted(drawn):
                for mat in drawn[joint].get('draw_order') or []:
                    e = self.man['materials'].get(mat, {})
                    if (any(a.startswith('DB0A') for a, _ in e.get('state') or [])
                            or any('light1' in c for c in e.get('costume_colors') or [])):
                        last = mat
                    else:
                        out.setdefault(mat, last)
        return out

    def acc(self, i):
        a = self.gl['accessors'][i]
        bv = self.gl['bufferViews'][a['bufferView']]
        dt = {5126: '<f4', 5123: '<u2', 5125: '<u4'}[a['componentType']]
        n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
        arr = np.frombuffer(self.buf, dt, a['count'] * n, bv.get('byteOffset', 0) + a.get('byteOffset', 0))
        return arr.reshape(a['count'], n) if n > 1 else arr

    def texture(self, mat, costume):
        """-> (rgba texture or None, flat color, wrap, blended?, (combiner, prim, env))"""
        e = self.man['materials'].get(mat, {})
        state = {int(a, 16) >> 24: int(b, 16) for a, b in e.get('state') or []}
        fc = next(((int(a, 16), int(b, 16)) for a, b in e.get('state') or [] if a.startswith('FC')), GAME_CC)
        color = lambda v: np.array([(v >> sh) & 255 for sh in (24, 16, 8, 0)], float) / 255  # noqa: E731
        geom = next((int(b, 16) for a, b in e.get('state') or [] if a.startswith('D9')), 0x20400)
        lights = {a: int(b, 16) for a, b in e.get('state') or [] if a.startswith('DB0A')}
        light = color(lights['DB0A0000'])[:3] if 'DB0A0000' in lights else LIGHT_COLOR
        amb = color(lights['DB0A0018'])[:3] if 'DB0A0018' in lights else AMBIENT
        # env: fighters' default is white (their combiner multiplies by it); items /
        # projectiles fade toward env by its alpha (flashing), drawn with alpha 0
        env0 = 0x00000000 if self.man.get('object') else 0xFFFFFFFF
        prim, env = color(state.get(0xFA, 0xFFFFFFFF)), color(state.get(0xFB, env0))
        if mat in self.inherit:                   # no colors of its own (see inherited_lights)
            src = self.man['materials'].get(self.inherit[mat]) if self.inherit[mat] else None
            if src is None:                       # whatever was drawn before the fighter: usually dark
                light, amb = color(UNSET_LIGHT)[:3], color(UNSET_SHADOW)[:3]
            else:
                st = {a: int(b, 16) for a, b in src.get('state') or [] if a.startswith('DB0A')}
                sc = src.get('costume_colors') or []
                cur = sc[min(costume, len(sc) - 1)] if sc else {}
                light = color(int(cur['light1'], 16) if 'light1' in cur else st.get('DB0A0000', 0xFFFFFFFF))[:3]
                amb = color(int(cur['light2'], 16) if 'light2' in cur else st.get('DB0A0018', 0x80808000))[:3]
        cc = e.get('costume_colors') or []
        if cc:                                    # the MObj's colors for this costume
            cur = cc[min(costume, len(cc) - 1)]
            prim = color(int(cur['prim'], 16)) if 'prim' in cur else prim
            env = color(int(cur['env'], 16)) if 'env' in cur else env
            light = color(int(cur['light1'], 16))[:3] if 'light1' in cur else light
            amb = color(int(cur['light2'], 16))[:3] if 'light2' in cur else amb
        shading = (fc, prim, env, bool(geom & 0x20000), light, amb)
        # translucent: the render mode's (cycle 2) blender weighs memory by 1 - alpha (XLU)
        rmode = next((int(b, 16) for a, b in e.get('state') or [] if a == 'E200001C'), None)
        blend = rmode is not None and (rmode >> 16) & 3 == 0
        pngs = e.get('costumes') or []
        if not pngs or not pngs[min(costume, len(pngs) - 1)]:
            if e.get('untextured'):               # its combiner takes the color (prim) itself
                return None, np.full(3, 255.0), None, blend, shading
            return None, np.array(e.get('color', [200, 200, 200, 255])[:3], float), None, blend, shading
        p = pngs[min(costume, len(pngs) - 1)]
        if p not in self.tex_cache:
            im = np.asarray(Image.open(os.path.join(self.dir, p)).convert('RGBA')).astype(float)
            # exports flipped upright to edit (manifest tex_flip_v): back to the game's rows
            self.tex_cache[p] = im[::-1] if self.man.get('tex_flip_v') else im
        return self.tex_cache[p], None, e.get('wrap'), blend, shading

    def tris(self, prefix, costume, override=None):
        out = []
        for m in self.gl['meshes']:
            if not m['name'].startswith(prefix):
                continue
            for pr in m['primitives']:
                P = self.acc(pr['attributes']['POSITION']).astype(float)
                NR = self.acc(pr['attributes']['NORMAL']).astype(float)
                VC = (self.acc(pr['attributes']['COLOR_0']).astype(float) if 'COLOR_0' in pr['attributes']
                      else np.ones((len(P), 4)))
                UV = self.acc(pr['attributes']['TEXCOORD_0']).astype(float)
                if self.man.get('tex_flip_v'):        # v = 1 - t / h: back to t / h
                    UV = np.column_stack([UV[:, 0], 1 - UV[:, 1]])
                e = self.man['materials'].get(self.mats[pr['material']], {})
                cull = next((int(b, 16) & 0x600 for a, b in e.get('state') or [] if a.startswith('D9')), 0x400)
                # render mode depth bits: Z compare 0x10, Z update 0x20 (no render mode: the game's, both)
                rmode = next((int(b, 16) for a, b in e.get('state') or [] if a == 'E200001C'), 0x30)
                zmode = rmode & 0x30
                lm = re.match(r'L(\d+)_', m['name'])
                if lm and int(lm.group(1)) != 1:      # stage layers 0, 2, 3: the game clears G_ZBUFFER
                    zmode = 0
                I = self.acc(pr['indices']).reshape(-1, 3)
                tex, col, wrap, blend, shading = self.texture(self.mats[pr['material']], costume)
                if override and self.mats[pr['material']] in override:
                    tex = override[self.mats[pr['material']]]
                for t in I:
                    out.append((P[t], UV[t], tex, col, wrap, blend, (NR[t], VC[t]), cull, shading, zmode,
                                int(lm.group(1)) if lm else None))
        return out


GAME_CC = (0xFC127E05, 0xFF17F3FF)            # the game's fighter combiner: texel x shade, then x env
OPAQUE_MODES = {0xC4112078}


def combine(cc, T, S, P, E):
    """N64 color combiner, 2-cycle: (a - b) * c + d per cycle, color and alpha.
    T: texel rgba (..., 4), S: shade rgb or rgba (..., 3 / 4); P, E: prim / env rgba (0..1).
    TEXEL1 is taken as TEXEL0, LOD fraction as 1 (texture LOD is off), noise as 0.5."""
    w0, w1 = cc
    sh = T.shape[:-1]
    one, zero = np.ones(sh + (1,)), np.zeros(sh + (1,))
    S4 = S if S.shape[-1] == 4 else np.concatenate([S, one], -1)     # (shade alpha: vertex alpha)
    P4, E4 = np.broadcast_to(P, sh + (4,)), np.broadcast_to(E, sh + (4,))
    fields = [((w0 >> 20) & 15, (w1 >> 28) & 15, (w0 >> 15) & 31, (w1 >> 15) & 7,
               (w0 >> 12) & 7, (w1 >> 12) & 7, (w0 >> 9) & 7, (w1 >> 9) & 7),
              ((w0 >> 5) & 15, (w1 >> 24) & 15, w0 & 31, (w1 >> 6) & 7,
               (w1 >> 21) & 7, (w1 >> 3) & 7, (w1 >> 18) & 7, w1 & 7)]
    comb = np.concatenate([np.zeros(sh + (3,)), one], -1)
    for a, b, c, d, aa, ab, ac, ad in fields:
        rgb = {0: comb[..., :3], 1: T[..., :3], 2: T[..., :3], 3: P4[..., :3], 4: S4[..., :3], 5: E4[..., :3]}
        al = {0: comb[..., 3:], 1: T[..., 3:], 2: T[..., 3:], 3: P4[..., 3:], 4: S4[..., 3:], 5: E4[..., 3:]}
        z3 = np.zeros(sh + (3,))
        A = rgb.get(a, np.full(sh + (3,), 1.0) if a == 6 else (np.full(sh + (3,), 0.5) if a == 7 else z3))
        B = rgb.get(b, z3)
        C = rgb.get(c) if c < 6 else {7: al[0], 8: al[1], 9: al[2], 10: al[3], 11: al[4], 12: al[5],
                                      13: one}.get(c, zero)
        D = rgb.get(d, np.full(sh + (3,), 1.0) if d == 6 else z3)
        AA, AB, AD = (al.get(x, one if x == 6 else zero) for x in (aa, ab, ad))
        AC = {0: one, 1: al[1], 2: al[2], 3: al[3], 4: al[4], 5: al[5]}.get(ac, zero)
        comb = np.clip(np.concatenate([(A - B) * C + D, (AA - AB) * AC + AD], -1), 0, 1)
    return comb


def wrap_coord(x, n, mode, clamp=None):
    if clamp:                     # the tile's clamp extent (in texture sizes), applied before the mask
        x = np.clip(x, 0, int(round(clamp * n)) - 1)
    if mode == 'clamp':
        return np.clip(x, 0, n - 1)
    if mode == 'mirror':
        x = np.mod(x, 2 * n)
        return np.where(x >= n, 2 * n - 1 - x, x)
    return np.mod(x, n)


STAGE_LAYER_PRIORITY = {0: 4, 1: 6, 2: 13, 3: 17}


def game_camera(view, tris=None):
    """The game camera (as build_blend.py's 'Game Camera'; gmcamera.c): 38 degrees vertical
    field of view, 320 x 240, tilted down by the stage's light_angle z (radians), framing the
    stage's camera bounds (else the model). -> dict(eye, at, fovy) in game units."""
    tilt = -float((view.get('light_angle') or [0, 0, -0.17453294])[2])
    if view.get('camera_bounds'):
        top, bottom, right, left = view['camera_bounds']
        cx, cy, half_w, half_h = (left + right) / 2, (top + bottom) / 2, (right - left) / 2, (top - bottom) / 2
    else:
        p = np.concatenate([t[0] for t in tris]) if tris else np.zeros((1, 3))
        cx, cy = (p[:, 0].min() + p[:, 0].max()) / 2, (p[:, 1].min() + p[:, 1].max()) / 2
        half_w = max(1.0, np.ptp(p[:, 0]) / 2 * 1.15)
        half_h = max(1.0, np.ptp(p[:, 1]) / 2 * 1.15)
    t = np.tan(np.radians(19.0))
    dist = max(half_h / t, half_w / (t * 320 / 240))
    eye = np.array([cx, cy + dist * np.sin(tilt), dist * np.cos(tilt)])
    return dict(eye=eye, at=np.array([cx, cy, 0.0]), fovy=38.0, near=128.0)


def look_at(eye, at):
    """Rows: camera right, up, back (the camera looks along its -z, like the orthographic views)."""
    back = eye - at
    back = back / np.linalg.norm(back)
    right = np.cross([0.0, 1.0, 0.0], back)
    right = right / np.linalg.norm(right)
    return np.array([right, np.cross(back, right), back])


def clip_near(q, attrs, near):
    """Clip a camera-space triangle to z <= -near (Sutherland-Hodgman) -> [(q, attrs)] triangles;
    attrs: per-vertex arrays (uv, normal, color) interpolated along."""
    inside = q[:, 2] <= -near
    if inside.all():
        return [(q, attrs)]
    if not inside.any():
        return []
    poly = []
    for i in range(3):
        j = (i + 1) % 3
        if inside[i]:
            poly.append((q[i], [a[i] for a in attrs]))
        if inside[i] != inside[j]:
            f = (-near - q[i, 2]) / (q[j, 2] - q[i, 2])
            poly.append((q[i] + f * (q[j] - q[i]), [a[i] + f * (a[j] - a[i]) for a in attrs]))
    out = []
    for k in range(1, len(poly) - 1):
        vs = (poly[0], poly[k], poly[k + 1])
        out.append((np.array([v[0] for v in vs]), [np.array([v[1][n] for v in vs]) for n in range(len(attrs))]))
    return out


def render(tris, yaw, H, bounds=None, pitch=0.0, cam=None):
    """Orthographic render looking along -z after rotating by yaw around y
    (and pitch around x: pi/2 = looking straight down). With cam (game_camera()): a
    perspective render from that camera, 4:3 (H tall), perspective-correct."""
    if cam is not None:
        rot = look_at(cam['eye'], cam['at'])
        W = H * 4 // 3
        focal = (H / 2) / np.tan(np.radians(cam['fovy']) / 2)
        lo = hi = scale = None
    else:
        c, s = np.cos(yaw), np.sin(yaw)
        rot = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
        cp, sp = np.cos(pitch), np.sin(pitch)
        rot = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]]) @ rot
        if bounds is None:
            allp = np.concatenate([t[0] for t in tris]) @ rot.T
            lo, hi = allp.min(0), allp.max(0)
        else:
            lo, hi = bounds
        span = max(hi[1] - lo[1], hi[0] - lo[0], 1e-6)
        scale = (H - 16) / span
        W = int((hi[0] - lo[0]) * scale) + 16
    origin = cam['eye'] if cam is not None else np.zeros(3)
    img = np.full((H, W, 3), 58.0)
    zb = np.full((H, W), -1e9)
    if all(t[9] == 0x30 for t in tris):
        # opaque first, then blended surfaces back to front (alpha blended, no depth write)
        opaque = [t for t in tris if not t[5]]
        blended = sorted((t for t in tris if t[5]), key=lambda t: ((t[0] - origin) @ rot.T)[:, 2].mean())
        order = opaque + blended
    else:
        # some surfaces aren't depth tested (stage backgrounds: painted in display-list
        # order): draw everything in the game's order, depth test / write as each says.
        # Stage layers draw by priority (grdisplay.c): 0 (4, background), 1 (6, depth-
        # tested, with the fighters), 2 (13) and 3 (17) over everything
        order = sorted(tris, key=lambda t: STAGE_LAYER_PRIORITY.get(t[10], 0)) if len(tris[0]) > 10 else tris
    for P, UV0, tex, col, wrap, blend, NR0, cull, shading, zmode, _layer in order:
        q0 = (P - origin) @ rot.T
        n = np.cross(q0[1] - q0[0], q0[2] - q0[0])
        ln = np.linalg.norm(n)
        if ln == 0:
            continue
        # counter-clockwise toward the viewer (perspective: toward the eye, at the origin)
        facing = (n @ -q0[0] > 0) if cam is not None else n[2] > 0
        if (cull & 0x400 and not facing) or (cull & 0x200 and facing):
            continue
        parts = (clip_near(q0, [UV0, NR0[0], NR0[1]], cam['near']) if cam is not None
                 else [(q0, [UV0, NR0[0], NR0[1]])])
        for q, (UV, nrm, vcol) in parts:
            raster(img, zb, q, UV, nrm, vcol, tex, col, wrap, blend, shading, zmode, rot,
                   W, H, lo, hi, scale, focal if cam is not None else None)
    return Image.fromarray(img.clip(0, 255).astype(np.uint8))


def raster(img, zb, q, UV, nrm, vcol, tex, col, wrap, blend, shading, zmode, rot, W, H, lo, hi, scale, focal):
    """One camera-space triangle into img / zb (orthographic, or perspective with focal)."""
    # per-vertex lighting from the model's normals (light fixed to the camera), interpolated
    if shading[3]:                            # lit: the material's (or model's) light colors
        nv = nrm @ rot.T
        vshade = shading[5][None, :] + shading[4][None, :] * np.clip(nv @ LIGHT, 0, None)[:, None]
    else:                                     # unlit: vertex colors
        c = vcol[:, :3]                       # linear in the glTF: back to the game's (sRGB) values
        vshade = np.where(c <= 0.0031308, c * 12.92, 1.055 * np.clip(c, 0, 1) ** (1 / 2.4) - 0.055)
    # shade alpha: the vertex alpha (unlit; glTF alpha is linear), 1 when lit
    va = vcol[:, 3:4] if not shading[3] and vcol.shape[1] > 3 else np.ones((3, 1))
    vshade = np.concatenate([vshade, va], 1)
    if focal:
        w = 1.0 / -q[:, 2]                    # 1 / depth: larger is closer, linear on screen
        x = W / 2 + focal * q[:, 0] * w
        y = H / 2 - focal * q[:, 1] * w
    else:
        w = np.ones(3)
        x = (q[:, 0] - lo[0]) * scale + 8
        y = (hi[1] - q[:, 1]) * scale + 8
    x0, x1 = int(max(0, np.floor(x.min()))), int(min(W - 1, np.ceil(x.max())))
    y0, y1 = int(max(0, np.floor(y.min()))), int(min(H - 1, np.ceil(y.max())))
    if x0 > x1 or y0 > y1:
        return
    d = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
    if abs(d) < 1e-9:
        return
    xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
    a = ((y[1] - y[2]) * (xs - x[2]) + (x[2] - x[1]) * (ys - y[2])) / d
    b = ((y[2] - y[0]) * (xs - x[2]) + (x[0] - x[2]) * (ys - y[2])) / d
    cc = 1 - a - b
    inside = (a >= 0) & (b >= 0) & (cc >= 0)
    if not inside.any():
        return
    if focal:
        z = a * w[0] + b * w[1] + cc * w[2]   # 1 / depth (interpolates linearly on screen)
        a, b = a * w[0] / z, b * w[1] / z     # perspective-correct weights
        cc = 1 - a - b
    else:
        z = a * q[0, 2] + b * q[1, 2] + cc * q[2, 2]
    shade = np.minimum(a[..., None] * vshade[0] + b[..., None] * vshade[1] + cc[..., None] * vshade[2], 1.0)
    sub = zb[y0:y1 + 1, x0:x1 + 1]
    m = inside & (z > sub) if zmode & 0x10 else inside
    if tex is not None:
        th, tw = tex.shape[:2]
        u = (a * UV[0, 0] + b * UV[1, 0] + cc * UV[2, 0]) * tw
        v = (a * UV[0, 1] + b * UV[1, 1] + cc * UV[2, 1]) * th
        ws, wt = (wrap or {}).get('s', 'repeat'), (wrap or {}).get('t', 'repeat')
        tx = wrap_coord(np.floor(u).astype(int), tw, ws, (wrap or {}).get('clamp_s'))
        ty = wrap_coord(np.floor(v).astype(int), th, wt, (wrap or {}).get('clamp_t'))
        texel = tex[ty, tx] / 255
    else:
        texel = np.concatenate([np.broadcast_to(col / 255, xs.shape + (3,)), np.ones(xs.shape + (1,))], -1)
    # the material's color combiner (two cycles), with its prim / env colors
    out = combine(shading[0], texel, shade, shading[1], shading[2])
    px, alpha = out[..., :3] * 255, out[..., 3]
    if not blend:
        m = m & (alpha >= 0.5)
    region = img[y0:y1 + 1, x0:x1 + 1]
    if blend:
        a = alpha[m][:, None]
        region[m] = px[m] * a + region[m] * (1 - a)
    else:
        region[m] = px[m]
        if zmode & 0x20:                      # Z update
            sub[m] = z[m]


def label(im, text):
    ImageDraw.Draw(im).text((4, 3), text, fill=(255, 230, 0))
    return im


def hstack(ims, pad=6, bg=(18, 18, 18)):
    W = sum(i.width for i in ims) + pad * (len(ims) + 1)
    H = max(i.height for i in ims) + 2 * pad
    out = Image.new('RGB', (W, H), bg)
    x = pad
    for i in ims:
        out.paste(i, (x, pad))
        x += i.width + pad
    return out


def vstack(ims, bg=(0, 0, 0)):
    W = max(i.width for i in ims)
    out = Image.new('RGB', (W, sum(i.height for i in ims)), bg)
    y = 0
    for i in ims:
        out.paste(i, (0, y))
        y += i.height
    return out


VIEWS = [(0.0, 0.0, 'front'), (np.pi / 2, 0.0, 'left'), (np.pi, 0.0, 'back'), (-np.pi / 2, 0.0, 'right'),
         (0.0, np.pi / 2, 'top'), (0.0, -np.pi / 2, 'bottom')]


def rotation(yaw, pitch):
    c, s = np.cos(yaw), np.sin(yaw)
    cp, sp = np.cos(pitch), np.sin(pitch)
    return np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]]) @ np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def bounds_of(tris, yaw, pitch):
    p = np.concatenate([t[0] for t in tris]) @ rotation(yaw, pitch).T
    return p.min(0), p.max(0)


def view_row(tris, size, title, frame=None):
    """One row: the six views of tris (framed on `frame` tris, default themselves)."""
    frame = frame or tris
    return hstack([label(render(tris, y, size, bounds_of(frame, y, p), pitch=p), f'{title} {n}')
                   for y, p, n in VIEWS])


def header(text, width):
    im = Image.new('RGB', (width, 18), (18, 18, 18))
    ImageDraw.Draw(im).text((6, 3), text, fill=(255, 230, 0))
    return im


def costume_varies(md, prefix):
    """Do the materials of these meshes look different in some costume?"""
    for m in md.gl['meshes']:
        if not m['name'].startswith(prefix):
            continue
        for pr in m['primitives']:
            e = md.man['materials'].get(md.mats[pr['material']], {})
            cm = e.get('costume_map') or []
            if len({tuple(x) for x in cm}) > 1:
                return True
    return False


def stage_sheet(md, size):
    """Stages: the whole stage (every layer, in the game's drawing order) from the front,
    left, back, right, top and bottom."""
    return vstack([header('stage (all layers)', 6 * (size + 6)), view_row(md.tris('L', 0), size, 'stage')])


def camera_sheet(md, height=480):
    """Stages: the whole stage through the game camera (game_camera(): the stage's camera
    bounds and tilt; the Blender export's 'Game Camera'), 4:3."""
    tris = md.tris('L', 0)
    if not tris:
        return None
    cam = game_camera(md.man.get('stage_view') or {}, tris)
    return label(render(tris, 0.0, height, cam=cam), 'game camera')


def layers_sheet(md, size):
    """Stages: each geometry layer alone (the six views)."""
    layers = sorted({m['name'].split('_')[0] for m in md.gl['meshes'] if m['name'].startswith('L')})
    rows = []
    for name in layers:
        tris = md.tris(f'{name}_', 0)
        if tris:
            rows += [header(f'layer {name[1:]}', 6 * (size + 6)), view_row(tris, size, name)]
    return vstack(rows) if rows else None


def body_sheet(md, size):
    n = md.man['costumes']
    body0 = md.tris('hi_', 0)
    rows = [view_row(md.tris('hi_', c), size, f'costume {c}', body0) for c in range(n)]
    return vstack(rows)


def parts_sheet(md, size):
    rows = []
    for p in md.man.get('model_parts', []):
        if p['detail'] != 'hi':
            continue
        t0 = md.tris(p['object'], 0)
        if not t0:
            continue
        costumes = range(md.man['costumes']) if costume_varies(md, p['object']) else [0]
        title = f"joint {p['joint']} part {p['variant']}"
        rows.append(header(f"{title} ({p['object']})" + ('' if len(costumes) > 1 else ': same in every costume'),
                           6 * (size + 6)))
        rows += [view_row(md.tris(p['object'], c), size, f'c{c}', t0) for c in costumes]
    return vstack(rows) if rows else None


def skeleton_sheet(md, size):
    rows = []
    for sid in sorted({s['id'] for s in md.man.get('skeletons', [])}):
        t = md.tris(f'skel{sid}_', 0)
        if t:
            rows += [header(f'electric skeleton {sid}', 6 * (size + 6)), view_row(t, size, f'skel {sid}')]
    return vstack(rows) if rows else None


def expressions_sheet(md, size):
    """Every image of every material with several (facial expressions, alternate
    textures), on the model: the meshes using that material, from the front."""
    rows = []
    for name, e in md.man['materials'].items():
        imgs = e.get('images') or []
        if len([x for x in imgs if x]) < 2:
            continue
        users = [m['name'] for m in md.gl['meshes'] if m['name'].startswith(('hi_', 'L'))
                 and any(md.mats[pr['material']] == name for pr in m['primitives'])]
        if not users:
            continue
        frame = [t for u in users for t in md.tris(u, 0)]
        tiles = []
        for i, rel in enumerate(imgs):
            if not rel:                               # an empty slot (expression numbers it skips)
                continue
            tex = np.asarray(Image.open(os.path.join(md.dir, rel)).convert('RGBA')).astype(float)
            tex = tex[::-1] if md.man.get('tex_flip_v') else tex
            tris = [t for u in users for t in md.tris(u, 0, override={name: tex})]
            tiles.append(label(render(tris, 0.0, size, bounds_of(frame, 0.0, 0.0)), f'{i}'))
        per = max(1, (6 * (size + 6)) // (tiles[0].width + 6))
        rows.append(header(f'{name}: {len([x for x in imgs if x])} images on {", ".join(users)} (costume 0 palette)',
                           6 * (size + 6)))
        rows += [hstack(tiles[k:k + per]) for k in range(0, len(tiles), per)]
    return vstack(rows) if rows else None


def sheets(folder, size=200):
    """{name: image} for every sheet that has something to show."""
    md = Model(folder)
    if (md.man.get('object') or {}).get('kind') == 'stage':
        out = {'stage': stage_sheet(md, size * 2), 'camera': camera_sheet(md, max(240, size * 12 // 5)),
               'layers': layers_sheet(md, size),
               'variants': expressions_sheet(md, size)}
        return {k: v for k, v in out.items() if v is not None}
    if md.man.get('object'):      # items / projectiles: model parts (sprite frames), alternate images
        out = {'body': body_sheet(md, size), 'parts': parts_sheet(md, size // 2 + 30),
               'variants': expressions_sheet(md, size)}
        return {k: v for k, v in out.items() if v is not None}
    out = {'body': body_sheet(md, size), 'expressions': expressions_sheet(md, size // 2 + 30),
           'parts': parts_sheet(md, size // 2 + 30), 'skeleton': skeleton_sheet(md, size)}
    return {k: v for k, v in out.items() if v is not None}


def save_sheets(folder, out_dir=None, size=200):
    out_dir = out_dir or os.path.join(folder, 'previews')
    os.makedirs(out_dir, exist_ok=True)
    paths = []
    for k, im in sheets(folder, size).items():
        paths.append(os.path.join(out_dir, f'{k}.png'))
        im.save(paths[-1])
    return paths


def sheet(folder, size=200):
    """Everything in one image (body, expressions, parts, skeleton)."""
    return vstack(list(sheets(folder, size).values()))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('folder')
    ap.add_argument('--out', help='output folder (default EXPORT_DIR/previews)')
    ap.add_argument('--size', type=int, default=200)
    a = ap.parse_args()
    for p in save_sheets(a.folder, a.out, a.size):
        print('wrote', p)


if __name__ == '__main__':
    main()
