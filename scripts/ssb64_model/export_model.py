#!/usr/bin/env python3
"""Export a Smash 64 model (fighter, item / projectile, stage) for editing in Blender.
Usually run through ssb64_model.py export, which picks the options and builds the .blend.

    python3 export_model.py CHAR_DIR OUT_DIR [--costumes N]          fighter
    python3 export_model.py --main main.bin --char character.bin OUT_DIR
    python3 export_model.py FOLDER OUT_DIR --object NAME             item / projectile
    python3 export_model.py STAGE_DIR OUT_DIR --stage                stage
    python3 export_model.py --rom ROM.z64 --fighter X | --stage X | --item X OUT_DIR

CHAR_DIR is an extra_characters/<Name> folder (main.bin, character.bin,
config.yaml: pointer chain offsets and num_costumes are read from it).

Writes to OUT_DIR:
  model.gltf/.bin   hi + lo body (one mesh per joint and detail, rigid on the
                    joint's bone) and every alternate part (model parts)
  textures/         <material>_c<costume>.png for every costume palette,
                    <material>_expr<k>.png for facial expression frames
  manifest.json     what's what (joints, materials per costume, parts,
                    expressions, source offsets)
Then build the .blend with build_blend.py (run inside Blender).
"""
import argparse
import hashlib
import json
import os
import re
import struct
import sys
import tempfile

import numpy as np
from PIL import Image

APPENDER_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, APPENDER_DIR)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import model_files as MF  # noqa: E402
import wallpaper  # noqa: E402
import matanim as MA  # noqa: E402
import jointanim as JA  # noqa: E402
import gamedata as GD  # noqa: E402
import shieldpose as SP  # noqa: E402
import figatree as FT  # noqa: E402
import motions as MO  # noqa: E402
from SSB import N64, SSBtbl  # noqa: E402

FLOAT, USHORT, UINT = 5126, 5123, 5125

VANILLA_FIGHTER_FILES = {
    'MARIO': (0xCB, 0x128),
    'FOX': (0xD1, 0x139),
    'DK': (0xD5, 0x13D),
    'SAMUS': (0xD9, 0x140),
    'LUIGI': (0xDD, 0x143),
    'LINK': (0xE1, 0x144),
    'YOSHI': (0xF7, 0x152),
    'CAPTAIN': (0xEC, 0x14C),
    'KIRBY': (0xE5, 0x148),
    'PIKACHU': (0xF3, 0x155),
    'JIGGLYPUFF': (0xE9, 0x14A),
    'NESS': (0xEF, 0x14F),
    'BOSS': (0xFA, 0x158),
    'METAL': (0xCE, 0x12C),
}
VANILLA_FIGHTER_COSTUMES = {
    **dict.fromkeys(('MARIO', 'FOX', 'DK', 'SAMUS', 'LUIGI', 'LINK', 'YOSHI',
                     'CAPTAIN', 'KIRBY', 'PIKACHU', 'JIGGLYPUFF', 'NESS'), 4),
    'BOSS': 1,
    'METAL': 1,
}
# vanilla common items: ITAttributes offsets in ITCommonData (file 0xFB), from the decomp's
# tools/relocFileDescriptions.us.txt
ITCOMMON_FILE = 0xFB
VANILLA_ITEMS = {
    'CAPSULE': 0x50, 'TOMATO': 0xB8, 'HEART': 0x100, 'STAR': 0x148, 'SWORD': 0x190, 'BAT': 0x1D8,
    'HARISEN': 0x220, 'LGUN': 0x268, 'FFLOWER': 0x2E4, 'HAMMER': 0x374, 'MSBOMB': 0x3BC,
    'BOMBHEI': 0x424, 'STARROD': 0x48C, 'GSHELL': 0x53C, 'RSHELL': 0x584, 'BOX': 0x5CC, 'TARU': 0x634,
    'NBUMPER': 0x69C, 'MBALL': 0x6E4, 'EGG': 0xACC,
}
# vanilla stages: their header file (decomp: Map file; MPGroundData at 0x14), decomp tools/relocFileDescriptions.us.txt
VANILLA_STAGES = {
    'DREAMLAND': 255, 'BETA_DREAMLAND': 256, 'ZEBES': 257, 'TEST': 258, 'CASTLE': 259,
    'MUSHROOM_KINGDOM': 260, 'JUNGLE': 261, 'SECTOR_Z': 262, 'YOSHIS_ISLAND': 263, 'SAFFRON': 264,
    'HYRULE': 265, 'FINAL_DESTINATION': 266, 'HOW_TO_PLAY': 267, 'DUEL_ZONE': 268, 'META_CRYSTAL': 269,
    'SMALL_YOSHIS_ISLAND': 270,
}


def remix_stages():
    """Remix stages' header (Map) files: File.asm *_HEADER constants."""
    file_asm = os.path.join(APPENDER_DIR, 'smashremix', 'src', 'File.asm')
    out = {}
    if os.path.isfile(file_asm):
        for line in open(file_asm, encoding='utf-8'):
            m = re.match(r'^\s*constant\s+(?:STG_)?([A-Z0-9_]+)_HEADER\((0x[0-9A-Fa-f]+|\d+)\)', line)
            if m:
                out[m.group(1)] = int(m.group(2), 0)
    return out


NEAREST, REPEAT, MIRRORED_REPEAT, CLAMP_TO_EDGE = 9728, 10497, 33648, 33071

def remix_fighter_files():
    """ROM file IDs for Remix fighters with both main and character files."""
    file_asm = os.path.join(APPENDER_DIR, 'smashremix', 'src', 'File.asm')
    if not os.path.isfile(file_asm):
        return {}
    pattern = re.compile(
        r'^\s*constant\s+([A-Z0-9_]+)_(MAIN|CHARACTER)\((0x[0-9A-Fa-f]+|\d+)\)'
    )
    parts = {}
    with open(file_asm, encoding='utf-8') as source:
        for line in source:
            match = pattern.match(line)
            if match:
                name, kind, value = match.groups()
                parts.setdefault(name, {})[kind] = int(value, 0)
    return {
        name: (files['MAIN'], files['CHARACTER'])
        for name, files in parts.items()
        if 'MAIN' in files and 'CHARACTER' in files
    }


REMIX_FIGHTER_FILES = remix_fighter_files()
FIGHTER_FILES = VANILLA_FIGHTER_FILES | REMIX_FIGHTER_FILES


def quat_from_matrix(R):
    t = np.trace(R)
    if t > 0:
        s = np.sqrt(t + 1.0) * 2
        return [(R[2, 1] - R[1, 2]) / s, (R[0, 2] - R[2, 0]) / s, (R[1, 0] - R[0, 1]) / s, 0.25 * s]
    i = int(np.argmax(np.diag(R)))
    if i == 0:
        s = np.sqrt(1.0 + R[0, 0] - R[1, 1] - R[2, 2]) * 2
        return [0.25 * s, (R[0, 1] + R[1, 0]) / s, (R[0, 2] + R[2, 0]) / s, (R[2, 1] - R[1, 2]) / s]
    if i == 1:
        s = np.sqrt(1.0 + R[1, 1] - R[0, 0] - R[2, 2]) * 2
        return [(R[0, 1] + R[1, 0]) / s, 0.25 * s, (R[1, 2] + R[2, 1]) / s, (R[0, 2] - R[2, 0]) / s]
    s = np.sqrt(1.0 + R[2, 2] - R[0, 0] - R[1, 1]) * 2
    return [(R[0, 2] + R[2, 0]) / s, (R[1, 2] + R[2, 1]) / s, 0.25 * s, (R[1, 0] - R[0, 1]) / s]


def object_files(cfg, char_dir, name):
    """An extra character's item / projectile by name (e.g. 'knuckle'): its attributes file
    (config.yaml files: <name>_hitbox or <name>) and model file (append_files: <name>_gfx),
    with their chain heads -> dict for MF.load_object."""
    def entries(lst):
        for e in lst or []:
            if e and isinstance(e[0], list):
                yield from entries(e)
            elif e:
                yield e
    files = {e[0]: e for e in entries(cfg.get('files'))}
    extra = {e[0]: e for e in entries(cfg.get('append_files'))}
    attr = files.get(f'{name}_hitbox') or files.get(name)
    if attr is None:
        raise SystemExit(f"config.yaml files: has no {name}_hitbox / {name} entry")
    model = (extra.get(f'{name}_gfx') or files.get(f'{name}_gfx')
             or (files.get(name) if attr[0] != name else None))       # stage items: NAME + NAME_hitbox
    out = dict(attr_path=os.path.join(char_dir, attr[0] + '.bin'),
               attr_int_head=int(attr[1], 16), attr_ext_head=int(attr[2], 16))
    # the attributes start with their data pointer, the first link of the external chain
    # (Remix projectiles: 0; stage items: a footer at 0x40)
    if out['attr_ext_head'] < 0x3FFFC:
        out['attr_offset'] = out['attr_ext_head']
    if model is not None:
        out.update(model_path=os.path.join(char_dir, model[0] + '.bin'), model_int_head=int(model[1], 16))
    return out


def stage_files(cfg, stage_dir):
    """A stage folder's header.bin / stage.bin and chain heads (config.yaml offsets). A stage.bin with an
    external chain (vanilla Dream Land: stage_reqlist.txt) comes with the files it points into appended."""
    off = cfg.get('offsets') or {}
    if 'header' not in off or 'stage' not in off:
        raise SystemExit(f'{stage_dir}/config.yaml: offsets: header / stage missing')
    out = dict(header_path=os.path.join(stage_dir, 'header.bin'), stage_path=os.path.join(stage_dir, 'stage.bin'),
               header_int_head=int(off['header'][0], 16), header_ext_head=int(off['header'][1], 16),
               stage_int_head=int(off['stage'][0], 16))
    if len(off['stage']) > 1 and int(off['stage'][1], 16) < 0x3FFFC:
        data, ext, _ = folder_external_data(cfg, stage_dir, open(out['stage_path'], 'rb').read(),
                                            'stage', 'stage_reqlist.txt')
        if ext:
            out.update(stage_data=data, stage_ext=ext)
    return out


def read_config(char_dir):
    cfg = {}
    path = os.path.join(char_dir, 'config.yaml')
    if os.path.exists(path):
        try:
            import yaml
            cfg = yaml.safe_load(open(path)) or {}
        except Exception:
            cfg = {}
    return cfg


def config_tex_flip_v(cfg):
    """config.yaml 'tex_flip_v' (default True): the model stores textures in the game's
    bottom-up order, so the export flips them upright to edit. False: the file already stores
    them top-down (made by a tool that wrote PNG row order), so flipping would turn them
    upside down."""
    v = cfg.get('tex_flip_v', True)
    return v if isinstance(v, bool) else str(v).strip().lower() not in ('0', 'false', 'no', 'off')


COLOR_FIELDS = {'prim': 0x50, 'env': 0x58, 'blend': 0x5C, 'light1': 0x60, 'light2': 0x64}   # in MObjSub
COLOR_FLAG_OF = {'prim': 0x200, 'env': 0x400, 'blend': 0x800, 'light1': 0x1000, 'light2': 0x2000}
COLOR_FLAGS = 0x3E00


def wrap_mode(cm, extent, size):
    """(manifest wrap mode, clamp extent) for one N64 tile axis (cm bit 0 = mirror,
    bit 1 = clamp). The RDP clamps texel coordinates to the tile's extent first,
    then wraps / mirrors them with the mask (= the texture size). When the extent
    fits in the texture, the clamp is what shows: 'clamp'. Vanilla fighters shift
    the tile and make it wider than the texture (Mario's face: 64 wide, a 32-texel
    half mirrored): the mode is then the mask's ('mirror' / 'repeat') and the clamp
    extent (in texture widths, e.g. 2.0) is returned too (else None). A clamped
    tile smaller than its texture (Meta Knight's skeleton cheeks: 21 of 32 rows
    loaded) returns its extent too: it clamps there, not at the texture's edge."""
    if cm & 2 and extent <= size:
        return 'clamp', (extent / size if extent < size else None)
    return ('mirror' if cm & 1 else 'repeat'), (extent / size if cm & 2 else None)


GL_WRAP = {'repeat': REPEAT, 'mirror': MIRRORED_REPEAT, 'clamp': CLAMP_TO_EDGE}


# Textures are written upside down from the game's row order (the N64's t grows the other way,
# so they look upright to edit), with V flipped to match (v = 1 - t / h; Blender: t / h). Recorded
# Texture files (manifest 'tex_layout'): 2 = one PNG per image / palette (<mat>.png, <mat>_img<i>.png,
# <mat>_pal<p>.png), costumes show those; 1 (older exports) = <mat>_img<i>, _pal<p> and _c<costume> copies.
TEX_LAYOUT = int(os.environ.get('N64_TEX_LAYOUT', 2))   # (1: the old layout, for comparisons)
# as manifest 'tex_flip_v': the import flips them back (exports without it: the game's order).
TEX_FLIP_V = True


class Exporter:
    # set by a caller exporting costumes held outside the fighter's files (scripts/tsh_assets)
    costume_hook = None

    def __init__(self, f, out_dir, costumes, flip_v=TEX_FLIP_V):
        self.f, self.out, self.costumes = f, out_dir, costumes
        self.flip_v = flip_v
        os.makedirs(os.path.join(out_dir, 'textures'), exist_ok=True)
        self.gl = {'asset': {'version': '2.0', 'generator': 'smashremix-extra ssb64_model/export_model.py'},
                   'scene': 0, 'scenes': [{'nodes': []}], 'nodes': [], 'meshes': [], 'materials': [],
                   'textures': [], 'images': [], 'samplers': [{'magFilter': NEAREST, 'minFilter': NEAREST,
                                                               'wrapS': REPEAT, 'wrapT': REPEAT}],
                   'skins': [], 'accessors': [], 'bufferViews': [], 'buffers': []}
        self.blob = bytearray()
        self.sampler_index = {(REPEAT, REPEAT): 0}
        self.manifest = dict(costumes=costumes, joints=[], materials={}, objects={}, model_parts=[],
                             expressions=[], attributes_offset=f.attr,
                             character_sha1=hashlib.sha1(bytes(f.char)).hexdigest(),
                             tex_flip_v=self.flip_v, tex_layout=TEX_LAYOUT)
        self.mat_index = {}
        self.mat_sig = {}
        self.mobj_name = {}
        self.expr_mobjs = set()

    # ---- glTF helpers
    def add(self, data, ctype, comps, target=None, minmax=False):
        data = np.ascontiguousarray(data)
        while len(self.blob) % 4:
            self.blob.append(0)
        view = {'buffer': 0, 'byteOffset': len(self.blob), 'byteLength': data.nbytes}
        if target:
            view['target'] = target
        self.blob.extend(data.tobytes())
        self.gl['bufferViews'].append(view)
        acc = {'bufferView': len(self.gl['bufferViews']) - 1, 'componentType': ctype,
               'count': len(data), 'type': comps}
        if minmax:
            acc['min'], acc['max'] = data.min(0).tolist(), data.max(0).tolist()
        self.gl['accessors'].append(acc)
        return len(self.gl['accessors']) - 1

    # ---- skeleton
    def skeleton(self, joints, prefix='', name='fighter'):
        """One skin (armature) of joints named <prefix>joint_NN; meshes made next use it."""
        self.joint_node = {}
        for j in joints:
            self.joint_node[j.index] = len(self.gl['nodes'])
            R = MF.rot_zyx(*j.r)
            self.gl['nodes'].append({'name': f'{prefix}joint_{j.index:02d}', 'translation': [float(x) for x in j.t],
                                     'rotation': [float(x) for x in quat_from_matrix(R)],
                                     'scale': [float(x) for x in j.s]})
            self.manifest['joints'].append(dict(index=j.index, parent=j.parent, depth=j.depth,
                                                **({'prefix': prefix} if prefix else {})))
        for j in joints:
            kids = [self.joint_node[c.index] for c in joints if c.parent == j.index]
            if kids:
                self.gl['nodes'][self.joint_node[j.index]]['children'] = kids
        roots = [self.joint_node[j.index] for j in joints if j.parent is None]
        # (pinv: a joint scaled to 0, e.g. a hidden stage part, has no inverse)
        ibm = [np.linalg.pinv(j.world).T.reshape(-1) for j in joints]
        skin_joints = [self.joint_node[j.index] for j in joints]
        self.root_node = {}
        if name == 'fighter' and not getattr(self.f, 'object', None):
            # the hidden parts above the body (fp->joints[1..3]): TopN (the armature object) ->
            # TransN -> XRotN -> the body's root joint(s), and YRotN (where the shield sits) as
            # XRotN's last child. Their rest is the identity (the animations move them), so the
            # body stays where it is; no vertices are on them. After the body joints in the skin,
            # so joint_NN keeps skin index NN.
            for nm in ('TransN', 'XRotN', 'YRotN'):
                self.root_node[nm] = len(self.gl['nodes'])
                self.gl['nodes'].append({'name': nm})
            self.gl['nodes'][self.root_node['TransN']]['children'] = [self.root_node['XRotN']]
            self.gl['nodes'][self.root_node['XRotN']]['children'] = roots + [self.root_node['YRotN']]
            roots = [self.root_node['TransN']]
            skin_joints += [self.root_node[nm] for nm in ('TransN', 'XRotN', 'YRotN')]
            ibm += [np.eye(4).reshape(-1)] * 3
            self.manifest['root_joints'] = ['TransN', 'XRotN', 'YRotN']
        self.gl['scenes'][0]['nodes'] += roots
        self.skin = len(self.gl['skins'])
        self.gl['skins'].append({'name': name, 'skeleton': roots[0], 'joints': skin_joints,
                                 'inverseBindMatrices': self.add(np.array(ibm, '<f4'), FLOAT, 'MAT4')})
        self.joints = joints

    def animation(self, name, anims, every_joint=False):
        """A glTF animation sampling joint animations every frame (60 per second): the
        joint's rest transform with its animated tracks (rotation x/y/z, translation,
        scale) replaced, as the game plays them (the scripts themselves are kept by the
        import, unchanged). Each joint has its own length (a looping one: one cycle).
        every_joint: key every joint even where it stays at its rest (actions swapped on one
        armature, like the shield's, then never leave a joint posed by the other one)."""
        times_of = {}
        samplers, channels = [], []
        for node, j, seq in anims:
            n = len(seq)
            if n not in times_of:
                times_of[n] = self.add(np.arange(n, dtype='<f4')[:, None] / 60.0, FLOAT, 'SCALAR', None, True)
            times = times_of[n]
            T, R, S = [], [], []
            r, t, sc = list(j.r), list(j.t), list(j.s)
            for v in seq:
                for k in range(3):
                    r[k] = v.get(k, r[k])
                    t[k] = v.get(4 + k, t[k])
                    sc[k] = v.get(7 + k, sc[k])
                T.append(list(t))
                R.append(quat_from_matrix(MF.rot_zyx(*r)))
                S.append(list(sc))
            rest = {'translation': list(j.t), 'rotation': quat_from_matrix(MF.rot_zyx(*j.r)), 'scale': list(j.s)}
            for path, vals, typ in (('translation', T, 'VEC3'), ('rotation', R, 'VEC4'), ('scale', S, 'VEC3')):
                arr = np.array(vals, '<f4')
                inp = times
                if np.allclose(arr, arr[0], atol=1e-6):
                    if not every_joint and np.allclose(arr[0], np.array(rest[path], '<f4')):
                        continue                          # not animated (it stays at the rest pose)
                    arr = arr[:1]                         # never changes: one key
                    if 1 not in times_of:
                        times_of[1] = self.add(np.zeros((1, 1), '<f4'), FLOAT, 'SCALAR', None, True)
                    inp = times_of[1]
                samplers.append({'input': inp, 'output': self.add(arr, FLOAT, typ), 'interpolation': 'LINEAR'})
                channels.append({'sampler': len(samplers) - 1, 'target': {'node': node, 'path': path}})
        if channels:
            self.gl.setdefault('animations', []).append({'name': name, 'samplers': samplers, 'channels': channels})

    def shield_animations(self, sp):
        """The shield pose (shieldpose.py) as two glTF animations on the fighter's armature:
        'Shield', frame = stick angle in degrees (0 forward, 90 up, 180 back, 270 down, 360
        forward again), the stick all the way; 'Shield Neutral' (one frame): the neutral pose,
        what every scripted joint leans toward as the stick comes back to the center."""
        node = dict(self.joint_node)
        joints = {f'joint_{j.index:02d}': j for j in self.joints}
        ident = MF.Joint(-1, 0, None, None, np.zeros(3), np.zeros(3), np.ones(3))
        tl = SP.timeline(sp)
        turn, neutral = [], []
        for i, nm in enumerate(sp['names']):
            n = self.root_node.get(nm, node.get(joints[nm].index) if nm in joints else None)
            if n is None:
                continue
            j = joints.get(nm, ident)
            turn.append((n, j, tl[i]))
            neutral.append((n, j, [SP.values_of(sp['lookup'][i])] * 2))
        self.animation('Shield', turn, every_joint=True)
        self.animation('Shield Neutral', neutral, every_joint=True)
        self.manifest['shield'] = dict(
            joints=sp['names'], frames=len(tl[0]), flags=f"{sp['flags']:08X}", int_head=sp['int_head'],
            lookup=sp['lookup_off'], file_size=sp['size'], source=sp.get('source'),
            radius=sp.get('radius', MF.f32(self.f.main, self.f.attr + SP.A_SHIELD_SIZE)),
            scripts=[''.join('S' if s is not None else '.' for s in sec['scripts']) for sec in sp['sectors']],
            keys={nm: ks for nm, ks in zip(sp['names'], sp['keys'])})

    def fighter_animations(self, anims):
        """Fighter animations (figatree.py): one glTF animation each, named after it, keying
        every bone (the joints an animation doesn't move: their rest; TransN / XRotN / YRotN:
        the identity), so actions swapped on the armature never keep another's pose.
        anims: [dict(name, anim (figatree.load), actions, flags, guessed, source)]."""
        joints = {f'joint_{j.index:02d}': j for j in self.joints}
        ident = MF.Joint(-1, 0, None, None, np.zeros(3), np.zeros(3), np.ones(3))
        idx = {k: JA.NAMES.index(k) for k in JA.EDITABLE}
        info = {}
        for e in anims:
            a = e['anim']
            n = a['frames']
            lst = []
            for nm, node in [(k, self.joint_node[j.index]) for k, j in joints.items()] + list(self.root_node.items()):
                j = joints.get(nm, ident)
                vals = a['values'].get(nm)
                if vals is None:
                    rest = JA.rest_values(j)
                    seq = [{idx[k]: rest[k] for k in JA.EDITABLE}] * n
                else:
                    seq = [{idx[k]: vals[k][t] for k in JA.EDITABLE} for t in range(n)]
                lst.append((node, j, seq))
            # (the glTF names it anim<N>: Blender's glTF importer drops longer names; the .blend
            # renames each action to its full name)
            gname = f'anim{len(info):03d}'
            self.animation(gname, lst, every_joint=True)
            info[e['name']] = dict(gltf=gname, frames=n, flags=f"{a['flags']:08X}", loop=bool(a.get('loop')), actions=e['actions'],
                                   flags_guessed=e['guessed'], source=e['source'], joints=a['names'],
                                   keys=a['keys'], **({'note': a['note']} if a['note'] else {}))
        self.manifest['fighter_animations'] = info

    def joint_animations(self, name, d, anims):
        """Joint animations (anim_joints scripts; stage layers, items, projectiles): each joint's
        values per frame (-> anims, for the glTF), its length and loop (-> manifest). Blender
        edits them; blend_to_gltf.py samples the bones back, the import writes the scripts (the
        original ones where nothing changed). -> the longest one's frame count."""
        f = self.f
        info = {}
        for j in d['joints']:
            sc = f.char_int.get(d['anim'] + 4 * j.index) if d.get('anim') is not None else None
            if sc is None:
                continue
            a = JA.play(f.char, f.char_int, sc, j)
            info[j.index] = dict(frames=a['frames'], loop=a['loop'], loop_start=a['loop_start'], keys=a['keys'],
                                 tracks=a['tracks'], locked=JA.uses_interp(f.char, f.char_int, sc))
            idx = {k: JA.NAMES.index(k) for k in JA.EDITABLE}
            seq = [{idx[k]: a['samples'][k][n] for k in JA.EDITABLE} for n in range(a['frames'] + 1)]
            anims.append((self.joint_node[j.index], j, seq))
        if not info:
            return 0
        frames = max(v['frames'] for v in info.values()) + 1
        self.manifest.setdefault('animations', {})[name] = dict(
            joints=sorted(info), frames=frames, field=d['field'] + 4,
            cycles={str(j): v['frames'] for j, v in info.items() if v['loop']},
            joint_info={str(j): v for j, v in info.items()})
        return frames

    def run_stage(self):
        """Stage geometry: one armature + meshes per layer (L<n>_joint_NN, L<n>_j<joint>)."""
        f = self.f
        self.script_of = {}
        for d in f.details.values():
            if d.get('matanim') is None:
                continue
            for j, lst in d['mobjs'].items():
                an = f.char_int.get(d['matanim'] + 4 * j)
                for i, ms in enumerate(lst):
                    sc = f.char_int.get(an + 4 * i) if an is not None else None
                    if sc is not None:
                        self.script_of.setdefault(ms, sc)
        self.manifest['lights'] = MF.model_lights(f)
        self.manifest['expressions'] = []
        # MPGroundData: light_angle (x, y degrees: the scene light's direction, which every lit
        # model is shaded with; z: the camera's tilt, radians) and the camera bounds
        g = f.object['ground']
        if g + 0x74 <= len(f.main):
            self.manifest['stage_view'] = dict(
                light_angle=[round(v, 6) for v in struct.unpack_from('>3f', f.main, g + 0x60)],
                camera_bounds=list(struct.unpack_from('>4h', f.main, g + 0x6C)),     # top, bottom, right, left
                preview=getattr(self, 'stage_preview', None))
        anims = []                                    # (joint node, rest joint, [{track: value}])
        n_frames = 0
        for name, d in f.details.items():
            L = int(name[1:])
            self.skeleton(d['joints'], prefix=f'{name}_', name=f'Layer {L}')
            n_frames = max(n_frames, self.joint_animations(name, d, anims))
            # (grdisplay.c: layer 1 draws list 1 G_RM_AA_ZB_XLU_SURF, the others G_RM_AA_XLU_SURF)
            geo, _ = MF.decode_model(f, d['joints'], d['mobjs'], [(j.index, j.dl) for j in d['joints']],
                                     carry_state=True, xlu_mode=0x005049D8 if L == 1 else 0x005041C8)
            self.mesh(name, geo, extra=dict(detail=name, layer=L), preserve_order=True)
            self.manifest.setdefault('mobj_order', {})[name] = {
                str(j): self.mobj_order(lst) for j, lst in d['mobjs'].items() if lst}
        if anims:
            self.animation('Stage', anims)
        self.gl['buffers'].append({'uri': 'model.bin', 'byteLength': len(self.blob)})
        open(os.path.join(self.out, 'model.bin'), 'wb').write(self.blob)
        open(os.path.join(self.out, 'model.gltf'), 'w').write(json.dumps(self.gl, indent=1))
        open(os.path.join(self.out, 'manifest.json'), 'w').write(json.dumps(self.manifest, indent=1, default=int))

    # ---- materials
    FMT = {(0, 2): 'RGBA16', (0, 3): 'RGBA32', (2, 0): 'CI4', (2, 1): 'CI8', (3, 0): 'IA4', (3, 1): 'IA8',
           (3, 2): 'IA16', (4, 0): 'I4', (4, 1): 'I8'}

    @staticmethod
    def wrap_entry(wrap, extent, size):
        """Manifest 'wrap': per axis mode, masks, and clamp_s / clamp_t (the tile's
        clamp extent in texture widths) when it clamps past the texture's size."""
        out = {}
        for i, a in enumerate('st'):
            mode, clamp = wrap_mode(wrap[i], extent[i], size[i])
            out[a] = mode
            if clamp is not None:
                out[f'clamp_{a}'] = clamp
        return dict(s=out['s'], t=out['t'], mask_s=wrap[2], mask_t=wrap[3],
                    **{k: v for k, v in out.items() if k.startswith('clamp_')})

    def sampler(self, entry):
        """glTF sampler index matching the material's wrap modes."""
        wrap = entry.get('wrap')
        if not wrap:
            return 0
        key = (GL_WRAP[wrap['s']], GL_WRAP[wrap['t']])
        if key not in self.sampler_index:
            self.sampler_index[key] = len(self.gl['samplers'])
            self.gl['samplers'].append({'magFilter': NEAREST, 'minFilter': NEAREST,
                                        'wrapS': key[0], 'wrapT': key[1]})
        return self.sampler_index[key]

    def material(self, key, desc, owner):
        i = self._material(key, desc)
        if key[0] == 'mobj':
            self.mobj_name.setdefault(key[1], self.gl['materials'][i]['name'])
        return i

    def costume_colors(self, mobj):
        """Per costume, the MObj colors it draws with (those its flags enable): the MObjSub's,
        changed by its costume script's color events. Hex RRGGBBAA."""
        f = self.f
        flags = MF.u16(f.char, mobj + 0x30)
        base = {k: MF.u32(f.char, mobj + off) for k, off in COLOR_FIELDS.items()}
        on = [k for k, bit in COLOR_FLAG_OF.items() if flags & bit]
        sc = self.script_of.get(mobj)
        frames = MF.decode_script(f.char, sc) if sc else []
        out = []
        for c in range(self.costumes):
            fr = frames[min(c, len(frames) - 1)] if frames else {}
            out.append({k: f'{fr.get(k, base[k]):08X}' for k in on})
        return out

    def material_scripts(self):
        """Do the MObj scripts animate materials (stages, items, projectiles)? A fighter's
        are its costume scripts (a frame per costume)."""
        return bool(getattr(self.f, 'object', None))

    def mobj_anim(self, entry, mobj):
        """Stages / items: the MObj's starting values (offsets, scales, LOD fraction) and tile
        setup, and its material script (texture flips, scrolling, palette / color changes)
        played into keyframes (matanim.py) for Blender. The import keeps the script as it
        is unless the keyframes were edited."""
        if not self.material_scripts():
            return
        f = self.f
        static = MA.mobj_static(f.char, mobj)
        entry['mobj_static'] = {k: static[k] for k in ('trau', 'trav', 'scau', 'scav', 'scrollu', 'scrollv', 'lfrac')}
        entry['tile'] = MA.tile_info(f.char, mobj)
        sc = self.script_of.get(mobj)
        if sc is None:
            return
        a = MA.play(f.char, f.char_int, sc, static)
        if not a['samples']:
            return
        entry['anim'] = dict(script=sc, frames=a['frames'], loop=a['loop'], loop_start=a['loop_start'],
                             keys={k: MA.to_keys(v, k) for k, v in a['samples'].items()})
        what = ', '.join(MA.PROP[k] for k in a['samples'])
        print(f'  material animation 0x{mobj:X}: {what}; {a["frames"]} frames'
              + (' (loops)' if a['loop'] else ''))

    def real_entries(self, addrs, size, name, what):
        """An image / palette list stops at its first entry that can't be one: data that runs
        into something else (another pointer target inside it). Lists have no stored length,
        and some carry leftover pointers to unrelated data after the real entries."""
        if not hasattr(self, '_targets'):
            self._targets = np.array(sorted(set(self.f.char_int.values())))
        for i, a in enumerate(addrs):
            if a is None:
                continue
            k = np.searchsorted(self._targets, a, side='right')
            if k < len(self._targets) and self._targets[k] < a + size:
                print(f'  note: {name}: {what} list cut at entry {i} of {len(addrs)} (0x{a:X} overlaps other data)')
                return addrs[:max(i, 1)]
        return addrs

    def model_light(self, cmd):
        """Is this a light color command that just repeats the model's own light colors?"""
        w0, w1 = cmd
        lights = self.manifest.get('lights') or {}
        if w0 in (0xDB0A0000, 0xDB0A0004):
            return f'{w1 >> 8:06X}' == lights.get('light')
        if w0 in (0xDB0A0018, 0xDB0A001C):
            return f'{w1 >> 8:06X}' == lights.get('shadow')
        return False

    def expression_mobjs(self):
        """The MObjSubs texture parts switch the image of (facial expressions): the joint's
        MObj at the part's index, in the hi / lo models and the joint's model part variants."""
        f, out = self.f, set()
        for tp in f.textureparts or []:
            j = tp['joint']
            for detail, key in (('hi', 'mobj_hi'), ('lo', 'mobj_lo')):
                lst = ((f.details.get(detail) or {}).get('mobjs') or {}).get(j) or []
                if tp.get(key) is not None and tp[key] < len(lst):
                    out.add(lst[tp[key]])
            for pair in (f.modelparts or {}).get(j, []):
                for part, key in zip(pair, ('mobj_hi', 'mobj_lo')):
                    if part is None or part.get('mobjsubs') is None:
                        continue
                    lst = MF.pointer_run(f.char_int, part['mobjsubs'])
                    if tp.get(key) is not None and tp[key] < len(lst):
                        out.add(lst[tp[key]])
        return out

    def mobj_order(self, mobjs):
        """Material names in a joint's MObj list order (None: an MObj its DL never uses).
        The order matters: texture parts (facial expressions) and code address MObjs by index."""
        return [self.mobj_name.get(ms) for ms in mobjs]

    def _material(self, key, desc):
        """One material: every image / palette list entry as a PNG, plus one PNG per
        costume (the entries its costume script selects), and how it's drawn."""
        if key in self.mat_index:
            return self.mat_index[key]
        name = f'mat_{len(self.manifest["materials"]):03d}'
        f = self.f
        entry = dict(kind=key[0], images=[], palettes=[], costumes=[], costume_map=[])
        if key[0] == 'prim':                     # untextured, one color (prim), no MObj
            entry['color'] = list(key[1:5])
            entry['state'] = [[f'{v[0]:08X}', f'{v[1]:08X}'] for k, v in key[5] if not self.model_light(v)]
        elif key[0] == 'mobj' and key[2] is None:
            # untextured, colored by its MObj (prim / env / light colors, may change per costume)
            mobj = key[1]
            entry.update(untextured=True, mobj=mobj, flags=MF.u16(f.char, mobj + 0x30),
                         state=[[f'{v[0]:08X}', f'{v[1]:08X}'] for k, v in key[7] if not self.model_light(v)],
                         costume_map=[[0, 0]] * self.costumes)
            entry['costume_colors'] = self.costume_colors(mobj)
            if self.costume_hook:
                self.costume_hook(entry, [], [], [[0, 0] for _ in range(self.costumes)], [])
            c0 = entry['costume_colors'][0].get('prim') if entry['costume_colors'] else None
            prim = int(c0, 16) if c0 else dict(key[7]).get((0xFA, 0), (0, 0xFFFFFFFF))[1]
            entry['color'] = [(prim >> sh) & 255 for sh in (24, 16, 8, 0)]
            ms = bytearray(f.char[mobj:mobj + 0x78])
            ms[0x04:0x08] = ms[0x2C:0x30] = b'\0' * 4
            self.mobj_anim(entry, mobj)
            sig = ('untextured', json.dumps(entry['state']), json.dumps(entry['costume_colors']), bytes(ms),
                   self.script_of.get(mobj) if self.material_scripts() else None)
            if sig in self.mat_sig:
                self.mat_index[key] = self.mat_sig[sig]
                return self.mat_index[key]
        else:
            tile_w, tile_h = desc['size']
            wrap, state = (key[6], key[7]) if key[0] == 'mobj' else (key[5], key[6])
            w, h = MF.texture_dimensions(desc['size'], wrap)
            fmt, siz = desc['tile']
            entry.update(size=[w, h], tile_size=[tile_w, tile_h], fmt=fmt, siz=siz,
                         format=self.FMT.get((fmt, siz), f'{fmt}/{siz}'),
                         wrap=self.wrap_entry(wrap, (tile_w, tile_h), (w, h)),
                         state=[[f'{v[0]:08X}', f'{v[1]:08X}']
                                for k, v in state if not self.model_light(v)])
            if key[0] == 'mobj':
                mobj = key[1]
                info = MF.mobj_textures(f, mobj, (w, h), gaps=mobj in self.expr_mobjs)
                flags = info['flags']
                imgs = self.real_entries(info['images'] if flags & 0x11 else [], MF.row_bytes(w, siz) * h, name, 'image')
                # palette size: what's loaded (the DL's TLUT load, or the MObj's: 256 if sub.siz is 8b)
                n_cols = desc.get('tlut_n') or (256 if f.char[mobj + 3] == 1 else 16)
                if flags & 0x04 and flags & 0x03:    # the MObj loads its palette itself (objdisplay.c)
                    n_cols = 256 if f.char[mobj + 3] == 1 else 16
                entry['palette_colors'] = n_cols
                pals = self.real_entries(info['palettes'] if flags & 0x04 else [], 2 * n_cols, name, 'palette')
                entry.update(mobj=mobj, flags=flags, mobj_fmt=f.char[mobj + 2], mobj_siz=f.char[mobj + 3])
                self.mobj_anim(entry, mobj)
                if flags & COLOR_FLAGS:
                    entry['costume_colors'] = self.costume_colors(mobj)
                if not imgs:
                    imgs = [key[4]]
                    entry['image_source'] = 'inline'
                else:
                    entry['image_source'] = 'list'
                if not pals and fmt == 2:
                    pals = [key[5]]
                    entry['palette_source'] = 'inline'
                else:
                    entry['palette_source'] = 'list' if pals else None
                frames = MF.decode_script(f.char, self.script_of.get(mobj)) if self.script_of.get(mobj) else []
            else:
                imgs, pals = [key[1]], ([key[2]] if fmt == 2 else [])
                if fmt == 2 and desc.get('tlut_n'):
                    entry['palette_colors'] = desc['tlut_n']
                entry.update(image_source='inline', palette_source='inline' if pals else None)
                frames = []
            cmap = []
            for c in range(self.costumes):
                fr = frames[c] if c < len(frames) else {}
                # an index the script never sets stays 0 (the MObj's initial value)
                ti = min(fr.get('tex', 0), len(imgs) - 1)
                pi = min(fr.get('pal', 0), max(len(pals) - 1, 0))
                cmap.append([ti, pi])
            if key[0] == 'mobj' and self.costume_hook:     # (costumes the file's scripts don't hold:
                self.costume_hook(entry, imgs, pals, cmap, frames)        # it changes these in place)
            entry['costume_map'] = cmap
            entry['image_addrs'] = [int(x) if x is not None else None for x in imgs]
            entry['palette_addrs'] = [int(x) if x is not None else None for x in pals]
            p0 = pals[cmap[0][1]] if pals else None
            i0 = imgs[cmap[0][0]]
            # same content as a material already exported (e.g. the hi and lo models' copies of one
            # MObjSub, often with their own copy of the same textures): one material, so an
            # edit applies to every model using it
            ms = bytearray(f.char[entry['mobj']:entry['mobj'] + 0x78]) if key[0] == 'mobj' else bytearray()
            if ms:
                ms[0x04:0x08] = ms[0x2C:0x30] = b'\0' * 4
            nb, npb = w * h * (4, 8, 16, 32)[siz] // 8, 2 * (256 if siz == 1 else 16)
            sig = (key[0], w, h, tile_w, tile_h, fmt, siz, json.dumps(entry['wrap']), json.dumps(entry['state']),
                   entry.get('image_source'), entry.get('palette_source'),
                   tuple(bytes(f.char[a:a + nb]) if a is not None else None for a in imgs),
                   tuple(bytes(f.char[a:a + npb]) if a is not None else None for a in pals),
                   json.dumps(cmap), bytes(ms), json.dumps(entry.get('costume_colors')),
                   # (stages, items: MObjs alike but for their material script are separate materials)
                   self.script_of.get(entry['mobj']) if key[0] == 'mobj' and self.material_scripts() else None)
            if sig in self.mat_sig:
                self.mat_index[key] = self.mat_sig[sig]
                return self.mat_index[key]
            # fighters: without a render setup of its own the part draws in the game's opaque mode,
            # where texel alpha does nothing: the PNGs are opaque too (else e.g. DK's pupils, alpha-0
            # palette entries, showed as holes)
            import materials as MT
            self._opaque_tex = (not getattr(f, 'object', None) and (fmt, siz) in ((2, 0), (2, 1), (0, 2))
                                and not MT.uses_texel_alpha([v for _, v in state]))
            if self._opaque_tex:
                entry['opaque_texels'] = True
            # one PNG per thing the material has (TEX_LAYOUT 2): <mat>.png = costume 0's image and
            # palette; <mat>_img<i>.png its other images (with costume 0's palette), <mat>_pal<p>.png
            # its other palettes (on costume 0's image). A costume shows the file of what it uses;
            # only one using another image AND another palette gets a picture of its own, in
            # textures/preview/ (painting it works like painting any costume)
            ti0, pi0 = cmap[0]
            if TEX_LAYOUT < 2:                  # (older layout: img / pal / costume copies)
                entry['images'] = [self.save_tex(name, f'img{i}', im, fmt, siz, w, h, p0) for i, im in enumerate(imgs)]
                entry['palettes'] = [self.save_tex(name, f'pal{i}', i0, fmt, siz, w, h, pl) for i, pl in enumerate(pals)]
                entry['costumes'] = [self.save_tex(name, f'c{c}', imgs[ti], fmt, siz, w, h, pals[pi] if pals else None,
                                                   fill=(entry['wrap'], (tile_w, tile_h)))
                                     for c, (ti, pi) in enumerate(cmap)]
            else:
                self._save_layout2(entry, name, imgs, pals, cmap, i0, p0, fmt, siz, w, h)
        self.manifest['materials'][name] = entry
        m = {'name': name, 'pbrMetallicRoughness': {'metallicFactor': 0.0, 'roughnessFactor': 1.0},
             'doubleSided': True}
        return self._material_gl(m, entry, name, key, locals().get('sig'))

    def _save_layout2(self, entry, name, imgs, pals, cmap, i0, p0, fmt, siz, w, h):
        """TEX_LAYOUT 2's files (see above): entry images / palettes / costumes."""
        if True:
            ti0, pi0 = cmap[0]
            base_rel = self.save_tex(name, None, i0, fmt, siz, w, h, p0)
            entry['images'] = [base_rel if i == ti0 and im is not None else
                               self.save_tex(name, f'img{i}', im, fmt, siz, w, h, p0) for i, im in enumerate(imgs)]
            entry['palettes'] = [base_rel if i == pi0 else self.save_tex(name, f'pal{i}', i0, fmt, siz, w, h, pl)
                                 for i, pl in enumerate(pals)]
            cos = []
            for c, (ti, pi) in enumerate(cmap):
                if ti == ti0 and (not pals or pi == pi0):
                    cos.append(base_rel)
                elif ti == ti0:
                    cos.append(entry['palettes'][pi])
                elif not pals or pi == pi0:
                    cos.append(entry['images'][ti])
                else:
                    cos.append(self.save_tex(name, f'c{c}', imgs[ti], fmt, siz, w, h, pals[pi], sub='preview'))
            entry['costumes'] = cos

    def _material_gl(self, m, entry, name, key, sig):
        if entry['costumes'] and entry['costumes'][0]:
            self.gl['images'].append({'uri': entry['costumes'][0]})
            self.gl['textures'].append({'source': len(self.gl['images']) - 1,
                                        'sampler': self.sampler(entry)})
            m['pbrMetallicRoughness']['baseColorTexture'] = {'index': len(self.gl['textures']) - 1}
            m['alphaMode'] = 'MASK'
        else:
            c = np.array(entry.get('color', [200, 200, 200, 255])[:3]) / 255
            lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
            m['pbrMetallicRoughness']['baseColorFactor'] = [*map(float, lin), 1.0]
        self.gl['materials'].append(m)
        self.mat_index[key] = len(self.gl['materials']) - 1
        if entry['kind'] != 'prim':
            self.mat_sig[sig] = self.mat_index[key]
        return self.mat_index[key]

    def save_tex(self, name, suffix, img, fmt, siz, w, h, pal, fill=None, sub=None):
        if img is None:
            return None
        # materials drawing the same image with the same palette (game addresses) share one file: edit it once
        ck = (img, pal, fmt, siz, w, h, repr(fill), bool(getattr(self, '_opaque_tex', False)), sub)
        cache = self.__dict__.setdefault('_tex_files', {})
        if ck in cache:
            return cache[ck]
        rgba = MF.decode_texture(self.f.char, img, fmt, siz, w, h, pal)
        if fill:
            rgba = MF.clamp_fill(rgba, *fill)
        if getattr(self, '_opaque_tex', False):
            rgba = rgba.copy()
            rgba[..., 3] = 255
        rel = f'textures/{sub + "/" if sub else ""}{name}{"_" + suffix if suffix else ""}.png'
        if sub:
            os.makedirs(os.path.join(self.out, 'textures', sub), exist_ok=True)
        if self.flip_v:
            rgba = np.ascontiguousarray(rgba[::-1])
        Image.fromarray(rgba, 'RGBA').save(os.path.join(self.out, rel))
        cache[ck] = rel
        return rel

    # ---- meshes
    def mesh(self, name, geo, owner_of=None, extra=None, preserve_order=False):
        """One glTF mesh per (joint drawing it): vertices rigid on their source joint."""
        by_joint = {}
        for t in geo.tris:
            by_joint.setdefault(t.joint, []).append(t)
        for j, tris in sorted(by_joint.items()):
            pos, nrm, uv, jnt, col = [], [], [], [], []
            prims = []
            for t in tris:
                desc = geo.materials[t.material]
                mi = self.material(t.material, desc, None)
                if t.link:                # drawn from a DObjDLLink list other than 0 (translucent...)
                    self.manifest['materials'][self.gl['materials'][mi]['name']]['dl_link'] = t.link
                wrap = desc['wrap']
                w, h = MF.texture_dimensions(desc['size'], wrap)
                lit = desc['state'].get((0xD9, 0), (0, MF.GEOM_DEFAULT))[1] & MF.G_LIGHTING
                idx = []
                world = [self.joints[c[0]].world @ np.array([*c[1], 1.0]) for c in t.corners]
                face_n = np.cross(world[1][:3] - world[0][:3], world[2][:3] - world[0][:3])
                face_n = face_n / (np.linalg.norm(face_n) or 1)
                for (src, p, n, st, rgba), wp in zip(t.corners, world):
                    W = self.joints[src].world
                    pos.append(wp[:3])
                    if lit:          # vertex bytes are a normal
                        nn = W[:3, :3] @ np.array(n, float)
                        nrm.append(nn / (np.linalg.norm(nn) or 1))
                        col.append((1.0, 1.0, 1.0, 1.0))
                    else:            # unlit: they're the vertex color (RGBA)
                        nrm.append(face_n)
                        # glTF colors are linear; Blender stores them as sRGB bytes: written as
                        # sRGB -> linear, Blender holds (and shows) the game's exact byte values
                        col.append(tuple(MF.srgb_to_linear(x / 255) for x in rgba[:3]) + (rgba[3] / 255,))
                    v = (st[1] - t.tile_ul[1]) / h
                    uv.append(((st[0] - t.tile_ul[0]) / w, 1 - v if self.flip_v else v))
                    jnt.append(src)
                    idx.append(len(pos) - 1)
                if preserve_order:
                    if not prims or prims[-1][0] != mi:
                        prims.append([mi, []])
                    prims[-1][1].extend(idx)
                else:
                    primitive = next((p for p in prims if p[0] == mi), None)
                    if primitive is None:
                        primitive = [mi, []]
                        prims.append(primitive)
                    primitive[1].extend(idx)
            P = np.array(pos, '<f4')
            J = np.zeros((len(jnt), 4), '<u2')
            J[:, 0] = jnt
            Wt = np.zeros((len(jnt), 4), '<f4')
            Wt[:, 0] = 1
            attrs = {'POSITION': self.add(P, FLOAT, 'VEC3', 34962, True),
                     'NORMAL': self.add(np.array(nrm, '<f4'), FLOAT, 'VEC3', 34962),
                     'TEXCOORD_0': self.add(np.array(uv, '<f4'), FLOAT, 'VEC2', 34962),
                     'COLOR_0': self.add(np.array(col, '<f4'), FLOAT, 'VEC4', 34962),
                     'JOINTS_0': self.add(J, USHORT, 'VEC4', 34962),
                     'WEIGHTS_0': self.add(Wt, FLOAT, 'VEC4', 34962)}
            mesh_name = f'{name}_j{j:02d}'
            self.gl['meshes'].append({'name': mesh_name, 'primitives': [
                {'attributes': attrs, 'material': mi,
                 'indices': self.add(np.array(ix, '<u4'), UINT, 'SCALAR', 34963)} for mi, ix in prims]})
            self.gl['nodes'].append({'name': mesh_name, 'mesh': len(self.gl['meshes']) - 1, 'skin': self.skin})
            self.gl['scenes'][0]['nodes'].append(len(self.gl['nodes']) - 1)
            obj_info = dict(
                joint=j, triangles=len(tris),
                draw_order=[self.gl['materials'][mi]['name'] for mi, _ in prims], **(extra or {}))
            if preserve_order:
                obj_info['draw_runs'] = [
                    dict(material=self.gl['materials'][mi]['name'], triangles=len(ix) // 3)
                    for mi, ix in prims]
            self.manifest['objects'][mesh_name] = obj_info

    def save_fighter_files(self):
        """The fighter's main.bin / character.bin as loaded, next to the export (fighter/), and how
        to load them (manifest fighter_files): the .blend reads animation files with them
        (n64_panel.py: Load Animation .bin)."""
        f = self.f
        la = getattr(f, 'load_args', None)
        if la is None:
            return
        d = os.path.join(self.out, 'fighter')
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'main.bin'), 'wb').write(bytes(f.main))
        open(os.path.join(d, 'character.bin'), 'wb').write(bytes(f.char))     # (ROM: + its external files)
        self.manifest['fighter_files'] = dict(main='fighter/main.bin', char='fighter/character.bin', **la)
        req = getattr(f, 'reqlist_path', None)      # (the import rebuilds from these after an earlier import)
        if req and os.path.exists(req):
            open(os.path.join(d, 'main_reqlist.txt'), 'wb').write(open(req, 'rb').read())
            self.manifest['fighter_files']['reqlist'] = 'fighter/main_reqlist.txt'

    def save_stage_files(self, stage_dir, kw):
        """The stage's header.bin / stage.bin / header_reqlist.txt as exported, next to the export (stage_base/,
        manifest stage_files): importing again after an earlier import (which rewrote the folder's files) rebuilds
        from these, like a fighter's fighter/ copies, so one export can be edited and imported any number of times."""
        d = os.path.join(self.out, 'stage_base')
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'header.bin'), 'wb').write(bytes(self.f.main))
        raw = open(kw['stage_path'], 'rb').read()         # (the folder's file: not the one with external files appended)
        open(os.path.join(d, 'stage.bin'), 'wb').write(raw)
        self.manifest['stage_raw_sha1'] = hashlib.sha1(raw).hexdigest()
        info = dict(header='stage_base/header.bin', stage='stage_base/stage.bin', stage_int_head=kw['stage_int_head'])
        sreq = os.path.join(stage_dir, 'stage_reqlist.txt')
        if 'stage_ext' in kw and os.path.exists(sreq):      # stage.bin's external pointers (vanilla Dream Land)
            open(os.path.join(d, 'stage_reqlist.txt'), 'wb').write(open(sreq, 'rb').read())
            info['stage_reqlist'] = 'stage_base/stage_reqlist.txt'
            info['stage_offsets'] = list(((read_config(stage_dir).get('offsets') or {}).get('stage')) or [])
        req = os.path.join(stage_dir, 'header_reqlist.txt')
        if os.path.exists(req):
            open(os.path.join(d, 'header_reqlist.txt'), 'wb').write(open(req, 'rb').read())
            info['reqlist'] = 'stage_base/header_reqlist.txt'
        self.manifest['stage_files'] = info

    def run(self):
        f = self.f
        if (getattr(f, 'object', None) or {}).get('kind') == 'stage':
            return self.run_stage()
        if not getattr(f, 'object', None):
            self.save_fighter_files()
        hi = f.details['hi']
        self.script_of = {}
        for d in f.details.values():
            if d.get('matanim') is None:
                continue
            for j, lst in d['mobjs'].items():
                an = f.char_int.get(d['matanim'] + 4 * j)
                for i, ms in enumerate(lst):
                    sc = f.char_int.get(an + 4 * i) if an is not None else None
                    if sc is not None:
                        self.script_of.setdefault(ms, sc)
        for joint, variants in f.modelparts.items():
            for pair in variants:
                for part in pair:
                    an = part.get('scripts')
                    ms_list = MF.pointer_run(f.char_int, part['mobjsubs']) if part['mobjsubs'] is not None else []
                    if an is not None:
                        for i, ms in enumerate(ms_list):
                            sc = f.char_int.get(an + 4 * i)
                            if sc is not None:
                                self.script_of.setdefault(ms, sc)
        self.skeleton(hi['joints'])
        if getattr(self, 'shield', None) and self.root_node:
            self.shield_animations(self.shield)
        if getattr(self, 'fighter_anims', None) and self.root_node:
            self.fighter_animations(self.fighter_anims)
        if self.root_node:
            # attr->hiddenparts: the joint each motion-flag bit (31 - i) adds (Blender: the flags'
            # checkboxes)
            self.manifest['hidden_parts'] = [SP.joint_name(h[0]) for h in SP.hidden_parts(f)]
            self.manifest['hidden_part_parents'] = [SP.joint_name(h[1]) if h[1] else 'TopN' for h in SP.hidden_parts(f)]
            # the joint tree per motion flags (Blender locks / hides the bones an animation leaves out)
            self.manifest['joint_tree'] = SP.tree_data(f)
            # the attributes that name joints (Blender: Bone > N64 Joint, Armature > N64 Fighter Joints)
            import jointattrs as JAT
            self.manifest['joint_attrs'] = JAT.joint_attrs(f)
            if any(tp.get('source') == 'config.yaml texture_forms' for tp in f.textureparts or []):
                # (the build writes config.yaml's texture_forms over main.bin's: they're what plays)
                tps = [[tp['joint'] + MF.JOINT_COMMON_START, tp['mobj_hi'], tp['mobj_lo']] for tp in f.textureparts]
                self.manifest['joint_attrs']['texture_parts'] = (tps + [[0, 0, 0]] * 2)[:max(2, len(tps))]
                self.manifest['joint_attrs']['texture_parts_source'] = 'config'
        self.manifest['lights'] = MF.model_lights(f)       # light / shadow (ambient) colors
        self.manifest['expressions'] = f.textureparts      # (texture-index switches: joint + material index)
        self.expr_mobjs = self.expression_mobjs()
        for detail in ('hi', 'lo'):
            d = f.details.get(detail)
            if not d:
                continue
            dls = [(j.index, j.dl) for j in d['joints']]
            geo, _ = MF.decode_model(f, d['joints'], d['mobjs'], dls,
                                     carry_state=bool(getattr(f, 'object', None)))
            self.mesh(detail, geo, extra=dict(detail=detail))
            self.manifest.setdefault('mobj_order', {})[detail] = {
                str(j): self.mobj_order(lst) for j, lst in d['mobjs'].items() if lst}
            if self.material_scripts() and d.get('anim') is not None:      # items / projectiles
                anims = []
                if self.joint_animations(detail, d, anims):
                    self.animation('Animation', anims)
        for joint, variants in sorted(f.modelparts.items()):
            for v, pair in enumerate(variants):
                for k, detail in enumerate(('hi', 'lo')):
                    part = pair[k]
                    if part['dl'] is None:
                        continue
                    lst = MF.pointer_run(f.char_int, part['mobjsubs']) if part['mobjsubs'] is not None else []
                    # a part's DL may draw with vertices the joints drawn before it left cached for
                    # its joint (the body's seams): start from the cache the body has at that point
                    body = f.details.get(detail) or hi
                    # parts swapped in together share a variant number (Link's pose head and hat
                    # tail): the joints above this one are drawn as that variant when they have it
                    parents = {j.index: j.parent for j in self.joints}
                    over, up = {}, parents.get(joint)
                    while up is not None:
                        others = f.modelparts.get(up) or []
                        if v < len(others) and others[v][k]['dl'] is not None:
                            over[(detail, up)] = others[v][k]['dl']
                        up = parents.get(up)
                    over.update(getattr(f, 'part_cache_dls', None) or {})
                    try:
                        _, cache = MF.decode_model(f, body['joints'], body['mobjs'],
                                                   # (limb parts replaced together: a later one reuses
                                                   # the earlier one's vertices, not the body's)
                                                   [(j.index, over.get((detail, j.index), j.dl))
                                                    for j in body['joints'] if j.index < joint])
                        geo, _ = MF.decode_model(f, self.joints, {joint: lst}, [(joint, part['dl'])],
                                                 cache=cache, carry_state=bool(getattr(f, 'object', None)))
                    except MF.BadDL as err:
                        print(f'  note: joint {joint} part {v} {detail}: {err}; not exported (kept as is)')
                        continue
                    name = f'part{v}_{detail}'
                    self.mesh(name, geo, extra=dict(detail=detail, model_part=v))
                    self.manifest['model_parts'].append(dict(joint=joint, variant=v, detail=detail,
                                                             field=part['field'], object=f'{name}_j{joint:02d}',
                                                             mobj_order=self.mobj_order(lst)))
        # electric-shock skeleton models (drawn instead of the body while shocked)
        hi_mobjs = f.details['hi']['mobjs']
        for sid, ents in sorted(f.skeletons.items()):
            for j, e in sorted(ents.items()):
                if e['flags'] & 0xF:
                    print(f'  note: skeleton {sid} joint {j}: two-DL entry, not exported (kept as is)')
                    continue
                try:
                    geo, _ = MF.decode_model(f, self.joints, {j: hi_mobjs.get(j, [])}, [(j, e['dl'])])
                except MF.BadDL as err:
                    print(f'  note: skeleton {sid} joint {j}: {err}; not exported (kept as is)')
                    continue
                name = f'skel{sid}'
                self.mesh(name, geo, extra=dict(detail='skeleton', skeleton=sid))
                # which of the joint's body MObjs (by index) each of its materials calls
                lst = hi_mobjs.get(j, [])
                slots = {self.gl['materials'][self.mat_index[k]]['name']: lst.index(k[1])
                         for k in geo.materials if k[0] == 'mobj' and k in self.mat_index and k[1] in lst}
                self.manifest.setdefault('skeletons', []).append(dict(id=sid, joint=j, field=e['field'],
                                                                      flags=e['flags'], object=f'{name}_j{j:02d}',
                                                                      mobj_slots=slots))
        self.gl['buffers'].append({'uri': 'model.bin', 'byteLength': len(self.blob)})
        open(os.path.join(self.out, 'model.bin'), 'wb').write(self.blob)
        open(os.path.join(self.out, 'model.gltf'), 'w').write(json.dumps(self.gl, indent=1))
        open(os.path.join(self.out, 'manifest.json'), 'w').write(json.dumps(self.manifest, indent=1, default=int))


def costumes_in_scripts(f):
    """Costume count from the costume scripts (one frame per costume), when config.yaml
    doesn't say: the length most of the body's material scripts have (not the longest: a
    script may also time a texture change, e.g. Captain Falcon's head: 52 frames, 6 costumes)."""
    from collections import Counter
    lengths = Counter()
    for d in f.details.values():
        if d.get('matanim') is None:
            continue
        for j, lst in d['mobjs'].items():
            an = f.char_int.get(d['matanim'] + 4 * j)
            for i in range(len(lst)):
                sc = f.char_int.get(an + 4 * i) if an is not None else None
                if sc is not None:
                    try:
                        lengths[len(MF.decode_script(f.char, sc))] += 1
                    except ValueError:               # (not a costume script: NaN values)
                        pass
    if not lengths:
        return 0
    top = max(lengths.values())
    return max(n for n, c in lengths.items() if c == top)


def rom_external_data(entries, entry):
    """A ROM file's data, followed by the files its external relocation chain points
    into, and {field offset: target offset} for those pointers (into the appended
    copies). Vanilla electric-shock skeletons take their bone texture from a shared
    file this way. Each external pointer's file ID comes from the entry's ID list,
    in chain order."""
    data = bytearray(entry.extract('data'))
    if entry.res is None:
        return bytes(data), {}
    ids = [int.from_bytes(entry.idx[i:i + 2], 'big') for i in range(0, len(entry.idx or b''), 2)]
    links = list(MF.chain(data, entry.res).items())
    base, ext = {}, {}
    for (field_off, target), file_id in zip(links, ids):
        if not 0 <= file_id < len(entries):
            continue
        if file_id not in base:
            data.extend(bytes(-len(data) % 8))
            base[file_id] = len(data)
            data.extend(entries[file_id].extract('data'))
        ext[field_off] = base[file_id] + target
    return bytes(data), ext


def folder_external_data(cfg, char_dir, char_bytes, key='character', reqname='character_reqlist.txt'):
    """A character folder's character.bin followed by the vanilla files its EXTERNAL chain points
    into (config.yaml offsets: character [internal, external head]; character_reqlist.txt: one file
    ID per pointer, in chain order; files from motions.ORIGINAL_ROM), and {field offset: target
    offset} for those pointers - like rom_external_data. Ryu's electric skeleton takes its bone
    texture from vanilla file 0x12B this way. -> (data, ext, ext_head) (ext_head None: no chain)."""
    off = (cfg.get('offsets') or {}).get(key) or []
    ext_head = int(off[1], 16) if len(off) > 1 else 0x3FFFC
    req = os.path.join(char_dir, reqname) if char_dir else None
    if ext_head >= 0x3FFFC or not req or not os.path.exists(req):
        return bytes(char_bytes), {}, None
    ids = []
    for ln in open(req, encoding='utf-8', errors='replace'):
        ln = ln.strip()
        if not ln or ln.startswith('END OF'):
            continue
        m = re.match(r'([0-9A-Fa-f]{1,4})\b', ln)
        if not m:
            raise SystemExit(f'{req}: "{ln}": only vanilla file IDs are supported in character_reqlist.txt')
        ids.append(int(m.group(1), 16))
    if not os.path.exists(MO.ORIGINAL_ROM):
        raise SystemExit(f'character.bin has an external chain ({req}): needs {MO.ORIGINAL_ROM}')
    entries = SSBtbl.fromROM(N64(open(MO.ORIGINAL_ROM, 'rb').read()))
    data = bytearray(char_bytes)
    links = list(MF.chain(bytes(data), ext_head).items())
    if len(links) != len(ids):
        raise SystemExit(f'{req}: {len(ids)} files for {len(links)} external pointers in character.bin')
    base, ext = {}, {}
    for (field_off, target), file_id in zip(links, ids):
        if file_id not in base:
            data.extend(bytes(-len(data) % 8))
            base[file_id] = len(data)
            data.extend(entries[file_id].extract('data'))
        ext[field_off] = base[file_id] + target
    return bytes(data), ext, ext_head


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('paths', nargs='+', metavar='PATH',
                    help='OUT_DIR, or CHAR_DIR OUT_DIR')
    ap.add_argument('--main')
    ap.add_argument('--char')
    ap.add_argument('--rom', help='extract the source fighter files from an N64 ROM')
    ap.add_argument('--fighter', type=str.upper, choices=FIGHTER_FILES,
                    help='fighter name to extract from --rom (vanilla name or File.asm constant)')
    ap.add_argument('--main-file-id', type=lambda value: int(value, 16),
                    help='hex ROM file ID for main.bin (use with --char-file-id)')
    ap.add_argument('--char-file-id', type=lambda value: int(value, 16),
                    help='hex ROM file ID for character.bin (use with --main-file-id)')
    ap.add_argument('--costumes', type=int)
    ap.add_argument('--no-preview', action='store_true', help="don't render previews/*.png")
    ap.add_argument('--no-animations', action='store_true', help="fighters: don't export their animations")
    ap.add_argument('--no-reference', action='store_true',
                    help="fighters: don't export the reference items (Ray Gun, Beam Sword, Hammer, Crate, "
                         "Barrel) and opponent (Mario, his grabbed / thrown animations) for the .blend")
    # items / projectiles (one model described by ITAttributes / WPAttributes)
    ap.add_argument('--object', metavar='NAME',
                    help="CHAR_DIR's (a character or stage folder) item / projectile NAME: config.yaml "
                         "files: NAME_hitbox + NAME_gfx (append_files) or NAME (stage items)")
    ap.add_argument('--attr', help='attributes .bin (with --model, or alone when the model is in it)')
    ap.add_argument('--model', help='model .bin the attributes point into')
    ap.add_argument('--attr-offset', type=lambda v: int(v, 16), help='hex offset of the attributes '
                    '(default: the attributes file\'s external chain head, else 0)')
    ap.add_argument('--attr-heads', default='3FFFC,0', help='hex internal,external chain heads of --attr')
    ap.add_argument('--model-head', type=lambda v: int(v, 16), default=0x3FFFC, help='hex internal chain head of --model')
    ap.add_argument('--item', type=str.upper, choices=VANILLA_ITEMS, help='vanilla common item from --rom')
    stage_names = list(VANILLA_STAGES) + [n for n in remix_stages() if n not in VANILLA_STAGES]
    ap.add_argument('--stage', nargs='?', const=True, default=None, type=str.upper,
                    metavar='{' + ','.join(stage_names) + '}',
                    help='alone: CHAR_DIR is a stage folder (its geometry layers: header.bin -> stage.bin); '
                         'with a name and --rom: a stage to extract from the ROM (vanilla name or File.asm '
                         'STG_<NAME>_HEADER constant), or its header file\'s hex ID')
    a = ap.parse_args(argv)
    if isinstance(a.stage, str) and not a.rom:
        # no ROM: what followed --stage is the stage folder (--stage STAGE_DIR OUT_DIR)
        a.paths.insert(0, os.path.normpath(next(x for x in (sys.argv[1:] if argv is None else argv) if x.upper() == a.stage)))
        a.stage = True
    if len(a.paths) == 1:
        char_dir, out_dir = None, a.paths[0]
    elif len(a.paths) == 2:
        char_dir, out_dir = a.paths
    else:
        ap.error('expected OUT_DIR or CHAR_DIR OUT_DIR')

    if a.rom and (a.main or a.char):
        ap.error('--rom cannot be combined with --main or --char')
    if not a.rom and (a.fighter or a.main_file_id is not None or a.char_file_id is not None):
        ap.error('--fighter and ROM file IDs require --rom')

    cfg = read_config(char_dir) if char_dir else {}
    if a.stage:
        if isinstance(a.stage, str):
            f = load_rom_stage(a.rom, a.stage, ap)
        elif a.rom:
            ap.error('--stage with --rom needs the stage\'s name')
        elif not char_dir:
            ap.error('--stage needs the stage folder (STAGE_DIR OUT_DIR)')
        else:
            f = MF.load_stage(**stage_files(cfg, char_dir))
        ex = Exporter(f, out_dir, 1, config_tex_flip_v(cfg))
        ex.manifest['object'] = f.object
        ex.manifest['source'] = source_info('stage', char_dir, a, a.stage if isinstance(a.stage, str) else None)
        # how the Stage Select screen shows it: [zoom, position] (stage_render.py)
        preview_view = (rom_stage_preview(a.rom, f.object['rom_header']) if a.rom else [float(cfg.get('sss_zoom', 0.5)), None])
        try:                       # collision lines, map objects, spawns, bounds (Blender: 'Collision')
            head = None if a.rom else stage_files(cfg, char_dir)['stage_int_head']
            ex.manifest['stage_collision'] = GD.stage_collision(f.char, head, f.main, f.object['ground'],
                                                                {} if a.rom else cfg)
        except Exception as e:     # (a stage whose geometry isn't found: the model still exports)
            print(f'  note: no collision exported ({e})')
        if not a.rom and char_dir:
            ex.save_stage_files(char_dir, stage_files(cfg, char_dir))
            f.wallpaper = folder_wallpaper(cfg, char_dir, f.object['ground'])
        save_wallpaper(ex, getattr(f, 'wallpaper', None))
        ex.stage_preview = preview_view
        ex.run()
        m = ex.manifest
        tris = sum(o['triangles'] for o in m['objects'].values())
        print(f"exported layers {f.object['layers']}: {len(m['objects'])} meshes ({tris} triangles), "
              f"{len(m['materials'])} materials, {sum(len(v['images']) for v in m['materials'].values())} image + "
              f"{sum(len(v['palettes']) for v in m['materials'].values())} palette entries -> {out_dir}")
        if not a.no_preview:
            import preview
            for p in preview.save_sheets(out_dir):
                print(f'preview: {p}')
        return
    if a.object or a.attr or a.item:
        f = load_object_args(a, ap, cfg, char_dir, out_dir)
        ex = Exporter(f, out_dir, a.costumes or costumes_in_scripts(f) or 1, config_tex_flip_v(cfg))
        ex.manifest['object'] = f.object
        ex.manifest['source'] = source_info('object', char_dir if a.object else None, a, a.object or a.item)
        # its map collision diamond (Blender: 'ECB')
        attr_name = os.path.relpath(os.path.splitext(f.object['attr_path'])[0], char_dir).replace(os.sep, '/') \
            if a.object else None
        kind = 'item' if a.item else GD.object_kind(char_dir if a.object else None, cfg, attr_name, f.object['attr'])
        ex.manifest['ecb'] = GD.object_ecb(f.main, f.object['attr'], kind, cfg if a.object else None, attr_name)
        ex.run()
        m = ex.manifest
        tris = sum(o['triangles'] for o in m['objects'].values())
        print(f"exported {'display list' if f.object['dl_only'] else str(len(m['joints'])) + ' joints'}, "
              f"{len(m['objects'])} meshes ({tris} triangles), {len(m['materials'])} materials, "
              f"{sum(len(v['images']) for v in m['materials'].values())} image + "
              f"{sum(len(v['palettes']) for v in m['materials'].values())} palette entries -> {out_dir}")
        if not a.no_preview:
            import preview
            for p in preview.save_sheets(out_dir):
                print(f'preview: {p}')
        return
    off = cfg.get('offsets', {})
    mi, me = (int(x, 16) for x in off.get('main', ['02CC', '0000']))
    ci = int(off.get('character', ['0004'])[0], 16)
    if a.rom:
        if a.fighter:
            if a.main_file_id is not None or a.char_file_id is not None:
                ap.error('--fighter cannot be combined with explicit ROM file IDs')
            main_id, char_id = FIGHTER_FILES[a.fighter]
        elif a.main_file_id is None or a.char_file_id is None:
            ap.error('--rom requires --fighter or both --main-file-id and --char-file-id')
        else:
            main_id, char_id = a.main_file_id, a.char_file_id

        entries = SSBtbl.fromROM(N64(open(a.rom, 'rb').read()))
        if not (0 <= main_id < len(entries) and 0 <= char_id < len(entries)):
            ap.error(f'ROM file ID out of range (ROM has {len(entries)} entries)')
        main_entry, char_entry = entries[main_id], entries[char_id]
        char_data, char_ext = rom_external_data(entries, char_entry)
        with tempfile.TemporaryDirectory() as temp_dir:
            main_path = os.path.join(temp_dir, 'main.bin')
            char_path = os.path.join(temp_dir, 'character.bin')
            with open(main_path, 'wb') as main_file:
                main_file.write(main_entry.extract('data'))
            with open(char_path, 'wb') as char_file:
                char_file.write(char_data)
            f = MF.load(main_path, char_path, main_entry.tbl or 0,
                        main_entry.res or 0, char_entry.tbl or 0, char_ext)
        shield = rom_shield_pose(entries, main_entry, f)
    else:
        main_path = a.main or os.path.join(char_dir, 'main.bin')
        char_path = a.char or os.path.join(char_dir, 'character.bin')
        char_data, char_ext, _ = folder_external_data(cfg, char_dir if not a.char else None,
                                                      open(char_path, 'rb').read())
        if char_ext:            # + the vanilla files its external chain points into (e.g. Ryu's bone texture)
            with tempfile.TemporaryDirectory() as temp_dir:
                tmp_char = os.path.join(temp_dir, 'character.bin')
                open(tmp_char, 'wb').write(char_data)
                f = MF.load(main_path, tmp_char, mi, me, ci, char_ext)
        else:
            f = MF.load(main_path, char_path, mi, me, ci)
        shield = folder_shield_pose(cfg, char_dir) if char_dir and not (a.main or a.char) else None
        if char_dir and not a.main:
            f.reqlist_path = os.path.join(char_dir, 'main_reqlist.txt')

    tf = (cfg.get('attributes') or {}).get('texture_forms') if not a.rom else None
    if tf:   # texture parts the build writes into main.bin (config.yaml attributes.texture_forms)
        seen = {}
        f.textureparts = []
        for k, part in enumerate(tf):
            gj = int(str(part), 16)
            occ = seen.get(gj, 0)
            seen[gj] = occ + 1
            f.textureparts.append(dict(index=k, joint=gj - MF.JOINT_COMMON_START, mobj_hi=occ, mobj_lo=occ,
                                       source='config.yaml texture_forms'))
    # costumes: what the file's costume scripts hold first (config.yaml num_costumes can say less: the
    # Ice Climbers' file has Popo's and Nana's, twice its num_costumes)
    n = (a.costumes or costumes_in_scripts(f) or cfg.get('num_costumes')
         or (VANILLA_FIGHTER_COSTUMES.get(a.fighter, 4) if a.fighter else None) or 1)
    ex = Exporter(f, out_dir, n, config_tex_flip_v(cfg))
    import legs
    _, _, _, note = legs.check(f)
    if note:
        print('  note: ' + note)
    if shield is not None:
        data, head, src = shield
        try:
            ex.shield = SP.load(f, data, head)
            ex.shield['source'] = src
            # the build writes config.yaml's shield_size over main.bin's (import_fighter compares to it)
            cfg_r = (cfg.get('attributes') or {}).get('shield_size')
            if cfg_r is not None:
                ex.shield['radius'] = float(cfg_r)
        except ValueError as e:
            print(f'  note: no shield pose exported ({e})')
    if not a.no_animations:
        try:
            ex.fighter_anims = (rom_animations(entries, f, a.fighter) if a.rom else
                                folder_animations(cfg, char_dir, f) if char_dir and not (a.main or a.char) else [])
        except (OSError, ValueError, KeyError) as e:
            print(f'  note: no animations exported ({e})')
            ex.fighter_anims = []
    ex.manifest['source'] = source_info('fighter', None if (a.main or a.char) else char_dir, a, a.fighter)
    ex.manifest['hurtboxes'] = GD.hurtboxes(f, {} if a.rom else cfg)     # (Blender: 'Hurtboxes')
    ex.manifest['ecb'] = GD.fighter_ecb(f.main, f.attr, {} if a.rom else cfg)    # (Blender: 'ECB')
    try:
        vs = vs1p_info(cfg, a, None if (a.main or a.char) else char_dir)
        if vs is not None:
            im, x, y = vs.pop('decal')
            os.makedirs(os.path.join(out_dir, 'textures'), exist_ok=True)
            im.save(os.path.join(out_dir, 'textures', 'vs_decal.png'))
            vs['decal'] = dict(image='textures/vs_decal.png', x=x, y=y, w=im.width, h=im.height)
        ex.manifest['vs_1p'] = vs
    except (OSError, IndexError, ValueError, struct.error) as e:
        print(f'  note: no 1P VS screen cameras ({e})')
    ex.run()
    m = ex.manifest
    tris = sum(o['triangles'] for o in m['objects'].values())
    print(f"exported {len(m['joints'])} joints, {len(m['objects'])} meshes ({tris} triangles), "
          f"{len(m['materials'])} materials x {n} costumes, {len(m['model_parts'])} model parts, "
          f"{len(m['expressions'])} expression slots, "
          f"{sum(len(v['images']) for v in m['materials'].values())} image + "
          f"{sum(len(v['palettes']) for v in m['materials'].values())} palette entries -> {out_dir}")
    if not a.no_preview:
        import preview
        for p in preview.save_sheets(out_dir):
            print(f'preview: {p}')
    if not a.no_reference:          # items in his hands, an opponent to throw (model.blend: 'Reference')
        import reference
        reference.export(f, out_dir, a.rom or reference.DEFAULT_ROM, animations=not a.no_animations)
    hat_bin = os.path.join(char_dir, 'kirby_hat', 'kirby_hat.bin') if char_dir and not (a.rom or a.main or a.char) else None
    if hat_bin and os.path.exists(hat_bin):      # its Kirby copy-ability hat: Kirby wearing it, OUT_DIR/kirby_hat
        import kirby_hat
        kirby_hat.export(hat_bin, os.path.join(out_dir, 'kirby_hat'), animations=not a.no_animations,
                         preview=not a.no_preview)


def animation_name(parts, suffix=''):
    """An animation's Blender name: its file and every action that plays it, ' | ' between (a
    search for any one of them finds it), each once."""
    seen, out = set(), []
    for p in parts:
        if p and p not in seen:
            seen.add(p)
            out.append(p)
    return ' | '.join(out) + suffix


def folder_animations(cfg, char_dir, f):
    """A character folder's animations/*.bin, with the flags main.asm gives the actions that
    play them (motions.py; -1: the base character's, from the original ROM)."""
    adir = os.path.join(char_dir, 'animations')
    base = (cfg.get('definitions') or {}).get('base_character')
    name = os.path.basename(os.path.normpath(char_dir))
    try:
        mot, overridden = MO.folder_motions(char_dir, name, base)
    except OSError as e:
        print(f'  note: action flags not read ({e}); guessing them from each file\'s joint count')
        mot, overridden = {}, set()
    out = []
    # (no animations/ folder yet, e.g. a new character: every action plays the parent's)
    for fn in sorted(os.listdir(adir) if os.path.isdir(adir) else [], key=str.lower):
        if not fn.lower().endswith('.bin'):
            continue
        stem = fn[:-4]
        data = open(os.path.join(adir, fn), 'rb').read()
        e = mot.get(stem) or dict(flags=None, actions=[], conflicts=[])
        flags, guessed = FT.pick_flags(f, data, [e['flags']] + [c[1] for c in e['conflicts']])
        try:
            anim = FT.load(f, data, flags=flags)
        except Exception as err:          # (a file that isn't an animation)
            print(f'  note: {fn}: not read ({err})')
            continue
        out.append(dict(name=animation_name([stem] + e['actions']), anim=anim, actions=e['actions'],
                        flags=flags, guessed=guessed or not e['actions'], source=f'animations/{fn}'))
    print(f'  {len(out)} animations ({sum(1 for x in out if x["guessed"])} with guessed flags: '
          f'no action in main.asm, or none whose flags fit the file)')
    out += parent_animations(f, base, overridden, {x['name'] for x in out})
    return out


def parent_animations(f, base, overridden, taken):
    """The base character's animations for the actions the character doesn't give its own
    (main.asm): the game plays the parent's file for them, on this character's skeleton, with
    the parent's flags. From the original ROM (motions.ORIGINAL_ROM). Named '<action> | ... (<PARENT>)'."""
    cid = MO.CHAR_IDS.get(str(base).upper()) if base else None
    if cid is None or not os.path.exists(MO.ORIGINAL_ROM):
        if cid is not None:
            print(f'  note: no parent animations ({MO.ORIGINAL_ROM} not found)')
        return []
    entries = SSBtbl.fromROM(N64(open(MO.ORIGINAL_ROM, 'rb').read()))
    by_file = {}
    for key, m in MO.rom_motions(cid).items():
        fid = m['file_id']
        acts = [x for x in m['actions'] if x not in overridden]
        if not fid or not acts or m['flags'] & FT.FLAG_SHIELDPOSE:
            continue
        e = by_file.setdefault(fid, dict(actions=[], flags=[]))
        e['actions'] += acts
        e['flags'].append(m['flags'])
    out, used = [], set(taken)
    tag = str(base).upper()
    for fid, e in sorted(by_file.items()):
        if not 0 <= fid < len(entries):
            continue
        ent = entries[fid]
        data = ent.extract('data')
        flags, _ = FT.pick_flags(f, data, e['flags'])
        try:
            anim = FT.load(f, data, ent.tbl if ent.tbl is not None else None, flags)
        except Exception as err:
            print(f'  note: parent file 0x{fid:X}: not read ({err})')
            continue
        name = animation_name(e['actions'], f' ({tag})')
        while name in used:
            name += '_'
        used.add(name)
        out.append(dict(name=name, anim=anim, actions=e['actions'], flags=flags, guessed=False,
                        source=f'{tag} (original ROM file 0x{fid:X})'))
    print(f'  {len(out)} {tag} animations for the actions main.asm leaves to the parent')
    return out


def rom_animations(entries, f, fighter):
    """A vanilla fighter's animations from the ROM: its motion table (original ROM: anim file
    IDs and flags per action), one animation per file, named after the actions playing it."""
    cid = MO.CHAR_IDS.get(str(fighter).upper())
    if cid is None:
        print(f'  note: no animations exported ({fighter}: not a vanilla fighter)')
        return []
    by_file = {}
    for key, m in MO.rom_motions(cid).items():
        fid = m['file_id']
        if not fid or not m['actions']:
            continue
        if m['flags'] & FT.FLAG_SHIELDPOSE:
            continue                          # (guard on / off: played from the shield-pose file)
        e = by_file.setdefault(fid, dict(actions=[], flags=[]))
        e['actions'] += m['actions']
        e['flags'].append(m['flags'])
    out, used = [], set()
    for fid, e in sorted(by_file.items()):
        if not 0 <= fid < len(entries):
            continue
        ent = entries[fid]
        data = ent.extract('data')
        flags, guessed = FT.pick_flags(f, data, e['flags'])
        try:
            anim = FT.load(f, data, ent.tbl if ent.tbl is not None else None, flags)
        except Exception as err:
            print(f'  note: file 0x{fid:X}: not read ({err})')
            continue
        name = animation_name(e['actions'])
        while name in used:
            name += '_'
        used.add(name)
        out.append(dict(name=name, anim=anim, actions=e['actions'], flags=flags, guessed=guessed,
                        source=f'ROM file 0x{fid:X}'))
    print(f'  {len(out)} animations')
    return out


def rom_shield_pose(entries, main_entry, f):
    """A ROM fighter's shield-pose file: the one main.bin's attr + 0x2D8 pointer (external)
    points into. Its file ID is the entry's ID list item in the external chain's order.
    -> (data, internal chain head, source) or None."""
    field = f.attr + SP.A_LOOKUP
    ids = [int.from_bytes(main_entry.idx[i:i + 2], 'big') for i in range(0, len(main_entry.idx or b''), 2)]
    fields = list(f.main_ext)
    if field not in fields or fields.index(field) >= len(ids):
        print('  note: no shield pose found (main.bin 0x2D8 is not an external pointer)')
        return None
    fid = ids[fields.index(field)]
    if not 0 <= fid < len(entries):
        return None
    e = entries[fid]
    return e.extract('data'), e.tbl if e.tbl is not None else 0x3FFFC, f'ROM file 0x{fid:X}'


def folder_shield_pose(cfg, char_dir, quiet=False):
    """A character folder's shield pose: config.yaml shield_pose: [internal head, external head]
    -> its shield_pose.bin; a ROM file ID, or none (its base character's): that file, from the
    original ROM (motions.ORIGINAL_ROM). -> (data, internal chain head, source) or None."""
    sp = cfg.get('shield_pose')
    path = os.path.join(char_dir, 'shield_pose.bin')
    if isinstance(sp, list) and os.path.exists(path):
        return open(path, 'rb').read(), int(str(sp[0]), 16), 'shield_pose.bin'
    if isinstance(sp, list):
        why = 'no shield_pose.bin'
    else:
        from smashremix_extra.constants import SHIELD_POSES
        base = str((cfg.get('definitions') or {}).get('base_character') or '').upper()
        fid = sp if sp is not None else SHIELD_POSES.get(base)
        if fid is not None and os.path.exists(MO.ORIGINAL_ROM):
            fid = int(str(fid), 16)
            entries = SSBtbl.fromROM(N64(open(MO.ORIGINAL_ROM, 'rb').read()))
            if 0 <= fid < len(entries):
                e = entries[fid]
                return (e.extract('data'), e.tbl if e.tbl is not None else 0x3FFFC,
                        f'ROM file 0x{fid:X}' + ('' if sp is not None else f' ({base}\'s)'))
        why = (f'ROM file {sp}' if sp is not None else f"its base character's ({base or '?'})") + \
            f', and {MO.ORIGINAL_ROM} not found'
    if not quiet:
        print(f'  note: no shield pose exported ({why})')
    return None


# the 1P mode "VS" screen (sc1pintro.c, overlay at RAM - 0x80006CC0 in the ROM): the player
# fighter (Menu 13) is framed by its own camera (sc1PIntroMakeFighterCamera: eye / at from
# the per-fighter CObjDesc table, fovy from its camera animation in file 0xB), the CPU (Menu 14,
# frozen at frame 0) by its 1P stage's camera (sc1PIntroMakeStageCamera: the animation's eye / at
# / fovy; VS Mario Bros: eye / at from the stage CObjDesc). Remix: a character uses its parent's
# camera (Character.singleplayer_vs_preview).
VS1P_FIGHTERS = ('MARIO', 'FOX', 'DK', 'SAMUS', 'LUIGI', 'LINK', 'YOSHI', 'CAPTAIN', 'KIRBY', 'PIKACHU',
                 'JIGGLY', 'NESS')
VS1P_STAGES = ('VS Link', 'VS Yoshi Team', 'VS Fox', None, 'VS Mario Bros.', 'VS Pikachu', 'VS Giant DK',
               None, 'VS Kirby Team', 'VS Samus', 'VS Metal Mario', None, 'VS Fighting Polygon Team',
               'VS Master Hand')
VS1P_OVERLAY = 0x80006CC0
VS1P_FIGHTER_DESCS, VS1P_STAGE_DESCS = 0x801351F0, 0x80134FF8      # CObjDesc: eye, at (f32 x 3), upz
VS1P_FIGHTER_ANIMS, VS1P_STAGE_ANIMS = 0x801359D0, 0x80135180      # file 0xB offsets
CHAR_ALIASES = {'DONKEY': 'DK', 'JIGGLYPUFF': 'JIGGLY', 'PURIN': 'JIGGLY', 'FALCON': 'CAPTAIN'}


def _remix_parent(name):
    src = os.path.join(APPENDER_DIR, 'smashremix', 'src', 'Character.asm')
    try:
        m = re.search(r'define_character\(' + re.escape(name) + r'\s*,\s*([A-Z0-9_]+)',
                      open(src, encoding='utf-8', errors='replace').read())
    except OSError:
        return None
    return m.group(1) if m else None


def vs1p_info(cfg, a, char_dir):
    """The 1P VS screen's cameras for this fighter -> dict(fighter, player={eye, at, fovy},
    cpu={stage: {eye, at, fovy}}) in game units, or None (no original ROM / unknown fighter)."""
    if not os.path.exists(MO.ORIGINAL_ROM):
        return None
    if not a.rom and char_dir:
        name = str((cfg.get('definitions') or {}).get('base_character') or '').upper()
    else:
        name = (a.fighter or '').upper()
        if CHAR_ALIASES.get(name, name) not in VS1P_FIGHTERS:
            name = _remix_parent(name) or name
    name = CHAR_ALIASES.get(name, name)
    if name not in VS1P_FIGHTERS:
        return None
    rom = open(MO.ORIGINAL_ROM, 'rb').read()

    def ram(addr, fmt):
        o = addr - VS1P_OVERLAY
        return struct.unpack(fmt, rom[o:o + struct.calcsize(fmt)])
    data = SSBtbl.fromROM(N64(rom))[0xB].extract('data')

    def anim(off):
        frames, _ = MF.simulate_anim(data, None, off, 2)
        v = frames[-1]                       # tracks: 0-2 eye, 4-6 at, 8 up x, 9 fovy
        return dict(eye=[v.get(i, 0.0) for i in (0, 1, 2)], at=[v.get(i, 0.0) for i in (4, 5, 6)],
                    fovy=v.get(9, 30.0))
    k = VS1P_FIGHTERS.index(name)
    # Remix's 1P mode: the CPU is framed by its match_pool entry's camera ("Model Scale":
    # SinglePlayerModes.asm; extras: config.yaml singleplayer.scale, default 6F80 = VS Fox's)
    remix_cam = int(str((cfg.get('singleplayer') or {}).get('scale', '6F80')), 16) \
        if (not a.rom and char_dir) else 0x6F80
    player = anim(ram(VS1P_FIGHTER_ANIMS + 4 * k, '>I')[0])
    desc = ram(VS1P_FIGHTER_DESCS + 28 * 6 * k, '>7f')          # (cobj_id 0: no allies)
    player.update(eye=list(desc[0:3]), at=list(desc[3:6]))
    cpu = {'Remix 1P': anim(remix_cam)}
    decal = vs1p_decal(data)
    for s, stage in enumerate(VS1P_STAGES):
        off = ram(VS1P_STAGE_ANIMS + 4 * s, '>I')[0]
        if stage is None or not off:
            continue
        cam = anim(off)
        if stage == 'VS Mario Bros.':
            desc = ram(VS1P_STAGE_DESCS + 28 * s, '>7f')
            cam.update(eye=list(desc[0:3]), at=list(desc[3:6]))
        cpu[stage] = cam
    return dict(fighter=name, player=player, cpu=cpu, decal=decal)


VS1P_DECAL = 0x1F10, 135, 104          # file 0xB: the 'VS' Sprite (sc1PIntroMakeVSDecal) + its screen position


def vs1p_decal(data):
    """The VS screen's 'VS' decal: (PIL image, x, y). An RGBA32 Sprite in bitmap strips (rows past
    the first in each 2-row pair have their 8-byte halves of each 16 bytes swapped, the TMEM layout)."""
    o, x, y = VS1P_DECAL
    w, h = struct.unpack_from('>hh', data, o + 4)
    nb = struct.unpack_from('>h', data, o + 0x28)[0]
    if data[o + 0x30] != 0 or data[o + 0x31] != 3:
        raise ValueError('VS decal: not an RGBA32 sprite')
    bm = struct.unpack_from('>H', data, o + 0x36)[0] * 4
    im = Image.new('RGBA', (w, h))
    y0 = 0
    for i in range(nb):
        b = bm + 0x10 * i
        w_img = struct.unpack_from('>h', data, b + 2)[0]
        bh = struct.unpack_from('>h', data, b + 0xC)[0]
        buf = struct.unpack_from('>H', data, b + 0xA)[0] * 4
        for r in range(min(bh, h - y0)):
            row = bytearray(data[buf + r * w_img * 4:buf + (r + 1) * w_img * 4])
            if r % 2:
                for k in range(0, len(row) - 15, 16):
                    row[k:k + 16] = row[k + 8:k + 16] + row[k:k + 8]
            im.paste(Image.frombytes('RGBA', (w, 1), bytes(row[:w * 4])), (0, y0 + r))
        y0 += bh
    return im, x, y


def source_info(kind, folder, a, name=None):
    """What was exported, for the import (ssb64_model.py import finds the folder to write back to):
    kind fighter / object / stage, the folder it came from (None: a ROM or loose files), its name."""
    return dict(kind=kind, folder=os.path.abspath(folder) if folder and not a.rom else None,
                rom=os.path.abspath(a.rom) if a.rom else None, name=name)


def folder_wallpaper(cfg, stage_dir, ground):
    """(background.bin, the Sprite's offset in it) of a stage folder, or None: header.bin's
    external pointer at MPGroundData.wallpaper says where."""
    path = os.path.join(stage_dir, 'background.bin')
    if not os.path.exists(path):
        return None
    kw = stage_files(cfg, stage_dir)
    header = open(kw['header_path'], 'rb').read()
    head = kw['header_ext_head']
    target = MF.chain(header, head).get(ground + wallpaper.FIELD) if head < 0x3FFFC else None
    return None if target is None else (open(path, 'rb').read(), target)


def save_wallpaper(ex, source):
    """wallpaper.png next to the export (Blender: behind the model in the Game Camera's view)."""
    path = os.path.join(ex.out, 'wallpaper.png')
    if os.path.exists(path):
        os.remove(path)
    if source is None:
        return
    try:
        wallpaper.decode_sprite(*source).save(path)
    except (struct.error, IndexError, ValueError) as e:
        print(f'  note: no wallpaper ({e})')
        return
    ex.manifest['wallpaper'] = 'wallpaper.png'


def rom_block_delta(data):
    """RAM address - ROM offset of Smash Remix's 0x80400000 block (None: not a Remix ROM), from its
    training menu's character name table: pointers to "Mario", "Fox", "Donkey Kong" ... "Kirby"."""
    mario, kirby = data.find(b'Mario\0Fox\0Donkey Kong\0'), 0
    kirby = data.find(b'Kirby\0', mario)
    if mario < 0 or kirby < 0:
        return None
    words = struct.unpack(f'>{len(data) // 4}I', data[:len(data) // 4 * 4])
    for i, w in enumerate(words[:-8]):
        if (0x80400000 <= w < 0x80800000 and words[i + 1] - w == 6 and words[i + 2] - w == 10
                and words[i + 8] - (w - mario) == kirby):
            return w - mario
    return None


def rom_stage_preview(rom_path, header):
    """[zoom, position or None] of a ROM stage on the Stage Select screen: Stages.asm's zoom_table /
    position_table, indexed by the stage id that uses its header file."""
    data = open(rom_path, 'rb').read()
    u32 = lambda o: int.from_bytes(data[o:o + 4], 'big')
    delta = rom_block_delta(data)
    if delta is None or header is None:
        return [0.5, None]
    blob = 0x80400000 - delta
    zooms = data.find(struct.pack('>9f', 0.5, 0.2, 0.6, 0.5, 0.3, 0.6, 0.5, 0.4, 0.2), blob)
    files = data.find(struct.pack('>I', 0x103), blob)            # (the stage file table's start)
    while files >= 0 and not (files % 4 == 0 and u32(files + 8) == 0x106 and u32(files + 16) == 0x105):
        files = data.find(struct.pack('>I', 0x103), files + 1)
    if zooms < 0 or files < 0:
        return [0.5, None]
    count = 0
    while u32(zooms + 4 * count):                        # (position_table follows; its id 0 is unset)
        count += 1
    sid = next((i for i in range(count) if u32(files + 8 * i) == header), None)
    if sid is None:
        return [0.5, None]
    p = u32(zooms + 4 * count + 4 * sid)
    return [struct.unpack_from('>f', data, zooms + 4 * sid)[0],
            list(struct.unpack_from('>3f', data, p - delta)) if p else None]


def load_rom_stage(rom, name, ap):
    """A stage's header file (decomp: Map file; MPGroundData at 0x14) from the ROM, and the file its geometry
    layers point into (its external chain: which file each pointer goes to is the
    entry's ID list, in chain order)."""
    key = name.upper()
    remix = remix_stages()
    if key in VANILLA_STAGES:
        header_id = VANILLA_STAGES[key]
    else:
        remix_name = key
        if remix_name.startswith('STG_'):
            remix_name = remix_name[4:]
        if remix_name.endswith('_HEADER'):
            remix_name = remix_name[:-7]
        if key in remix:
            header_id = remix[key]
        elif remix_name in remix:
            header_id = remix[remix_name]
        else:
            try:
                header_id = int(name, 16)
            except ValueError:
                ap.error(f'unknown stage {name!r} (choose from {", ".join(list(VANILLA_STAGES) + list(remix))}, '
                         'or a hex header file ID)')
    entries = SSBtbl.fromROM(N64(open(rom, 'rb').read()))
    if not 0 <= header_id < len(entries):
        ap.error(f'stage header file ID 0x{header_id:X} is outside the ROM file table (0..0x{len(entries) - 1:X})')
    entry = entries[header_id]
    header = entry.extract('data')
    ids = [int.from_bytes(entry.idx[i:i + 2], 'big') for i in range(0, len(entry.idx or b''), 2)]
    targets = MF.chain(header, entry.res) if entry.res is not None else {}
    links = list(targets)
    # Remix's headers have a 0x14-byte preamble, the original game's (Final Destination) don't:
    # MPGroundData.map_geometry (+0x40) is a pointer in either
    ground = MF.GROUND_DATA if MF.GROUND_DATA + 0x40 in links else 0
    layer_files = {ids[links.index(ground + 0x10 * L)] for L in range(MF.GROUND_LAYERS)
                   if ground + 0x10 * L in links}
    if not layer_files:
        raise SystemExit(f'stage header file 0x{header_id:X}: no geometry layers')
    stage_id = min(layer_files)
    if len(layer_files) > 1:
        print(f'  note: layers point into files {sorted(hex(x) for x in layer_files)}; '
              f'exporting those in 0x{stage_id:X}')
    stage_data, stage_ext = rom_external_data(entries, entries[stage_id])
    with tempfile.TemporaryDirectory() as temp_dir:
        hp, sp = os.path.join(temp_dir, 'header.bin'), os.path.join(temp_dir, 'stage.bin')
        open(hp, 'wb').write(header)
        open(sp, 'wb').write(stage_data)
        f = MF.load_stage(hp, sp, entry.tbl if entry.tbl is not None else 0x3FFFC,
                          entry.res if entry.res is not None else 0x3FFFC,
                          entries[stage_id].tbl if entries[stage_id].tbl is not None else 0x3FFFC,
                          ground=ground, stage_ext=stage_ext, only_file=(ids, links, stage_id))
    f.object.update(rom_header=header_id, rom_stage=stage_id, name=name)
    field = ground + wallpaper.FIELD
    if field in links:
        f.wallpaper = (entries[ids[links.index(field)]].extract('data'), targets[field])
    return f


def load_rom_item(rom, item):
    """A vanilla common item (VANILLA_ITEMS name) from the ROM -> MF.load_object fighter-like model."""
    entries = SSBtbl.fromROM(N64(open(rom, 'rb').read()))
    entry = entries[ITCOMMON_FILE]
    off = VANILLA_ITEMS[item]
    # the attributes point (external chain) into the item model file; which file each
    # external pointer goes to: the entry's ID list, in chain order
    attr = entry.extract('data')
    ids = [int.from_bytes(entry.idx[i:i + 2], 'big') for i in range(0, len(entry.idx or b''), 2)]
    links = list(MF.chain(attr, entry.res).keys()) if entry.res is not None else []
    if off not in links:
        raise SystemExit(f'{item}: no model pointer at 0x{off:X}')
    model_id = ids[links.index(off)]
    model_data, model_ext = rom_external_data(entries, entries[model_id])
    with tempfile.TemporaryDirectory() as temp_dir:
        ap_, mp_ = os.path.join(temp_dir, 'attr.bin'), os.path.join(temp_dir, 'model.bin')
        open(ap_, 'wb').write(attr)
        open(mp_, 'wb').write(model_data)
        f = MF.load_object(ap_, mp_, entry.tbl, entry.res, entries[model_id].tbl, off, model_ext)
    f.object.update(kind='item', rom_file=ITCOMMON_FILE, model_file=model_id, name=item)
    f.item_attr = attr[off:off + 0x48]                  # (ITAttributes: its weight bit, ...)
    return f


def load_object_args(a, ap, cfg, char_dir, out_dir):
    """MF.load_object from --object / --attr [--model] / --rom --item."""
    if a.item:
        if not a.rom:
            ap.error('--item requires --rom')
        return load_rom_item(a.rom, a.item)
    if a.object:
        if not char_dir:
            ap.error('--object needs CHAR_DIR (CHAR_DIR OUT_DIR)')
        kw = object_files(cfg, char_dir, a.object)
        if a.attr_offset is not None:
            kw['attr_offset'] = a.attr_offset
        f = MF.load_object(**kw)
        f.object.update(name=a.object, char_dir=char_dir, **{k: v for k, v in kw.items() if k.endswith('path')})
        return f
    ih, eh = (int(x, 16) for x in a.attr_heads.split(','))
    f = MF.load_object(a.attr, a.model, ih, eh, a.model_head,
                       a.attr_offset if a.attr_offset is not None else (eh if a.model and eh < 0x3FFFC else 0))
    f.object.update(attr_path=a.attr, model_path=a.model)
    return f


if __name__ == '__main__':
    main()
