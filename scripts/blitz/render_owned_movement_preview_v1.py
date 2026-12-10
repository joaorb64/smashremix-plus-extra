"""Private binding-aware routine preview; preserves the existing renderer file.

Run inside Blender with its normal render_preview.py arguments. This executes
the reviewed source-only proposal in a private namespace, no shared patch.
"""
from __future__ import annotations
from pathlib import Path
import sys

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz.prepare_binding_preview_patch_v1 import proposal,SOURCE
from scripts.blitz import owned_movement_source_v1 as O


def main():
    import argparse
    import bpy
    p=argparse.ArgumentParser(allow_abbrev=False,add_help=False)
    p.add_argument('--profile',type=Path,required=True)
    p.add_argument('--output-dir',type=Path,required=True)
    args,_=p.parse_known_args(sys.argv[sys.argv.index('--')+1:])
    package=O.chain(args.profile.parent);output=O.chain(args.output_dir)
    O.need(not output.exists() and output!=package and package not in output.parents
           and output not in package.parents,'Fresh disjoint owned preview output required')
    subject=O.guard(package);before=subject['inventory']
    source=Path(bpy.data.filepath).absolute()
    O.need(source==(package/'blitz.blend').absolute() and O.sha(source.read_bytes())==O.SCENE_SHA,
           'Open the authenticated owned92 scene for this preview')
    raw=SOURCE.read_bytes();text=proposal(raw)
    ns=dict(__name__='_blitz_owned_binding_preview_private',__file__=str(SOURCE))
    exec(compile(text,str(SOURCE)+'::<owned-active-bindings-only>','exec'),ns)
    ns['main']()
    O.need(SOURCE.read_bytes()==raw and O.inventory(args.profile.parent)==before,
           'Owned preview changed source or original renderer')


if __name__=='__main__':main()
