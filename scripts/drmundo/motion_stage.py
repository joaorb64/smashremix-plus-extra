"""Minimal239-file ground-motion overlay protecting the entire231-file baseline."""
import hashlib
import json
from pathlib import Path
from scripts.drmundo.dash_data import content_digest
from scripts.drmundo.motion_data import SLOTS
from scripts.drmundo.motion_moves import move_data,expected_main,expected_bindings

CHANGED_BASELINE={'drmundo.blend','source-manifest.json','classic-integration.json','main.asm','animation_sources.json'}


def stable_sha(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode('utf-8')).hexdigest()


def select_proof(package,source,author,snapshot,markers,audit_path=None):
    """First export binds the reviewed RAW scene; repeat binds all seven curves.

    The accepted evidence is retained in the existing integration record. A
    portable export never opens its historical ignored receipt/source paths.
    """
    names={row['action_name']for row in author['motion_tuning'].values()}
    if len(names)!=7 or not names<=set(snapshot['actions'])or set(markers)!=names:
        raise ValueError('Exact seven saved motion Actions/markers required')
    fingerprint=json.loads(json.dumps(dict(curves={n:snapshot['actions'][n]for n in sorted(names)},markers=markers)))
    if audit_path is not None:
        path=Path(audit_path).resolve();proof=json.loads(path.read_text(encoding='utf-8'))
        if proof['source_sha256']!=hashlib.sha256(Path(source).read_bytes()).hexdigest():
            raise ValueError('First motion proof must identify this exact reviewed saved scene')
        selected=dict(source_native_geometry=proof,source_native_geometry_sha256=stable_sha(proof),
            original_geometry_receipt_path=str(path),original_geometry_receipt_raw_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            source_action_fingerprints=fingerprint,source_action_fingerprints_sha256=stable_sha(fingerprint),
            measured_native_reference=author['motion_tuning'],native_reference_receipt_sha256=author['reference_sha256'],
            playback_receipt_sha256=author['playback_sha256'])
    else:
        record=json.loads((package/'classic-integration.json').read_text(encoding='utf-8'))
        selected=record.get('major_motion_overlay')
        if not selected:raise ValueError('First seven-motion export requires an explicit reviewed --motion-audit')
        if selected['source_action_fingerprints']!=fingerprint:
            raise ValueError('Saved seven source Actions/markers differ from their reviewed geometry proof')
        if selected['measured_native_reference']!=author['motion_tuning']or selected['native_reference_receipt_sha256']!=author['reference_sha256']or selected['playback_receipt_sha256']!=author['playback_sha256']:
            raise ValueError('Reviewed native clocks/phase/physics reference differs')
    if stable_sha(selected['source_action_fingerprints'])!=selected['source_action_fingerprints_sha256']or stable_sha(selected['source_native_geometry'])!=selected['source_native_geometry_sha256']:
        raise ValueError('Embedded reviewed motion evidence/fingerprint differs')
    proof_guard(selected['source_native_geometry'])
    return selected


def proof_guard(proof):
    if not proof.get('pass_all')or proof.get('actual_native_faces')!=5295 or proof.get('actual_held_cleaver_faces')!=104:
        raise ValueError('Complete actual classic movement geometry required')
    if not proof.get('source_old37_actions_exact')or not proof.get('owned_idle_byte_exact')or not proof.get('all_quarter_frames'):
        raise ValueError('Original37 Actions/idle and complete quarter proof required')
    if not proof.get('model_root0_horizontal_carry_unchanged')or not proof.get('pelvis_sway_analytic_bound_and_loop_zero_net_proved')or proof['maximum_body_horizontal_carry_native']!=0:
        raise ValueError('Fixed model root and analytic periodic zero-net hip acting required')
    if(proof['maximum_direct_source_native_vertex_default']>2 or proof['maximum_fixed_link_error_native']>.1251 or
       proof['minimum_body_floor_delta_native']< -2 or proof['minimum_boot_floor_delta_native']< -2 or
       proof['maximum_support_sole_error_native']>2 or proof['maximum_hurtbox_body_outside_native']>0 or
       proof['maximum_body_horizontal_carry_native']>.25 or proof['maximum_quarter_leg_angle_radians']>=.5 or
       proof['maximum_pelvis_analytic_sway_error_native']>.25 or proof['pelvis_sway_bound_source_m']!=.075):
        raise ValueError('Unchanged source/geometry/root/analytic-sway limits failed')
    if len(proof['integer_samples'])!=342 or len(proof['quarter_samples'])!=1347 or len(proof['hurtbox_coverage'])!=3762:
        raise ValueError('Complete342 integer/1347 quarter/11hurtbox inventory required')
    if{j['slot']for j in proof['joins']}!=set(SLOTS)or len(proof['native_fractional_dash_run_joins'])!=5:
        raise ValueError('All seven source/geometric joins and full native Dash hold required')
    for row in proof['joins']:
        equal=row['source_pose_equality'];seam=row['native_geometric_seam']
        if not equal['all26_source_bones_equal']or equal['actual_evaluated_source_vertex_error_native']>.003 or seam['maximum_visible_vertex_seam_default_native']>2:
            raise ValueError('Actual source mesh/geometric native seam failed')
    for row in proof['native_fractional_dash_run_joins']:
        if row['all26_intra_clip_packed_hold_error']!=0 or row['native_geometric_handoff']['maximum_visible_vertex_seam_default_native']>2:
            raise ValueError('Native intra-hold/geometric Run handoff failed')


def reference(package,author):
    current=json.loads((package/'source-manifest.json').read_text(encoding='utf-8'))
    record=json.loads((package/'classic-integration.json').read_text(encoding='utf-8'))
    ref=record['major_motion_overlay']['original_binding_reference']if current.get('own_major_motions')else{n:(package/n).read_bytes().decode('utf-8')for n in('main.asm','animation_sources.json')}
    if set(ref)!={'main.asm','animation_sources.json'}:raise ValueError('Exact previous231 main/bindings required')
    for name,text in ref.items():
        if content_digest(name,text.encode('utf-8'))!=author['baseline231_content_sha256'][name]:raise ValueError('Motion binding reference differs: '+name)
    return ref


def overlay(stage,manifest,record,package):
    from scripts.drmundo.recovery_stage import digest
    author=manifest['motion_authoring'];ref=reference(package,author)
    (stage/'main.asm').write_text(expected_main(ref),encoding='utf-8');(stage/'animation_sources.json').write_text(json.dumps(expected_bindings(ref,author),indent=2)+'\n',encoding='utf-8')
    selected=manifest.pop('motion_reviewed_evidence')
    selected.update(dict(original_binding_reference=ref,original_binding_reference_sha256=stable_sha(ref),
        original_carried_hashes={n:author['baseline231_content_sha256'][n]for n in ref},
        protected_previous231_except_declared_changes=True,old36_clips_and_owned_idle_exact=True,preserved159_bank214_routes11_hurtboxes=True,
        native_callbacks_commands_physics_unchanged=True,model_root_fixed_and_analytic_periodic_pelvis=True,deliberate_motion_overrides=list(SLOTS)))
    record['major_motion_overlay']=selected
    for name in ref:record['carried_files'][name]=digest(stage/name)
    manifest.update(schema='drmundo-classic-major-motions-source-v1',declared_original231_changes=sorted(CHANGED_BASELINE),
        motion_geometry_sha256=selected['source_native_geometry_sha256'],motion_action_fingerprints_sha256=selected['source_action_fingerprints_sha256'],
        motion_binding_reference_sha256=selected['original_binding_reference_sha256'])


def guard(stage,manifest):
    author=manifest['motion_authoring'];baseline=author['baseline231_content_sha256']
    record=json.loads((stage/'classic-integration.json').read_text(encoding='utf-8'));selected=record['major_motion_overlay'];ref=selected['original_binding_reference']
    if len(baseline)!=231 or len(author['original_native_clips'])!=36 or len(author['original_pose_markers'])!=37:
        raise ValueError('Exact231/36clip/37Action preservation baseline required')
    for name,expected in baseline.items():
        if name not in CHANGED_BASELINE and content_digest(name,(stage/name).read_bytes())!=expected:raise ValueError('Protected231 movement baseline differs: '+name)
    for name,text in ref.items():
        if content_digest(name,text.encode('utf-8'))!=baseline[name]:raise ValueError('Original movement binding identity differs: '+name)
    if manifest.get('own_air_motions'):
        from scripts.drmundo.air_stage import historical_bindings
        previous=historical_bindings(stage,manifest) # Current physical outer guard executes first.
        actual_main=previous['main.asm'];actual_bindings=json.loads(previous['animation_sources.json'])
    else:actual_main=(stage/'main.asm').read_text(encoding='utf-8');actual_bindings=json.loads((stage/'animation_sources.json').read_text(encoding='utf-8'))
    if actual_main!=expected_main(ref)or actual_bindings!=expected_bindings(ref,author):
        raise ValueError('Final seven-motion dispatch differs')
    if stable_sha(selected['source_native_geometry'])!=manifest['motion_geometry_sha256']or stable_sha(selected['source_action_fingerprints'])!=manifest['motion_action_fingerprints_sha256']or stable_sha(ref)!=manifest['motion_binding_reference_sha256']:
        raise ValueError('Motion manifest/embedded geometry identity differs')
    proof_guard(selected['source_native_geometry'])
    for slot in SLOTS:
        if hashlib.sha256((stage/'animations'/f'{slot}.bin').read_bytes()).hexdigest()!=author['actions'][slot]['sha256']:raise ValueError('Saved movement native clip differs: '+slot)
    expected=move_data(manifest['animations'],author)
    if content_digest('motions_data.asm',(stage/'motions_data.asm').read_bytes())!=content_digest('motions_data.asm',expected):raise ValueError('Native movement parameter-only source differs')


def check_fresh_raw(stage,package,manifest):
    """Keep current-checkout raw preservation distinct from durable LF hashes."""
    baseline=manifest['motion_authoring']['baseline231_files'];protected=set(baseline)-CHANGED_BASELINE
    if len(protected)!=226:raise ValueError('Exact226 protected baseline files required')
    for name in protected:
        if(stage/name).read_bytes()!=(package/name).read_bytes():raise ValueError('Fresh movement stage changed protected RAW input: '+name)
    return dict(protected_files=226,declared_overlays=sorted(CHANGED_BASELINE),all_protected_raw_exact=True)
