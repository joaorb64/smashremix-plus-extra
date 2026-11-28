"""V2 loader-aware observations for native alias refresh/default draw.

Real native world-point/cache instructions execute. The RSP matrix-command
output boundary is supplied explicitly; this is not GPU, native graphics-matrix
generation, electric/hide compatibility, a complete Main or a fighter install.
"""
import argparse
from collections import Counter
import copy
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
import numpy as np
import model_files as MF
from scripts.godzilla import probe_constructor_loader_v2 as L
from scripts.godzilla.constructor_loader_fixture_v2 import install, state, pointers, LoaderRom
from scripts.godzilla.constructor_fixture_v3 import O, FP, MAIN, COMMON, DESC, CHARACTER, PARTS
from scripts.godzilla.alias_setup_v2 import graph_policy, validate_graph
from scripts.godzilla.render_alias_refresh_v1 import assembly, PAIRS, TRS
from scripts.rodman.kit_native_fixture import fault_context

LOADER12_PROOF_SHA256 = '038913f9190cc9079583af2ccc9064da969bb950dbb5e3a90abf54fbd7396645'
LOADER12_ROOT_REVIEW_SHA256 = 'c547b09020cced6bdb040e33d2536e0a3240e12beebc2d104684ac08af2e7e3e'
CODE, DLBUF, POINT = 0x81600000, 0x81700000, 0x817F0000


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def need(ok, message):
    if not ok:
        raise ValueError(message)


def prerequisites(a):
    need(isinstance(LOADER12_PROOF_SHA256, str) and isinstance(LOADER12_ROOT_REVIEW_SHA256, str) and
         a.loader_proof_sha256 == LOADER12_PROOF_SHA256 and a.loader_root_review_sha256 == LOADER12_ROOT_REVIEW_SHA256,
         'Actual root-reviewed loader12 positive pins are unset')
    L.require_setup(a.setup_proof, a.setup_proof_sha256, a.setup_root_review, a.setup_root_review_sha256)
    need(sha(a.loader_proof) == LOADER12_PROOF_SHA256 and sha(a.loader_root_review) == LOADER12_ROOT_REVIEW_SHA256,
         'Actual immutable loader12/review records changed')
    proof, review = read(a.loader_proof), read(a.loader_root_review)
    need(proof['schema'] == 'godzilla-real-constructor-loader12-high-low-v2' and proof['pass_bounded_loader12'] and
         (proof['actual_12_Files'], proof['actual_paired_high_low_cases'], proof['actual_paired_integer_samples']) == (12, 24, 1256) and
         proof['actual_setup132_sha256'] == a.setup_proof_sha256 and proof['actual_setup_root_review_sha256'] == a.setup_root_review_sha256 and
         proof['all_native_samples_full_descriptor_hidden_graph_guarded'] and
         proof['helper_sha256'] == sha(ROOT / 'scripts/godzilla/probe_constructor_loader_v2.py') and
         proof['fixture_sha256'] == sha(ROOT / 'scripts/godzilla/constructor_loader_fixture_v2.py') and
         not proof['installed'] and not proof['full156_passed'], 'Actual same-policy loader12 producer required')
    need(review['schema'] == 'godzilla-constructor-loader12-v2-root-review-v1' and
         review['accepted_for_alias_refresh_draw_preparation'] is True and
         review['actual_loader12_sha256'] == LOADER12_PROOF_SHA256 and
         review['actual_setup132_sha256'] == a.setup_proof_sha256 and
         (review['actual_12_Files'], review['actual_paired_high_low_cases'], review['actual_paired_integer_samples']) == (12, 24, 1256),
         'Actual positive loader12 root review required')
    for path, digest in proof['actual_input_RAW_sha256'].items():
        need(sha(path) == digest, 'Actual loader12 input changed: ' + path)
    return proof


class DrawRom(LoaderRom):
    @staticmethod
    def offset(address):
        # Exact primary gcDrawMObjForDObj function, including its ordinary NULL
        # MObj early return. Actual own inline materials have no MObj lists.
        if 0x80012D90 <= address < 0x80013D90:
            return address - 0x7FFFF400
        return LoaderRom.offset(address)


def native_point(c, node, value):
    """Real point API, including its native mode/cache/locks and matrix math."""
    saved = c.r.copy(), c.f.copy(), c.hi, c.lo, c.condition, c.pc
    try:
        for i, v in enumerate(value):
            c.float_at(POINT + 4 * i, float(v))
        c.r[5] = POINT
        c.run(0x800EDF24, a0=node, limit=500000)
        return np.asarray([c.float_at(POINT + 4 * i) for i in range(3)])
    finally:
        c.r[:], c.f[:], c.hi, c.lo, c.condition, c.pc = saved


def native_world(c, node):
    origin = native_point(c, node, (0, 0, 0))
    basis = np.column_stack([native_point(c, node, p) - origin for p in np.eye(3)])
    return basis, origin


def observed_state(c, pools, anims, policy):
    """Loaded AObjs are legitimate; keep the original non-animation guards."""
    observed = state(c, pools, anims, policy=policy)
    ps = pointers(c, pools)
    for game, node in ps.items():
        part = c.read(node + 0x84)
        need(c.read(part + 0xDC) == 0, 'Actual unowned native accessory appeared')
        observed['graph']['nodes'][game]['actual_modelpart_status'] = (None if game < 4 else
            [c.read(FP + 0x97C + 2 * (game - 4) + i, 1) for i in range(2)])
    observed['bounded_allocator_counts'] = dict(pools.counts)
    return observed


def protected(c, pools, anims, policy):
    s = observed_state(c, pools, anims, policy)
    for row in s['graph']['nodes'].values():
        # Native point queries may warm ordinary caches. A real mode3 locked
        # local matrix remains part of the exact protected representation.
        row.pop('native_transform_aux_word')
        if row['native_transform_mode'] != 3:
            row.pop('native_local_matrix_words')
        row.pop('native_transform_mode')
    return s


def sample_guards(c, pools, anims, policy, alias_clocks, locked_reference):
    observed = observed_state(c, pools, anims, policy)
    rows = observed['graph']['nodes']
    for _source, alias in PAIRS:
        row = rows[alias]
        need(not row['AObjs'] and row['script_cursor'] == 0 and row['wait_word'] == 0xFF7FFFFF and
             row['is_have_anim'] == 0 and row['frame_word'] == alias_clocks[alias] and
             row['native_transform_mode'] in (0, 1),
             'Actual copied alias lost trueNULL/no-AObj/inactive-clock behavior')
    locked = {g: row['native_local_matrix_words'] for g, row in rows.items()
              if g < 32 and row['native_transform_mode'] == 3}
    need(locked == locked_reference, 'Actual original lock membership or precomputed matrix bytes changed')
    return dict(actual_GObj_clock_word=observed['GObj_frame_word'],
        actual_present_games=observed['graph']['present_game_joints'],
        actual_mode3_original_games=sorted(locked),
        actual_active_AObj_count=len(anims.active),
        actual_graph_programs_NULL_clocks_and_original_locked_matrices_guarded=True)


def full_original(c, pools):
    """Full original native DObj/FTParts bytes before/after refresh only."""
    return {g: dict(node=bytes(c.read(p + i, 1) for i in range(0x88)),
        parts=bytes(c.read(c.read(p + 0x84) + i, 1) for i in range(0xE0)))
        for g, p in pointers(c, pools).items() if g < 32}


def prepare_draw(c, pools, anims, policy, model, joints, report_rows):
    """Observe actual Gfx calls; never calculate native traversal results."""
    c.map(DLBUF, bytes(0x10000))
    c.map(POINT, bytes(16))
    c.map(0x800465B0, struct.pack('>4I', DLBUF, 0, 0, 0))
    c.map(0x800D62D0, struct.pack('>3f', 1., 1., 1.))
    c.actual_DL, c.matrix_seen, c.native_worlds = [], set(), {}
    raw_write = c.write
    def observe_write(address, value, size=4):
        raw_write(address, value, size)
        if size == 4 and DLBUF <= address < DLBUF + 0x10000 and address % 8 == 4:
            need(c.read(address - 4) == 0xDE000000, 'Unexpected native Gfx command outside declared no-RSP-output boundary')
            inverse = {node: game for game, node in pointers(c, pools).items()}
            need(c.r[17] in inverse, 'Native traversal DL has a foreign allocated DObj owner')
            game = inverse[c.r[17]]
            need(game >= 4, 'Control-only actual DObj unexpectedly emitted geometry')
            phase = 'post' if c.r[17] in c.matrix_seen else 'pre'
            parent = c.read(c.r[17] + 0x14)
            owner = game if phase == 'post' else inverse.get(parent)
            need(owner is not None and owner >= 4 and CHARACTER <= value < CHARACTER + len(model.char),
                 'Actual native pre/post DL matrix ownership escaped the emitted model')
            c.actual_DL.append(dict(game=game, phase=phase, matrix_game=owner, target=value))
    c.write = observe_write
    def graphics_matrix_boundary(s):
        ps = pointers(s, pools)
        need(s is c and s.r[4] == 0x800465B0 and s.r[5] in ps.values(), 'Foreign native RSP matrix command request')
        node = s.r[5]
        c.matrix_seen.add(node)
        c.native_worlds[node] = native_world(s, node)
        # Native collision-matrix/cache execution above is real. RSP graphics
        # matrix packing and command output are intentionally not supplied.
        s.r[2] = 0
    def fog_device(s):
        need(s.r[4] & 15 == 1 and s.r[5] == FP, 'Unexpected non-owned fog/output call')
    def outer_display(s):
        need(s.r[4] == O, 'Actual refresh display changed native GObj argument')
        observed_state(s, pools, anims, policy)
        s.run(0x800F1E60, a0=s.read(O + 0x74), limit=2000000)
    c.traps[0x80010D70] = graphics_matrix_boundary
    c.traps[0x800F1C08] = fog_device
    c.traps[0x800F293C] = outer_display


def material_key(value):
    """Exact typed complete material state, including native tuple-key tables."""
    if isinstance(value, dict):
        return ('dict', tuple(sorted(((material_key(k), material_key(v)) for k, v in value.items()), key=repr)))
    if isinstance(value, (list, tuple)):
        return (type(value).__name__, tuple(material_key(v) for v in value))
    if isinstance(value, np.ndarray):
        return ('ndarray', value.dtype.str, value.shape, value.tobytes())
    if isinstance(value, np.generic):
        return ('numpy', value.dtype.str, value.tobytes())
    need(isinstance(value, (str, int, float, bool, bytes)) or value is None,
         'Unexpected native material state type: ' + type(value).__name__)
    return (type(value).__name__, value)


def geometry_key(geometry):
    result = Counter()
    semantic = {28: 1, 29: 2, 30: 3, 31: 4}
    for tri in geometry.tris:
        material = material_key(geometry.materials[tri.material])
        corners = [tuple((semantic.get(owner, owner), *p, *n, *st, *rgba)) for owner, p, n, st, rgba in tri.corners]
        result[(material, min(tuple(corners[i:] + corners[:i]) for i in range(3)))] += 1
    return result


def draw_case(c, pools, anims, policy, model, joints, baseline, refresh, display):
    ps = pointers(c, pools)
    # Genuine native cache priming reproduces the mode1 stale-cache condition.
    source_worlds = {g: native_world(c, ps[g]) for g, _ in PAIRS}
    for _, alias in PAIRS:
        native_world(c, ps[alias])
        need(c.read(c.read(ps[alias] + 0x84)) == 1, 'Actual alias cache priming did not use native mode1')
    original = full_original(c, pools)
    c.run(refresh, a0=O, limit=1000000)
    need(c.r[2] == 1 and full_original(c, pools) == original, 'Refresh failed or changed original native DObj/FTParts bytes')
    maximum = 0.
    for source, alias in PAIRS:
        need([c.read(ps[source] + off) for off in TRS] == [c.read(ps[alias] + off) for off in TRS], 'Actual raw nine-word alias copy differs')
        part = c.read(ps[alias] + 0x84)
        need(c.read(part) == 0 and c.read(part + 4) == 0, 'Native EB648 did not invalidate every alias descendant')
        actual = native_world(c, ps[alias])
        maximum = max(maximum, *(float(np.max(np.abs(a - b))) for a, b in zip(actual, source_worlds[source])))
    need(maximum <= 1e-4, 'Native source/alias world transforms differ after real cache invalidation')
    before = protected(c, pools, anims, policy)
    c.actual_DL.clear(); c.matrix_seen.clear(); c.native_worlds.clear()
    c.write(0x800465B0, DLBUF)
    c.run(display, a0=O, limit=2500000)
    need(c.r[2] == 1 and protected(c, pools, anims, policy) == before, 'Native drawing changed protected TRS/flags/links/locks/NULL state')
    state(c, pools, anims, policy=policy)
    flattened = [(row['matrix_game'] - 4, row['target'] - CHARACTER) for row in c.actual_DL]
    geometry, _ = MF.decode_model(model, joints, {}, flattened, carry_state=True)
    need(len(geometry.tris) == 600 and geometry_key(geometry) == baseline, 'Actual native DL/cache sequence lost or changed source600 corners/materials')
    cloud = []
    for tri in geometry.tris:
        for owner, position, normal, st, rgba in tri.corners:
            node = ps[owner + 4]
            need(node in c.native_worlds, 'Actual loaded corner has no native point/cache matrix witness')
            basis, origin = c.native_worlds[node]
            cloud.append(basis @ np.asarray(position) + origin)
    cloud = np.asarray(cloud, np.float64)
    need(cloud.shape == (1800, 3) and np.isfinite(cloud).all(), 'All moving packed600 world corners required')
    return dict(actual_present_games=sorted(ps), actual_native_DL_rows=list(c.actual_DL),
        actual_native_world_cache_queries=len(c.native_worlds), actual_decoded_faces=600,
        source_alias_native_world_matrix_maximum_error=maximum,
        original_full_DObj_FTParts_bytes_unchanged_by_refresh=True,
        original_TRS_flags_programs_graph_locks_unchanged_by_draw=True,
        native_EB648_all_four_aliases_invalidated=True,
        actual_native_cache_and_world_point_API_executed=True, _world_cloud=cloud,
        actual_native_cache_world_bounds=[cloud.min(axis=0).tolist(), cloud.max(axis=0).tolist()],
        RSP_graphics_matrix_packing_and_GPU_executed=False)


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing sole heavy lease required')
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('donor-dir', 'bank-dir', 'expanded-dir', 'emitted-study', 'setup-proof', 'setup-root-review',
                 'loader-proof', 'loader-root-review', 'rom', 'output-dir'):
        p.add_argument('--' + name, type=Path, required=True)
    for name in ('setup-proof-sha256', 'setup-root-review-sha256', 'loader-proof-sha256', 'loader-root-review-sha256'):
        p.add_argument('--' + name, required=True)
    a = p.parse_args(); out = a.output_dir.resolve(); out.mkdir(parents=True, exist_ok=False)
    result = dict(schema='godzilla-real-constructor-alias-refresh-default-draw-study-v2',
        pass_bounded_default_refresh_draw=False, installed=False, native_fighter_qualified=False,
        GPU_verified=False, RSP_graphics_matrix_packing_executed=False, rows=[], sample_guard_rows=[])
    c = None
    def save():
        (out / 'native-alias-refresh-draw.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    try:
        prior = prerequisites(a)
        inputs = dict(prior['actual_input_RAW_sha256'])
        for path in (a.loader_proof, a.loader_root_review, a.setup_proof, a.setup_root_review,
                     ROOT / 'scripts/godzilla/render_alias_refresh_v1.py', Path(__file__)):
            inputs[str(path.resolve())] = sha(path)
        own28, own32, d28, d32, char, mask_policy = L.prepared_model(a.donor_dir, a.emitted_study)
        policy = graph_policy(own32, d32)
        emitted = read(a.emitted_study / 'emitted-cache-context.json')
        bank, expanded = read(a.bank_dir / 'native-axis-bank.json'), read(a.expanded_dir / 'render-alias-bank.json')
        need(sha(a.bank_dir / 'native-axis-bank.json') == L.BANK_SHA and sha(a.expanded_dir / 'render-alias-bank.json') == L.EXPANDED_SHA and
             sha(a.rom) == L.ROM_SHA, 'Actual immutable own bank/native ROM changed')
        files = read(a.donor_dir / 'manifest.json')['fighter_files']
        model = MF.load(a.donor_dir / files['main'], a.donor_dir / files['char'], files['main_int_head'], files['main_ext_head'], files['char_int_head'])
        model.char = (a.emitted_study / 'character-cache-study.bin').read_bytes()
        model.char_int = MF.chain(model.char, files['char_int_head'])
        joints = MF.read_skeleton(model.char, model.char_int, emitted['actual_DObjDesc'])
        full_pairs = [CHARACTER + model.char_int[emitted['actual_DObjDesc'] + i * 44 + 4] for i in range(32)]
        baseline_geometry, _ = MF.decode_model(model, joints, {},
            [(row['matrix_owner'], row['DL']) for row in emitted['actual_DL_contexts']], carry_state=True)
        need(len(baseline_geometry.tris) == 600, 'Actual immutable emitted600 decode prerequisite changed')
        baseline = geometry_key(baseline_geometry)
        runtime = assembly(full_pairs, MAIN + own32.attr, COMMON, DESC)
        include = Path(os.path.relpath(ROOT / 'smashremix/assembler/N64.inc', out)).as_posix()
        source = (f'arch n64.cpu\nendian msb\ninclude "{include}"\nscope Character {{ scope id {{ constant GODZILLA(0x35) }} }}\norigin 0\nbase {CODE}\n').encode() + runtime + b'\ndw GodzillaAliasRefresh.refresh_,GodzillaAliasRefresh.display_\n'
        (out / 'alias-refresh.asm').write_bytes(source)
        binary_path = out / 'alias-refresh.bin'
        with (out / 'bass.stdout.log').open('w') as stdout, (out / 'bass.stderr.log').open('w') as stderr:
            built = subprocess.run([str(ROOT / 'smashremix/assembler/bass.exe'), '-o', str(binary_path), str(out / 'alias-refresh.asm')],
                cwd=ROOT, stdout=stdout, stderr=stderr, timeout=30, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        need(built.returncode == 0, 'Actual alias refresh assembly failed; preserve BASS logs')
        binary = binary_path.read_bytes(); refresh, display = struct.unpack('>2I', binary[-8:]); rom = DrawRom(a.rom)
        result['actual_native_code_sha256'] = {name: hashlib.sha256(rom.block(start, end - start)).hexdigest()
            for name, start, end in [('subtree-refresh', 0x800EB648, 0x800EB6EC),
                ('native-world-point', 0x800EDF24, 0x800EE018),
                ('native-default-traversal', 0x800F1E60, 0x800F21B4),
                ('native-ordinary-player-with-refresh', 0x800E07D4, 0x800E0830)]}
        wanted = set(L.SMOKE_FILES); rows = [(key, row) for key, row in bank['resources'].items() if row.get('original_File') in wanted and 'binary' in row]
        need(len(rows) == 12, 'All actual twelve ordinary16/32 arrays required')
        loaded_samples = 0
        (out / 'world-surfaces').mkdir()
        for key, row in rows:
            target = expanded['resources'][key]; duration = 2 * row['decoded_frames'] + 3
            for detail in (1, 2):
                result['active_pair'] = dict(resource=key, detail=detail, flags=row['flags']); save()
                c, pools, anims, info = install(rom, own32, d32, char, detail, Path(target['binary']).read_bytes(),
                    target['internal_head'], row['flags'], policy=policy)
                c.map(CODE, binary)
                prepare_draw(c, pools, anims, policy, model, joints, result['rows'])
                initial = observed_state(c, pools, anims, policy)
                locked_reference = {g: row['native_local_matrix_words'] for g, row in initial['graph']['nodes'].items()
                    if g < 32 and row['native_transform_mode'] == 3}
                alias_clocks = info['alias_initial_inactive_clock_words']
                for tick in range(duration):
                    if tick:
                        c.run(0x800E07D4, a0=O, limit=700000)
                    guarded = sample_guards(c, pools, anims, policy, alias_clocks, locked_reference)
                    result['sample_guard_rows'].append(dict(resource=key, detail=detail, actual_player_sample=tick, **guarded))
                    loaded_samples += 1
                    if tick in (0, duration // 2, duration - 1):
                        observed = draw_case(c, pools, anims, policy, model, joints, baseline, refresh, display)
                        cloud = observed.pop('_world_cloud')
                        witness = out / 'world-surfaces' / (key + '-detail' + str(detail) + '-sample' + str(tick) + '.npz')
                        np.savez_compressed(witness, packed600_native_cache_world_corners=cloud)
                        observed.update(actual_moving_world_surface_sha256=sha(witness),
                            actual_moving_world_surface_path=str(witness),
                            native_cache_world_cloud_sha256=hashlib.sha256(cloud.tobytes()).hexdigest())
                        result['rows'].append(dict(resource=key, actual_File=row['original_File'], flags=row['flags'], detail=detail,
                            actual_player_sample=tick, actual_GObj_clock_word=c.read(O + 0x78), **observed)); save()
        need(len(result['rows']) == 72 and loaded_samples == 1256 and len(result['sample_guard_rows']) == 1256, 'All24 native pairs/1256 updates/72 moving draw observations required')
        groups = {}
        for row in result['rows']:
            groups.setdefault((row['resource'], row['detail']), set()).add(row['native_cache_world_cloud_sha256'])
        need(any(len(values) > 1 for values in groups.values()), 'Bounded moving-draw study has no actual moving surface witness')
        need(all(sha(path) == digest for path, digest in inputs.items()), 'Actual immutable model/bank/source/producer input changed')
        result.update(pass_bounded_default_refresh_draw=True, actual_native_player_samples=loaded_samples,
            actual_native_draw_observations=72, actual_Files=12, actual_high_low_cases=24,
            all1256_samples_graph_AObj_NULL_clock_and_mode3_lock_guarded=True,
            loaded_observer_uses_constructor_only_is_have_anim_zero_guard=False,
            all600_corner_RGBA_in_exact_geometry_key=True,
            actual_setup132_sha256=a.setup_proof_sha256, actual_loader12_sha256=a.loader_proof_sha256,
            helper_sha256=sha(__file__), runtime_helper_sha256=sha(ROOT / 'scripts/godzilla/render_alias_refresh_v1.py'),
            actual_runtime_binary_sha256=sha(binary_path), actual_moving_surface_pairs=sum(len(v) > 1 for v in groups.values()),
            actual_input_RAW_sha256=inputs,
            boundaries=['Real constructor/loader/player allocated graph, raw alias TRS copy, native EB648/world-point/cache and recursive default traversal',
                'RSP graphics matrix packing/command output, outer camera dispatch and fog output remain declared services; native collision matrices are not trapped',
                'All600 packed source corners/materials retain exact cache ownership in ordinary visible default drawing; fractional source surface2 audit remains separate',
                'Known native part-hide/preload/electric counterexamples remain unaccepted; no flags/DL overrides or broad visibility adoption',
                'Source/Main/bank/File installation, full156, native graphics matrix packing, completed forms/LOD, heap/GPU and manual gameplay remain pending'])
        save()
    except BaseException as error:
        result['exception'] = traceback.format_exc()
        failed = getattr(error, 'actual_constructor_cpu', c)
        if failed is not None:
            result['fault_context'] = fault_context(failed, 'actual constructor alias refresh/default draw')
        (out / 'exception.txt').write_text(result['exception'], encoding='utf-8'); save(); raise


if __name__ == '__main__':
    main()
