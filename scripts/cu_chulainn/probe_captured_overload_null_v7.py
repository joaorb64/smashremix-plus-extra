"""V7 exact ovl0 native collision sine/cosine lookup routing after V6 witness.

No new build, payload, source or qualification. Uses the exact191220 capture
and its original baseline. ReflectBreak/audio devices retain their existing
guards; the two new exact AV allocators explicitly have zero capacity. Native
RNG/effect constructors plus overload/SetAir/ShieldBreak constructor and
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
from scripts.cu_chulainn.hurley_compiled import sha
from scripts.cu_chulainn.hurley_event_resources_v5 import verify_event_resources
from scripts.cu_chulainn.hurley_texture_parts_v6 import TexturePartCapturedHurley as CapturedHurley,load_actual_body,verify_texture_parts
from scripts.cu_chulainn.hurley_startup_services_v6 import RngMemoryGuard,prepare_rng,prepare_zero_capacity_av,native_rng_controls,startup_audit,verify_startup
from scripts.cu_chulainn.hurley_native_lookup_v7 import ROM_RANGES,OVL0_DELTA,native_lookup_definition,native_lookup_controls,verify_lookup_playback
from scripts.cu_chulainn import hurley_compiled as Context
from scripts.cu_chulainn.hurley_player_null_v2 import descriptor_rest_TRS
from scripts.rodman.kit_native_fixture import NODES, PARTS, TRS


class TypedNullRom(Context.CuConstructorRom):
    @staticmethod
    def offset(address):
        # Exact ovl0 literal loaded by real lbCommon's NULL branch; source
        # OS.patch44220->800C8840 establishes the same80084620 delta.
        if any(start<=address<end for start,end in ROM_RANGES):
            return address-OVL0_DELTA
        if 0x80018948<=address<0x80018994 or 0x8003B940<=address<0x8003B948:
            return address-0x7FFFF400
        if 0x800D5E80 <= address < 0x800D5E84:
            return address - 0x80084620
        return ContextBaseRom.offset(address)


ContextBaseRom = Context.CuConstructorRom

class AccessibilityScratchMips(RngMemoryGuard,Context.CuNativeMathMips):
    def __init__(self,rom):
        super().__init__(rom)
        def target(pc):
            word=rom.word(pc)
            need(word>>26==2,'Exact native Accessibility J hook required')
            return ((pc+4)&0xF0000000)|((word&0x03FFFFFF)<<2)
        save,clear=target(0x800EABF4),target(0x800EB388)
        need(0x80400000<=save<0x80800000 and clear==save+20,'Actual save/clear hook layout changed')
        hi,lo=rom.word(save),rom.word(save+4)
        chi,clo=rom.word(clear),rom.word(clear+4)
        need(hi&0xFFFF0000==0x3C010000 and lo&0xFFFF0000==0x34210000 and
             chi&0xFFFF0000==0x3C100000 and clo&0xFFFF0000==0x36100000 and
             rom.word(save+8)==0xAC2F0000 and rom.word(clear+8)==0xAE000000,
             'Actual Accessibility scratch save_t7/clear native opcodes changed')
        address=((hi&65535)<<16)|(lo&65535)
        need(address==((chi&65535)<<16)|(clo&65535) and rom.word(address)==0,
             'Exact paired writable scratch/init0 required')
        self.map(address,rom.block(address,4))
        self.actual_accessibility_scratch_address=address
        prepare_rng(self,rom);prepare_zero_capacity_av(self,rom)

from scripts.cu_chulainn import hurley_capture_checks as H
from scripts.cu_chulainn import hurley_capture_tests as T
from scripts.cu_chulainn import hurley_captured_audio_v4 as Audio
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
    voice=Audio.verified_captured_voice(subject)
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
                need((state.pc,state.r[31],state.r[4]) in ((0x800269C0,0x801494FC,0xF),(0x800269C0,0x800E810C,voice['fgm'])) and state.read(FP+0x24)==0x9E,
                     'Unexpected exact captured-event/constructor audio device caller/resource')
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
                     not c.read(FP + 0x850) and not c.read(FP + 0x18C) & 0x04000000 and effects and [(r['return_address'],r['original_FGM_ID'])for r in sounds]==[('0x800e810c',voice['fgm']),('0x801494fc',0xF)],
                     'Actual ShieldBreak status/cleanup/effect/audio path differs')
                abi = c.actual_status_loader_ABI
                need((abi['actual_frame_begin'], abi['actual_anim_speed'], abi['actual_status_preservation_flags'],
                      abi['actual_motion_flags']) == (0., 1., 0x1000, 0),
                     'Actual ShieldBreak frame0/speed1/preserve1000/motion0 must remain distinct')
                kinds = sorted({c.read(AOBJS + (i * 10 + t) * 0x24 + 5, 1) for i in range(25) for t in range(10)})
                # The subsequent ordinary player activates scripted channels.
                # The loader inspected all250 slots before playback: native
                # reset190 and intentionally preserved exact NULL60 poison.
                need(abi['all250_channel_slots_inspected'] and abi['scripted_channels_reset']==190 and
                     abi['inactive_NULL_poison_channels_preserved']==60 and abi['native_NULL_AObj_player_reads']==0 and
                     not abi['all250_poisoned_AObj_kinds_cleared'] and c.actual_null_rest_slots == [3, 9, 15, 18, 20, 23],
                     'Actual typed ALL250/190reset/60inactive exact-poison and six NULL/rest channels required')
                skip_rows=[]
                for update in range(2):
                    read_start=len(c.reads);c.run(0x800E07D4,a0=O,limit=160000)
                    native_reads=c.reads[read_start:]
                    nulls=c.actual_null_rest_slots
                    need(not any(AOBJS+i*10*0x24<=address<AOBJS+(i+1)*10*0x24 for i in nulls for address in native_reads),
                         'Actual ordinary player sampled an inactive NULL AObj bank')
                    need(all(c.read(NODES+i*0x100+0x74)==0xFF7FFFFF and c.read(PARTS+i*0x80+0xE,1)==0 and
                         all(c.read(AOBJS+(i*10+t)*0x24+5,1)==2 and c.float_at(AOBJS+(i*10+t)*0x24+0x10)==9999. for t in range(10)) and
                         max(abs(c.float_at(NODES+i*0x100+off)-expected) for off,expected in zip(TRS,descriptor_rest_TRS(subject.descriptor,i)))<=1e-5 for i in nulls),
                         'Native NULL rest/inactive sentinel/exact60 poison changed during ordinary playback')
                    skip_rows.append(dict(update=update+1,actual_clock=c.float_at(O+0x78),inactive_NULL_AObj_reads=0,
                         all60_exact_poison_preserved=True,all6_descriptor_rest_error_at_most=1e-5))
                row.update(actual_lookup_checks=verify_lookup_playback(subject,c),actual_texturepart_checks=verify_texture_parts(subject,c),actual_startup_checks=verify_startup(subject,c),actual_captured_event_resource_checks=verify_event_resources(subject,c),actual_loader_ABI=abi, actual_null_rest_TRS=c.actual_null_rest_TRS,
                    actual_post_player_AObj_kinds=kinds, actual_inherited_File=subject.native_end_rows[0x9E]['file'],
                    native_ShieldBreak_constructor_not_trapped=True,actual_ordinary_NULL_skip_controls=skip_rows)
            else:
                need(len(c.status_requests) == before and not effects and not sounds,
                     'Ordinary NONE24 acquired recoil/overload status')
            scratch=c.actual_accessibility_scratch_address
            need(scratch==subject.labels['Accessibility.ParamMakeEffect.gobj'] and c.read(scratch)==0,
                 'Actual native Accessibility scratch identity/clear failed')
            row.update(actual_Accessibility_scratch_address=hex(scratch),native_effect_scratch_cleared=True)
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
    parser.add_argument('--observer-proof',type=Path,required=True)
    parser.add_argument('--observer-sha256',required=True)
    parser.add_argument('--failed-v4-proof',type=Path,required=True)
    parser.add_argument('--failed-v4-sha256',required=True)
    parser.add_argument('--failed-v5-proof',type=Path,required=True)
    parser.add_argument('--failed-v5-sha256',required=True)
    parser.add_argument('--failed-v6-proof',type=Path,required=True)
    parser.add_argument('--failed-v6-sha256',required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='cu-typed-NULL-native-ovl0-collision-lookup-followup-v7', phase=args.phase,
        pass_all=False, full_fresh_public_qualification=False, compiled_payload_changed=False)
    subject = None
    helpers = ['scripts/cu_chulainn/hurley_compiled.py', 'scripts/cu_chulainn/hurley_player.py',
               'scripts/cu_chulainn/hurley_native_math.py', 'scripts/cu_chulainn/probe_captured_overload.py',
               'scripts/cu_chulainn/hurley_player_null_v2.py','scripts/cu_chulainn/probe_captured_overload_null_v2.py',
               'scripts/cu_chulainn/probe_captured_overload_null_v3.py','scripts/cu_chulainn/probe_captured_overload_null_v4.py',
               'scripts/cu_chulainn/hurley_captured_audio_v4.py','scripts/cu_chulainn/hurley_event_resources_v5.py',
               'scripts/cu_chulainn/probe_captured_overload_null_v5.py',
               'scripts/cu_chulainn/hurley_texture_parts_v6.py','scripts/cu_chulainn/hurley_startup_services_v6.py',
               'scripts/cu_chulainn/probe_captured_overload_null_v6.py',
               'scripts/cu_chulainn/hurley_native_lookup_v7.py','scripts/cu_chulainn/probe_captured_overload_null_v7.py']
    original_routes=H.routes
    original_subject=T.CapturedHurley
    original_factory,original_loader,original_mips=Context.CuConstructorRom,Context.load_actual_body,Context.CuNativeMathMips
    try:
        need(sha(args.failed_v6_proof)==args.failed_v6_sha256 and sha(ROOT/'scripts/cu_chulainn/probe_captured_overload_null_v6.py')=='92bf70c598ece79b97c3d4f71d0453c4a9758f8744617628d16b5f1ca142989f',
             'Actual preserved failed V6 and original executed driver required')
        failed_v6=json.loads(args.failed_v6_proof.read_bytes());v6_fault=failed_v6['fault_context']
        need(not failed_v6['pass_all']and failed_v6['phase']=='overload'and not failed_v6['compiled_payload_changed']and
             v6_fault['pc']=='0x800c7844'and v6_fault['ra']=='0x800ece10'and
             'Unsupported instruction 0x6f66663a'in failed_v6['exception']and
             len(failed_v6['independent_actual_native_LCG_controls'])==9 and
             all(row['actual_state']==row['independent_expected_state']and row['actual_F0_word']==row['independent_expected_F0_word']for row in failed_v6['independent_actual_native_LCG_controls']),
             'Exact actual V6 native-LCG pass and collision lookup wrong-segment failure required')
        result['actual_failed_V6_counterexample_sha256']=args.failed_v6_sha256
        need(sha(args.failed_v5_proof)==args.failed_v5_sha256 and sha(ROOT/'scripts/cu_chulainn/probe_captured_overload_null_v5.py')=='7cf537931848b87e69528df46719c6c351dd4ce40b4891e711980b10d11cb43a',
             'Actual preserved failed V5 and original executed driver required')
        failed_v5=json.loads(args.failed_v5_proof.read_bytes());v5_fault=failed_v5['fault_context']
        need(not failed_v5['pass_all']and failed_v5['phase']=='overload'and not failed_v5['compiled_payload_changed']and
             v5_fault['pc']=='0x800e9654'and v5_fault['ra']=='0x800e0068'and
             v5_fault['all_GPR_words'][3]==v5_fault['all_GPR_words'][15]=='0x1f0006d'and
             all(address in v5_fault['last_data_reads']for address in('0x81250c98','0x81250c44','0x81008330')),
             'Exact actual V5 relocated GO_TO progress and packed Main texture pointer failure required')
        result['actual_failed_V5_counterexample_sha256']=args.failed_v5_sha256
        need(sha(args.failed_v4_proof)==args.failed_v4_sha256 and sha(ROOT/'scripts/cu_chulainn/probe_captured_overload_null_v4.py')=='9944232afe43ac95213a9b26a4d7fab89ad68133d02c31826d9d0fa4583277a2',
             'Actual preserved failed V4 and executed helper required')
        failed=json.loads(args.failed_v4_proof.read_bytes());fault=failed['fault_context']
        need(not failed['pass_all']and failed['phase']=='overload'and not failed['compiled_payload_changed']and
             fault['pc']=='0x80470c54'and fault['ra']=='0x800e0390'and fault['all_GPR_words'][2]==fault['all_GPR_words'][15]=='0x3280311'and
             '0x81250c98'in fault['last_data_reads'],'Exact actual packed GO_TO link counterexample must remain unqualified')
        result['actual_failed_V4_counterexample_sha256']=args.failed_v4_sha256
        need(sha(args.observer_proof)==args.observer_sha256,'Actual reviewed observer proof SHA required')
        observer=json.loads(args.observer_proof.read_text())
        need(observer['observation_completed'] and observer['actual_nonzero_kind_count']==60 and
             observer['actual_NULL_body_slots']==[3,9,15,18,20,23] and observer['all_nonzero_kind_indices_are_NULL_slots'] and
             observer['all_nonNULL250_minus_NULL_banks_cleared'] and
             {(r['body_slot'],r['track'],r['kind']) for r in observer['actual_nonzero_kind_indices']}==
                 {(i,t,2) for i in (3,9,15,18,20,23) for t in range(10)},
             'Exact native NULL60 poison2/nonNULL190 reset counterexample required')
        need(all(observer['actual_current_helpers'][n]==sha(ROOT/('scripts/cu_chulainn/'+n)) for n in
            ('hurley_compiled.py','hurley_player.py','hurley_native_math.py','probe_captured_overload.py')),
            'Preserved exact observer implementation required; no overwritten predecessor')
        Context.CuConstructorRom,Context.load_actual_body,Context.CuNativeMathMips=TypedNullRom,load_actual_body,AccessibilityScratchMips
        result['actual_observer_sha256']=args.observer_sha256
        current = {name: sha(ROOT / name) for name in helpers}
        control_rom=TypedNullRom(args.capture.resolve()/'CuChulainn-signatures.z64')
        result['independent_actual_native_LCG_controls']=native_rng_controls(control_rom,AccessibilityScratchMips,result)
        result['actual_ovl0_lookup_definition']=native_lookup_definition(control_rom)
        result['independent_actual_native_lookup_controls']=native_lookup_controls(control_rom,AccessibilityScratchMips,result)
        if args.phase == 'case05':
            need(args.smoke_proof is not None and args.smoke_sha256 is not None and sha(args.smoke_proof) == args.smoke_sha256,
                 'Actual reviewed same-helper overload smoke required before full05')
            smoke = json.loads(args.smoke_proof.read_text())
            need(smoke['pass_all'] and smoke['phase'] == 'overload' and len(smoke['overload_rows']) == 4 and
                 smoke['helpers_sha256'] == current, 'Exact actual passed overload4 and same helper pair required')
            H.routes=Audio.routes;T.CapturedHurley=CapturedHurley
            result['original_case05_method_ID_unchanged']=True
            result['only_owned_audio_declaration_scope_adapter_applied']=True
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
            result['actual_startup_static_audit']=startup_audit(subject)
            result['overload_rows'] = overload(subject)
            need(len(result['overload_rows']) == 4, 'All four actual24/25/both-facing overload controls required')
        result['actual_startup_static_audit']=startup_audit(subject)
        result['actual_texture_part_resource']=subject.actual_texture_part_resource
        result['all_actual_texture_native_checks']=[verify_texture_parts(subject,c)for c in subject.actual_inherited_event_cpus]
        result['all_actual_collision_lookup_checks']=[verify_lookup_playback(subject,c)for c in subject.actual_inherited_event_cpus]
        result['all_actual_startup_checks']=[verify_startup(subject,c)for c in subject.actual_inherited_event_cpus]
        result['actual_event_resource_materialization']=subject.actual_event_resource_records
        result['all_actual_inherited_event_CPU_checks']=[verify_event_resources(subject,c)for c in subject.actual_inherited_event_cpus]
        need(bool(result['all_actual_inherited_event_CPU_checks']),'Actual inherited motion resource was not exercised')
        raw_output=output/'actual-resources';raw_output.mkdir()
        for file,raw in subject.actual_event_raw.items():
            (raw_output/(f'File{file:04X}.raw.bin')).write_bytes(raw)
            (raw_output/(f'File{file:04X}.materialized.bin')).write_bytes(subject.actual_event_materialized[file])
        need({p.relative_to(subject.package).as_posix(): sha(p) for p in subject.package.rglob('*') if p.is_file()} == subject.raw,
             'Actual immutable captured42 files changed')
        result.update(pass_all=True, helpers_sha256=current, actual_ROM_sha256=subject.build['rom_sha256'],
            actual_symbols_sha256=subject.build['symbols_sha256'], actual_source42_RAW=subject.raw,
            actual_capture=str(subject.capture), actual_baseline=str(subject.baseline), fighter_id=hex(subject.own_id),
            boundaries=['Only actual captured overload4 smoke or unchanged case05 retry; old failed publicV3 capture remains failed',
                'True frame0/speed1 preserved; status1000 remains at native stack+A0, independent of motion0',
                'Actual native descriptor T/R/S data compare in diagnostic R/T/S order; ALL250 inspected:190 scripted reset,60 exact inactive NULL poison retained',
                'Only actual4-byte ovl0 ANIM_NULL literal mapping corrected; original ROM bytes unchanged',
                'Only actual4-byte Accessibility.ParamMakeEffect scratch mapped writable; native save_t7/clear and effect body execute',
                'Actual ordinary native player must skip every NULL AObj read and preserve six descriptor rests across two additional ticks',
                'Retained captured VOICE015F at800E810C and original constructor000F at801494FC are separately enumerated device outputs',
                'Actual captured original motionEB all37 internals+23 ordered C9 externals, colorC9 all54 internals materialized; raw/opcodes/VOICE unchanged; native GO_TO and Command execute',
                'No memory region for packed03280311, no event/Command/parser/result trap; all other resource/DObj/cache and exact original AV devices are supplied services; native constructor/SetAir/player/vector/collision/angle results not trapped',
                'Only actual recorded Main attr330 part0 target3 captured bytes mapped; native texture handler/hook execute, all other attribute bytes exact',
                'Actual native LCG words80018948..18994 plus captured seed/pointer8003B940/944; deterministic initial1 and nine independent native controls, no RNG result trap',
                'Retained startup chain executes through first WAIT4; exact zero-capacity AV allocator services for script5B/descriptor8012DF4C, native effect constructors handle NULL; no particle/GPU qualification',
                'Only actual ovl0 lbCommonSin/Cos text7840..793C, 1024-float lookup4CA0..5CA0 and three literals5E60..5E6C rerouted at80084620 delta; all native matrix/point/lookup/TRUNC instructions execute unchanged',
                '26 independent actual native signed-quadrant controls compare primary C float32 index/table/sign semantics; original source table1024 entries matched RAW in read-only preflight',
                'Fresh complete six-case public suite plus all old/resource/heap/boot/wrapper qualification remains mandatory'])
        print(json.dumps(dict(pass_all=True, phase=args.phase, full_public_qualification=False)))
    except BaseException:
        result['exception'] = traceback.format_exc()
        if subject is not None:
            if hasattr(subject,'actual_texture_part_resource'):result['actual_texture_part_resource']=subject.actual_texture_part_resource
            if hasattr(subject,'actual_event_resource_records'):
                result['actual_event_resource_materialization']=subject.actual_event_resource_records
                raw_output=output/'actual-resources';raw_output.mkdir(exist_ok=True)
                for file,raw in subject.actual_event_raw.items():
                    (raw_output/(f'File{file:04X}.raw.bin')).write_bytes(raw)
                    (raw_output/(f'File{file:04X}.materialized.bin')).write_bytes(subject.actual_event_materialized[file])
            cpu = getattr(subject, 'capture_cpu', None)
            result['fault_context'] = None if cpu is None else getattr(cpu, 'actual_fault_context', fault_context(cpu, 'Cu captured overload/status stack'))
        raise
    finally:
        H.routes=original_routes;T.CapturedHurley=original_subject
        Context.CuConstructorRom,Context.load_actual_body,Context.CuNativeMathMips=original_factory,original_loader,original_mips
        (output / 'captured-overload.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
