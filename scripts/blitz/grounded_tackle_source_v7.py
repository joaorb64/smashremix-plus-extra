"""Closed explicit original92 + one grounded-tackle Action (actual93) role."""
from __future__ import annotations
import base64
import json
from scripts.blitz import owned_movement_source_v1 as O

SCHEMA='blitz-private-owned92-plus-one-grounded-tackle-Action-source-v7'
PROFILE='grounded_tackle_source.json'
PARENT_SHA='547e55699679119998d2ccc289c2a5a42806b2e35dcf9d5fcfdb24f496c72799'
ACTION='BLITZ_GROUNDED_TACKLE_V7_DSP_GROUND'
OLD92_RECORDS_SHA='4440dfa95ae12dbb5cba9183654c9b35ea2311346e1c8a9d9150da677522875b'


def guard(package,expected_profile_sha256=None):
    package=O.chain(package);actual=O.inventory(package);raw=(package/PROFILE).read_bytes();d=json.loads(raw)
    O.need(raw==O.canonical(d)+b'\n' and d['schema']==SCHEMA,'Explicit canonical owned93 source role required')
    if expected_profile_sha256:O.need(O.sha(raw)==expected_profile_sha256,'Expected actual93 source profile differs')
    parent_raw=(package/O.PROFILE).read_bytes();parent=json.loads(parent_raw)
    O.need(O.sha(parent_raw)==d['parent_owned92_profile_sha256']==PARENT_SHA,'Retained original92 metadata differs')
    old={**parent['source_payload_RAW_sha256'],O.PROFILE:PARENT_SHA}
    O.need(len(old)==122 and d['parent_payload_RAW']==old,'Authenticated whole122 predecessor map differs')
    current=d['current_payload_RAW'];O.need(set(current)==set(old),'Actual93 payload domain differs')
    O.need({n for n in old if old[n]!=current[n]}=={'blitz.blend','animation_sources.json','animations/DSP_GROUND.bin'},
           'Ground-only source changed a protected predecessor input')
    required={*current,PROFILE};extra=set(actual)-required
    O.need(extra<={'blitz.blend1'} and required<=set(actual),'Unexpected/missing actual93 source path')
    O.need({n:actual[n] for n in current}==current,'Actual93 payload bytes differ')
    O.need(d['Action_count']==93 and d['old_Action_count']==92 and
           O.sha(O.canonical(d['old92_Action_records']))==OLD92_RECORDS_SHA and
           set(d['new_Action_records'])=={ACTION},'Complete original92 + one actual GroundV7 record required')
    O.need(d['source_scene_sha256']==current['blitz.blend'] and d['source_assets_sha256']==O.ASSETS_SHA and
           d['original_ROM_sha256']==O.ORIGINAL_ROM_SHA,'Actual93 source/rig/assets/ROM identity differs')
    previous=base64.b64decode(d['parent_animation_sources_RAW_base64'],validate=True)
    O.need(O.sha(previous)==old['animation_sources.json'],'Actual original92 binding RAW differs')
    want=json.loads(previous);want['DSP_GROUND']['action']=ACTION
    bindings=json.loads((package/'animation_sources.json').read_bytes())
    O.need(len(bindings)==73 and bindings==want==d['active_bindings'],'Only the GroundV7 binding may change')
    files=d['generated83_SHA256'];O.need(len(files)==83 and set(files)==set(parent['generated83_RAW_sha256']),
                                       'Complete actual83 output domain differs')
    O.need(all(current[n]==h for n,h in files.items()) and
           {n for n,h in files.items() if h!=parent['generated83_RAW_sha256'][n]}=={'animations/DSP_GROUND.bin'},
           'AIR/current6/other72 motions/model/Main/uniform outputs changed')
    contact=d['source_and_decoded_contact_checks']
    O.need([r['tick'] for r in contact['decoded_rows']]==[n/4 for n in range(100,181)] and
           contact['maximum_decoded_support_relative_world']<=2 and contact['maximum_decoded_extra_body_sink_world']<=2 and
           contact['relative_transport_budget_world']==2 and contact['absolute_floor_acceptance_claim'] is False,
           'Explicit reference-relative saved/decoded support contract differs')
    active=d['active_decoded_geometry'];O.need([r['tick'] for r in active]==[n/4 for n in range(36,101)] and
        max(r['body_world'] for r in active)<=2 and max(r['hurt_world'] for r in active)<=2,'Active65 body/hurt contract differs')
    O.need(d['source_prefix0_25_and45_46_exact'] is True and d['source_reload_channel_error']==0,
           'Actual93 source prefix/endpoints/save-readback contract differs')
    return dict(profile=d,profile_sha256=O.sha(raw),inventory=actual,
                required_inventory={n:actual[n] for n in sorted(required)},parent_profile=parent)
