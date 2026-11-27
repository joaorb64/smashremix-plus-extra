"""Explicit231-file dash overlay protecting the complete qualified229 baseline."""
import json
from scripts.drmundo.dash_data import content_digest,native_clip,executable_root_bytes
from scripts.drmundo.dash_moves import expected_main,expected_bindings,move_data

CHANGED_BASELINE={'drmundo.blend','source-manifest.json','classic-integration.json','main.asm','animation_sources.json'}


def reference(package,author):
    current=json.loads((package/'source-manifest.json').read_text())
    ref=current['dash_binding_reference']if current.get('own_dash')else{n:(package/n).read_bytes().decode('utf-8')for n in ('main.asm','animation_sources.json')}
    for name,text in ref.items():
        if content_digest(name,text.encode())!=author['baseline229_content_sha256'][name]:raise ValueError('Original229 dash binding identity differs: '+name)
    if set(ref)!={'main.asm','animation_sources.json'}:raise ValueError('Complete original229 main/bindings required')
    return ref


def overlay(stage,manifest,record,package):
    from scripts.drmundo.recovery_stage import digest
    ref=reference(package,manifest['dash_authoring']);manifest['dash_binding_reference']=ref
    (stage/'main.asm').write_text(expected_main(ref));(stage/'animation_sources.json').write_text(json.dumps(expected_bindings(ref),indent=2)+'\n')
    record.setdefault('dash_overlay',dict(original_carried_hashes={n:manifest['dash_authoring']['baseline229_content_sha256'][n]for n in ('main.asm','animation_sources.json')},
        preserved_all35_owned_clips=True,preserved_159_bank_and214routes=True,preserved_shield_and11hurtboxes=True,preserved_nativeC0_callbacks=True,
        original_native_root_span_copied_exactly=True,original_noncontact_AV_clocks_preserved=True,deliberate_motion_override='DASH_ATTACK'))
    for name in ('main.asm','animation_sources.json'):record['carried_files'][name]=digest(stage/name)
    manifest.update(schema='drmundo-classic-dash-source-v1',declared_original229_changes=sorted(CHANGED_BASELINE))


def guard(stage,manifest):
    import hashlib
    author=manifest['dash_authoring'];geometry=manifest['dash_geometry'];baseline=author['baseline229_content_sha256'];ref=manifest['dash_binding_reference']
    if len(baseline)!=229 or len(author['original_native_clips'])!=35 or len(author['original_pose_markers'])!=36:raise ValueError('Exact229/35clip/36Action dash preservation baseline required')
    for name,expected in baseline.items():
        if name not in CHANGED_BASELINE and content_digest(name,(stage/name).read_bytes())!=expected:raise ValueError('Dash changed protected229 baseline: '+name)
    for name,text in ref.items():
        if content_digest(name,text.encode())!=baseline[name]:raise ValueError('Dash original binding reference differs: '+name)
    if manifest.get('own_major_motions'):
        record=json.loads((stage/'classic-integration.json').read_text(encoding='utf-8'));carried=record['major_motion_overlay']['original_binding_reference']
        main_text=carried['main.asm'].replace('\r\n','\n');bindings=json.loads(carried['animation_sources.json'])
    else:main_text=(stage/'main.asm').read_text();bindings=json.loads((stage/'animation_sources.json').read_text())
    if main_text!=expected_main(ref)or bindings!=expected_bindings(ref):raise ValueError('Dash final or exactly retained231 main/bindings differ')
    body=bytes.fromhex(manifest['dash_body_animation_hex']);root=bytes.fromhex(author['original_root_script_hex']);native=(stage/'animations/DASH_ATTACK.bin').read_bytes();clip=author['actions']['DASH_ATTACK']
    if hashlib.sha256(body).hexdigest()!=clip['body_sha256']or hashlib.sha256(native).hexdigest()!=clip['sha256']or native_clip(body,root,author['native_reference'])!=native:raise ValueError('Dash saved body/native/root correspondence differs')
    if executable_root_bytes(root)!=author['executable_root_bytes']or len(root)-executable_root_bytes(root)!=author['preserved_unexecuted_original_tail_bytes']:raise ValueError('Dash executed/root-span boundary differs')
    if geometry['actual_native_faces']!=5295 or geometry['held_uv_weapon_faces']!=104 or geometry['original_thrown_weapon_faces']!=86:raise ValueError('Dash classic body/cleaver identity differs')
    if (geometry['maximum_contact_outside_native']>0 or geometry['maximum_body_hurtbox_outside_native']>0 or geometry['maximum_support_sole_delta_native']>2 or geometry['minimum_body_floor_delta_native']< -2 or
        geometry['maximum_direct_source_native_vertex_delta_native']>2 or geometry['maximum_body_pelvis_forward_change_native']>.25 or geometry['maximum_rest_join_rotation']>.004 or geometry['maximum_rest_join_translation']>.25):raise ValueError('Dash actual contact/hurt/floor/source-native/once-carry/join proof failed')
    expected=move_data(manifest['animations']['DASH_ATTACK'],geometry,author['native_reference'])
    if content_digest('dash_data.asm',(stage/'dash_data.asm').read_bytes())!=content_digest('dash_data.asm',expected):raise ValueError('Dash source-derived events/binding differ')
