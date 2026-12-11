"""Disabled exact private512 source/decoded preview role over frozen renderer.

Only source/package metadata routing changes. Pose decoder, source evaluation,
camera, materials, geometry visibility and rendering remain the tested paths.
This integer-frame media is not a fractional-source or native-clock proof.
"""
import argparse
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).absolute().parents[2]
BASE = Path(__file__).with_name('preview_movement_pairs_v1.py')
BASE_SHA = '214e6931c69639cb04cadd7d650369ac9c924fb99f9dd16d4a216db70316f391'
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
    out = {}
    for p in sorted(root.rglob('*')):
        need(not p.is_symlink() and not getattr(p.lstat(), 'st_file_attributes', 0) & 0x400,
             'Reparse private/source input refused')
        if p.is_file():
            out[p.relative_to(root).as_posix()] = sha(p)
        need(len(out) <= 1024, 'Private Gengar source domain exceeds bound')
    return out


def private_base_tree(path, package):
    """Bind the base renderer's two direct input paths after its real import."""
    need(sha(path) == RENDER_SHA, 'Exact original render math required')
    class Inputs(ast.NodeTransformer):
        hits = 0
        def visit_ImportFrom(self, node):
            if node.module == 'scripts.gengar_runtime_layout':
                need([x.name for x in node.names] == ['CHARACTER', 'PACKAGE', 'RUNTIME_BLEND', 'PARENTS'],
                     'Exact base renderer runtime import shape differs')
                self.hits += 1
                return [node, *ast.parse('PACKAGE=_private_package\nCHARACTER=_private_package/"character.bin"').body]
            return node
    adapter = Inputs()
    tree = adapter.visit(ast.parse(path.read_bytes()))
    need(adapter.hits == 1, 'Exactly one base-render input binding required')
    # These names are supplied to the base exec namespace by the adapted outer.
    return tree


class PrivateRole(ast.NodeTransformer):
    def __init__(self):
        self.hits = dict(package=0, base_parse=0, base_namespace=0, schema=0)

    def visit_Assign(self, node):
        expected = ast.parse("PACKAGE=ROOT/'extra_characters/Gengar'").body[0]
        if ast.dump(node) == ast.dump(expected):
            self.hits['package'] += 1
            node.value = ast.Name(id='_private_package', ctx=ast.Load())
            return node
        return self.generic_visit(node)

    def visit_Call(self, node):
        expected = ast.parse('ast.parse(BASE.read_bytes())', mode='eval').body
        if ast.dump(node) == ast.dump(expected):
            self.hits['base_parse'] += 1
            return ast.parse('_private_base_tree(BASE,_private_package)', mode='eval').body
        if (isinstance(node.func, ast.Name) and node.func.id == 'dict'
                and any(k.arg == '__name__' and isinstance(k.value, ast.Constant)
                        and k.value.value == '_gengar_current_saved_and_decoded_preview_v1' for k in node.keywords)):
            self.hits['base_namespace'] += 1
            node.keywords.append(ast.keyword(arg='_private_package', value=ast.Name(id='_private_package', ctx=ast.Load())))
        return self.generic_visit(node)

    def visit_Constant(self, node):
        if node.value == 'gengar-current-saved-source-or-decoded-preview-context-v1':
            self.hits['schema'] += 1
            node.value = 'gengar-private512-unit-scale-source-or-decoded-preview-context-v2'
        return node


def main():
    args = sys.argv[sys.argv.index('--')+1:]
    p = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    p.add_argument('--source-package', type=Path, required=True)
    selected, rest = p.parse_known_args(args)
    q = argparse.ArgumentParser(add_help=False, allow_abbrev=False)
    q.add_argument('--output-dir', type=Path, required=True)
    output, _ = q.parse_known_args(rest)
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing sole lease required')
    need(EXPECTED_STUDY_SHA is not None and EXPECTED_PROFILE_SHA is not None,
         'Actual successful source study/profile review pending; private preview disabled')
    need(sha(STUDY) == EXPECTED_STUDY_SHA and sha(BASE) == BASE_SHA, 'Exact accepted source/renderer required')
    package = selected.source_package.absolute()
    need(package == STUDY.parent/'Gengar', 'Exact declared private512 source package required')
    marker = package/'jump_startup_source.json'
    need(sha(marker) == EXPECTED_PROFILE_SHA, 'Exact actual saved source profile required')
    study, profile = json.loads(STUDY.read_bytes()), json.loads(marker.read_bytes())
    need(study['schema'] == profile['schema'] == SCHEMA and study['passed']
         and study['source_saved'] and study['source_reloaded'] and all(study['protections'].values()),
         'Genuine passed saved/reopened private study required')
    before = inventory(package)
    need(len(before) == 512 and before == study['matched_private_files']
         and set(before) == set(profile['candidate511_RAW']) | {'jump_startup_source.json'}
         and {n: h for n, h in before.items() if n != 'jump_startup_source.json'} == profile['candidate511_RAW'],
         'Complete explicit512 role required; no511 projection or stale source substitution')
    canonical = ROOT/'extra_characters/Gengar'
    need(inventory(canonical) == study['source_before'] == profile['original511_RAW'],
         'Exact current511 predecessor must stay protected during private review')
    need(profile['named_authored_Action_count'] == 162 and profile['authored_native_clips'] == 161
         and profile['bindings'] == 229 and profile['native_tail4_to36_quarters_exact']
         and profile['saved_tail4_to36_quarters_exact'] and profile['all_other161_packets_RAW_exact'],
         'Honest162-source-Action /161-motion-clip/229-binding study required')
    need(all(before[n] == profile['original511_RAW'][n] for n in ('main.bin', 'character.bin',
         'model-abi-v1.json', 'presentation.bin', 'main.asm', 'config.yaml')),
         'Model/native rig/bindings/presentation/physics must remain unchanged')
    metadata = json.loads((package/'animation-actions.json').read_bytes())
    book = json.loads((package/'ghost-pose-book.json').read_bytes())
    need(metadata['blender_actions']['HOVER_JUMP'] == 'GENGAR_GHOST_HOVER_JUMP_STARTUP_V2'
         and book['clips']['HOVER_JUMP']['sha256'] == sha(package/'animations/HOVER_JUMP.bin')
         and metadata['blender_library_sha256'] == sha(package/metadata['derivative_scene'])
         and Path(bpy.data.filepath).absolute() == package/metadata['derivative_scene'],
         'Actual new saved Action and current matching packet/source scene required')
    adapter = PrivateRole()
    tree = adapter.visit(ast.parse(BASE.read_bytes()))
    need(adapter.hits == dict(package=1, base_parse=1, base_namespace=1, schema=1),
         'Exact private source-role adapter shape differs: '+repr(adapter.hits))
    ns = dict(__name__='_gengar_exact_private512_startup_preview', __file__=str(BASE),
              _private_package=package, _private_base_tree=private_base_tree)
    exec(compile(ast.fix_missing_locations(tree), str(BASE)+'::<private512-input-role-only>', 'exec'), ns)
    own = sha(Path(__file__).absolute())
    original_argv = sys.argv
    error = None
    try:
        sys.argv = [sys.argv[0], '--', *rest]
        ns['main']()
    except BaseException as e:
        error = e
        raise
    finally:
        sys.argv = original_argv
        checks = dict(private512_RAW_exact=inventory(package) == before,
            canonical511_RAW_exact=inventory(canonical) == profile['original511_RAW'],
            exact_source_receipt_and_profile=sha(STUDY) == EXPECTED_STUDY_SHA and sha(marker) == EXPECTED_PROFILE_SHA,
            source_adapter_bytes_exact=sha(BASE) == BASE_SHA and sha(Path(__file__).absolute()) == own)
        output.output_dir.mkdir(parents=True, exist_ok=True)
        (output.output_dir/'private512-source-role.json').write_text(json.dumps(dict(
            schema='gengar-private512-unit-scale-preview-role-v2', passed=error is None and all(checks.values()),
            actual_source_role=SCHEMA, source_study_SHA256=EXPECTED_STUDY_SHA,
            profile_SHA256=EXPECTED_PROFILE_SHA, private512_RAW=before, protections=checks,
            actual_named_saved_Actions=162, actual_saved_Action_census=profile['actual_saved_Action_count'],
            actual_native_clips=161, bindings=229, adapter_AST_matches=adapter.hits,
            original_camera_pose_visibility_render_math_unchanged=True,
            integer_source_clock_only=True, fractional_or_native_clock_facing_floor_GPU_gameplay_accepted=False,
            error=None if error is None else dict(type=type(error).__name__, message=str(error))), indent=2)+'\n', encoding='utf-8')
        if error is None:
            need(all(checks.values()), 'Protected private preview role/source changed')


if __name__ == '__main__':
    main()
