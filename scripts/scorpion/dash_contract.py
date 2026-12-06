"""Explicit dash overlay on the qualified32-clip source; no historical rebase."""
from scripts.scorpion.spear_damage_contract import historical_scope
import hashlib
import json
from pathlib import Path
from scripts.scorpion.source_contract import sha
from scripts.scorpion.dash_layout import FLAGS,DASH,ROOT_SHA,native_clip
from scripts.scorpion.dash_moves import moves,integration,main_overlay

BASELINE_MANIFEST='9787101e84b7796346bdaad9917c834439ec469b45e08d89d45bcbcca147c3ae'
BASELINE_BLEND='ad1ec124a40ec526c51427a2f2ce000fc61e6a6e78b1f16fd538c58a97c028cc'
OVERLAYS={'source-manifest.json','scorpion.blend','main.asm','animation_sources.json'}
ADDITIONS={'animations/DASH_ATTACK.bin','ScorpionDash.asm','dash_data.asm','dash-source.json'}


def prior_blend(package,manifest):
    if not manifest.get('own_native_dash'):return manifest['blend_sha256']
    proof=json.loads((Path(package)/'dash-source.json').read_text())
    if hashlib.sha256(proof['prior_manifest_text'].encode()).hexdigest()!=BASELINE_MANIFEST:raise ValueError('Dash historical manifest is not qualified32-clip baseline')
    prior=json.loads(proof['prior_manifest_text'])
    if prior['blend_sha256']!=BASELINE_BLEND or prior.get('own_native_dash')or len(prior['animations'])!=32:raise ValueError('Dash prior source identity differs')
    return BASELINE_BLEND


@historical_scope('dash')
def verify_dash(package,manifest,*,stage=False):
    from scripts.scorpion.verify_specials import logical_bytes
    from scripts.scorpion.special_air_contract import historical_raw_reader
    package=Path(package);motion_proof=None;old_raw=historical_raw_reader(package)
    if manifest.get('own_major_motions'):
        # The old dash derivation remains byte-for-byte historical. A verified
        # outer motion layer supplies its exact qualified33-clip subject; it
        # separately validates today's scene/main/bindings against that subject.
        from scripts.scorpion.motion_contract import baseline_subject
        motion_proof,manifest=baseline_subject(package,manifest)
    proof=json.loads((package/'dash-source.json').read_text());old=json.loads(proof['prior_manifest_text']);author=proof['authoring'];audit=proof['packed_dash_audit']
    prior_blend(package,manifest)
    subject_blend=manifest['blend_sha256']if motion_proof else sha(package/'scorpion.blend')
    if author['baseline_scene_sha256']!=BASELINE_BLEND or author['candidate_sha256']!=manifest['blend_sha256']or subject_blend!=author['candidate_sha256']:raise ValueError('Dash editable source bridge differs')
    if len(author['preserved_actions'])!=33 or len(author['old_native_clips_exact'])!=32 or not author['saved_reloaded_original_source_exact']:raise ValueError('All33 old Actions/32clips must survive saved readback')
    if author['root_motion_baked_into_body']or not author['unused_descriptor29_omitted_only_in_new_dash']or author['native_action_flags']!=FLAGS:raise ValueError('Dash hidden-tree/body contract differs')
    inventory=author['canonical_package_sha256']
    if len(inventory)!=135 or inventory['source-manifest.json']!=BASELINE_MANIFEST or inventory['scorpion.blend']!=BASELINE_BLEND:raise ValueError('Incomplete qualified135-file preservation ledger')
    for name,value in inventory.items():
        if name not in OVERLAYS and old_raw(name)!=value:
            row=old['matched_outputs'].get(name,old['reference_files'].get(name))
            if stage or not row or row.get('raw_source_asset')or hashlib.sha256(logical_bytes(package/name)).hexdigest()!=row['sha256']:raise ValueError('Dash changed a protected prior file: '+name)
    for slot,row in old['animations'].items():
        if manifest['animations'][slot]!=row or author['old_native_clips_exact'][slot]!=row['sha256']or old_raw(f'animations/{slot}.bin')!=row['sha256']:raise ValueError('Dash changed accepted native32 clips')
    if set(manifest['matched_outputs'])!=set(old['matched_outputs'])|ADDITIONS or manifest['reference_files']!=old['reference_files']:raise ValueError('Dash portable inventory differs')
    unchanged_keys=set(old)-{'schema','blend_sha256','bindings_sha256','animations','matched_outputs','runtime_sources'}
    if any(manifest[k]!=old[k]for k in unchanged_keys):raise ValueError('Dash rebased historical provenance')
    if not audit['pass_all']or audit['candidate_sha256']!=manifest['blend_sha256']or audit['actual_native_faces']!=741 or not audit['raw_root_script_exact']:raise ValueError('Actual dash tree/geometry proof incomplete')
    if audit['native_flags']!=FLAGS or audit['actual_native_tree']!=[1,*range(4,29)]or audit['body_pelvis_forward_change_native']>.25:raise ValueError('Root carry duplicated or native order differs')
    body=bytes.fromhex(proof['body_animation_hex']);root=bytes.fromhex(proof['root_script_hex'])
    if hashlib.sha256(root).hexdigest()!=ROOT_SHA or native_clip(body,root)!=(package/'animations/DASH_ATTACK.bin').read_bytes():raise ValueError('Mixed26 native root/body payload differs')
    if moves(audit)!=logical_bytes(package/'dash_data.asm')or integration()!=logical_bytes(package/'ScorpionDash.asm'):raise ValueError('Dash native timing/physical data differs')
    prior_main=proof['prior_main_text'].encode()
    subject_main=motion_proof['prior_main_text'].encode('utf-8').replace(b'\r\n',b'\n')if motion_proof else logical_bytes(package/'main.asm')
    if hashlib.sha256(prior_main).hexdigest()!=inventory['main.asm']or main_overlay(prior_main).replace(b'\r\n',b'\n')!=subject_main:raise ValueError('Dash overwrote existing action hooks')
    prior_binding=json.loads(proof['prior_bindings_text']);current=json.loads(motion_proof['prior_bindings_text'])if motion_proof else json.loads((package/'animation_sources.json').read_text())
    expected=dict(prior_binding);expected['bindings']=dict(prior_binding['bindings'],DASH_ATTACK=dict(action='SCORPION_DASH_ATTACK',loop=False,native_flags=FLAGS,native_roles=[1,*range(4,29)]))
    if hashlib.sha256(proof['prior_bindings_text'].encode()).hexdigest()!=inventory['animation_sources.json']or current!=expected:raise ValueError('Dash changed unrelated animation binding/gameplay metadata')
    if proof['dash_tuning']!=DASH:raise ValueError('Unreviewed dash tuning')
    return proof
