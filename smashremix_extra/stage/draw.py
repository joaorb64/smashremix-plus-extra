"""
Draw a top-down diagram of a stage's layout - collision lines coloured by
yakumono group, blast zones, camera bounds, and map objects (player starts,
item spawns, ...). Pure inspection; reads stage.bin + header.bin, writes a PNG.

    from smashremix_extra.stage import draw
    draw.render_files("stage.bin", "header.bin", "out.png",
                      chain_head=0x5E4C, groupdata_off=0x14)
"""
from __future__ import annotations

import math
from io import BytesIO

from PIL import Image, ImageDraw, ImageFont

from smashremix_extra import cache
from smashremix_extra.stage import collision, ground

# Cached renders are only reusable while the drawing/decoding code is unchanged.
_PREVIEW_FINGERPRINT = cache.fingerprint(
    __file__, collision.__file__, ground.__file__)

# one distinct colour per yakumono group id (1..)
_GROUP_COLORS = [
    (232, 68, 68), (68, 160, 232), (96, 200, 96), (232, 176, 64),
    (176, 112, 232), (64, 208, 200), (232, 120, 176), (150, 150, 150),
    (200, 200, 80), (120, 90, 60), (90, 200, 140), (200, 140, 200),
]
_BG = (24, 26, 30)
_GRID = (44, 47, 52)
_BLAST = (220, 60, 60)
_CAMERA = (210, 190, 70)
_TEXT = (210, 213, 218)
_MAPOBJ = (255, 255, 255)
_PORT_COLORS = [(235, 70, 70), (70, 130, 240), (240, 205, 60), (80, 205, 90)]
_MAPOBJ_NAMES = {
    0x04: "item spawn", 0x05: "scale L", 0x06: "scale R", 0x07: "pakkun L",
    0x08: "pakkun R", 0x09: "power block", 0x0A: "pipe L", 0x0B: "pipe R",
    0x0C: "acid", 0x0D: "twister", 0x0E: "monster", 0x13: "bumper",
    0x14: "pipe wall", 0x20: "rebirth platform", 0x21: "1P player",
    0x29: "taru bomb", 0x2B: "enemy team", 0x2C: "challenger",
}


def _mapobj_style(k):
    """(label, shape, colour, filled) for a map-object kind."""
    if 0x00 <= k <= 0x03:
        return f"P{k + 1} start", "circle", _PORT_COLORS[k], True
    if k == 0x04:
        return "item spawn", "diamond", (255, 150, 40), True
    if k == 0x20:
        return "rebirth platform", "plat", (120, 225, 235), True
    if 0x18 <= k <= 0x1F:
        n = k - 0x18
        return f"demo P{n + 1}", "circle", _PORT_COLORS[n % 4], False
    if 0x15 <= k <= 0x17:
        return f"movie player {k - 0x14}", "square", (200, 200, 200), False
    if k == 0x21:
        return "1P player", "star", (80, 205, 90), True
    if 0x22 <= k <= 0x24:
        return f"1P ally {k - 0x21}", "square", (70, 130, 240), True
    if 0x25 <= k <= 0x28:
        return f"1P enemy {k - 0x24}", "tri_down", (235, 70, 70), True
    if k == 0x2B:
        return "1P enemy team", "tri_down", (235, 120, 60), False
    if k == 0x2C:
        return "challenger", "star", (240, 205, 60), True
    if k == 0x29:
        return "taru bomb", "square", (190, 120, 60), True
    if k in _MAPOBJ_NAMES:                       # stage hazards
        return _MAPOBJ_NAMES[k], "tri_up", (225, 90, 220), True
    return f"kind 0x{k:02X}", "cross", (170, 170, 170), False


def _draw_mapobj(dr, sx, sy, shape, color, filled, r=5):
    fill = color if filled else None
    kw = dict(fill=fill, outline=(255, 255, 255) if filled else color)
    if shape == "circle":
        dr.ellipse([sx - r, sy - r, sx + r, sy + r], width=2, **kw)
    elif shape == "square":
        dr.rectangle([sx - r, sy - r, sx + r, sy + r], width=2, **kw)
    elif shape == "diamond":
        dr.polygon([(sx, sy - r - 1), (sx + r + 1, sy), (sx, sy + r + 1),
                    (sx - r - 1, sy)], **kw)
    elif shape == "plat":
        dr.polygon([(sx - r - 4, sy + 3), (sx + r + 4, sy + 3),
                    (sx + r, sy - 3), (sx - r, sy - 3)], **kw)
    elif shape == "tri_up":
        dr.polygon([(sx, sy - r - 1), (sx + r, sy + r - 2),
                    (sx - r, sy + r - 2)], **kw)
    elif shape == "tri_down":
        dr.polygon([(sx, sy + r + 1), (sx + r, sy - r + 2),
                    (sx - r, sy - r + 2)], **kw)
    elif shape == "star":
        pts = []
        for i in range(10):
            a = -math.pi / 2 + i * math.pi / 5
            rr = (r + 2) if i % 2 == 0 else (r + 2) * 0.45
            pts.append((sx + rr * math.cos(a), sy + rr * math.sin(a)))
        dr.polygon(pts, **kw)
    else:                                         # cross (unknown kind)
        dr.line([(sx - r, sy - r), (sx + r, sy + r)], fill=color, width=3)
        dr.line([(sx - r, sy + r), (sx + r, sy - r)], fill=color, width=3)


def _font(sz=12):
    try:
        return ImageFont.truetype("DejaVuSans.ttf", sz)
    except OSError:
        return ImageFont.load_default()


# Draw a translucent slab to tell different collision lines apart
_SLAB_SIDE = {"floor": (0, 1), "ceil": (0, -1),
              "lwall": (1, 0), "rwall": (-1, 0)}
_SLAB_DEPTH = 10
_SLAB_ALPHA = 105


def _slab_quad(ax, ay, bx, by, tname):
    """The 4 screen points of the mass-side slab for a segment, or None."""
    side = _SLAB_SIDE.get(tname)
    if side is None:
        return None
    dx, dy = bx - ax, by - ay
    L = math.hypot(dx, dy) or 1.0
    # unit normal, flipped to point at the body side
    nx, ny = -dy / L, dx / L
    if nx * side[0] + ny * side[1] < 0:
        nx, ny = -nx, -ny
    ox, oy = nx * _SLAB_DEPTH, ny * _SLAB_DEPTH
    return [(ax, ay), (bx, by), (bx + ox, by + oy), (ax + ox, ay + oy)]


def _floor_segments(geo):
    """yid -> [((ax,ay),(bx,by)), ...] for every floor segment."""
    out: dict = {}
    for yid, tname, _ln, pts in geo.iter_lines():
        if tname != "floor":
            continue
        segs = out.setdefault(yid, [])
        for a, b in zip(pts, pts[1:]):
            segs.append(((a[0], a[1]), (b[0], b[1])))
    return out


def _floor_continues_both_sides(segs, x, y):
    """True if a floor in the same group runs past (x, y) to both its left
    and its right - i.e. an interior polyline joint or a floor-floor seam,
    where we don't want to draw a ledge grab indicator."""
    left = right = False
    for (ax, ay), (bx, by) in segs:
        if (ax, ay) == (x, y):
            ox = bx
        elif (bx, by) == (x, y):
            ox = ax
        else:
            continue
        if ox < x:
            left = True
        elif ox > x:
            right = True
    return left and right


def render(stage_bytes, header_bytes, *, chain_head=None, groupdata_off=0x14,
           width=2000, margin=90, only_group=None, objects="all"):
    """objects: "all" (default), "none" (collision only) or "only" (map objects
    only, no collision lines). only_group: if set, draw collision lines for just that yakumono id (the
    view bounds, grid, blast/camera boxes and map objects are unchanged, so a
    set of per-group images all share the same framing)."""
    geo = collision.decode(stage_bytes, chain_head)
    gd = ground.read(header_bytes, groupdata_off)

    # View = blast zone (grown) + camera bounds + map objects, then collision
    # vertices that fall within ~1.6x of that (keeps huge blast-corner diagonals
    # from blowing up the scale - they just clip at the canvas edge).
    xs, ys = [], []
    for b in (gd["blast_zones"], gd["camera_bounds"]):
        xs += [b["left"], b["right"]]
        ys += [b["bottom"], b["top"]]
    for _k, x, y in geo.mapobjs:
        xs.append(x)
        ys.append(y)
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    hw = (max(xs) - min(xs)) * 0.8 + 500
    hh = (max(ys) - min(ys)) * 0.8 + 500
    for _yid, _tn, _ln, pts in geo.iter_lines():
        for x, y, _f in pts:
            if abs(x - cx) <= hw and abs(y - cy) <= hh:
                xs.append(x)
                ys.append(y)
    minx, maxx, miny, maxy = min(xs), max(xs), min(ys), max(ys)

    span_x = max(maxx - minx, 1)
    span_y = max(maxy - miny, 1)
    scale = (width - 2 * margin) / span_x
    height = max(int(span_y * scale + 2 * margin), 400)

    def px(x, y):
        return (margin + (x - minx) * scale,
                height - margin - (y - miny) * scale)   # flip: game Y is up

    img = Image.new("RGB", (width, height), _BG)
    dr = ImageDraw.Draw(img)
    f, fs = _font(17), _font(14)

    # grid at 0 and every 1000 units
    for gx in range(int(minx // 1000) * 1000, int(maxx) + 1000, 1000):
        x0, _ = px(gx, 0)
        dr.line([(x0, 0), (x0, height)], fill=_GRID)
    for gy in range(int(miny // 1000) * 1000, int(maxy) + 1000, 1000):
        _, y0 = px(0, gy)
        dr.line([(0, y0), (width, y0)], fill=_GRID)
    ox, oy = px(0, 0)
    dr.line([(ox, 0), (ox, height)], fill=(70, 74, 80))
    dr.line([(0, oy), (width, oy)], fill=(70, 74, 80))

    def rect(b, color, dash, tag):
        x0, y0 = px(b["left"], b["top"])
        x1, y1 = px(b["right"], b["bottom"])
        step = 14 if dash else 0
        if step:
            for a, c in ((x0, x1), ):
                for xx in range(int(a), int(c), step):
                    dr.line([(xx, y0), (min(xx + step / 2, c), y0)], fill=color)
                    dr.line([(xx, y1), (min(xx + step / 2, c), y1)], fill=color)
            for a, c in ((y0, y1) if y0 < y1 else (y1, y0), ):
                for yy in range(int(a), int(c), step):
                    dr.line([(x0, yy), (x0, min(yy + step / 2, c))], fill=color)
                    dr.line([(x1, yy), (x1, min(yy + step / 2, c))], fill=color)
        else:
            dr.rectangle([x0, y0, x1, y1], outline=color)
        ymin, ymax = min(y0, y1), max(y0, y1)
        th = 15
        # tag centred just above the top edge
        tw = dr.textlength(tag, font=fs)
        dr.text(((x0 + x1) / 2 - tw / 2, ymin - th - 5),
                tag, fill=color, font=fs)
        # corner coordinates, just outside each corner
        for cx, cy, sx, sy in ((b["left"], b["top"], x0, ymin),
                               (b["right"], b["top"], x1, ymin),
                               (b["left"], b["bottom"], x0, ymax),
                               (b["right"], b["bottom"], x1, ymax)):
            t = f"{cx}, {cy}"
            w = dr.textlength(t, font=fs)
            dx = -w - 4 if sx <= (x0 + x1) / 2 else 4
            dy = -th - 3 if sy <= (ymin + ymax) / 2 else 3
            dr.text((sx + dx, sy + dy), t, fill=color, font=fs)

    rect(gd["camera_bounds"], _CAMERA, False, "camera")
    rect(gd["blast_zones"], _BLAST, False, "blast zone")

    # collision lines
    ftiny = _font(11)
    labeled = set()   # screen positions already given an x,y label
    floor_segs = _floor_segments(geo)
    lines = [(yid, tn, ln, pts) for yid, tn, ln, pts in geo.iter_lines()
             if (only_group is None or yid == only_group) and objects != "only"]

    # pass 1: translucent mass-side slabs on their own RGBA layer, composited
    # under the strokes so the outline stays crisp.
    slab = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sdr = ImageDraw.Draw(slab)
    for yid, tname, _ln, pts in lines:
        color = _GROUP_COLORS[(yid - 1) % len(_GROUP_COLORS)]
        scr = [px(x, y) for x, y, _f in pts]
        for (ax, ay), (bx, by) in zip(scr, scr[1:]):
            quad = _slab_quad(ax, ay, bx, by, tname)
            if quad:
                sdr.polygon(quad, fill=color + (_SLAB_ALPHA,))
    img = Image.alpha_composite(img.convert("RGBA"), slab).convert("RGB")
    dr = ImageDraw.Draw(img)

    # pass 2: strokes, vertices, labels
    for yid, tname, line_id, pts in lines:
        color = _GROUP_COLORS[(yid - 1) % len(_GROUP_COLORS)]
        scr = [px(x, y) for x, y, _f in pts]
        w = 3 if tname in ("rwall", "lwall") else 2
        # One pass per segment. The engine reads the drop-through / ledge /
        # material bits from the FIRST vertex of whichever segment you are
        # above (mpCollisionGetFCCommon), so a polyline can be solid on one
        # span and drop-through on the next - render each span on its own.
        for i, ((ax, ay), (bx, by)) in enumerate(zip(scr, scr[1:])):
            seg_flags = pts[i][2]
            if seg_flags & 0x4000:                       # drop-through: dashed
                seg_len = math.hypot(bx - ax, by - ay)
                n = max(int(seg_len / 9), 1)             # ~6px dash, ~3px gap
                for k in range(n):
                    if k % 3 == 2:                       # skip 1 in 3
                        continue
                    dr.line([(ax + (bx - ax) * k / n, ay + (by - ay) * k / n),
                             (ax + (bx - ax) * (k + 1) / n,
                              ay + (by - ay) * (k + 1) / n)], fill=color, width=w)
            else:
                dr.line([(ax, ay), (bx, by)], fill=color, width=w)
        for idx, ((sx, sy), (x, y, pf)) in enumerate(zip(scr, pts)):
            dr.ellipse([sx - 4, sy - 4, sx + 4, sy + 4], fill=color)
            # grab-able ledge: only ring a vertex where the floor actually
            # ENDS - an interior joint / floor-floor seam still carries the
            # 0x8000 bit but you stand on it, you don't hang off it. The bit
            # lives on a segment (its first vertex), so a line's far end has
            # a 0 flag word of its own - check the incident segment too.
            seg_ledge = (pf & 0x8000) or (idx and pts[idx - 1][2] & 0x8000)
            if (seg_ledge and tname == "floor"
                    and not _floor_continues_both_sides(
                        floor_segs.get(yid, []), x, y)):
                dr.ellipse([sx - 10, sy - 10, sx + 10, sy + 10],
                           outline=color, width=3)
            key = (round(sx), round(sy))
            if key in labeled:
                continue
            labeled.add(key)
            # offset the label away from the rest of the line: a point that is
            # the left/upper end of its line gets its text on the left/above,
            # etc.; centred when the two ends line up on that axis.
            ox2, oy2 = scr[idx - 1] if idx else scr[idx + 1]
            txt = f"{x}, {y}"
            tw, th, pad = dr.textlength(txt, font=ftiny), 12, 6
            dx = (pad if sx > ox2 + 1 else -tw -
                  pad if sx < ox2 - 1 else -tw / 2)
            dy = (-th - pad if sy < oy2 - 1 else pad if sy > oy2 + 1 else -th / 2)
            dr.text((sx + dx, sy + dy), txt, fill=_TEXT, font=ftiny)
        # line id at the midpoint of the middle segment
        i = max(len(scr) // 2 - 1, 0)
        mx = (scr[i][0] + scr[i + 1][0]) / 2 if len(scr) > 1 else scr[0][0]
        my = (scr[i][1] + scr[i + 1][1]) / 2 if len(scr) > 1 else scr[0][1]
        dr.text((mx + 3, my - 12), f"L{line_id} g{yid}", fill=color, font=fs)

    # map objects: one icon shape + colour per kind (player starts take the
    # port colour), every kind named
    seen = {}
    for k, x, y in (geo.mapobjs if objects != "none" else ()):
        sx, sy = px(x, y)
        label, shape, color, filled = _mapobj_style(k)
        _draw_mapobj(dr, sx, sy, shape, color, filled)
        short = {0x04: "item", 0x20: "rebirth"}.get(k, label)
        tw = dr.textlength(short, font=fs)
        if k in (0x04, 0x20):                     # item / rebirth: string above
            tx, ty = sx - tw / 2, sy - 26
        elif 0x18 <= k <= 0x1F:                   # demo: string on the left
            tx, ty = sx - 10 - tw, sy - 8
        else:                                     # players & the rest: right
            tx, ty = sx + 10, sy - 8
        dr.text((tx, ty), short, fill=color, font=fs,
                stroke_width=2, stroke_fill=_BG)   # halo for overlaps
        # crosshair on the exact point, over the icon
        dr.line([(sx - 3, sy), (sx + 3, sy)], fill=(0, 0, 0), width=3)
        dr.line([(sx, sy - 3), (sx, sy + 3)], fill=(0, 0, 0), width=3)
        dr.line([(sx - 2, sy), (sx + 2, sy)], fill=(255, 255, 255), width=1)
        dr.line([(sx, sy - 2), (sx, sy + 2)], fill=(255, 255, 255), width=1)
        seen.setdefault(k, (label, shape, color, filled))

    # legend
    ly = 12
    head = ("map objects only" if objects == "only" else
            f"group {only_group} only" if only_group is not None
            else f"{geo.group_count} groups")
    dr.text((12, ly), f"{head}   "
            f"light {gd['light_angle'][0]:.0f},{gd['light_angle'][1]:.0f}   "
            f"1000u grid", fill=_TEXT, font=f)
    for yid in sorted({y for y, *_ in geo.groups}):
        if objects == "only" or (only_group is not None and yid != only_group):
            continue
        ly += 16
        c = _GROUP_COLORS[(yid - 1) % len(_GROUP_COLORS)]
        dr.line([(12, ly + 6), (30, ly + 6)], fill=c, width=3)
        dr.text((36, ly), f"group {yid}", fill=c, font=fs)
    for k in sorted(seen):
        label, shape, color, filled = seen[k]
        ly += 18
        _draw_mapobj(dr, 21, ly + 7, shape, color, filled)
        dr.text((36, ly), label, fill=color, font=fs)
    if objects != "only":
        ly += 20
        dr.text((12, ly), "shaded slab = solid-body side   dashed = "
                "drop-through span   ring = grab-able ledge",
                fill=_TEXT, font=fs)
    return img


def _render_png(stage_bytes, header_bytes, **kwargs):
    """PNG bytes for `render(...)`, served from the build cache when possible."""
    cacheable = cache.enabled()
    key = None
    if cacheable:
        key = cache.digest(
            "stage-preview", _PREVIEW_FINGERPRINT, stage_bytes, header_bytes,
            kwargs.get("chain_head"), kwargs.get("groupdata_off"),
            kwargs.get("only_group"), kwargs.get("objects", "all"),
            kwargs.get("width", 2000),
            kwargs.get("margin", 90))
        data = cache.get("stage-preview", key)
        if data is not None:
            return data

    buf = BytesIO()
    render(stage_bytes, header_bytes, **kwargs).save(buf, format="PNG")
    data = buf.getvalue()
    if key is not None:
        cache.put("stage-preview", key, data)
    return data


def render_files(stage_path, header_path, out_path, *,
                 chain_head=None, groupdata_off=0x14, only_group=None):
    data = _render_png(open(stage_path, "rb").read(),
                       open(header_path, "rb").read(),
                       chain_head=chain_head, groupdata_off=groupdata_off,
                       only_group=only_group)
    with open(out_path, "wb") as f:
        f.write(data)
    return out_path


def render_group_set(stage_path, header_path, out_path, *,
                     chain_head=None, groupdata_off=0x14):
    """Write `out_path` (all groups), `<stem>_noobjects` (collision only),
    `<stem>_objects` (map objects only), plus one `<stem>_groupN.<ext>` per group.
    Returns the list of paths written."""
    import os

    sb = open(stage_path, "rb").read()
    hb = open(header_path, "rb").read()
    kw = dict(chain_head=chain_head, groupdata_off=groupdata_off)

    with open(out_path, "wb") as f:
        f.write(_render_png(sb, hb, **kw))
    written = [out_path]

    stem, ext = os.path.splitext(out_path)
    for mode, suffix in (("none", "noobjects"), ("only", "objects")):
        p = f"{stem}_{suffix}{ext}"
        with open(p, "wb") as f:
            f.write(_render_png(sb, hb, objects=mode, **kw))
        written.append(p)
    geo = collision.decode(sb, chain_head)
    for yid in sorted({y for y, *_ in geo.groups}):
        p = f"{stem}_group{yid}{ext}"
        with open(p, "wb") as f:
            f.write(_render_png(sb, hb, only_group=yid, **kw))
        written.append(p)
    return written
