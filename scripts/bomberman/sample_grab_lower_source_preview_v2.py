"""Read saved55 poses for a separately rendered native-presentation comparison."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).absolute().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
site = ROOT / '.venv/Lib/site-packages'
if str(site) not in sys.path:
    sys.path.append(str(site))
import bpy
import numpy as np
import jointanim as JA
from scripts.bomberman import author_grabs_v8 as A
from scripts.bomberman import inspect_grab_source_reach_v1 as I
from scripts.bomberman import hurt_audio_contract_v2 as V2
from scripts.bomberman import export_grab_lunge_packets_v3 as PACKET
from scripts.bomberman.audit_grab_quarters_v2 import fractional_sampler, source_worlds
from scripts.bomberman.prepare import REFERENCE
from blend_gamespace import _GameSpace

AUTHOR_HELPER_PATH = 'scripts/bomberman/study_grab_lower_reach_v6.py'
AUTHOR_HELPER_SHA = 'bf0b4a092672e69ddf31584df36679973dcc7be5d4a2331ad0fe039a8dfe4515'
PACKET_HELPER_SHA = '92e980acc983542e79efd3670c0d04be8d835b9571dec50eed54d39547c552ba'
SLOTS = {'GRAB_LOWER_REACH_STUDY_V1': ('GRAB_NATIVE_V1', 28),
         'GRAB_PULL_LOWER_REACH_STUDY_V1': ('GRAB_PULL_NATIVE_V1', 12)}
QUARTERS = [4.25, 4.5, 4.75, 8.25, 8.5, 8.75, 9.25, 9.5, 9.75, 10.25, 10.5, 10.75]
CONTROLS = {'GRAB_NATIVE_V1': [0, 8, 11, 28], 'GRAB_PULL_NATIVE_V1': [0, 12]}
HELPERS = tuple(dict.fromkeys(('scripts/bomberman/sample_grab_lower_source_preview_v2.py', AUTHOR_HELPER_PATH, *PACKET.HELPERS)))


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def need(ok, message):
    if not ok:
        raise ValueError(message)


def path(value, missing=False):
    value = Path(value)
    return V2.chain(value if value.is_absolute() else Path.cwd() / value, missing=missing)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source-package', 'study', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--author-receipt-sha256',required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing sole root lease required')
    source, study, out = path(args.source_package), path(args.study), path(args.output, True)
    need(not out.exists() and out.is_relative_to(ROOT / 'artifacts/bomberman'), 'Fresh own output required')
    for protected in (source, study, ROOT / 'extra_characters/Bomberman'):
        need(not (out == protected or out.is_relative_to(protected) or protected.is_relative_to(out)),
             'Preview sample output overlaps an input')
    author_path = path(study / 'source-lunge-study.json')
    author_raw = author_path.read_bytes()
    author_sha=args.author_receipt_sha256
    need(sha(author_raw) == author_sha, 'Exact actual V6 receipt SHA required')
    author = json.loads(author_raw)
    need(author['schema'] == 'bomberman-source55-lower-visible-reach-study-v6'
         and author['passed'] is True and author['source_saved'] is True, 'Actual V6 pass required')
    need(not author['final_protection']['errors']
         and all(author['final_protection']['checks'].values()), 'Incomplete V6 input protection')
    need(author['helpers'][AUTHOR_HELPER_PATH]==AUTHOR_HELPER_SHA
         and sha(path(ROOT/AUTHOR_HELPER_PATH).read_bytes())==AUTHOR_HELPER_SHA,
         'Exact lower-source V6 author helper required')
    before = V2.snapshot(source, 276)
    need({n: sha(b) for n, b in before.items()} == author['source276_RAW'],
         'Exact private276 source subject differs')
    candidate = path(author['candidate'])
    need(candidate.is_relative_to(study) and candidate.name == 'bomberman-grab-lower-reach-source55.blend',
         'Saved55 scene role differs')
    scene_raw = candidate.read_bytes()
    scene_sha=author['candidate_sha256']
    need(sha(scene_raw) == scene_sha,
         'Exact actual saved55 scene required')
    helpers = {name: sha(path(ROOT / name).read_bytes()) for name in HELPERS}
    need(helpers['scripts/bomberman/export_grab_lunge_packets_v3.py'] == PACKET_HELPER_SHA,
         'Frozen packet helper differs')
    owned = json.loads(before['animation_sources.json'])['owned']
    out.mkdir(parents=True, exist_ok=False)
    report = dict(schema='bomberman-saved55-lower-source-only-preview-pose-samples-v2', passed=False,
        installed=False, source_or_native_GPU_or_gameplay_accepted=False,
        author_receipt_sha256=author_sha, packet_qualification=False,
        candidate_sha256=scene_sha, helpers=helpers, source276_RAW=author['source276_RAW'],
        source_pose_is_actual_saved_scene=True, native_presentation_mesh_only=True,
        model_space_scale=1, actual_native_actor_Size_or_world_placement_qualified=False,
        common_root_treatment='Unchanged neutral common local matrices checked against actual Idle0; body25 matrices retained',
        rows=[], old_controls=[], contact_quarter_ticks=QUARTERS)
    gs = rig = restore = None
    actions = None
    try:
        load_folder, loader_proof = PACKET.byte_only_loader()
        fighter = load_folder(source)
        report['byte_only_loader'] = loader_proof
        bpy.ops.wm.open_mainfile(filepath=str(candidate), load_ui=False)
        rig = bpy.data.objects['fighter']
        gs = _GameSpace.make(REFERENCE)
        need(gs is not None and gs.arm == rig and len(bpy.data.actions) == 55, 'Actual saved55 rig differs')
        actions = {a.name: A.digest(A.record(a)) for a in bpy.data.actions}
        expected = dict(author['original53_Action_sha256'])
        expected.update({r['action']: r['record_sha256'] for r in author['variants'].values()})
        need(actions == expected and A.digest(I.asset_records(rig)) == author['assets_sha256'],
             'Actual saved55 Actions/assets differ')
        need(PACKET.material_users() == author['saved_material_users_expected'], 'Material retention differs')
        restore, fractional = gs.keep(), fractional_sampler()
        gs.use(bpy.data.actions['BOMBERMAN_IDLE'])
        idle = fractional(gs, 0.)
        common = {name: np.array(idle[name]) for name in ('TransN', 'XRotN', 'YRotN')}

        def sample(slot, action_name, tick, kind):
            gs.use(bpy.data.actions[action_name])
            local = fractional(gs, float(tick))
            need(all(float(np.max(np.abs(np.array(local[n]) - m))) <= 2e-5
                     for n, m in common.items()), 'Common root changed; a new prefix model is required')
            world, scale = source_worlds(fighter, local), []
            for joint in fighter.details['hi']['joints']:
                value = JA.decompose(local[f'joint_{joint.index:02d}'])['sx']
                scale.append(value * (1 if joint.parent is None else scale[joint.parent]))
            need(np.isfinite(world).all() and np.isfinite(scale).all(), 'Nonfinite saved-source pose')
            return dict(slot=slot, action=action_name, tick=tick, kind=kind,
                world=np.array(world).tolist(), cumulative_x_scale=scale,
                common_local={n: np.array(local[n]).tolist() for n in common})

        for slot, (_parent, duration) in SLOTS.items():
            action = author['variants'][slot]['action']
            for tick in range(duration + 1):
                report['rows'].append(sample(slot, action, tick, 'integer'))
            if duration == 28:
                for tick in QUARTERS:
                    report['rows'].append(sample(slot, action, tick, 'contact-quarter'))
        for slot, ticks in CONTROLS.items():
            for tick in ticks:
                report['old_controls'].append(sample(slot, owned[slot]['action'], tick, 'retained-parent-control'))
        need(sum(r['kind'] == 'integer' for r in report['rows']) == 42
             and len(report['rows']) == 54 and len(report['old_controls']) == 6, 'Declared sample domain differs')
        report['passed'] = True
    except BaseException:
        report['exception'] = traceback.format_exc()
        raise
    finally:
        primary, checks, errors = sys.exc_info()[1], {}, []
        if restore is not None:
            try:
                restore()
                bpy.context.view_layer.update()
                checks['all55_Action_records_exact'] = actions == {a.name: A.digest(A.record(a)) for a in bpy.data.actions}
                checks['saved_assets_exact'] = A.digest(I.asset_records(rig)) == author['assets_sha256']
                checks['material_retention_exact'] = PACKET.material_users() == author['saved_material_users_expected']
            except Exception as error:
                errors.append('scene restore: ' + repr(error))
        for name, fn in (
            ('source276_RAW_exact', lambda: V2.snapshot(source, 276) == before),
            ('saved55_scene_RAW_exact', lambda: candidate.read_bytes() == scene_raw),
            ('author_receipt_RAW_exact', lambda: author_path.read_bytes() == author_raw),
            ('helpers_RAW_exact', lambda: helpers == {n: sha(path(ROOT / n).read_bytes()) for n in HELPERS})):
            try:
                checks[name] = fn()
            except Exception as error:
                errors.append(name + ': ' + repr(error))
        report['final_protection'] = dict(checks=checks, errors=errors)
        if primary is not None or errors or not all(checks.values()):
            report['passed'] = False
        with (out / 'source-only-preview-poses.json').open('x', encoding='utf-8') as stream:
            json.dump(report, stream, indent=2, allow_nan=False)
            stream.write('\n')
        if primary is None and not report['passed']:
            raise ValueError('Preview source/input protection failed')
    print(json.dumps(dict(passed=True, source_integer_poses=42, contact_quarters=12, historical_controls=6)))


if __name__ == '__main__':
    main()
