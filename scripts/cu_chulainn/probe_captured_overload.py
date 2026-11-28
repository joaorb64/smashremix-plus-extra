"""Only-overload smoke then the unchanged actual captured case05 retry.

No new build, payload, source or qualification. Uses the exact191220 capture
and its original baseline. Device effect/audio sinks retain the existing exact
caller/resource guards. Native overload/SetAir/ShieldBreak constructor and
ordinary File/reset/player/callback/cleanup paths execute.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import traceback
from types import SimpleNamespace
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests')]
from scripts.cu_chulainn.hurley_compiled import CapturedHurley, sha
from scripts.cu_chulainn import hurley_capture_checks as H
from scripts.cu_chulainn import hurley_capture_tests as T
from scripts.cu_chulainn.hurley_data import STUDY
from scripts.rodman.kit_native_fixture import O, FP, TOP, AOBJS, fault_context


def need(value, message):
    if not value:
        raise ValueError(message)


def overload(subject):
    geometry, fit, constants = H.inputs(subject)
    native = H.labels(subject)
    slot, tick = 'HURLEY_MID', 10.
    action = STUDY[slot]['native_actions'][0]
    binary = subject.rows[action]['binary']
    need((subject.rom.word(0x801494F4), subject.rom.word(0x801494F8)) == (0x0C009A70, 0x2404000F),
         'Exact original native ShieldBreak audio call/resource required')
    result = []
    for facing in (-1, 1):
        for damage in (24, 25):
            subject.capture_active = dict(group='only_actual_ShieldBreak_overload', facing=facing, damage=damage)
            c = H.world_fixture(subject, action, tick, facing=facing)
            c.write(FP + 0xC, 2, 1)
            c.write(FP + 0xD, 3, 1)
            c.write(FP + 0x12, 6, 1)
            c.write(FP + 0x18, 9)
            c.write(FP + 0xB4C, 2)
            c.write(FP + 0x34, 55)
            c.write(FP + 0x5BC, 0)
            c.run(native['main_'], a0=O, limit=240000)
            need(c.read(FP + 0x850) == native['reflector'], 'Actual source phase reflector absent')
            world = np.asarray(H.local([0, facing * np.pi / 2, 0, 0, 0, 0, subject.size, subject.size, subject.size])) @ np.asarray(H.worlds(subject.profile, binary, tick)[12])
            c.map(H.CACHE, bytes(0x200))
            H.cache(c, H.HAND, H.CACHE, world)
            center = world @ np.asarray([*fit['reflector']['center'], 1.])
            c.write(H.W + 4, 0)
            c.write(H.WP + 0x100, 1)
            c.write(H.WP + 0x104, damage)
            c.float_at(H.WP + 0x108, 1.)
            c.float_at(H.WP + 0x128, 2.)
            c.write(H.WP + 0x144, 1, 1)
            c.write(H.WP + 0x148, 4, 1)
            c.write(H.WP + 0x150, 1)
            for off in (0x154, 0x160):
                for i in range(3):
                    c.float_at(H.WP + off + i * 4, float(center[i]))
            c.write(H.WP + 0x268, 17)
            c.float_at(H.WP + 0x20, -25.)
            c.write(H.WP + 0x290, subject.rom.word(subject.label('spear_projectile') + 44))
            c.map(0x80046704, struct.pack('>I', H.W))
            c.map(0x800A50E8, struct.pack('>I', H.BATTLE))
            c.map(H.BATTLE, bytes(10))
            c.map(0x801311A0, bytes(32))
            c.run(0x800E4ED4, a0=O, limit=180000)
            need(bool(c.read(FP + 0x7D8)) == (damage == 25), 'Actual native resistance24/overload25 boundary differs')
            effects, sounds = [], []
            c.traps[0x8010155C] = lambda state: effects.append(tuple(state.r[4:6]))
            def audio(state):
                need((state.pc, state.r[31], state.r[4]) == (0x800269C0, 0x801494FC, 0xF),
                     'Unexpected original ShieldBreak audio device caller/resource')
                sounds.append(dict(return_address=hex(state.r[31]), original_FGM_ID=state.r[4]))
                state.r[2] = 0
            c.traps[0x800269C0] = audio
            before = len(c.status_requests)
            c.run(0x800E61EC, a0=O, limit=240000)
            need(c.read(FP + 0x7D8) == 0, 'Native frame left overload record unconsumed')
            row = dict(facing=facing, damage=damage, status_requests=c.status_requests[before:],
                actual_effect_device_calls=len(effects), actual_audio_device_calls=sounds)
            if damage == 25:
                need(len(c.status_requests) == before + 1 and c.read(FP + 0x24) == 0x9E and
                     not c.read(FP + 0x850) and not c.read(FP + 0x18C) & 0x04000000 and effects and len(sounds) == 1,
                     'Actual ShieldBreak status/cleanup/effect/audio path differs')
                abi = c.actual_status_loader_ABI
                need((abi['actual_frame_begin'], abi['actual_anim_speed'], abi['actual_status_preservation_flags'],
                      abi['actual_motion_flags']) == (0., 1., 0x1000, 0),
                     'Actual ShieldBreak frame0/speed1/preserve1000/motion0 must remain distinct')
                kinds = sorted({c.read(AOBJS + (i * 10 + t) * 0x24 + 5, 1) for i in range(25) for t in range(10)})
                # The subsequent ordinary player activates valid channels;
                # the loader has already independently required ALL250 zeros
                # immediately after native reset, before parsing/player.
                need(abi['all250_poisoned_AObj_kinds_cleared'] and c.actual_null_rest_slots == [3, 9, 15, 18, 20, 23],
                     'Actual poison reset and six NULL/rest channels required')
                row.update(actual_loader_ABI=abi, actual_null_rest_TRS=c.actual_null_rest_TRS,
                    actual_post_player_AObj_kinds=kinds, actual_inherited_File=subject.native_end_rows[0x9E]['file'],
                    native_ShieldBreak_constructor_not_trapped=True)
            else:
                need(len(c.status_requests) == before and not effects and not sounds,
                     'Ordinary NONE24 acquired recoil/overload status')
            result.append(row)
    return result


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing sole heavy lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--phase', choices=('overload', 'case05'), required=True)
    parser.add_argument('--smoke-proof', type=Path)
    parser.add_argument('--smoke-sha256')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='cu-actual-captured-status-stack-overload-followup-v1', phase=args.phase,
        pass_all=False, full_fresh_public_qualification=False, compiled_payload_changed=False)
    subject = None
    helpers = ['scripts/cu_chulainn/hurley_compiled.py', 'scripts/cu_chulainn/hurley_player.py',
               'scripts/cu_chulainn/hurley_native_math.py', 'scripts/cu_chulainn/probe_captured_overload.py']
    try:
        current = {name: sha(ROOT / name) for name in helpers}
        if args.phase == 'case05':
            need(args.smoke_proof is not None and args.smoke_sha256 is not None and sha(args.smoke_proof) == args.smoke_sha256,
                 'Actual reviewed same-helper overload smoke required before full05')
            smoke = json.loads(args.smoke_proof.read_text())
            need(smoke['pass_all'] and smoke['phase'] == 'overload' and len(smoke['overload_rows']) == 4 and
                 smoke['helpers_sha256'] == current, 'Exact actual passed overload4 and same helper pair required')
            T.CONFIG = SimpleNamespace(capture=args.capture.resolve(), baseline=args.baseline.resolve())
            T.FreshCapturedHurleyTests.__unittest_skip__ = False
            suite = unittest.TestSuite([T.FreshCapturedHurleyTests('test_05_projectile_manager_capabilities_and_overload')])
            run = unittest.TextTestRunner(stream=sys.stderr, verbosity=2).run(suite)
            subject = T.FreshCapturedHurleyTests.subject
            result.update(tests_run=run.testsRun, errors=len(run.errors), failures=len(run.failures), skipped=len(run.skipped),
                rows=T.FreshCapturedHurleyTests.rows, smoke_proof_sha256=args.smoke_sha256)
            need(run.wasSuccessful() and run.testsRun == 1 and not run.skipped, 'Actual unchanged native case05 must pass without skips')
        else:
            subject = CapturedHurley(args.capture.resolve(), args.baseline.resolve())
            result['overload_rows'] = overload(subject)
            need(len(result['overload_rows']) == 4, 'All four actual24/25/both-facing overload controls required')
        need({p.relative_to(subject.package).as_posix(): sha(p) for p in subject.package.rglob('*') if p.is_file()} == subject.raw,
             'Actual immutable captured42 files changed')
        result.update(pass_all=True, helpers_sha256=current, actual_ROM_sha256=subject.build['rom_sha256'],
            actual_symbols_sha256=subject.build['symbols_sha256'], actual_source42_RAW=subject.raw,
            actual_capture=str(subject.capture), actual_baseline=str(subject.baseline), fighter_id=hex(subject.own_id),
            boundaries=['Only actual captured overload4 smoke or unchanged case05 retry; old failed publicV3 capture remains failed',
                'True frame0/speed1 preserved; status1000 remains at native stack+A0, independent of motion0',
                'Actual native descriptor T/R/S data compare in diagnostic R/T/S order; all250 poison reset and six NULL bounds unchanged',
                'Resource/DObj/cache and exact original AV devices are supplied services; native constructor/SetAir/player/vector/collision/angle results not trapped',
                'Fresh complete six-case public suite plus all old/resource/heap/boot/wrapper qualification remains mandatory'])
        print(json.dumps(dict(pass_all=True, phase=args.phase, full_public_qualification=False)))
    except BaseException:
        result['exception'] = traceback.format_exc()
        if subject is not None:
            cpu = getattr(subject, 'capture_cpu', None)
            result['fault_context'] = None if cpu is None else getattr(cpu, 'actual_fault_context', fault_context(cpu, 'Cu captured overload/status stack'))
        raise
    finally:
        (output / 'captured-overload.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
