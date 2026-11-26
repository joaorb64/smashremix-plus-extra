"""Verify the actual ROM model/HUD processing and refreshed CSS portrait."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import yaml

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tests'))
from SSB import N64,SSBtbl
from blitz_mips import symbols
from scripts.drmundo.verify_animation_heap import NativeRom
from scripts.blitz_humanoid.profile import chain,target
from smashremix_extra.character import hud_icons
from smashremix_extra.image_appender import get_image_data,rgba5551,interleave


def sha(data):return hashlib.sha256(data).hexdigest()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use shared heavy lease')
    ap=argparse.ArgumentParser();ap.add_argument('--capture',type=Path,required=True);args=ap.parse_args()
    folder=args.capture.resolve();build=json.loads((folder/'build.json').read_text());package=ROOT/'extra_characters/CuChulainn'
    for name,digest in build['package_source_hashes'].items():
        if sha((package/name).read_bytes())!=digest:raise ValueError('Package differs from frozen build: '+name)
    review=json.loads((package/'visual-review.json').read_text());manifest=json.loads((package/'source-manifest.json').read_text())
    if review['source_blend_sha256']!=manifest['blend_sha256'] or sha((package/'cu_chulainn.blend').read_bytes())!=review['source_blend_sha256']:
        raise ValueError('Build/source/review scene mismatch')
    rom=NativeRom(Path(build['rom']));labels=symbols(Path(build['symbols']))
    if sha(rom.data)!=build['rom_sha256'] or sha(Path(build['symbols']).read_bytes())!=build['symbols_sha256']:
        raise ValueError('Captured ROM/symbols changed')
    table=SSBtbl.fromROM(N64(rom.data));base=labels['Character.CUCHULAINN_character_struct']
    model_id=rom.word(base+0xc);actual=bytes(table[model_id].extract('data'))
    config=yaml.safe_load((package/'config.yaml').read_text());offsets=config['offsets'];profile=json.loads((package/'profile.json').read_text())
    source=(package/'character.bin').read_bytes();expected=bytearray(source)
    if sha(source)!=review['model_sha256']:raise ValueError('Reviewed raw model changed')
    icons=hud_icons.HudIcons((package/'main.bin').read_bytes(),int(offsets['main'][0],16),int(offsets['main'][1],16),
        (package/'main_reqlist.txt').read_text().splitlines(keepends=True))
    if not icons.ok:raise ValueError(icons.reason)
    head=int(offsets['character'][0],16)
    if (package/'hud.png').is_file():hud_icons.replace_emblem(icons,expected,head,str(package/'hud.png'))
    paths=hud_icons.stock_icon_paths(str(package),config['num_costumes']);palettes=hud_icons.replace_stock_icon(icons,expected,head,paths)
    _,luts=hud_icons.build_palette_array(icons,expected,head,config['num_costumes'],palettes)
    hud_icons.fix_transparent_colors(expected,luts)
    # Only external dependency relocation words change when the appender assigns
    # real resource IDs. All model/vertex/color/stock bytes must otherwise match.
    external=profile['donor']['character']['resource_head'];fields=chain(expected,external)
    if fields!=chain(actual,external):raise ValueError('Compiled model external pointer structure differs')
    masked=bytearray(actual);masked_expected=bytearray(expected)
    for field in fields:masked[field:field+4]=masked_expected[field:field+4]=bytes(4)
    if masked!=masked_expected:raise ValueError('ROM model/stock palette differs from exact reviewed-source processing')
    smooth_joints=manifest.get('native_vertex_color_proof',{}).get('explicit_smooth_geometry_joints',[])
    for joint in smooth_joints:
        field=profile['descriptor']['high_offset']+joint*profile['descriptor']['stride_bytes']+4
        display=target(actual,field)
        if struct.unpack_from('>II',actual,display+16)!=(0xd9fdffff,0x00200005):
            raise ValueError('Compiled body joint lacks explicit native smooth shading')
    if 'native_vertex_color_proof' in manifest and not smooth_joints:raise ValueError('No explicit native smooth shading proof')
    smooth_variants=manifest.get('native_vertex_color_proof',{}).get('explicit_smooth_variants',[])
    for name in smooth_variants:
        display=manifest['props']['variants'][name]['display']
        if struct.unpack_from('>II',actual,display+16)!=(0xd9fdffff,0x00200005):
            raise ValueError('Compiled colored variant lacks explicit native smooth shading')
    # processor.py explicitly appends CSS portraits into resource0xA05 and emits
    # this captured offset to the Sprite, whose preceding16B bitmap holds pixels.
    # Bass exports labels, not compile-time constants. Follow the actual
    # per-character compiled CSS table used by the portrait route.
    portrait_table=labels['CharacterSelect.portrait_offset_by_character_table']
    fighter=rom.fighter_id(base);sprite=rom.word(portrait_table+fighter*4)
    css=bytes(table[0xA05].extract('data'));bitmap=sprite-0x10
    if struct.unpack_from('>h',css,bitmap)[0]!=32 or struct.unpack_from('>h',css,bitmap+12)[0]!=32:
        raise ValueError('Compiled portrait dimensions differ')
    pixels,width,height=get_image_data(str(package/'portrait.png'));portrait=rgba5551(pixels);interleave(portrait,height)
    pixel_start=target(css,bitmap+8)
    if css[pixel_start:pixel_start+len(portrait)]!=portrait:raise ValueError('ROM CSS portrait pixels differ from the refreshed design')
    proof=dict(character='CuChulainn',rom_sha256=build['rom_sha256'],fighter_id=build['fighter_id'],
        source_blend_sha256=review['source_blend_sha256'],raw_native_model_bytes=len(source),processed_native_model_bytes=len(actual),
        model_resource=model_id,all_model_vertices_colors_and_six_stock_palettes_match_reviewed_source=True,
        stock_png_sha256=sha((package/'stock_icon_0.png').read_bytes()),css_portrait_resource=0xA05,
        css_portrait_sprite_offset=sprite,css_portrait_pixel_offset=pixel_start,css_portrait_exact_pixel_bytes=len(portrait),
        portrait_png_sha256=sha((package/'portrait.png').read_bytes()),css_portrait_matches_refreshed_source=True,
        all12_action_binaries_preserved=manifest['visual_revision']['all_native_actions_markers_rig_profile_functional_props_exact'],
        explicit_native_smooth_geometry_joints_verified=smooth_joints,
        explicit_native_smooth_variants_verified=smooth_variants,
        live_gameplay_verified=False)
    (folder/'visual-verification.json').write_text(json.dumps(proof,indent=2)+'\n');print(json.dumps(proof,indent=2))


if __name__=='__main__':main()
