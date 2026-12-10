"""Explicit portable private94 role; never projects its scene into owned92."""
from __future__ import annotations
import base64
import json
from pathlib import Path
from scripts.blitz import owned_movement_source_v1 as O

SCHEMA='blitz-private-owned92-plus-two-supported-tackle-join-Actions-source-v6'
PROFILE='tackle_join_source.json'
PARENT_PROFILE_SHA='547e55699679119998d2ccc289c2a5a42806b2e35dcf9d5fcfdb24f496c72799'
SLOTS=('DSP_GROUND','DSP_AIR')


def guard(package,expected_profile_sha256=None):
    package=O.chain(package);actual=O.inventory(package);raw=(package/PROFILE).read_bytes();data=json.loads(raw)
    O.need(raw==O.canonical(data)+b'\n' and data['schema']==SCHEMA,'Explicit canonical private94 source role required')
    if expected_profile_sha256:O.need(O.sha(raw)==expected_profile_sha256,'Expected qualified private94 profile differs')
    parent_raw=(package/O.PROFILE).read_bytes()
    O.need(O.sha(parent_raw)==data['parent_owned92_profile_sha256']==PARENT_PROFILE_SHA,
           'Exact retained owned92 parent metadata required')
    parent=json.loads(parent_raw);old={**parent['source_payload_RAW_sha256'],O.PROFILE:PARENT_PROFILE_SHA}
    O.need(data['parent_payload_RAW']==old and len(old)==122,'Whole authenticated122 predecessor map required')
    current=data['current_payload_RAW'];O.need(set(current)==set(old),'Current payload domain differs from true parent')
    changed={n for n in old if old[n]!=current[n]}
    O.need(changed=={'blitz.blend','animation_sources.json',*(f'animations/{s}.bin' for s in SLOTS)},
           'Private94 changed a protected parent input')
    required={*current,PROFILE};extra=set(actual)-required
    O.need(extra<={'blitz.blend1'} and required<=set(actual),'Unexpected or missing private94 source paths')
    O.need({n:actual[n] for n in current}==current,'Private94 source payload bytes differ')
    O.need(data['source_scene_sha256']==current['blitz.blend'] and data['source_assets_sha256']==O.ASSETS_SHA
           and data['original_ROM_sha256']==O.ORIGINAL_ROM_SHA,'Private94 scene/native/assets identity differs')
    bindings_raw=(package/'animation_sources.json').read_bytes();bindings=json.loads(bindings_raw)
    parent_bindings_raw=base64.b64decode(data['parent_animation_sources_RAW_base64'],validate=True)
    O.need(O.sha(parent_bindings_raw)==old['animation_sources.json'],'Actual parent binding RAW differs')
    parent_bindings=json.loads(parent_bindings_raw)
    O.need(len(bindings)==len(parent_bindings)==73 and bindings==data['active_bindings'],'Actual73 active bindings differ')
    expected=json.loads(json.dumps(parent_bindings))
    for slot in SLOTS:expected[slot]['action']='BLITZ_TACKLE_JOIN_V6_'+slot
    O.need(bindings==expected,'Private94 changed bindings beyond the two new spear Actions')
    old_names=set(parent['original86_Action_records'])|{v['action'] for v in parent['active_six_bindings'].values()}
    O.need(set(data['old92_Action_records'])==old_names and len(old_names)==92
           and data['old_Action_count']==92 and data['Action_count']==94,'Named complete92 history required')
    new_names={bindings[s]['action'] for s in SLOTS}
    O.need(set(data['new_Action_records'])==new_names and len(new_names)==2,'Actual two appended Action records required')
    files=data['generated83_SHA256'];O.need(set(files)==set(parent['generated83_RAW_sha256']) and len(files)==83,
                                         'Exact complete83 generated domain required')
    O.need(all(current[n]==h for n,h in files.items()),'Owned binaries do not match current83 records')
    O.need({n for n in files if files[n]!=parent['generated83_RAW_sha256'][n]}=={f'animations/{s}.bin' for s in SLOTS},
           'A protected current83 output changed')
    support=data['source_and_decoded_boot_envelope_checks']
    O.need(set(data['boot_envelope_authoring'])==set(support)==set(SLOTS),
           'Both complete supported take records required')
    expected_ticks=[n/4 for n in range(37)]+[n/4 for n in range(100,181)]
    for slot in SLOTS:
        c=support[slot]
        O.need([r['tick'] for r in c['rows']]==expected_ticks
               and c['maximum_source_deficit']<=.01
               and c['maximum_decoded_envelope_deficit_derived_world']<=2
               and c['maximum_added_vertical_transport_error_derived_world']
                   <=c['added_transport_budget_derived_world']
               and c['outside_active_full_body_debt']['diagnostic_only'] is True
               and c['outside_active_full_body_debt']['all_clip_two_unit_acceptance_claim'] is False,
               'Explicit source/packed quarter support contract differs: '+slot)
    return dict(profile=data,inventory=actual,profile_sha256=O.sha(raw),
                required_inventory={n:actual[n] for n in sorted(required)},parent_profile=parent)
