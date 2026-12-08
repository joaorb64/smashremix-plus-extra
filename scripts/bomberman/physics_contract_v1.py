"""Explicit source contract for Bomberman's geometry-derived push range."""
import hashlib
import json
import math
from pathlib import Path
import struct
import yaml

SCHEMA='bomberman-neutral-core-push-range-v1'
PROFILE='physics_source/profile.json'
ATTRIBUTE='push_range_width'


def sha(raw):return hashlib.sha256(raw).hexdigest()


def json_bytes(value):return (json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()


def strict_json(raw):
    def unique(pairs):
        result={}
        for key,value in pairs:
            if key in result:raise ValueError('Duplicate physics JSON key: '+key)
            result[key]=value
        return result
    def invalid(value):raise ValueError('Nonfinite physics JSON number: '+value)
    return json.loads(raw.decode('utf-8'),object_pairs_hook=unique,parse_constant=invalid)


def yaml_bytes(config,newline):
    if newline not in ('LF','CRLF'):raise ValueError('Unknown config newline contract')
    raw=yaml.safe_dump(config,sort_keys=False,default_flow_style=None).encode('utf-8')
    return raw if newline=='LF'else raw.replace(b'\n',b'\r\n')


def marker(raw):
    return dict(schema=SCHEMA,profile=PROFILE,profile_sha256=sha(raw),base_producer='export_v11',attribute=ATTRIBUTE,value=72.0)


def validate(package,raw,source_scene=None):
    from scripts.bomberman.measure_neutral_core_v1 import measure
    package=Path(package);profile=strict_json(raw)
    if profile.get('schema')!=SCHEMA or profile.get('attribute')!=ATTRIBUTE or profile.get('source_core_draw_joints')!=[2,8]:raise ValueError('Unsupported fixed physics profile')
    for key,wanted in (('old_value',112.5),('reserve_world',1.0),('value',72.0)):
        value=profile.get(key)
        if type(value)not in(int,float)or not math.isfinite(value)or value!=wanted:raise ValueError('Wrong physics '+key)
    subjects=profile['source_sha256']
    if set(subjects)!={'main.bin','character.bin','animations/IDLE.bin','bomberman.blend'}:raise ValueError('Incomplete physics subject identity')
    for name in ('main.bin','character.bin','animations/IDLE.bin','bomberman.blend'):
        path=Path(source_scene)if name=='bomberman.blend'and source_scene is not None else package/name
        if sha(path.read_bytes())!=subjects[name]:raise ValueError('Changed physics subject '+name)
    measured=measure(package)
    if measured['current_raw_jostle_halfwidth']!=112.5 or measured['current_jostle_offset']!=0.0:raise ValueError('Source Main must retain original push fields')
    if len(measured['rows'])!=484 or measured['maximum_core_halfextent_world'].hex()!=profile['maximum_core_halfextent_hex']or math.ceil(measured['maximum_core_halfextent_world']+profile['reserve_world'])!=72:raise ValueError('Actual complete neutral-core measurement differs')
    if sha(json_bytes(measured['rows']))!=profile['measurement_rows_sha256']or measured['geometry']!=profile['packed_core_geometry']:raise ValueError('Changed packed core geometry or poses')
    rows=profile['native_costume_geometry'];keys=[(r['detail'],r['costume'])for r in rows]
    if len(keys)!=10 or any(type(c)is not int for d,c in keys)or set(keys)!={(d,c)for d in('hi','lo')for c in range(5)}:raise ValueError('Ten native costume/detail cases required')
    for detail in('hi','lo'):
        native=[r for r in rows if r['detail']==detail];first=native[0]['native_core']
        for row in native:
            if row['passed']is not True or row['model_sha256']!=subjects['character.bin']or row['native_core']!=first or len(row['receipt_sha256'])!=64:raise ValueError('Native geometry evidence differs')
        if [r['source_joint']for r in first]!=[2,8]or any(r['native_game_joint']!=r['source_joint']+4 or r['DL_offset']!=measured['geometry'][detail]['core_DL_offsets'][str(r['source_joint'])]for r in first):raise ValueError('Native base-part selection differs from measured geometry')
    return dict(profile=profile,measurement=measured,marker=marker(raw))


def check_source(package,manifest,source_scene=None):
    package=Path(package);enabled=manifest.get('owned_physics');directory=package/'physics_source';cfg=yaml.safe_load((package/'config.yaml').read_bytes())
    if enabled is None:
        if directory.exists()or any(n.startswith('physics_source/')for n in manifest.get('files',{}))or ATTRIBUTE in cfg.get('attributes',{}):raise ValueError('Physics input/override requires its explicit profile')
        return None
    if not directory.is_dir()or{p.name for p in directory.iterdir()}!={'profile.json'}:raise ValueError('Incomplete or unknown physics inputs')
    raw=(package/PROFILE).read_bytes()
    if enabled!=marker(raw)or manifest['files'].get(PROFILE)!=sha(raw):raise ValueError('Physics marker/input hash differs')
    value=cfg.get('attributes',{}).get(ATTRIBUTE)
    if type(value)not in(int,float)or value!=72:raise ValueError('Selected source config lacks its derived named attribute')
    contract=validate(package,raw,source_scene);base=dict(cfg);base['attributes']=dict(cfg['attributes']);del base['attributes'][ATTRIBUTE]
    if sha(yaml_bytes(base,contract['profile']['config_newline']))!=contract['profile']['base_config_sha256']:raise ValueError('Unrelated config changes outside physics profile')
    return contract


def configuration(base_raw,profile):
    if sha(base_raw)!=profile['base_config_sha256']:raise ValueError('Frozen V11 config baseline differs')
    cfg=yaml.safe_load(base_raw)
    if ATTRIBUTE in cfg.get('attributes',{}):raise ValueError('V11 unexpectedly emitted a physics override')
    if yaml_bytes(cfg,profile['config_newline'])!=base_raw:raise ValueError('Baseline serializer parity failed')
    cfg['attributes']=dict(cfg.get('attributes',{}));cfg['attributes'][ATTRIBUTE]=72.0
    return yaml_bytes(cfg,profile['config_newline'])


def audit_processed_main(before,after,attribute_base):
    """Independent oracle after the existing processor writes the named field."""
    at=attribute_base+0x80
    if len(before)!=len(after)or not 0<=at<=len(before)-4 or before[at:at+4]!=struct.pack('>f',112.5):raise ValueError('Unexpected processed Main baseline')
    expected=bytearray(before);struct.pack_into('>f',expected,at,72.0)
    if after!=expected:raise ValueError('Processed Main differs beyond the declared width')
    return dict(offset=at,old_value=112.5,new_value=72.0,changed_byte_offsets=[i for i,(a,b)in enumerate(zip(before,after))if a!=b],all_other_processed_Main_bytes_exact=True)
