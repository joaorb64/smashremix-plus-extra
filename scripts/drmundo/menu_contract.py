"""Unexecuted261-file menu layer; physical current inputs precede history.

Six additions/five declared overlays protect250 previous physical files.
Only exact old main/binding/integration texts may form historical subjects.
"""
import hashlib
import json
import copy
from pathlib import Path
from scripts.drmundo.menu_data import MENU
from scripts.drmundo.menu_moves import move_data, main_overlay, binding
from scripts.drmundo.signature_data import artifact_digest

SOURCE = 'cff058215f0431c0fed95fdcda064ca08d0d57e942867692bf7983c4678cabcf'
SCHEMA = 'drmundo-classic-original-menus-v1'
PROOF = 'menus-source.json'
ADDED = {*(f'animations/{slot}.bin' for slot in MENU), 'menus_data.asm', PROOF}
OVERLAYS = {'drmundo.blend', 'main.asm', 'animation_sources.json', 'classic-integration.json', 'source-manifest.json'}
# Authored package notes and the pre-existing appender extension are outside
# the qualified255 managed resource set. Unexpected other files still fail.
UNMANAGED = {'README.md', 'CLASSIC_SOURCE.md', 'falcon_runtime.asm', 'additions/falcon_runtime.yaml', 'report.json'}
RECORD_SHA = dict(authoring='b38cbfe210268ae1a703e0a2f8d8e4374779dc4a6c31bb900f9d6182af1ffb66',
    geometry='f28e87f2f90fdfb89be4c5d02bf076965dba5c77cb9791a6dd46570be405a40a',
    contact_review='6c77b3035a0bbb761179d533493e692dc94f6f9042f4ccd94552dcd345710fab',
    qualified133='1929c691381379967a61b9232fc324aa20ee9fd713eaf1c0e052447f1b8470e5',
    full_movie_review='9c81542e91289e542287d473adae9394110d435f3b6853622410f276c42aca0e',
    native_menu='e24c08bc25e27fca165ab01e453c533f9574714bcfa013b0ed09011ed8056f7a')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def encode(value):
    return (json.dumps(value, indent=2) + '\n').encode('utf-8')


def inventory(package):
    return {p.relative_to(package).as_posix(): sha(p) for p in sorted(Path(package).rglob('*'))
        if p.is_file() and p.relative_to(package).as_posix() not in UNMANAGED}


def expected_clip(author, slot):
    result = copy.deepcopy(author['new_animation_reports'][slot])
    result['markers'] = [[name, tick] for name, tick in result['markers'].items()]
    return result


def subject(proof, name):
    raw = proof['subjects'][name].encode('utf-8')
    if hashlib.sha256(raw).hexdigest() != RECORD_SHA[name]:
        raise ValueError('Accepted menu subject changed: ' + name)
    return json.loads(raw)


def proof_guard(proof):
    if any(value is None for value in RECORD_SHA.values()):
        raise ValueError('Full menu movies/native review are not yet accepted')
    if set(proof) != {'schema', 'subjects', 'previous255_manifest_text', 'previous255_sources'} or proof['schema'] != 'drmundo-reviewed-original-menus-v1' or set(proof['subjects']) != set(RECORD_SHA):
        raise ValueError('Exact complete reviewed menu proof required')
    records = {name: subject(proof, name) for name in RECORD_SHA}
    author, audit, qualified = (records[name] for name in ('authoring', 'geometry', 'qualified133'))
    baseline = author['baseline255_RAW']
    if not qualified['all_gates_passed'] or (qualified['unique_checks'], qualified['data_checks'], qualified['native_checks']) != (133, 65, 68) or not qualified['portable255_RAW_exact'] or baseline != qualified['raw_captured_input_hashes'] or len(baseline) != 255:
        raise ValueError('Exact qualified133/255 predecessor required')
    raw = proof['previous255_manifest_text'].encode('utf-8')
    if hashlib.sha256(raw).hexdigest() != baseline['source-manifest.json']:
        raise ValueError('Menus cannot rebase the qualified255 manifest')
    prior = json.loads(raw)
    if set(proof['previous255_sources']) != {'main.asm', 'animation_sources.json', 'classic-integration.json'}:
        raise ValueError('Only three exact old source texts may form history')
    for name, text in proof['previous255_sources'].items():
        if hashlib.sha256(text.encode('utf-8')).hexdigest() != baseline[name]:
            raise ValueError('Original255 text differs: ' + name)
    if len(prior['animations']) != 54 or not prior['own_source_hud'] or prior['blend_sha256'] != qualified['source_sha256'] or author['candidate_sha256'] != SOURCE or not author['saved_reload_passed'] or (author['source_actions'], author['prospective_native_clips']) != (59, 58) or len(author['old54_native_reexports']) != 54:
        raise ValueError('Actual59/58 source and complete55/54 predecessor preservation required')
    if not audit['pass_all'] or audit['violations'] or audit['source_sha256'] != SOURCE or (audit['quarter_count'], audit['hurtbox_rows'], audit['actual_faces'], audit['actual_held_faces']) != (1588, 17468, 5295, 104):
        raise ValueError('Complete unchanged source geometry bank required')
    if audit['maxima']['motion'] > 2 or audit['maxima']['skin'] > .003 or audit['maxima']['grid'] > audit['independent_integer_grid_bound_native'] + 1e-5 or audit['maxima']['fixed'] > .1251 or audit['maxima']['carry'] > .25:
        raise ValueError('Mundo motion2 plus separate grid/skin bounds changed')
    review, native = records['full_movie_review'], records['native_menu']
    if not review['accepted_for_matched_stage'] or review['source_sha256'] != SOURCE or not review['all400_RAW_source_and_native_reviewed'] or not review['all_actual_decoded_source_and_native_reviewed'] or not review['all22_native_front_contacts_reviewed'] or review['RAW_lossless_claimed']:
        raise ValueError('Complete coordinator RAW/actual-decoded menu review required')
    if not native['pass_all'] or not native['prototype_only'] or native['source_sha256'] != SOURCE or native['audit_sha256'] != RECORD_SHA['geometry'] or native['full_visual_sha256'] != RECORD_SHA['full_movie_review'] or native['qualification_sha256'] != RECORD_SHA['qualified133'] or native['actual_compiled_new_File_or_menu_array_claimed'] or len(native['initializer_rows']) != 12 or len(native['rows']) != 12:
        raise ValueError('Explicit prospective twelve-initializer/body family proof required')
    if {(row['slot'], row['facing']) for row in native['rows']} != {(slot, facing) for slot in range(6) for facing in (-1, 1)}:
        raise ValueError('Both facings and all six menu roles required')
    durations = {0: 96, **{index: row['duration_ticks'] for row in MENU.values() for index in row['slots']}}
    for row in native['rows']:
        if len(row['body_rows']) != (4 if row['slot'] == 4 else durations[row['slot']] + 4) or any(sample['native25_TRS_error'] > .0001 or sample['actual5295_FK_error_native'] > .03 for sample in row['body_rows']):
            raise ValueError('Complete actual25 player/5295 arithmetic witnesses required')
    return records, prior


def expected_bindings(proof):
    result = json.loads(proof['previous255_sources']['animation_sources.json'])
    if len(result['bindings']) != 54:
        raise ValueError('Exact old54 binding subject required')
    for slot in MENU:
        result['bindings'][slot] = binding(slot)
    result['menu_presentation'] = dict(original_quiet_acting=True, slots={'0': 'IDLE', **{str(index): slot for slot, row in MENU.items() for index in row['slots']}}, protected_slots=list(range(6, 15)), native_NULL_callbacks_preserved=True, live_acceptance_pending=True)
    return result


def expected_integration(proof, proof_sha):
    result = json.loads(proof['previous255_sources']['classic-integration.json'])
    for name, data in (('main.asm', main_overlay(proof['previous255_sources']['main.asm'].encode('utf-8'))),
            ('animation_sources.json', encode(expected_bindings(proof)))):
        result['carried_files'][name] = hashlib.sha256(data).hexdigest()
    result['menu_acting_overlay'] = dict(schema=SCHEMA, source_sha256=SOURCE, reviewed_proof_sha256=proof_sha,
        new_native_slots=list(MENU), menu0_reuses_owned_Idle=True, declared_menu_rows=list(range(6)),
        protected_menu_rows=list(range(6, 15)), flags=1, callbacks_changed=False)
    return result


def expected_manifest(proof, package):
    records, prior = proof_guard(proof)
    result = copy.deepcopy(prior)
    result.update(schema=SCHEMA, blend_sha256=SOURCE, own_menu_acting=True,
        menu_acting_authoring=records['authoring'], menu_source_sha256=sha(Path(package) / PROOF),
        declared_original255_changes=sorted(OVERLAYS),
        original255_preserved_except_declared_source_and_bindings=True,
        classic_integration_sha256=sha(Path(package) / 'classic-integration.json'))
    result['animations'].update({slot: expected_clip(records['authoring'], slot) for slot in MENU})
    for name in sorted((ADDED | OVERLAYS) - {'source-manifest.json'}):
        result['generated_files'][name] = artifact_digest(name, (Path(package) / name).read_bytes())
    return result


def outer_guard(package, supplied_manifest=None):
    package = Path(package)
    manifest = json.loads((package / 'source-manifest.json').read_text(encoding='utf-8'))
    if supplied_manifest is not None and supplied_manifest != manifest:
        raise ValueError('Menus changed protected qualified input supplied metadata')
    if manifest.get('own_original_arrival'):
        from scripts.drmundo import arrival_package_v1 as arrival
        arrival.outer_guard(package, manifest)
        # The protected menu proof remains the exact original265 subject.
        return proof_guard(json.loads((package / PROOF).read_text(encoding='utf-8')))
    proof = json.loads((package / PROOF).read_text(encoding='utf-8'))
    records, prior = proof_guard(proof)
    author = records['authoring']
    baseline = author['baseline255_RAW']
    names = set(baseline) | ADDED
    if set(inventory(package)) != names or (package / PROOF).read_bytes() != encode(proof):
        raise ValueError('Exact physical261 inventory and deterministic reviewed menu proof required')
    if len(names) != 261 or not manifest.get('own_menu_acting') or manifest['schema'] != SCHEMA or manifest['blend_sha256'] != SOURCE or set(manifest['generated_files']) != names - {'source-manifest.json'}:
        raise ValueError('Complete actual261/58 source ledger with qualified255 predecessor required')
    for name, expected in manifest['generated_files'].items():
        if artifact_digest(name, (package / name).read_bytes()) != expected:
            raise ValueError('A current physical menu input changed: ' + name)
    if any(sha(package / name) != value for name, value in baseline.items() if name not in OVERLAYS):
        raise ValueError('Menus changed protected qualified input prior250 physical RAW')
    added_keys = {'own_menu_acting', 'menu_acting_authoring', 'menu_source_sha256', 'declared_original255_changes', 'original255_preserved_except_declared_source_and_bindings'}
    if set(manifest) != set(prior) | added_keys or manifest['menu_acting_authoring'] != author or manifest['menu_source_sha256'] != sha(package / PROOF) or manifest['declared_original255_changes'] != sorted(OVERLAYS) or manifest['original255_preserved_except_declared_source_and_bindings'] is not True:
        raise ValueError('Only declared menu metadata may overlay the predecessor')
    changed = {'schema', 'blend_sha256', 'animations', 'generated_files', 'classic_integration_sha256'}
    if any(manifest[key] != value for key, value in prior.items() if key not in changed):
        raise ValueError('Menus rebased unrelated predecessor metadata')
    if sha(package / 'drmundo.blend') != SOURCE or (package / 'main.asm').read_bytes() != main_overlay(proof['previous255_sources']['main.asm'].encode('utf-8')) or (package / 'menus_data.asm').read_bytes() != move_data():
        raise ValueError('Menus changed protected qualified input scene/main/menu event source')
    if (package / 'animation_sources.json').read_bytes() != encode(expected_bindings(proof)) or (package / 'classic-integration.json').read_bytes() != encode(expected_integration(proof, sha(package / PROOF))):
        raise ValueError('Actual bindings/integration differ from the exact declared overlay')
    if set(manifest['animations']) != set(prior['animations']) | set(MENU):
        raise ValueError('Exactly54 preserved and four new native clips required')
    for slot, row in prior['animations'].items():
        if manifest['animations'][slot] != row or sha(package / 'animations' / (slot + '.bin')) != author['old54_native_reexports'][slot]:
            raise ValueError('An original54 animation/report changed')
    for slot in MENU:
        expected = expected_clip(author, slot)
        if manifest['animations'][slot] != expected or sha(package / 'animations' / (slot + '.bin')) != expected['report']['sha256']:
            raise ValueError('A reviewed new menu resource/report changed')
    if manifest != expected_manifest(proof, package) or (package / 'source-manifest.json').read_bytes() != encode(manifest):
        raise ValueError('Exact deterministic261 menu manifest required')
    return records, prior


def validate_stage(package):
    package = Path(package)
    outer_guard(package)
    manifest = json.loads((package / 'source-manifest.json').read_text(encoding='utf-8'))
    if manifest.get('own_original_arrival'):
        from scripts.drmundo.arrival_package_v1 import validate_stage as validate_arrival
        return validate_arrival(package)
    report = json.loads((package / 'report.json').read_text(encoding='utf-8'))
    names = set(manifest['generated_files']) | {'source-manifest.json'}
    if len(names) != 261 or set(report) != set(manifest) | {'files'} or any(report[k] != v for k, v in manifest.items()) or set(report['files']) != names:
        raise ValueError('Exact261 menu stage report required')
    for name, row in report['files'].items():
        if row != dict(bytes=(package / name).stat().st_size, sha256=sha(package / name)):
            raise ValueError('Current physical menu stage report differs: ' + name)
    return report


def previous_bytes(package, name):
    outer_guard(package)
    if name not in ('main.asm', 'animation_sources.json', 'classic-integration.json'):
        raise ValueError('Historical menu source access is narrowly typed')
    proof = json.loads((Path(package) / PROOF).read_text(encoding='utf-8'))
    return proof['previous255_sources'][name].encode('utf-8')


def qualified255_view(package):
    """Typed predecessor subjects only after every current261 byte passes."""
    records, prior = outer_guard(package)
    proof = json.loads((Path(package) / PROOF).read_text(encoding='utf-8'))
    return dict(manifest=prior, sources=proof['previous255_sources'],
        raw=records['authoring']['baseline255_RAW'])


def hud_view(package):
    """Expose the exact qualified255 HUD/253 taunt subject, never old scene bytes."""
    view = qualified255_view(package)
    from scripts.drmundo.hud_contract import proof_guard as hud_proof_guard, base_manifest, subject
    from scripts.drmundo.taunt_contract import proof_guard as taunt_proof_guard
    package = Path(package)
    hud = hud_proof_guard(json.loads((package / 'hud-source.json').read_text(encoding='utf-8')))
    old = base_manifest(view['manifest'])
    raw = subject(hud, 'qualified253')['raw_captured_input_hashes']
    if hashlib.sha256(encode(old)).hexdigest() != raw['source-manifest.json']:
        raise ValueError('The exact immutable253 HUD predecessor manifest changed')
    taunt = taunt_proof_guard(json.loads((package / 'taunt-source.json').read_text(encoding='utf-8')))
    return dict(proof=hud, manifest=old, raw=raw, taunt_proof=taunt)


def canonical_request(package, args):
    outer_guard(package)
    if json.loads((Path(package) / 'source-manifest.json').read_text(encoding='utf-8')).get('own_original_arrival'):
        from scripts.drmundo.arrival_package_v1 import canonical_request as arrival_request
        return arrival_request(package,args)
    names = ('create', 'source_blend', 'author_signatures', 'refine_bonesaw', 'runtime_reference',
        'grab_runtime', 'motion_audit', 'air_evidence', 'taunt_evidence', 'hud_evidence', 'hud_input',
        'menu_study', 'menu_native_proof')
    if any(getattr(args, name, None) for name in names):
        raise ValueError('Installed menu source is canonical-only; external overrides are prohibited')
    return True
