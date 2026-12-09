"""Source33-only public75 export route; legacy routes remain outside this module.

The coordinator may call preflight at the start of rodman_pipeline.run, then
run only when it returns a subject. No install/build/native execution occurs.
Full1690/root-review pins must already be real before any output is created.
"""
from datetime import datetime, timezone
import os
from pathlib import Path
import subprocess

from scripts.blitz_humanoid.profile import read_donor, derive_profile
from scripts.rodman import crouch33_contract_v1 as C
from scripts.rodman import crouch33_public_codec_v1 as CODEC
from scripts.rodman import crouch33_public_contract_v1 as PUBLIC


ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT / 'extra_characters/Rodman'
ARTIFACTS = ROOT / 'artifacts/rodman'
EXPORTER = ROOT / 'scripts/rodman/export_crouch33_public_v1.py'
DEFAULT_SOURCE = ARTIFACTS / 'source'
PUBLIC_MARKER = 'rodman-crouch33-public-source-identity-v1'
DIRECT_HELPERS = (
    'scripts/rodman/crouch33_public_pipeline_v1.py',
    'scripts/rodman/crouch33_public_codec_v1.py',
    'scripts/rodman/crouch33_public_contract_v1.py',
    'scripts/rodman/export_crouch33_public_v1.py',
    'scripts/rodman/crouch33_contract_v1.py',
    'scripts/rodman/crouch_contract.py',
    'scripts/rodman/tilt_contract.py',
    'scripts/rodman/crouch_moves.py',
    'scripts/rodman/tilt_moves.py',
    'scripts/rodman/tilt_branch_export.py',
    'scripts/rodman/author_visual_study.py',
    'scripts/rodman/author_kit.py',
    'scripts/rodman/signature_data.py',
    'scripts/blitz_humanoid/profile.py',
    'scripts/blitz_humanoid/export_model.py',
    'scripts/blitz_humanoid/model.py',
    'scripts/blitz_humanoid/rig.py',
    'scripts/blitz_humanoid/textures.py',
    'scripts/humanoid/neutral_special.py',
)


def _overlap(a, b):
    return a == b or a.is_relative_to(b) or b.is_relative_to(a)


def record_kind(path):
    """Identify this layer without imposing its guard on historical29 records."""
    path = Path(path)
    if not os.path.lexists(path):
        return None
    path = PUBLIC.safe(path)
    size = path.stat().st_size
    # Public envelopes are bounded separately. The exact original C33 base is
    # also recognized so it cannot fall through to a legacy production route.
    if size > max(CODEC.MAX_ENVELOPE, CODEC.BASE_SIZE):
        return None
    value = CODEC.read_json(path.read_bytes())
    if type(value) is not dict:
        return None
    if value.get('schema') == CODEC.SCHEMA:
        return 'public-source33'
    if value.get('schema') == C.SCHEMA or value.get('source_sha256') == C.SOURCE:
        return 'unwrapped-source33'
    return None


def preflight(args, package=None):
    """Return the guarded C33 subject, or None for an unchanged legacy route."""
    package = Path(PACKAGE if package is None else package).absolute()
    manifest_path = package / 'source-manifest.json'
    manifest = C.read(manifest_path) if manifest_path.is_file() else {}
    marker = manifest.get('public_source') if type(manifest) is dict else None
    marker_claim = type(marker) is dict and marker.get('schema') == PUBLIC_MARKER
    source_claim = (type(manifest) is dict and
                    (manifest.get('blend_sha256') == C.SOURCE or
                     manifest.get('editable_source_Action_count') == 33))
    kind = record_kind(package / PUBLIC.RECORD)
    if kind is None and not marker_claim and not source_claim:
        return None
    if kind != 'public-source33':
        raise ValueError('Source33 requires its completed public envelope; no private/legacy fallback')
    for name in ('create', 'author_signatures'):
        if getattr(args, name, False):
            raise ValueError('Public C33 rejects author/create override: '+name)
    for name in ('kit_study', 'kit_native_proof', 'tilt_install_staged',
                 'tilt_backup63', 'crouch_backup63'):
        if getattr(args, name, None) is not None:
            raise ValueError('Public C33 rejects historical study/proof/backup override: '+name)
    source_override = getattr(args, 'source', None)
    if source_override is not None and Path(source_override).absolute() != DEFAULT_SOURCE:
        raise ValueError('Public C33 uses only package/rodman.blend; source override rejected')
    # This refuses pending/stale native/root pins before donor or output writes.
    CODEC.complete_pins()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole heavy lease required before public proof validation')
    base, raw = PUBLIC.guard(package)
    if len(raw) != 75 or len(base['animations']) != 20 or len(base['all33_Actions']) != 33:
        raise ValueError('Exact public75/source33/active20 subject required')
    return dict(package=package, base=base, before=raw)


def resource_roles(base):
    roles = {'RODMAN_MAIN': 'main.bin', 'RODMAN_CHARACTER': 'character.bin',
             'RODMAN_FILE_BASKETBALL': 'basketball.bin'}
    roles.update({'RODMAN_ANIM_'+slot: 'animations/'+slot+'.bin'
                  for slot in base['animations']})
    if len(roles) != 23 or len(set(roles.values())) != 23:
        raise ValueError('Exact23 distinct owned source roles required')
    return roles


def run(args, package=None):
    """Read-only canonical-source export/repeat under the existing outer lease."""
    selected = preflight(args, package)
    if selected is None:
        raise ValueError('This route requires an actual C33 public75 package')
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole heavy lease required; no nested wrapper')
    package, base, before = selected['package'], selected['base'], selected['before']
    blender, rom = PUBLIC.safe(args.blender), PUBLIC.safe(args.rom)
    if not blender.is_file() or not rom.is_file():
        raise ValueError('Actual locked Blender executable and donor ROM required')
    result_output = getattr(args, 'result_output', None)
    if result_output is not None:
        result_output = Path(result_output).absolute()
        PUBLIC.safe(result_output.parent)
        if (not result_output.is_relative_to(ARTIFACTS) or os.path.lexists(result_output) or
                any(_overlap(result_output, p) for p in (package, blender, rom))):
            raise ValueError('Fresh external Rodman artifact receipt required')
    helpers_before = {name: C.sha(ROOT/name) for name in DIRECT_HELPERS}
    inputs_before = dict(rom_sha256=C.sha(rom), blender_sha256=C.sha(blender))
    resources, main, model = read_donor(rom)
    if derive_profile(resources, main, model) != C.read(package/'profile.json'):
        raise ValueError('Actual unchanged native26 donor/profile required')
    folder = ARTIFACTS/'exports'/('c33-public-'+datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f'))
    if result_output is not None and _overlap(result_output, folder):
        raise ValueError('External receipt must be disjoint from generated export/donor roots')
    folder.mkdir(parents=True, exist_ok=False)
    donor = folder/'donor'; donor.mkdir()
    (donor/'main.bin').write_bytes(main); (donor/'character.bin').write_bytes(model)
    exported = folder/'actual-public33-source-export'
    command = [str(blender), '--background', '--threads', '2', '--disable-autoexec',
               '--python-exit-code', '1', '--python', str(EXPORTER), '--',
               '--package', str(package), '--donor', str(donor), '--output', str(exported)]
    env = dict(os.environ, PYTHONUNBUFFERED='1', OPENBLAS_NUM_THREADS='2',
               OMP_NUM_THREADS='2', MKL_NUM_THREADS='2')
    flags = (getattr(subprocess, 'CREATE_NO_WINDOW', 0) |
             getattr(subprocess, 'BELOW_NORMAL_PRIORITY_CLASS', 0))
    # The existing outer resource job owns the only timeout/lease.
    with (folder/'source-export.stdout.log').open('w') as stdout, (folder/'source-export.stderr.log').open('w') as stderr:
        child = subprocess.run(command, cwd=ROOT, stdout=stdout, stderr=stderr,
                               env=env, creationflags=flags)
    if child.returncode:
        raise RuntimeError('C33 owned-source export failed; preserve '+str(folder))
    receipt = exported/'crouch-export.json'; actual = C.read(receipt)
    if (actual['pass_all'] is not True or actual['canonical_only'] is not True or
            actual['source_sha256'] != C.SOURCE or
            (actual['source_Actions'], actual['native_clips']) != (33, 20) or
            actual['source_base_proof_sha256'] != CODEC.BASE_SHA or
            actual['original_source_export_authority'] != CODEC.SOURCE_AUTHORITY or
            actual['canonical_source_envelope_sha256'] != before[PUBLIC.RECORD] or
            actual['helper_sha256'] != helpers_before[EXPORTER.relative_to(ROOT).as_posix()] or
            actual['current_inputs_RAW'] != before or actual['full75_RAW_repeat_exact'] is not True or
            actual['source_saved'] is not False or actual['installed'] is not False):
        raise ValueError('Actual complete canonical-only C33 export subject differs')
    for name, row in actual['files'].items():
        if C.sha(exported/name) != row['sha256'] or row['sha256'] != before[name]:
            raise ValueError('Actual re-exported resource differs RAW: '+name)
    stage = exported/'package'
    if PUBLIC.guard(stage)[1] != before or PUBLIC.guard(package)[1] != before:
        raise ValueError('Owned-source full75 repeat/current source differs')
    if ({name: C.sha(ROOT/name) for name in DIRECT_HELPERS} != helpers_before or
            C.sha(rom) != inputs_before['rom_sha256'] or C.sha(blender) != inputs_before['blender_sha256']):
        raise ValueError('Consumed code/donor/tool changed during export')
    result = dict(schema='rodman-source33-public75-normal-owned-repeat-v1', passed=True,
        installed=False, routine_canonical_only=True, source_Actions=33, native_clips=20,
        physical_inputs=75, declared_resource_roles=resource_roles(base), all75_RAW=before,
        source_sha256=C.SOURCE, original_source_export_authority=CODEC.SOURCE_AUTHORITY,
        actual_source_export=str(receipt), actual_source_export_sha256=C.sha(receipt),
        actual_export_command=command, actual_export_exit_code=child.returncode,
        direct_helpers_RAW=helpers_before, donor_tool_RAW=inputs_before,
        donor_payloads_RAW={n: C.sha(donor/n) for n in ('main.bin', 'character.bin')},
        stage=str(stage), protected59_predecessor_inputs_RAW_exact=True,
        new_compiled23_or_heap_or_GPU_or_live_gameplay_accepted=False)
    report = folder/'normal-owned-repeat.json'
    with report.open('xb') as stream: stream.write(C.encode(result))
    if result_output is not None:
        with result_output.open('xb') as stream: stream.write(C.encode(result))
    print(C.encode(dict(result, stage_report=str(report))).decode(), flush=True)
    return dict(result, stage_report=str(report))
