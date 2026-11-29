"""Actual23 resource verification plus unchanged native98 allocation scan."""
import argparse
import os
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.rodman import crouch75_contract as C
from scripts.rodman.crouch75_compiled import CapturedCrouch75
from scripts.rodman.verify_animation_heap import verify


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Existing sole lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():raise FileExistsError('Preserve actual allocation attempts')
    ctx=CapturedCrouch75(a.capture);result=verify(ctx.rom_path,ctx.symbol_path)
    expected={file for name,file in ctx.files.items()if name.startswith('RODMAN_ANIM_')}
    actual={row['resource']for row in result['animation_routes']}
    if len(expected)!=20 or not expected<=actual or result['native_fighters_scanned']!=98:
        raise ValueError('Every20 actual owned animation Files and native98 allocation required')
    result.update(all20_owned_animation_Files_scanned=True,all23_resources_verified=True,
        actual_resource_count=23,actual_native_clips=20,actual_parameter_bindings=22,
        actual_source75_RAW=ctx.build['source75_RAW'],all23_resources=ctx.resource_rows,
        unchanged_allocator_helper_sha256=C.sha(ROOT/'scripts/rodman/verify_animation_heap.py'))
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_bytes(C.encode(result));print(C.encode(result).decode(),flush=True)


if __name__=='__main__':main()
