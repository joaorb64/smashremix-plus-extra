"""Exact existing appender processing for a captured matched42 model.

Raw editable source and the processed File payload are distinct. Reproduce
the existing stock/HUD palette operations; only external resource relocation
words may then differ. Never accept a geometry-only or ignored-study fallback.
"""
import hashlib
import json
from pathlib import Path
import yaml

from scripts.blitz_humanoid.profile import chain
from scripts.cu_chulainn import hurley_contract as C
from smashremix_extra.character import hud_icons


def digest(data):return hashlib.sha256(data).hexdigest()


def equal_except_external_words(actual,expected,head,label):
    actual,expected=bytes(actual),bytes(expected)
    if len(actual)!=len(expected):raise ValueError(label+' processed length differs from exact source processing')
    fields=chain(expected,head)
    if fields!=chain(actual,head):raise ValueError(label+' actual external relocation structure changed')
    left,right=bytearray(actual),bytearray(expected)
    for field in fields:left[field:field+4]=right[field:field+4]=bytes(4)
    if left!=right:raise ValueError(label+' differs outside actual external resource relocation words')
    return dict(actual_bytes=len(actual),expected_processing_sha256=digest(expected),actual_payload_sha256=digest(actual),external_relocation_fields=fields,all_other_bytes_exact=True)


def expected_model(package):
    package=Path(package);proof,_=C.guard(package);profile=C.read(package/'profile.json');config=yaml.safe_load((package/'config.yaml').read_text());offsets=config['offsets'];raw=(package/'character.bin').read_bytes();model=bytearray(raw)
    if digest(raw)!=json.loads(proof['source_reexport_RAW'])['model']['sha256']:raise ValueError('Actual immutable reviewed raw source model required')
    icons=hud_icons.HudIcons((package/'main.bin').read_bytes(),int(offsets['main'][0],16),int(offsets['main'][1],16),(package/'main_reqlist.txt').read_text().splitlines(keepends=True))
    if not icons.ok:raise ValueError(icons.reason)
    head=int(offsets['character'][0],16)
    if(package/'hud.png').is_file():hud_icons.replace_emblem(icons,model,head,str(package/'hud.png'))
    paths=hud_icons.stock_icon_paths(str(package),config['num_costumes']);palettes=hud_icons.replace_stock_icon(icons,model,head,paths);_,luts=hud_icons.build_palette_array(icons,model,head,config['num_costumes'],palettes);hud_icons.fix_transparent_colors(model,luts)
    return bytes(model),dict(raw_source_model_sha256=digest(raw),source_sha256=C.SOURCE,expected_processed_model_sha256=digest(model),raw_source_bytes=len(raw),expected_processed_bytes=len(model),stock_sources={Path(p).name:C.sha(p)for p in paths},num_costumes=config['num_costumes'],existing_appender_HUD_stock_palette_and_transparent_color_operations=True),profile


def verify_model(package,actual):
    expected,report,profile=expected_model(package);report['comparison']=equal_except_external_words(actual,expected,profile['donor']['character']['resource_head'],'Captured Cu model/HUD/stock')
    return report


def verify_main(package,actual):
    package=Path(package);C.guard(package);profile=C.read(package/'profile.json')
    return equal_except_external_words(actual,(package/'main.bin').read_bytes(),profile['donor']['main']['resource_head'],'Captured Cu Main/attributes')
