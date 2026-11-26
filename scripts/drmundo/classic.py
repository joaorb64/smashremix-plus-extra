"""Classic Mundo source selection; native rig fitting is a separate operation."""
from __future__ import annotations
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[2]
LOCK=Path(__file__).with_name('classic-source-lock.json')
SYRINGE_INFLUENCES=frozenset((8,9))


def syringe_triangle(vertices):
    # The source's seven disconnected syringe components are rigidly weighted
    # to8/9; the tiny shoulder attachment remains part of those same islands.
    return sum(weight for vertex in vertices for bone,weight in zip(vertex.bones,vertex.weights)
               if bone in SYRINGE_INFLUENCES)/3>.5


def source_identity(folder):
    from PIL import Image
    lock=json.loads(LOCK.read_text())
    for name,record in lock['files'].items():
        path=Path(folder)/name
        if name.endswith('.png'):
            with Image.open(path) as image:
                rgba=image.convert('RGBA')
                if list(rgba.size)!=record['pixel_size'] or hashlib.sha256(rgba.tobytes()).hexdigest()!=record['rgba_sha256']:
                    raise ValueError('Classic diffuse pixels differ from selected source')
        elif hashlib.sha256(path.read_bytes()).hexdigest()!=record['sha256']:
            raise ValueError('Classic mesh differs from selected source')
    return lock


def owner(bone):
    # Original SKL is unavailable in this extracted archive. These anatomical
    # regions are calibrated from the actual source influence/position ranges,
    # not claimed extracted source bone names or animation bindings.
    groups={
        'pelvis':(0,27),'spine':(1,),'neck':(2,), 'head':(3,4,5,6),
        'upper_arm.L':(7,10),'forearm.L':(11,), 'hand.L':(12,13,14,15,16),
        'upper_arm.R':(17,18),'forearm.R':(19,), 'hand.R':(20,21,22,23,24,25,26),
        'thigh.R':(28,), 'shin.R':(29,), 'foot.R':(30,31),
        'thigh.L':(32,), 'shin.L':(33,), 'foot.L':(34,35),
    }
    for region,indices in groups.items():
        if bone in indices:return region
    if bone in SYRINGE_INFLUENCES:raise ValueError('Syringe influence reached fitted body')
    raise ValueError(f'Unknown classic source influence{bone}; inspect before assigning')
