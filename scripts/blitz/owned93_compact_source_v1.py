"""DISABLED draft: explicit owned93 /121 payloads+one manifest closed122 role.

Uses ordinary JSON only. Historical O92/V7 files and guards stay unchanged.
Complete Action bytes are recomputed one Action at a time in the scene producer.
"""
from __future__ import annotations
import base64
import hashlib
import json
import re
from scripts.blitz import owned_movement_source_v1 as O

SCHEMA='blitz-owned93-streamed-Action-identities-source-v1'
PROFILE='owned_source.json'
ACTION='BLITZ_GROUNDED_TACKLE_V7_DSP_GROUND'
ORIGINAL_O92_PROFILE_SHA='547e55699679119998d2ccc289c2a5a42806b2e35dcf9d5fcfdb24f496c72799'
ORIGINAL_V7_PROFILE_SHA='2a931307b6096ca0a1414c680e5466a65c2fe9eaaa4c403204755b6f883c4750'
OLD92_RECORDS_SHA='4440dfa95ae12dbb5cba9183654c9b35ea2311346e1c8a9d9150da677522875b'
RECORD_PRIMITIVES_SHA='5670ac57363b93062d5b36f2e7341bf94d9108b77226de7a04605774d282e71c'

# Root may pin these only from the completed leased migration/equivalence audit.
# These are earned private migration identities only; no repeat or public acceptance is implied.
PROFILE_SHA256='65b5df97cc076a7f684856ff9b269ec2b51ad48246e16b3701300695ef0edad7'
ACTION_IDENTITIES_SHA256='5749c54f437bc1f88fa63b2b6dede941d18c2ea20d2001677f7cb1f38c547b62'
SCALAR_GUARDS_SHA256='5eaeb1848069579e87bceb9bb36989bfb85d7e4e6269e5fec0c696ecefe9ec02'
HISTORICAL123_MAP_SHA256='0c56b961a6210e53da80d0aa0ad461e40b2e2f9b3408c2f96dcb3f4f925559f0'
PUBLIC_ACCEPTANCE_SHA256=None


def hex_sha(value):return type(value) is str and re.fullmatch('[0-9a-f]{64}',value) is not None


def require_pins():
    O.need(all(hex_sha(v) for v in (PROFILE_SHA256,ACTION_IDENTITIES_SHA256,SCALAR_GUARDS_SHA256,HISTORICAL123_MAP_SHA256)),
           'Compact owned93 migration/record/scalar/profile identities are not earned')


def scalar_guards(data):
    return {k:data[k] for k in ('source_and_decoded_contact_checks','active_decoded_geometry',
                               'source_prefix0_25_and45_46_exact','source_reload_channel_error')}


def guard(package,expected_profile_sha256=None):
    require_pins()
    if expected_profile_sha256 is not None:
        O.need(expected_profile_sha256==PROFILE_SHA256,'Explicit compact profile pin differs')
    package=O.chain(package);actual=O.inventory(package)
    O.need('movement_source.json' not in actual and 'grounded_tackle_source.json' not in actual,
           'Compact122 cannot contain the retired historical markers')
    raw=(package/PROFILE).read_bytes();O.need(len(raw)<=2*1024*1024,'Compact manifest exceeds explicit2MiB bound')
    data=json.loads(raw)
    O.need(raw==O.canonical(data)+b'\n' and O.sha(raw)==PROFILE_SHA256 and data['schema']==SCHEMA,
           'Explicit sealed compact owned93 source role required')
    history=data['historical_installed123_RAW']
    O.need(len(history)==123 and O.sha(O.canonical(history))==HISTORICAL123_MAP_SHA256 and
           history['movement_source.json']==ORIGINAL_O92_PROFILE_SHA and
           history['grounded_tackle_source.json']==ORIGINAL_V7_PROFILE_SHA,'Historical complete123 identity differs')
    current=data['current_payload_RAW'];payload={n:h for n,h in history.items() if n not in ('movement_source.json','grounded_tackle_source.json')}
    O.need(len(current)==121 and current==payload,'Exact actual121 non-marker payload domain differs')
    required={*current,PROFILE};extra=set(actual)-required
    O.need(extra<={'blitz.blend1'} and required<=set(actual) and
           {n:actual[n] for n in current}==current,'Complete compact122 payloads differ')
    parent=data['parent_profile_nonrecord']
    O.need(parent['schema']==O.SCHEMA and parent['Action_count']==92 and parent['original_Action_count']==86 and
           O.sha(O.canonical(parent['source_payload_RAW_sha256']))==O.SOURCE_MAP_SHA and
           O.sha(O.canonical(parent['generated83_RAW_sha256']))==O.GENERATED_MAP_SHA and
           parent['source_scene_sha256']==O.SCENE_SHA and parent['source_assets_sha256']==O.ASSETS_SHA and
           parent['original_ROM_sha256']==O.ORIGINAL_ROM_SHA,'Explicit inert original92 metadata differs')
    old={**parent['source_payload_RAW_sha256'],'movement_source.json':ORIGINAL_O92_PROFILE_SHA}
    O.need(data['parent_owned92_profile_sha256']==ORIGINAL_O92_PROFILE_SHA and data['parent_payload_RAW']==old,
           'Authenticated historical122 predecessor map differs')
    old_current=data['historical_V7_current_payload_RAW']
    O.need(set(old_current)==set(old) and {n for n in old if old[n]!=old_current[n]}==
           {'blitz.blend','animation_sources.json','animations/DSP_GROUND.bin'} and
           old_current['movement_source.json']==ORIGINAL_O92_PROFILE_SHA and
           {n:h for n,h in old_current.items() if n!='movement_source.json'}==current,
           'The actual93 non-marker source changed outside the earned Ground layer')
    O.need(data['Action_count']==93 and data['old_Action_count']==92 and
           data['source_scene_sha256']==current['blitz.blend'] and
           data['source_assets_sha256']==O.ASSETS_SHA and data['original_ROM_sha256']==O.ORIGINAL_ROM_SHA and
           data['native_profile_sha256']==current['profile.json'],'Actual93 scene/rig/assets/ROM identity differs')
    identities=data['Action_record_identities']
    O.need(O.sha(O.canonical(identities))==ACTION_IDENTITIES_SHA256 and
           identities['record_primitives_sha256']==RECORD_PRIMITIVES_SHA,'Sealed complete-record identities differ')
    groups=identities['groups'];O.need(set(groups)=={'original86','original92','current93'},'Exact three Action aggregates required')
    names={k:groups[k]['names'] for k in ('original86','original92','current93')}
    O.need(all(names[k]==sorted(set(names[k])) and len(names[k])==n for k,n in
               (('original86',86),('original92',92),('current93',93))) and
           set(names['original86'])<=set(names['original92'])<set(names['current93']) and
           set(names['current93'])-set(names['original92'])=={ACTION} and
           set(names['original92'])-set(names['original86'])=={'BLITZ_MOVEMENT_POLISH_V3_'+s for s in O.SLOTS},
           'Complete original86/original92/current93 Action domains differ')
    record_hashes=identities['per_Action_SHA256']
    O.need(set(record_hashes)==set(names['current93']) and all(hex_sha(h) for h in record_hashes.values()) and
           groups['original86']['canonical_SHA256']==O.OLD86_SHA and
           groups['original92']['canonical_SHA256']==OLD92_RECORDS_SHA and
           hex_sha(groups['current93']['canonical_SHA256']),'Exact complete-record digests differ')
    previous=base64.b64decode(data['parent_animation_sources_RAW_base64'],validate=True)
    O.need(O.sha(previous)==old['animation_sources.json'],'Original92 binding RAW differs')
    want=json.loads(previous);want['DSP_GROUND']['action']=ACTION
    bindings=json.loads((package/'animation_sources.json').read_bytes())
    O.need(len(bindings)==73 and bindings==want==data['active_bindings'],'Only Ground binding may change')
    files=data['generated83_SHA256']
    O.need(len(files)==83 and set(files)==set(parent['generated83_RAW_sha256']) and
           all(current[n]==h for n,h in files.items()) and
           {n for n,h in files.items() if h!=parent['generated83_RAW_sha256'][n]}=={'animations/DSP_GROUND.bin'},
           'Complete83/Main/model/AIR/current6/uniform outputs differ')
    O.need(O.sha(O.canonical(scalar_guards(data)))==SCALAR_GUARDS_SHA256,'All saved scalar guard values differ')
    contact=data['source_and_decoded_contact_checks'];decoded=contact['decoded_rows']
    O.need([r['tick'] for r in decoded]==[n/4 for n in range(100,181)] and
           contact['maximum_decoded_support_relative_world']<=2 and contact['maximum_decoded_extra_body_sink_world']<=2 and
           contact['relative_transport_budget_world']==2 and contact['absolute_floor_acceptance_claim'] is False,
           'Original exact81 reference-relative contact/body contract differs')
    O.need(max(e['relative_error_world'] for r in decoded for e in r['designated_contacts'])==contact['maximum_decoded_support_relative_world'] and
           max(r['extra_body_sink_world'] for r in decoded)==contact['maximum_decoded_extra_body_sink_world'],
           'Complete scalar rows disagree with their original maxima')
    active=data['active_decoded_geometry']
    O.need([r['tick'] for r in active]==[n/4 for n in range(36,101)] and
           max(r['body_world'] for r in active)<=2 and max(r['hurt_world'] for r in active)<=2 and
           data['source_prefix0_25_and45_46_exact'] is True and data['source_reload_channel_error']==0,
           'Original active65/source prefix/endpoints/readback contract differs')
    return dict(profile=data,profile_sha256=O.sha(raw),inventory=actual,
                required_inventory={n:actual[n] for n in sorted(required)},parent_profile=parent)


def verify_scene_records(actions,action_record,data):
    """Hash FULL original record serialization one Action at a time; no parser."""
    identities=data['Action_record_identities'];groups=identities['groups']
    ordered=sorted(actions,key=lambda action:action.name);names=[a.name for a in ordered]
    O.need(names==groups['current93']['names'] and len(names)==93,'Actual complete93 scene Action domain differs')
    expected=identities['per_Action_SHA256'];hashers={k:hashlib.sha256() for k in groups}
    sets={k:set(v['names']) for k,v in groups.items()};counts={k:0 for k in groups}
    for h in hashers.values():h.update(b'{')
    observed={}
    for action in ordered:
        record=action_record(action);raw=O.canonical(record);digest=O.sha(raw)
        O.need(record['name']==action.name and digest==expected[action.name],
               'Complete live Action record differs: '+action.name)
        observed[action.name]=digest
        for group,nameset in sets.items():
            if action.name not in nameset:continue
            h=hashers[group]
            if counts[group]:h.update(b',')
            h.update(O.canonical(action.name));h.update(b':');h.update(raw);counts[group]+=1
        del record,raw
    for group,h in hashers.items():
        h.update(b'}');O.need(h.hexdigest()==groups[group]['canonical_SHA256'] and counts[group]==len(sets[group]),
                             'Actual streamed canonical '+group+' aggregate differs')
    return dict(per_Action_SHA256=observed,groups={k:dict(Action_count=counts[k],canonical_SHA256=h.hexdigest()) for k,h in hashers.items()},
                all_record_fields_included=True,simultaneous_record_memory='One complete Action plus its canonical bytes')
