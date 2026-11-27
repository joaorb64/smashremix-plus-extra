"""Exact62-file Rodman layer; the qualified54 subject remains explicit.

The prospective native pin is intentionally pending actual coordinator review.
This module never discovers ignored artifacts during routine validation and
does not accept a metadata rehash as permission to alter predecessor inputs.
"""
import copy,hashlib,json
from pathlib import Path
from scripts.rodman.kit_data import KIT,OLD_SOURCE,OLD_MANIFEST
from scripts.rodman.kit_moves import move_data,integration_source
from scripts.rodman.kit_runtime import runtime_source
from scripts.rodman.signature_data import artifact_digest

SOURCE='57644d540770baeef2e344279303fab8d02614cd3e2918ed11531d992677c981'
PROOF_PINS={
    'author':'74bddd764f33066762de2de716db151dfd51c3f0b5b1e42087222ff400946d5c',
    'audit':'218b4d2b3aebb02ad59962fefaba13a44e282e6e03b3794a5a5a54d7179e6321',
    'visual':'40e2852d4cc5fa11a2b12cfe216f94d2d77939ecd8bc359fa5728b9eb8de4778',
    'timing':'7c74603f6c6ccc82455a541d76cdec5564333577e3e49269e83599e9e729d16f',
    'reference':'74e1576e91131824c12175888300e9e6600e8dd255305515df29ff835ba44fdd',
    'qualified_build':'79c7e653b094f2d0d636ef3aa5e3d2071875fac8148a3ed178537995283558bc',
    'qualified_boot':'05b3ffffa62dd07fd6fa3688ba1e49bcd7d55e981e1bec562ff4db6b3bb66450',
    'native_prospective':'20688d51b634e4fbc5a197588a06c7093008d8d876b670ee5320b79e0517c76e',
}
OVERLAYS={'rodman.blend','main.asm','animation_sources.json','source-manifest.json'}
ADDITIONS={'RodmanKit.asm','kit_data.asm','kit-source.json',*('animations/'+s+'.bin'for s in KIT)}
RECORD_KEYS={'schema','baseline54_RAW','old_manifest_RAW','old_main_asm_RAW','old_bindings_RAW','proofs'}


def digest(raw):return hashlib.sha256(raw).hexdigest()
def sha(path):return digest(Path(path).read_bytes())
def encode(value):return(json.dumps(value,indent=2,ensure_ascii=False)+'\n').encode('utf-8')
def inventory(package):return{p.relative_to(package).as_posix():sha(p)for p in sorted(package.rglob('*'))if p.is_file()}


def validate_proofs(records):
    if set(records)!=RECORD_KEYS or records['schema']!='rodman-original-physical-kit-source-v1':raise ValueError('Rodman kit typed source record changed')
    proofs=records['proofs']
    if set(proofs)!=set(PROOF_PINS):raise ValueError('Rodman kit complete reviewed proof inventory required')
    for name,expected in PROOF_PINS.items():
        if expected is None:raise ValueError('Rodman kit prospective native proof is not yet reviewed/pinned: '+name)
        if not isinstance(proofs[name],str)or digest(proofs[name].encode('utf-8'))!=expected:raise ValueError('Rodman kit changed immutable reviewed proof: '+name)
    decoded={n:json.loads(raw)for n,raw in proofs.items()};author=decoded['author'];audit=decoded['audit'];reference=decoded['reference'];native=decoded['native_prospective']
    if records['baseline54_RAW']!=author['canonical54_RAW']or records['baseline54_RAW']!=reference['all_old_physical_inputs_RAW']or len(records['baseline54_RAW'])!=54:raise ValueError('Rodman kit changed protected qualified input identities')
    if digest(records['old_manifest_RAW'].encode('utf-8'))!=OLD_MANIFEST or records['baseline54_RAW']['rodman.blend']!=OLD_SOURCE:raise ValueError('Rodman kit rebased protected qualified input history')
    for field,name in(('old_main_asm_RAW','main.asm'),('old_bindings_RAW','animation_sources.json')):
        if digest(records[field].encode('utf-8'))!=records['baseline54_RAW'][name]:raise ValueError('Rodman kit changed protected qualified input: '+name)
    if author['candidate_sha256']!=SOURCE or not author['pass_all']or not author['save_reload_and_all12_reexports_passed']or len(author['preserved_actions'])!=8 or len(author['new_actions'])!=5 or author['new_source_Action_count']!=13:raise ValueError('Rodman kit actual source/all13 Actions provenance changed')
    if not audit['pass_all']or audit['source_sha256']!=SOURCE or audit['quarter_rows']!=637 or audit['maximum_actual_source_native_default']>2 or audit['maximum_all_boot_delta_default']>2 or audit['minimum_floor_delta_default']< -2 or audit['maximum_fixed_link_native']>.1251 or audit['hurt_rows_count']!=7007 or audit['join_rows']!=10:raise ValueError('Rodman kit strict source/native geometry proof changed')
    if not decoded['visual']['accepted_for_native_kit_development']or decoded['visual']['source_sha256']!=SOURCE or not decoded['timing']['pass_all']or decoded['timing']['movie_count']!=10:raise ValueError('Rodman kit actual full timed visual proof changed')
    if not native['pass_all']or not native['prospective_only']or native['source_sha256']!=SOURCE or native['rom_sha256']!=reference['rom_sha256']or native['fighter_id'].lower()!=reference['fighter_id'].lower():raise ValueError('Rodman kit prospective native proof changed')
    for key,name in(('runtime_sha256','kit_runtime.py'),('move_helper_sha256','kit_moves.py'),('fixture_sha256','kit_native_fixture.py')):
        if native[key]!=sha(Path(__file__).with_name(name)):raise ValueError('Rodman kit changed the actual executed native support: '+name)
    if not native['actual_post_SetStatus_callback_stores_before_hook']or not native['actual_main9D4_before_interrupt9DC']or not native['accessory9D8_not_repurposed']or len(native['body_rows'])!=326:raise ValueError('Rodman kit actual callback/body/queue proof incomplete')
    old=json.loads(records['old_manifest_RAW'])
    if old['blend_sha256']!=OLD_SOURCE or len(old['animations'])!=7:raise ValueError('Rodman kit qualified54/old7 historical subject changed')
    if decoded['qualified_build']['rom_sha256']!=reference['rom_sha256']or not decoded['qualified_boot']['offline_boot_checks_passed']:raise ValueError('Rodman kit qualified predecessor ROM/boot provenance changed')
    return decoded


def main_overlay(records):
    old=records['old_main_asm_RAW'].replace('\r\n','\n')
    return(old.rstrip('\n')+'\n\n'+integration_source().decode('ascii')).encode('utf-8')


def binding_overlay(records):
    old=json.loads(records['old_bindings_RAW']);bindings=old['bindings']
    if len(bindings)!=7 or any(s in bindings for s in KIT):raise ValueError('Rodman kit original seven binding identity changed')
    for slot,row in KIT.items():bindings[slot]=dict(action=row['action'],loop=False)
    old['gameplay']['custom_action_overrides']['Down B ground/air']='Original finite44-tick low box-out; ordinary physics, no armor/projectile/jump refund'
    old['gameplay']['custom_action_overrides']['Three jabs']='Original18/22/30 physical checks/shove; fresh A queues9..17/11..21, exact neutral18/22 transition'
    old['signature_identity_targets']['down_special']='Original physical box-out; no Hangtime skeletal motion/authentic new audio claim'
    return encode(old)


def expected_new_files(records):
    proofs=validate_proofs(records);author=proofs['author'];audit=proofs['audit'];events,_=move_data(author,audit)
    return{'RodmanKit.asm':runtime_source(),'kit_data.asm':events,'kit-source.json':encode(records),
           'main.asm':main_overlay(records),'animation_sources.json':binding_overlay(records)}


def manifest_value(records):
    proofs=validate_proofs(records);author=proofs['author'];old=json.loads(records['old_manifest_RAW']);manifest=copy.deepcopy(old)
    manifest.update(blend_sha256=SOURCE,own_physical_kit=True,physical_kit_source='kit-source.json',live_gameplay_verified=False)
    for slot,row in KIT.items():manifest['animations'][slot]=dict(action=row['action'],report=author['new_animation_reports'][slot]['report'],markers=author['new_animation_reports'][slot]['markers'])
    updates={'rodman.blend':SOURCE,**{n:artifact_digest(n,b)for n,b in expected_new_files(records).items()},**{'animations/'+s+'.bin':author['new_animation_reports'][s]['report']['sha256']for s in KIT}}
    manifest['generated_files'].update(updates)
    return manifest


def guard(package):
    package=Path(package)
    if not(package/'kit-source.json').is_file():raise ValueError('Rodman kit source proof file missing')
    raw=(package/'kit-source.json').read_bytes();records=json.loads(raw.decode('utf-8'))
    proofs=validate_proofs(records)
    if raw!=encode(records):raise ValueError('Rodman kit source proof physical serialization changed')
    baseline=records['baseline54_RAW'];actual=inventory(package);expected=set(baseline)|ADDITIONS
    if len(expected)!=62 or set(actual)!=expected:raise ValueError('Rodman kit complete62-file inventory changed')
    for name,identity in baseline.items():
        if name not in OVERLAYS and actual[name]!=identity:raise ValueError('Rodman kit changed protected qualified input RAW: '+name)
    if actual['rodman.blend']!=SOURCE:raise ValueError('Rodman kit actual saved source changed')
    for name,identity in proofs['author']['preserved7_native'].items():
        if actual['animations/'+name+'.bin']!=identity:raise ValueError('Rodman kit changed protected qualified input old native: '+name)
    for name,binary in expected_new_files(records).items():
        if(package/name).read_bytes()!=binary:raise ValueError('Rodman kit new runtime/event/binding/proof bytes changed: '+name)
    for slot in KIT:
        if actual['animations/'+slot+'.bin']!=proofs['author']['new_animation_reports'][slot]['report']['sha256']:raise ValueError('Rodman kit actual new source/native body changed: '+slot)
    manifest=manifest_value(records)
    if(package/'source-manifest.json').read_bytes()!=encode(manifest):raise ValueError('Rodman kit matched manifest physical bytes changed')
    return records,manifest


def select_source(package,study=None):
    """Routine installed selection is self-contained; no ignored-path fallback."""
    package=Path(package);manifest=json.loads((package/'source-manifest.json').read_bytes().decode('utf-8'))
    if manifest.get('own_physical_kit'):
        if study is not None:raise ValueError('Installed Rodman kit rejects external source/study override before export')
        records,_=guard(package)
        return package/'rodman.blend',records
    if study is None:raise ValueError('First reviewed Rodman kit stage requires an explicit study')
    raise ValueError('First-stage proof assembly belongs to the explicit reviewed host stage')
