"""Disabled targeted real-quarter old/trial saved-Action and native16 preview.

Both comparisons use the actual private512 scene: its old Action history is
preserved. Previous decoded HOVER_JUMP is the actual protected original511
packet, never the candidate relabeled. Cameras/materials/visibility stay fixed.
"""
import argparse
import ast
from functools import lru_cache
import hashlib
import json
import math
import os
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).absolute().parents[2]
sys.path.insert(0, str(ROOT))
BASE = Path(__file__).with_name('preview_movement_pairs_v1.py')
BASE_SHA = '214e6931c69639cb04cadd7d650369ac9c924fb99f9dd16d4a216db70316f391'
RENDER = ROOT/'scripts/preview_gengar_ghost_animations.py'
RENDER_SHA = '8c1e6ba44e3c0ff0ac2001ecc0fca51fc01641ba54372a1cc919cfceb963c367'
STUDY = ROOT/'artifacts/gengar-jump-startup-unit-scale-source-study-20261210-v2/jump-startup-study.json'
EXPECTED_STUDY_SHA = '8a511323fb2816dcaf849fd0bd4376299d9f69b02ad1660b16fef905dfe8a16d'
EXPECTED_PROFILE_SHA = '9c9dc0bcf1a333aab2f22177e9c8cd9e794a8858cd244d59559adf6d578d8d23'
SCHEMA = 'gengar-private-unit-scale-KneeBend5-jump-startup-Action-v2'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inventory(root):
    result = {}
    for path in sorted(root.rglob('*')):
        need(not path.is_symlink() and not getattr(path.lstat(), 'st_file_attributes', 0) & 0x400,
             'Reparse input refused')
        if path.is_file():
            result[path.relative_to(root).as_posix()] = sha(path)
        need(len(result) <= 1024, 'Exact bounded Gengar package exceeded')
    return result


class QuarterRole(ast.NodeTransformer):
    """Exact input/quarter dispatch; no camera, mesh or material edits."""
    def __init__(self, outer):
        self.outer = outer
        self.hits = dict(package=0, parse=0, namespace=0, schema=0,
                         imports=0, cast=0, frame_set=0, book=0, metadata=0, packet=0, filename=0)

    def visit_JoinedStr(self, n):
        # Frozen8c uses :03 (without d). Use an explicit integer quarter tag
        # anyway, so filenames identify source quarters unambiguously.
        expected = ast.parse("f'{stem.lower()}-{frame:03}.png'", mode='eval').body
        if not self.outer and ast.dump(n) == ast.dump(expected):
            self.hits['filename'] += 1
            return ast.parse("f'{stem.lower()}-q{round(frame*4):03d}.png'", mode='eval').body
        return self.generic_visit(n)

    def visit_ImportFrom(self, n):
        if not self.outer and n.module == 'scripts.gengar_runtime_layout':
            need([a.name for a in n.names] == ['CHARACTER', 'PACKAGE', 'RUNTIME_BLEND', 'PARENTS'],
                 'Exact real renderer input import required')
            self.hits['imports'] += 1
            return [n, *ast.parse('PACKAGE=_package\nCHARACTER=_package/"character.bin"').body]
        if not self.outer and n.module == 'scripts.gengar_figatree_runtime':
            need([a.name for a in n.names] == ['simulate'], 'Exact integer decoder import required')
            self.hits['imports'] += 1
            return [n, *ast.parse('simulate=_quarter_simulate').body]
        return n

    def visit_Assign(self, n):
        if self.outer and ast.dump(n) == ast.dump(ast.parse("PACKAGE=ROOT/'extra_characters/Gengar'").body[0]):
            self.hits['package'] += 1
            n.value = ast.Name(id='_package', ctx=ast.Load())
            return n
        if len(n.targets) == 1 and isinstance(n.targets[0], ast.Name):
            name = n.targets[0].id
            if name in ('book', 'metadata') and isinstance(n.value, ast.Call):
                # Both original functions read these owned input JSONs directly.
                text = ast.unparse(n.value)
                expected = 'ghost-pose-book.json' if name == 'book' else 'animation-actions.json'
                if expected in text:
                    self.hits[name] += 1
                    n.value = ast.Call(func=ast.Name(id='_book' if name == 'book' else '_metadata', ctx=ast.Load()),
                                       args=[n.value], keywords=[])
        return self.generic_visit(n)

    def visit_BinOp(self, n):
        patterns = ["PACKAGE/f'animations/{stem}.bin'", "PACKAGE/'animations'/f'{stem}.bin'"]
        if any(ast.dump(n) == ast.dump(ast.parse(x, mode='eval').body) for x in patterns):
            self.hits['packet'] += 1
            return ast.parse('_packet(stem)', mode='eval').body
        return self.generic_visit(n)

    def visit_Call(self, n):
        if self.outer and ast.dump(n) == ast.dump(ast.parse('ast.parse(BASE.read_bytes())', mode='eval').body):
            self.hits['parse'] += 1
            return ast.parse('_base_tree(BASE)', mode='eval').body
        if (isinstance(n.func, ast.Name) and n.func.id == 'int' and len(n.args) == 1
                and isinstance(n.args[0], ast.Name) and n.args[0].id in ('frame', 'framing_frame')):
            self.hits['cast'] += 1
            n.func.id = 'float'
        if self.outer and ast.dump(n) == ast.dump(ast.parse('bpy.context.scene.frame_set(frame)', mode='eval').body):
            self.hits['frame_set'] += 1
            return ast.parse('bpy.context.scene.frame_set(math.floor(frame),subframe=frame%1)', mode='eval').body
        if (self.outer and isinstance(n.func, ast.Name) and n.func.id == 'dict'
                and any(k.arg == '__name__' and isinstance(k.value, ast.Constant)
                        and k.value.value == '_gengar_current_saved_and_decoded_preview_v1' for k in n.keywords)):
            self.hits['namespace'] += 1
            for key in ('_package', '_packet', '_metadata', '_book', '_quarter_simulate'):
                n.keywords.append(ast.keyword(arg=key, value=ast.Name(id=key, ctx=ast.Load())))
        return self.generic_visit(n)

    def visit_Constant(self, n):
        if n.value == 'gengar-current-saved-source-or-decoded-preview-context-v1':
            self.hits['schema'] += 1
            n.value = 'gengar-explicit-unit-scale-private512-quarter-preview-context-v2'
        return n


def main():
    args = sys.argv[sys.argv.index('--')+1:]
    p = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    p.add_argument('--source-package', type=Path, required=True)
    p.add_argument('--comparison-role', choices=('previous', 'trial'), required=True)
    selected, rest = p.parse_known_args(args)
    q = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    q.add_argument('--output-dir', type=Path, required=True)
    output, _ = q.parse_known_args(rest)
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing sole heavy lease required')
    need(EXPECTED_STUDY_SHA is not None and EXPECTED_PROFILE_SHA is not None,
         'Actual source/review pins pending; quarter preview disabled')
    need(sha(STUDY) == EXPECTED_STUDY_SHA and sha(BASE) == BASE_SHA and sha(RENDER) == RENDER_SHA,
         'Exact successful study and render functions required')
    package = selected.source_package.absolute()
    need(package == STUDY.parent/'Gengar', 'Exact explicit private512 source path required')
    marker = package/'jump_startup_source.json'
    need(sha(marker) == EXPECTED_PROFILE_SHA, 'Actual private source profile required')
    study, profile = json.loads(STUDY.read_bytes()), json.loads(marker.read_bytes())
    need(study['schema'] == profile['schema'] == SCHEMA and study['passed']
         and study['source_reloaded'] and all(study['protections'].values()), 'Actual saved/reloaded source study required')
    tests = study['unchanged_fluid_leg_tests']
    need(study['constant_unit_body_scale'] and tests['successful'] and tests['tests'] == 4
         and tests['failures'] == tests['errors'] == tests['skipped'] == 0
         and profile['native_control_recipe']['first_pose']['scale'] == 1.0,
         'Actual unit-scale V2 and all unchanged rigid-limb tests required')
    before = inventory(package)
    canonical = ROOT/'extra_characters/Gengar'
    old = inventory(canonical)
    need(len(before) == 512 and before == study['matched_private_files']
         and old == profile['original511_RAW'] == study['source_before'] and len(old) == 511,
         'Complete genuine current512 and previous511 identities required')
    need(profile['named_authored_Action_count'] == 162 and profile['authored_native_clips'] == 161
         and profile['actual_saved_Action_count'] == 185 and len(profile['original_Action_digests']) == 184,
         'Actual185 total /184 historical /162 named /161 active-clip domains must stay distinct')
    actual_metadata = json.loads((package/'animation-actions.json').read_bytes())
    old_metadata = json.loads((canonical/'animation-actions.json').read_bytes())
    old_book = json.loads((canonical/'ghost-pose-book.json').read_bytes())
    need(Path(bpy.data.filepath).absolute() == package/actual_metadata['derivative_scene']
         and sha(package/actual_metadata['derivative_scene']) == actual_metadata['blender_library_sha256'],
         'Open actual saved185 source scene')
    source_name = (old_metadata if selected.comparison_role == 'previous' else actual_metadata)['blender_actions']['HOVER_JUMP']
    need(source_name in bpy.data.actions and source_name in (
        'GENGAR_GHOST_HOVER_JUMP', 'GENGAR_GHOST_HOVER_JUMP_STARTUP_V2'), 'Exact actual old/trial saved Action required')
    def packet(stem):
        return (canonical if selected.comparison_role == 'previous' and stem == 'HOVER_JUMP' else package)/'animations'/(stem+'.bin')
    def metadata(value):
        if selected.comparison_role == 'previous':
            value = json.loads(json.dumps(value))
            value['blender_actions']['HOVER_JUMP'] = old_metadata['blender_actions']['HOVER_JUMP']
        return value
    def book(value):
        if selected.comparison_role == 'previous':
            value = json.loads(json.dumps(value))
            value['clips']['HOVER_JUMP'] = old_book['clips']['HOVER_JUMP']
        return value

    from scripts import gengar_figatree_runtime as FR
    from scripts import gengar_action_contract as AC
    from scripts.godzilla.motion_samples import sample16
    integer_parities = []
    @lru_cache(maxsize=12)
    def samples(data, flags):
        need(flags == 1 and AC.runtime_order(flags) == tuple(range(4, 36)), 'Exact actual32 movement script domain required')
        ptrs, _ = AC.directory(data)
        need(len(ptrs) == 33 and ptrs[32] is None and all(p is not None for p in ptrs[:32]),
             'Exact native32 live + unused auxiliary directory required')
        result = []
        for ptr in ptrs[:32]:
            quarter, _ = sample16(data, ptr, 33, step=.25)
            integer, _ = AC.FT.simulate16(data, ptr, 9)
            need(quarter[::4] == integer, 'Actual own-script typed quarter/integer parity failed')
            result.append(quarter)
        integer_parities.append(dict(packet_SHA256=hashlib.sha256(data).hexdigest(), actual32_scripts=True,
                                     all9_integer_samples_exact=True, no_rate_division_or_dtype_change=True))
        return result
    def simulate(data, character, clock, flags):
        need(math.isfinite(clock) and 0 <= clock <= 8 and clock*4 == round(clock*4),
             'Only actual0..8 binary-exact quarter clocks are supported')
        sampled = samples(data, flags)
        if float(clock).is_integer():
            return FR.simulate(data, character, int(clock), flags)
        bind, parents = FR.descriptor_pose(character)
        values, locals_, worlds = [], [], []
        fields = {0: 3, 1: 4, 2: 5, 4: 0, 5: 1, 6: 2, 7: 6, 8: 7, 9: 8}
        for joint in range(32):
            v = list(bind[joint])
            for track, value in sampled[joint][round(clock*4)].items():
                v[fields[track]] = value
            local = FR.matrix4(v[:3], v[3:6], v[6:9])
            values.append(tuple(v))
            locals_.append(local)
            parent = parents[joint]
            worlds.append(local if parent is None else FR.multiply4(worlds[parent], local))
        return dict(values=values, local=locals_, world=worlds, parents=parents)

    base_hits = []
    def base_tree(path):
        need(sha(path) == RENDER_SHA, 'Exact base render source required')
        role = QuarterRole(False)
        tree = role.visit(ast.parse(path.read_bytes()))
        need(role.hits == dict(package=0, parse=0, namespace=0, schema=0, imports=2,
             cast=2, frame_set=0, book=1, metadata=0, packet=2, filename=1), 'Exact base quarter boundary shape differs: '+repr(role.hits))
        base_hits.append(role.hits)
        return tree
    role = QuarterRole(True)
    tree = role.visit(ast.parse(BASE.read_bytes()))
    need(role.hits == dict(package=1, parse=1, namespace=1, schema=1, imports=0,
         cast=2, frame_set=1, book=1, metadata=1, packet=2, filename=0), 'Exact source quarter boundary shape differs: '+repr(role.hits))
    ns = dict(__name__='_gengar_private185_old_or_trial_real_quarter_preview', __file__=str(BASE),
        _package=package, _packet=packet, _metadata=metadata, _book=book,
        _quarter_simulate=simulate, _base_tree=base_tree)
    exec(compile(ast.fix_missing_locations(tree), str(BASE)+'::<explicit-real-quarter-and-comparison-inputs>', 'exec'), ns)
    own = sha(Path(__file__).absolute())
    old_argv = sys.argv
    error = None
    try:
        sys.argv = [sys.argv[0], '--', *rest]
        ns['main']()
    except BaseException as e:
        error = e
        raise
    finally:
        sys.argv = old_argv
        checks = dict(private512_exact=inventory(package) == before, old511_exact=inventory(canonical) == old,
            source_evidence_exact=sha(STUDY) == EXPECTED_STUDY_SHA and sha(marker) == EXPECTED_PROFILE_SHA,
            helper_exact=sha(Path(__file__).absolute()) == own and sha(BASE) == BASE_SHA and sha(RENDER) == RENDER_SHA)
        output.output_dir.mkdir(parents=True, exist_ok=True)
        (output.output_dir/'quarter-comparison-role.json').write_text(json.dumps(dict(
            schema='gengar-private185-unit-scale-quarter-preview-role-v2', passed=error is None and all(checks.values()),
            comparison_role=selected.comparison_role, actual_HOVER_JUMP_Action=source_name,
            actual_HOVER_JUMP_packet_path=str(packet('HOVER_JUMP')), actual_packet_SHA256=sha(packet('HOVER_JUMP')),
            actual_source185_scene_SHA256=sha(package/actual_metadata['derivative_scene']),
            total_saved_Actions=185, historical_Actions=184, named_authored_Actions=162, active_native_clips=161,
            protections=checks, source_study_SHA256=EXPECTED_STUDY_SHA, profile_SHA256=EXPECTED_PROFILE_SHA,
            outer_AST=role.hits, base_AST=base_hits, typed_integer_parity=integer_parities,
            integer_native_decoder_unchanged=True, fractional_reader_uses_real_native16_units=True,
            source_subframe_evaluated_without_integer_cast=True, same_camera_material_visibility_math=True,
            native_CPU_GC_facing_floor_GPU_or_gameplay_accepted=False,
            error=None if error is None else dict(type=type(error).__name__, message=str(error))), indent=2)+'\n', encoding='utf-8')
        if error is None:
            need(all(checks.values()), 'Protected quarter-preview inputs changed')


if __name__ == '__main__':
    main()
