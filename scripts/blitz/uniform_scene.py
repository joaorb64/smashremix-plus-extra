"""Read packed team material sets without editing Blitz's authored source."""
from __future__ import annotations
import hashlib
import json
import bpy
from scripts.blitz_humanoid.export_model import collect_material
from scripts.blitz.uniforms import TEAMS


def collect_costumes():
    raw=bpy.context.scene.get('blitz_uniform_sets')
    if not raw:raise ValueError('Save the four packed uniforms with scripts/blitz/author_uniforms.py first')
    saved=json.loads(raw)
    if len(saved)!=4 or tuple(item['team'] for item in saved)!=TEAMS:
        raise ValueError('Saved uniform set does not match all four requested teams')
    costumes=[]
    for index,item in enumerate(saved):
        if item['slot']!=index:raise ValueError('Saved costume indices must be contiguous')
        textures={}
        for source_name,variant_name in item['materials'].items():
            original=bpy.data.materials.get(source_name);variant=bpy.data.materials.get(variant_name)
            if original is None or variant is None:raise ValueError('Saved team material is missing')
            source=collect_material(original);selected=collect_material(variant)
            a,b=source.get('texture'),selected.get('texture')
            if a is None or b is None or source['color']!=selected['color']:
                raise ValueError('Team materials require matching native image surfaces')
            if any(a[field]!=b[field] for field in ('width','height','extension','filter','alpha')):
                raise ValueError('Team texture changed the native sampling/alpha contract')
            key=hashlib.sha256(a['rgba16']).hexdigest()
            if key in textures and textures[key]!=b['rgba16']:
                raise ValueError('Canonical texture deduplication merged distinct team tile roles')
            textures[key]=b['rgba16']
        costumes.append(dict(team=item['team'],textures=textures))
    return costumes


def apply_costume(index):
    """Select the same saved materials only in this temporary preview scene."""
    saved=json.loads(bpy.context.scene.get('blitz_uniform_sets','[]'))
    if not 0<=index<len(saved):raise ValueError('Unknown saved team costume')
    mapping=saved[index]['materials']
    for obj in bpy.context.scene.objects:
        if obj.type!='MESH':continue
        for slot in obj.material_slots:
            if slot.material and slot.material.name in mapping:
                slot.material=bpy.data.materials[mapping[slot.material.name]]
    return saved[index]['team']
