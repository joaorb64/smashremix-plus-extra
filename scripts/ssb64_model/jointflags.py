"""The matrix flags of a joint's DObjDesc id word (the bits above its depth, decomp gcDecideDObj3TransformsKind).
build_blend.py keeps them on each joint bone (n64_joint_flags, edited in Bone > N64 Joint Flags),
blend_to_gltf.py passes them on in costumes.json, the importers write them back with apply()."""
import json
import os

MASK = 0xF000


def load(work_dir):
    """{bone name: flags} of the joint bones that have the property (others keep the file's bits)."""
    p = os.path.join(work_dir, 'costumes.json')
    if not os.path.exists(p):
        return {}
    with open(p) as fh:
        return json.load(fh).get('joint_flags') or {}


def apply(word, flags, bone):
    return (word & ~MASK) | (flags[bone] & MASK) if bone in flags else word
