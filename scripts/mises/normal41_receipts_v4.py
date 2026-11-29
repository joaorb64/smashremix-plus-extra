"""Fail-closed corrected-A0C source/input/contact adoption receipt successor.

No native job, package mutation or positive full-contact pin is supplied here.
Callers must provide the literal SHA of the actual reviewed full receipt. The
five production approval pins remain owned by the separate closed contract.
"""
import hashlib
import json
import math
from pathlib import Path
import struct

from scripts.mises.attack_data import ATTACKS

ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'artifacts/mises/attacks-20261128'
SOURCE='b66a0414c8709150542c445c59379f83603b9de5f83e5d72e965843e029ac251'
RECORD='9fdc31bebc9b1301aa6705c0730fba7dadd6ce318fa3b10d3644185b6a34e6f2'
EXPORTER='2fadfba58b0b040ffb01dd57f658386aa95186a319c4ca008f01138bb06b5e24'
INPUT_FULL=SMOKE=SERIAL=SMOKE_REVIEW=CONTACT_FULL=None
def helper(name):return hashlib.sha256((ROOT/'scripts/mises'/name).read_bytes()).hexdigest()
INPUT_HELPER=helper('probe_normals_input_v4.py')
PLAYER=helper('normals_native_context_v2.py')
CONTACT_HELPER=helper('probe_normals_contacts_v5.py')
PHYSICAL='da1c8fb0fcb4a24abb42a98cdc5697807f3d49f1d34ec35ad0974c2a55986551'
SERIAL_HELPER=helper('probe_normals_contacts_v4.py')
LIFECYCLE=helper('normal_status_lifecycle.py')
SOURCE_EXPORT='a5f27c08f82765dbcd5507c10f39d5897282ad7cadf8116356e31ce882b384dd'
FIELD_AUDIT='e27b24ba394e2a12b28a76bd6e4152f8564a219decba9026f8acfc433eaa6fd6'
ROM='b9a5a400ae19534d4b1de54eb8184c65160b254d4e1e323d8e38c48a0a94ed97'
SIZE=1.0499999523162842
SCHEMA='mises-prospective-own-book-Size-full11-victim-group-v5-A0C-independent-startups'


def need(ok,message):
    if not ok:raise ValueError(message)
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def identities(rows,fields,expected,label):
    actual=[tuple(r[k]for k in fields)for r in rows]
    need(len(actual)==len(set(actual))==len(expected) and set(actual)==expected,'Complete unique actual row identities required: '+label)


def verify_source_receipt(path,raw):
    need(sha(path)==SOURCE_EXPORT,'Actual existing immutable source41 export required')
    r=read(path)
    need(r['schema']=='mises-actual-source17-complete41-export-v1' and r['pass_all'] and r['source_regenerated'] and
        r['source25_sha256']==SOURCE and r['normal_source_sha256']==RECORD and
        (r['native_clips'],r['registered_resources'],r['actual_source_quarter_poses'],r['actual_source_vertices'])==(17,19,1267,723) and
        r['geometry_support_body_book_pass'] and r['original7_native_and_model_RAW_exact'] and r['only264_Main_bytes_permitted'] and
        r['no_ignored_study_inputs_needed_for_canonical_regeneration'] and r['files41_RAW']==raw and len(raw)==41 and
        r['helper_sha256']==EXPORTER==sha(ROOT/'scripts/mises/export_normal_source.py') and
        r['installed'] is False and r['canonical_only_repeat_required_after_install_before_build'] and not r['GPU_or_live_gameplay_verified'],
        'Actual JSON-book-corrected source25/native17/full41/1267 export receipt required')
    need(set(r['maximum'])=={'source_packed','codec','source_foot','packed_foot','body_gap'} and
        all(isinstance(v,(int,float)) and math.isfinite(v) and 0<=v<=2 for v in r['maximum'].values()) and
        set(r['minimum'])=={'floor','active_book_margin'} and math.isfinite(r['minimum']['floor']) and
        math.isfinite(r['minimum']['active_book_margin']) and r['minimum']['floor']>=-2 and r['minimum']['active_book_margin']>=0,
        'Unchanged complete source/codec/feet/floor/body/book bounds required')
    return r


def verify_input_receipt(path,expected_sha=None):
    need(isinstance(INPUT_FULL,str) and len(INPUT_FULL)==64 and expected_sha==INPUT_FULL and sha(path)==INPUT_FULL,
        'Corrected-A0C full input positive pin is unset or changed; old5c is historical only')
    r=read(path)
    need(r['schema']=='mises-prospective-own7-native-input-constructors-v4-A0C' and r['phase']=='full' and r['pass_all'] and
        r['true_A0C_lifecycle_verified'] and r['field_audit_sha256']==FIELD_AUDIT and
        r['lifecycle_helper_sha256']==LIFECYCLE==helper('normal_status_lifecycle.py') and
        r['helper_sha256']==INPUT_HELPER==sha(ROOT/'scripts/mises/probe_normals_input_v4.py') and
        r['player_sha256']==PLAYER==sha(ROOT/'scripts/mises/normals_native_context_v2.py') and r['rom_sha256']==ROM and
        [len(r[k])for k in ('input_rows','body_rows','combo_rows','end_rows')]==[18,450,6,14] and
        r['actual_owned_book_faces']==48 and r['actual_default_Size']==SIZE and r['actual_two_predicate_tables_only'] and
        r['new_compiled_File_verified'] is False and r['installed'] is False and
        r['complete_native_gate'] is False and r['physical_victim_contact_complete'] is False,
        'Actual V3 input18/body450/combo6/finite14 scope required; broader gates stay false')
    identities(r['input_rows'],('facing','actual_status'),{(f,a)for f in (-1,1)for a in (0xBE,0xBF,0xC1,0xC2,0xC3,0xC4,0xC5,0xC7,0xC9)},'native inputs')
    from scripts.mises.normal_status_lifecycle import require_record
    for row in r['input_rows']:require_record(row['actual_constructor_request'])
    identities(r['body_rows'],('slot','facing','tick'),{(s,f,t)for s,spec in ATTACKS.items()for f in (-1,1)for t in range(spec['duration']+1)},'body/event windows')
    identities(r['end_rows'],('slot','facing'),{(s,f)for s in ATTACKS for f in (-1,1)},'finite endpoints')
    need(all(row['maximum_native25_error']<=1e-4 for row in (*r['input_rows'],*r['body_rows'])) and
        all(row['final_Wait_constructor_not_trapped'] and row['native_CrouchWait_constructor']==(row['slot']=='DTILT')for row in r['end_rows']),
        'Actual native pose and real owned CrouchWait endpoint requirements changed')
    need(len(r['actual_input_proof_pins'])==10,'Actual complete source/native input authority required')
    for p,h in r['actual_input_proof_pins'].items():need(sha(p)==h,'Actual source/native input archive changed: '+p)
    return r


def verify_contact_smoke():
    need(all(isinstance(pin,str)and len(pin)==64 for pin in (SMOKE,SERIAL,SMOKE_REVIEW,INPUT_FULL)),
        'Fresh corrected-A0C cold/independent smoke/review pins unset; old469 is historical only')
    p=BASE/'normal-A0C-contact-independent-smoke-v1/native-normals-contacts.json'
    q=BASE/'normal-A0C-contact-cold-smoke-v1/native-normals-contacts.json'
    review=BASE/'normal-A0C-contact-independent-smoke-v1/root-independent-smoke-review-v1.json'
    need(sha(p)==SMOKE and sha(q)==SERIAL and sha(review)==SMOKE_REVIEW,'Actual independent/cold smoke and root review required')
    r,s,v=map(read,(p,q,review))
    need(r['schema']==SCHEMA and r['phase']=='smoke' and r['pass_all'] and
        r['helper_sha256']==CONTACT_HELPER==sha(ROOT/'scripts/mises/probe_normals_contacts_v5.py') and
        r['true_A0C_input_lifecycle_prerequisite'] and r['field_audit_sha256']==FIELD_AUDIT and r['lifecycle_helper_sha256']==LIFECYCLE and
        r['preserved_physical_helper_sha256']==PHYSICAL==sha(ROOT/'scripts/mises/probe_normals_contacts.py') and
        r['player_sha256']==PLAYER and r['input_proof_sha256']==INPUT_FULL and
        r['actual_serial_V4_smoke_sha256']==SERIAL and s['helper_sha256']==SERIAL_HELPER==sha(ROOT/'scripts/mises/probe_normals_contacts_v4.py') and
        s['phase']=='smoke' and s['pass_all'] and s['input_proof_sha256']==INPUT_FULL and
        [len(r[k])for k in ('surface_rows','victim_rows')]==[3,3] and all(r[k]==s[k]for k in ('surface_rows','victim_rows')) and
        r['all_six_physical_rows_exactly_equal_actual_serial_V4'] and
        r['all_control_clones_full_RAM_GPR_FPR_HI_LO_condition_metadata_independent'] and r['all_original_startups_unchanged_after_each_control'] and
        r['physical_contact_scope_complete'] is False and v['accepted_for_full168_surface126_victim_run'] and
        v['actual_same_helper_smoke_sha256']==SMOKE and v['actual_cold_serial_smoke_sha256']==SERIAL and
        v['actual_full_input_sha256']==INPUT_FULL and not v['full42_startup_168_surface_126_victim_run_executed'],
        'Actual reviewed independent smoke/cold parity is preparation only')
    return r


def own_descriptors(folder):
    folder=Path(folder);profile=read(folder/'profile.json');main=(folder/'main.bin').read_bytes();attr=profile['engine']['attribute_offset']
    result=[]
    for i in range(11):
        words=struct.unpack_from('>3i6f',main,attr+0x104+i*0x24)
        result.append(dict(joint=words[0],placement=words[1],grabbable=words[2],offset=list(words[3:6]),original_full_size=list(words[6:]),runtime_half_size=[x/2 for x in words[6:]]))
    return result


def verify_contact_receipt(path,expected_sha,folder):
    need(isinstance(CONTACT_FULL,str) and len(CONTACT_FULL)==64 and expected_sha==CONTACT_FULL and sha(path)==expected_sha,
        'Literal actual reviewed full-contact SHA is unset or changed; smoke is insufficient')
    smoke=verify_contact_smoke();r=read(path)
    need(r['schema']==SCHEMA and r['phase']=='full' and r['pass_all'] and r['physical_contact_scope_complete'] and
        r['helper_sha256']==CONTACT_HELPER and r['player_sha256']==PLAYER and r['preserved_physical_helper_sha256']==PHYSICAL and
        r['input_proof_sha256']==INPUT_FULL and r['actual_serial_V4_smoke_sha256']==SERIAL and
        r['true_A0C_input_lifecycle_prerequisite'] and r['field_audit_sha256']==FIELD_AUDIT and r['lifecycle_helper_sha256']==LIFECYCLE and
        r['actual_input_pins']==smoke['actual_input_pins'] and r['actual_events_sha256']==smoke['actual_events_sha256'] and
        r['victim_attributes_sha256']==smoke['victim_attributes_sha256'] and r['actual_book_faces']==48 and r['own_default_Size']==SIZE and
        r['all_control_clones_full_RAM_GPR_FPR_HI_LO_condition_metadata_independent'] and r['all_original_startups_unchanged_after_each_control'] and
        r['installed'] is False and r['complete_native_gate'] is False and r['new_compiled_File_verified'] is False and
        r['native_fighter_or_GPU_qualified'] is False and r['live_gameplay_verified'] is False,
        'Actual independent V3 full physical scope required; compiled/installation/functional gates stay false')
    identities(r['surface_rows'],('slot','facing','Size','tick'),{(s,f,z,t)for s,spec in ATTACKS.items()for f in (-1,1)for z in (.5,1.,2.)for t in range(spec['on'],spec['off'])},'all168 book surfaces')
    identities(r['victim_rows'],('slot','facing','Size','control'),{(s,f,z,c)for s in ATTACKS for f in (-1,1)for z in (.5,1.,2.)for c in ('hit','miss','sweep')},'all126 intact own11 victims')
    identities(r['startup_reuse'],('slot','facing','Size'),{(s,f,z)for s in ATTACKS for f in (-1,1)for z in (.5,1.,2.)},'all42 actual native startups')
    need(sum(row['actual_native_samples']for row in r['startup_reuse'])==480 and
        all(row['actual_native_samples']==ATTACKS[row['slot']]['on']+1 and len(row['snapshot_sha256'])==64 for row in r['startup_reuse']),
        'All480 real loaded0/advance startup samples remain required')
    expected=own_descriptors(folder)
    need(all(row['own_full11_descriptors']==expected and row['native_hurtbox_copy_and_halving_executed'] and
        row['intact_volumes_not_resized'] and row['repeated_search_group0_once']for row in r['victim_rows']) and
        all(row['actual_book_surface_maximum_outside']<=1e-4 for row in r['surface_rows']),
        'All intact source-Main11 descriptors/halving/group/book bounds required')
    return r
