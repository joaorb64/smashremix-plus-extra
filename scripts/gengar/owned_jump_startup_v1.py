"""Explicit compact Gengar owned185/161/506 source role, no legacy projection."""
from __future__ import annotations
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).absolute().parents[2]
SCHEMA = 'gengar-owned-unit-scale-jump-startup-source-v1'
MARKER = 'owned_source.json'
ACTION = 'GENGAR_GHOST_HOVER_JUMP_STARTUP_V2'
QUALIFICATION_SHA = '291a2c41981e46822b6498d5c66ca3869c98034377ddf0e6d87cf632d1516c90'
LEGACY_GENERATOR_SHA = 'eb2dc2a5adc6ce9a25bd409d1a8466b740470634402a7c76e3aa5a64aafd334f'
LEGACY_MODULE_AST_SHA = '1e6e475ed0f1f9352e4e1b5a709f194ae8e292db9e5bbbf1eb27d0812ec7af45'
PUBLIC_GENERATOR_SHA = '8dad7e4871c25e6988b6f9e5e3ccfde910078db01e7ea244d7519b2360aa0590'
OPTIONAL_BACKUPS = tuple('Gengar_Stadium2_Assets/'+name+'.blend1' for name in (
    'gengar_ghost_polish', 'gengar_model_v1', 'gengar_model_v1_animation',
    'gengar_runtime', 'gengar_runtime_candidate', 'gengar_runtime_custom_idle'))
CHANGED = ('Gengar_Stadium2_Assets/gengar_ghost_polish.blend',
           'animations/HOVER_JUMP.bin', 'ghost-pose-book.json', 'animation-actions.json',
           'runtime-report.json')
REPORT_REFRESH_SHA = '4d9a2d6a3b2904b2b224dfc4a706aa40330861db3d70590a5ae33893fe0405fa'
TERMINAL = '''if __name__=="__main__":
    if (PACKAGE/"owned_source.json").exists():
        raise SystemExit("Owned Gengar source: use scripts/gengar/export_owned_jump_startup_v1.py; legacy regeneration refused.")
    main()
'''


def need(ok, message):
    if not ok:
        raise ValueError(message)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(1024*1024), b''):
            h.update(block)
    return h.hexdigest()


def chain(path):
    path = Path(path).absolute()
    for p in [*reversed(path.parents), path]:
        if p.exists():
            need(not p.is_symlink() and not getattr(p.lstat(), 'st_file_attributes', 0) & 0x400,
                 'Reparse owned source/output refused')
    return path


def inventory(root):
    result = {}
    for p in sorted(chain(root).rglob('*')):
        chain(p)
        if p.is_file():
            result[p.relative_to(root).as_posix()] = sha(p)
        need(len(result) <= 512, 'Owned required506 plus ONLY six named optional backups exceeded')
    return result


def recipe_identity(path):
    need(sha(path) == PUBLIC_GENERATOR_SHA, 'Exact reviewed terminal-only public recipe module required')
    tree = ast.parse(Path(path).read_bytes())
    need(ast.dump(tree.body[-1]) == ast.dump(ast.parse(TERMINAL).body[0]),
         'Only the exact fail-closed terminal dispatcher is authorized')
    tree.body[-1] = ast.parse('if __name__=="__main__": main()').body[0]
    actual = hashlib.sha256(ast.dump(tree, annotate_fields=True, include_attributes=False).encode()).hexdigest()
    need(actual == LEGACY_MODULE_AST_SHA, 'Any original recipe/function/import/packing/threshold changed')
    return dict(current_module_RAW_SHA256=PUBLIC_GENERATOR_SHA,
        original_qualified_module_RAW_SHA256=LEGACY_GENERATOR_SHA,
        complete_original_module_AST_SHA256=actual, exact_terminal_only=True)


def guard(package, expected_manifest_sha):
    package = chain(package)
    need(expected_manifest_sha is not None, 'Actual prepared public manifest review pending; role disabled')
    need(sha(package/MARKER) == expected_manifest_sha, 'Exact reviewed owned source manifest required')
    profile = json.loads((package/MARKER).read_bytes())
    need(profile['schema'] == SCHEMA and profile['qualification_identity'] == QUALIFICATION_SHA
         and profile['required_file_count'] == 506 and profile['payload_count'] == 505
         and tuple(profile['explicit_optional_backups']) == OPTIONAL_BACKUPS,
         'Exact current owned506 role required')
    raw = inventory(package)
    required = set(profile['payloads_RAW']) | {MARKER}
    optional = set(raw) - required
    need(len(profile['payloads_RAW']) == 505 and len(required) == 506
         and optional <= set(OPTIONAL_BACKUPS) and required <= set(raw)
         and all(raw[n] == h for n, h in profile['payloads_RAW'].items()),
         'Complete required506 payload domain differs; no arbitrary ignored files')
    old = dict(profile['payloads_RAW'])
    need(set(profile['historical_changed_payload_RAW']) == set(CHANGED), 'Exact five historical changed roles required')
    old.update(profile['historical_changed_payload_RAW'])
    need(digest(old) == profile['historical505_payload_map_SHA256']
         and all(profile['payloads_RAW'][n] != old[n] for n in CHANGED),
         'Lossless original505 identity and exactly five modified payload roles required')
    actions = profile['Action_identity']
    need(actions['actual_saved_Actions'] == 185 and actions['historical_Actions'] == 184
         and actions['named_authored_Actions'] == 162 and actions['active_native_clips'] == 161
         and actions['bindings'] == 229 and len(actions['per_Action_SHA256']) == 185
         and ACTION in actions['per_Action_SHA256'], 'Actual185/184/162/161/229 source identities required')
    recipe = profile['native_control_recipe']
    need(recipe['base_generator_sha256'] == LEGACY_GENERATOR_SHA
         and recipe['rejoin_clock'] == 4 and recipe['first_pose']['scale'] == 1.0,
         'Exact qualified unit-scale/native first-control recipe required')
    metadata = json.loads((package/'animation-actions.json').read_bytes())
    book = json.loads((package/'ghost-pose-book.json').read_bytes())
    need(metadata['blender_actions']['HOVER_JUMP'] == ACTION and len(metadata['blender_actions']) == 161
         and metadata['blender_library_sha256'] == raw[metadata['derivative_scene']]
         and len(book['clips']) == 161 and len(list((package/'animations').glob('*.bin'))) == 162
         and all(raw['animations/'+s+'.bin'] == e['sha256'] for s, e in book['clips'].items()),
         'Actual saved Action/library/current161 book/native packet identities differ')
    # The static model report also inventories animation hashes. Its model,
    # contract, material, output and evidence-scope fields remain unchanged;
    # the published report must inventory this exact animation bank.
    refresh = profile['runtime_report_refresh']
    need(refresh['independent_report_delta_SHA256'] == REPORT_REFRESH_SHA
         and refresh['new_report_SHA256'] == raw['runtime-report.json']
         and refresh['only_changed_field'] == ['package_animations', 'files', 'HOVER_JUMP.bin', 'sha256'],
         'Explicit independently regenerated animation-inventory refresh required')
    runtime = json.loads((package/'runtime-report.json').read_bytes())
    animations = {p.name: dict(bytes=p.stat().st_size, sha256=raw['animations/'+p.name])
                  for p in sorted((package/'animations').glob('*.bin'))}
    need(runtime['schema'] == 'gengar-model-runtime-report-v1'
         and runtime['package_animations']['files'] == animations
         and runtime['package_animations']['file_count'] == len(animations) == 162
         and runtime['package_animations']['total_bytes'] == sum(v['bytes'] for v in animations.values()),
         'Checked-in runtime report must match all actual162 animation resources')
    return dict(profile=profile, all_RAW=raw, required_RAW={n: raw[n] for n in sorted(required)},
        optional_RAW={n: raw[n] for n in sorted(optional)}, required_count=506, physical_count=len(raw))


def action_identity(actions, record, historical_names):
    """Stream exact full records; no source fields dropped or JSON parser added."""
    names = sorted(x.name for x in actions)
    historical = set(historical_names)
    need(len(names) == 185 and len(historical) == 184 and set(names) == historical | {ACTION},
         'Exact original184 plus current trial185 Action census required')
    aggregate, old_aggregate = hashlib.sha256(), hashlib.sha256()
    aggregate.update(b'{')
    old_aggregate.update(b'{')
    old_count = 0
    hashes = {}
    for i, name in enumerate(names):
        raw = canonical(record(actions[name]))
        hashes[name] = hashlib.sha256(raw).hexdigest()
        entry = canonical(name)+b':'+raw
        if i:
            aggregate.update(b',')
        aggregate.update(entry)
        if name in historical:
            if old_count:
                old_aggregate.update(b',')
            old_aggregate.update(entry)
            old_count += 1
    aggregate.update(b'}')
    old_aggregate.update(b'}')
    return dict(actual_saved_Actions=185, historical_Actions=184, named_authored_Actions=162,
        active_native_clips=161, bindings=229, per_Action_SHA256=hashes,
        historical184_full_record_aggregate_SHA256=old_aggregate.hexdigest(),
        all185_full_record_aggregate_SHA256=aggregate.hexdigest())
