"""Stage only the selected real mesh, diffuse sources and native pixel tiles.

Incoming ZIPs and unwanted alternate/frozen variants never enter the package.
The original OBJ/MTL and diffuse files remain editable/reproducible source assets.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.scorpion.mk4_source import read_source

ARCHIVE_SHA='cc440984342ef78a3b71682a4c5c02560f41dbacaabcadff4424c3b9f46bd991'


def stage(source_folder,texture_folder,output):
    source_folder=Path(source_folder);texture_folder=Path(texture_folder);output=Path(output)
    source=read_source(source_folder);records={}
    for path in (source_folder/'Scorpion.obj',source_folder/'Scorpion.mtl',*source['maps'].values()):
        relative='source/mk4/'+path.name
        destination=output/relative;destination.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(path,destination)
        records[relative]=dict(bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    textures=json.loads((texture_folder/'textures.json').read_text())
    for name in ('textures.json',*(tile['file'] for tile in textures['tiles'])):
        relative='textures/mk4/'+name;destination=output/relative
        destination.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(texture_folder/name,destination)
    manifest=dict(schema='scorpion-model-sources-v2',visual_status='Actual user-selected MK4 source fitted to preserved native26 rig; live acceptance pending',
        user_selected_source=dict(url='https://models.spriters-resource.com/nintendo_64/mortalkombat4/asset/348275/',
            game='Mortal Kombat 4',platform='Nintendo 64',uploader='BillyGaming964',
            acquisition='User supplied exact ZIP; no browser challenge bypass',archive_bytes=574401,archive_sha256=ARCHIVE_SHA,
            installed=True,selected='Scorpion/Scorpion.obj + Scorpion.mtl + 24 referenced diffuse PNGs only',
            excluded='Alternate/frozen/recolor meshes and their textures',source_rig=False,source_animations=False),
        installed_source=dict(kind='Actual game geometry and diffuse; authored rigid fit to existing native skeleton',
            scene='scorpion.blend',source_vertices=417,source_triangles=621,source_materials=24,
            texture_transform='Full original RGBA pixels; row split and repeated-edge column padding to <=4KB RGBA16 tiles; no resize',
            fit_script='scripts/scorpion/mk4_fit.py',import_script='scripts/scorpion/import_mk4.py',
            custom_spear_actions_and_projectile_retained=True),source_files=records)
    (output/'model_sources.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return manifest


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True)
    p.add_argument('--textures',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();stage(a.source,a.textures,a.output)
