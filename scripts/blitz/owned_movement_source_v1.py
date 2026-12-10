"""Closed owned-source contract for the reviewed six-Action Blitz layer.

Historical receipts are inert provenance. Routine validation reads this package
and locked code only; it does not require the original private study directory.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import stat

SCHEMA='blitz-owned-original86-plus-six-movement-Actions-source-v1'
PROFILE='movement_source.json'
SOURCE_MAP_SHA='75c330c7516694563c39fc81276b2cffb015329fe7e0804907128f96dba03bd6'
OLD86_SHA='34d7059dec86ae7f5075d8a15333572ffdd9dd692aa833b04ac3ec8a74fbca32'
GENERATED_MAP_SHA='0b2f7c836ceb7052e876e89a082e255befe1bf8be1dc661778c4e4412199132f'
SCENE_SHA='af86babbb85819cde83e04fe451ad04bea7643af24c063401f7b5a8c07fe03de'
ASSETS_SHA='96f0c716f89a0290b0e184175d9d4daab41b37ac00b6783f09b66f775c04238b'
ORIGINAL_ROM_SHA='cf2e1875a9b136975e03799feb1ef38d1c351ec153017ce077e3092c72627846'
SLOTS=('DASH','RUN_BRAKE','FALL','FALL_SPECIAL','LANDING','LANDING_SPECIAL')


def need(ok,message):
    if not ok:raise ValueError(message)


def sha(raw):return hashlib.sha256(raw).hexdigest()


def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()


def chain(path):
    path=Path(path).absolute()
    for node in [*reversed(path.parents),path]:
        if not node.exists():continue
        s=node.lstat()
        need(not stat.S_ISLNK(s.st_mode) and not getattr(s,'st_file_attributes',0)&0x400,
             'Reparse path refused: '+str(node))
    return path


def inventory(root):
    root=chain(root);result={}
    for p in sorted(root.rglob('*')):
        chain(p);s=p.lstat()
        if stat.S_ISREG(s.st_mode):result[p.relative_to(root).as_posix()]=sha(p.read_bytes())
        else:need(stat.S_ISDIR(s.st_mode),'Nonregular owned source input')
        need(len(result)<=512,'Owned Blitz inventory exceeds declared bound')
    return result


def guard(package):
    package=chain(package);files=inventory(package)
    raw=(package/PROFILE).read_bytes();data=json.loads(raw)
    need(raw==canonical(data)+b'\n','Canonical owned source JSON required')
    need(data['schema']==SCHEMA,'Explicit owned movement source role required')
    expected=data['source_payload_RAW_sha256']
    need(len(expected)==121 and sha(canonical(expected))==SOURCE_MAP_SHA,
         'Exact earned121-payload source set required')
    need(sha(canonical(data['original86_Action_records']))==OLD86_SHA
         and len(data['original86_Action_records'])==86,'Complete authenticated original86 records required')
    need(sha(canonical(data['generated83_RAW_sha256']))==GENERATED_MAP_SHA
         and len(data['generated83_RAW_sha256'])==83,'Exact current83-output contract required')
    need(data['source_scene_sha256']==SCENE_SHA==expected['blitz.blend']
         and data['source_assets_sha256']==ASSETS_SHA,'Current source scene/assets identity differs')
    need(data['original_ROM_sha256']==ORIGINAL_ROM_SHA,'Locked original ROM identity differs')
    required={*expected,PROFILE};extra=set(files)-required
    # Preserve this specifically named Blender backup if present. It is neither
    # a routine export prerequisite nor a broad ignored-file policy.
    need(extra<= {'blitz.blend1'} and required<=set(files),'Unexpected/missing owned source paths')
    need({n:files[n] for n in expected}==expected,'Owned source payload bytes differ')
    bindings=json.loads((package/'animation_sources.json').read_bytes())
    need(len(bindings)==73 and data['active_six_bindings']=={s:bindings[s] for s in SLOTS},
         'Actual active six bindings differ')
    for s in SLOTS:
        need(bindings[s]['action']=='BLITZ_MOVEMENT_POLISH_V3_'+s,'Wrong active owned Action: '+s)
    need(data['Action_count']==92 and data['original_Action_count']==86,'Exact named appended layer required')
    return dict(profile=data,inventory=files,required_inventory={n:files[n] for n in sorted(required)},
        optional_backup_present='blitz.blend1' in extra,profile_sha256=sha(raw))
