"""Held production context for the captured V7 typed-NULL/native-collision services.

No diagnostic driver import, source edit, native result trap or new launcher.
Both reviewed bounded proofs must be pinned before this context can execute.
The original six test methods and f0dd physical helper remain unchanged.
"""
import ast
import hashlib
import json
from pathlib import Path

from scripts.cu_chulainn import hurley_compiled as Context
from scripts.cu_chulainn.hurley_event_resources_v5 import verify_event_resources
from scripts.cu_chulainn.hurley_texture_parts_v6 import TexturePartCapturedHurley, load_actual_body, verify_texture_parts
from scripts.cu_chulainn.hurley_startup_services_v6 import RngMemoryGuard, prepare_rng, prepare_zero_capacity_av, native_rng_controls, startup_audit, verify_startup
from scripts.cu_chulainn.hurley_native_lookup_v7 import ROM_RANGES, OVL0_DELTA, native_lookup_definition, native_lookup_controls, verify_lookup_playback
from scripts.cu_chulainn.hurley_player_null_v2 import descriptor_rest_TRS
from scripts.rodman.kit_native_fixture import O, FP, NODES, PARTS, TRS, AOBJS

ROOT = Path(__file__).resolve().parents[2]
# Root fills these only after the actual same-V7 overload4 and unchanged05 pass.
# A pin is {"path": "repository-relative actual receipt", "sha256": "literal"}.
ADOPTED_OVERLOAD4 = {'path': 'artifacts/cu_chulainn/next-kit-scout-20261128/native-overload-typedNULL-smoke-v7/captured-overload.json', 'sha256': '3a1e70604e22a60e85a9b81cb0d167a243fab6c4ddfaedff200ce58e62398167'}
ADOPTED_CASE05 = {'path': 'artifacts/cu_chulainn/next-kit-scout-20261128/native-typedNULL-case05-v7/captured-overload.json', 'sha256': 'c78a9c6f948b5a337ca461a22f83dc8915f1ff7cda0160714031a3918295cd7a'}
SIX_METHODS_AST_SHA256 = '6f708848ae6c6fe4bb238476d3b4cb2373a9cbaa282e00e3b07708165b836b94'
FROZEN_IMPLEMENTATIONS = {
    'hurley_compiled.py': '7f79a31c3f659177ec39935a43277e24f7221ebbe469fa5a926f07aca742a050',
    'hurley_player.py': '125064b42c0fdd3fa1817d67d47ab0a60e7110b6c756a6691a43cfdee8576b84',
    'hurley_native_math.py': '5245789d46c4ca02b584b33ff35243034ea91636fdafdfc52641f8a905d22b83',
    'hurley_capture_checks.py': 'f0dddec58cecba388bba2c9b981ecbc37b8bed1b8bce9a04b33a4de15b3f1e53',
    'hurley_player_null_v2.py': '1de2affeb23c5e3a667b2029ff84239c6f50ed5d45e8e01d8af9f08bf53a862f',
    'hurley_captured_audio_v4.py': '57f4ad5cd94f2036c24e8195cfc19c18333a3a54ceba5459cb5ea2c138095724',
    'hurley_event_resources_v5.py': '8786948f052d63ad5b6c9e3bf7e3a584d97db5ff361335cf92970a5b95bb3e59',
    'probe_captured_overload_null_v5.py': '7cf537931848b87e69528df46719c6c351dd4ce40b4891e711980b10d11cb43a',
    'hurley_texture_parts_v6.py': 'fc02410698a26ec463e749a17f4ac5a58ffe02bee302300ad71c8a4d456b3316',
    'hurley_startup_services_v6.py': '328221cc701bf2dcd116a67c1e30ccacb13632d7d0f640e3dc3ee27d6f6fe727',
    'probe_captured_overload_null_v6.py': '92bf70c598ece79b97c3d4f71d0453c4a9758f8744617628d16b5f1ca142989f',
    'hurley_native_lookup_v7.py': '6a8151a9594f722037c2451c0222f816965ebac339ac86d5b628a07b57dd29a9',
    'probe_captured_overload_null_v7.py': '0f02c256489873b7f121ca1a75cdd740536d3c5907915b98b57043d93bf917dc',
}


def need(value, message):
    if not value:
        raise ValueError(message)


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
ContextBaseMips = Context.CuNativeMathMips
ContextBaseLoader = Context.load_actual_body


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


def _positive_proof(pin, phase):
    need(type(pin) is dict and set(pin) == {'path', 'sha256'},
         'Held V7 production context requires actual reviewed overload4 AND unchanged05 literal pins')
    path = (ROOT / pin['path']).resolve()
    need(path.is_relative_to(ROOT) and path.is_file() and Context.sha(path) == pin['sha256'],
         'Actual V7 adoption receipt path/hash differs')
    proof = Context.read(path)
    need(proof['schema'] == 'cu-typed-NULL-native-ovl0-collision-lookup-followup-v7'
         and proof['pass_all'] and proof['phase'] == phase and not proof['full_fresh_public_qualification']
         and not proof['compiled_payload_changed'], 'Actual bounded V7 proof has wrong scope or failed')
    for name, digest in proof['helpers_sha256'].items():
        need(Context.sha(ROOT / name) == digest, 'Executed bounded V7 helper changed: ' + name)
    need(proof['all_actual_inherited_event_CPU_checks'] and
         all(all(row.values()) for row in proof['all_actual_inherited_event_CPU_checks']),
         'Actual native materialized GO_TO execution proof required')
    need(len(proof['independent_actual_native_LCG_controls'])==9 and
         all(row['native_RNG_not_trapped'] and row['actual_state']==row['independent_expected_state'] and
             row['actual_F0_word']==row['independent_expected_F0_word'] for row in proof['independent_actual_native_LCG_controls']),
         'All nine actual native LCG state/float controls required')
    need(proof['all_actual_texture_native_checks'] and proof['all_actual_startup_checks'] and
         all(row['pass_all'] for row in proof['all_actual_texture_native_checks']+proof['all_actual_startup_checks']),
         'Actual native Main part0 and first-WAIT4 checks required')
    need(len(proof['independent_actual_native_lookup_controls'])==26 and
         all(row['native_math_not_trapped'] and row['actual_F0_word']==row['independent_expected_F0_word'] for row in proof['independent_actual_native_lookup_controls']) and
         proof['all_actual_collision_lookup_checks'] and all(row['pass_all'] for row in proof['all_actual_collision_lookup_checks']),
         'All26 actual native lookup quadrant controls and actual startup collision lookup required')
    return proof


def reviewed_prerequisites():
    # Fail before namespace mutation, allocation, capture reads or native code.
    smoke = _positive_proof(ADOPTED_OVERLOAD4, 'overload')
    case = _positive_proof(ADOPTED_CASE05, 'case05')
    need(len(smoke['overload_rows']) == 4 and
         {(r['facing'], r['damage']) for r in smoke['overload_rows']} == {(-1,24),(-1,25),(1,24),(1,25)},
         'Actual both-facing24/25 overload4 controls required')
    need(case['tests_run'] == 1 and not any(case[n] for n in ('errors', 'failures', 'skipped')) and
         case['original_case05_method_ID_unchanged'] and case['only_owned_audio_declaration_scope_adapter_applied'] and
         case['smoke_proof_sha256'] == ADOPTED_OVERLOAD4['sha256'],
         'Actual unchanged05 must consume the same reviewed overload4')
    for key in ('helpers_sha256', 'actual_ROM_sha256', 'actual_symbols_sha256', 'actual_source42_RAW',
                'actual_capture', 'actual_baseline', 'actual_observer_sha256',
                'actual_failed_V4_counterexample_sha256', 'actual_failed_V5_counterexample_sha256',
                'actual_event_resource_materialization', 'actual_texture_part_resource',
                'actual_startup_static_audit', 'independent_actual_native_LCG_controls',
                'actual_failed_V6_counterexample_sha256', 'actual_ovl0_lookup_definition',
                'independent_actual_native_lookup_controls'):
        need(case[key] == smoke[key], 'Bounded V7 pair differs: ' + key)
    for name, digest in FROZEN_IMPLEMENTATIONS.items():
        need(Context.sha(Path(__file__).with_name(name)) == digest, 'Frozen V7/native/physical implementation changed: ' + name)
    tree = ast.parse(Path(__file__).with_name('hurley_capture_tests.py').read_bytes())
    methods = {fn.name: ast.dump(fn, include_attributes=False) for cls in tree.body
               if isinstance(cls, ast.ClassDef) and cls.name == 'FreshCapturedHurleyTests'
               for fn in cls.body if isinstance(fn, ast.FunctionDef) and fn.name.startswith('test_')}
    encoded = (json.dumps(methods, sort_keys=True, separators=(',', ':')) + '\n').encode()
    need(len(methods) == 6 and hashlib.sha256(encoded).hexdigest() == SIX_METHODS_AST_SHA256,
         'All six original captured method ASTs/IDs must remain exact')
    return smoke, case


def adoption_record():
    reviewed_prerequisites()
    return dict(schema='cu-reviewed-production-context-v7',
                overload4_sha256=ADOPTED_OVERLOAD4['sha256'], case05_sha256=ADOPTED_CASE05['sha256'],
                original_six_method_AST_sha256=SIX_METHODS_AST_SHA256)


def production_dependency_files():
    # These helpers are read for provenance, not imported as executable drivers.
    # Include both literal receipts and every runtime-read implementation in the
    # existing builder's start/end freeze; AST import discovery alone misses it.
    smoke, case = reviewed_prerequisites()
    paths = {Path(__file__).with_name(name).resolve() for name in FROZEN_IMPLEMENTATIONS}
    paths.update((ROOT / name).resolve() for proof in (smoke, case) for name in proof['helpers_sha256'])
    paths.update((ROOT / pin['path']).resolve() for pin in (ADOPTED_OVERLOAD4, ADOPTED_CASE05))
    need(all(path.is_relative_to(ROOT) and path.is_file() for path in paths), 'Production context dependency escaped repository')
    return paths


def activate_context():
    # Original status closures resolve these globals on every later call.
    # Persist the single owned namespace for this dedicated native-test process;
    # a temporary __init__/fixture patch would silently restore the old loader.
    actual = (Context.CuConstructorRom, Context.load_actual_body, Context.CuNativeMathMips)
    original = (ContextBaseRom, ContextBaseLoader, ContextBaseMips)
    desired = (TypedNullRom, load_actual_body, AccessibilityScratchMips)
    need(actual in (original, desired), 'Unknown prior Cu ROM/loader/math namespace replacement')
    Context.CuConstructorRom, Context.load_actual_body, Context.CuNativeMathMips = desired


class CapturedHurley(TexturePartCapturedHurley):
    def __init__(self, *args, **kwargs):
        smoke, _case = reviewed_prerequisites()
        activate_context()
        super().__init__(*args, **kwargs)
        need(self.raw == smoke['actual_source42_RAW'], 'Fresh source42 must match the actually reviewed V7 subject')
        self.actual_v7_context_diagnostics={}
        self.actual_v7_native_LCG_controls=native_rng_controls(self.rom,AccessibilityScratchMips,self.actual_v7_context_diagnostics)
        self.actual_v7_startup_audit=startup_audit(self)
        self.actual_v7_lookup_definition=native_lookup_definition(self.rom)
        self.actual_v7_lookup_controls=native_lookup_controls(self.rom,AccessibilityScratchMips,self.actual_v7_context_diagnostics)

    def runtime_context_report(self):
        need((Context.CuConstructorRom, Context.load_actual_body, Context.CuNativeMathMips) ==
             (TypedNullRom, load_actual_body, AccessibilityScratchMips), 'Cu native namespace changed during suite')
        need(self.rom.word(0x800D5E80) == 0xFF7FFFFF and len(self.actual_inherited_event_cpus) == 2,
             'Actual NULL literal and both positive overload CPUs required')
        rows = []
        for c in self.actual_inherited_event_cpus:
            abi = c.actual_status_loader_ABI
            need(abi['all250_channel_slots_inspected'] and abi['scripted_channels_reset'] == 190 and
                 abi['inactive_NULL_poison_channels_preserved'] == 60 and abi['native_NULL_AObj_player_reads'] == 0 and
                 not abi['all250_poisoned_AObj_kinds_cleared'] and c.actual_null_rest_slots == [3,9,15,18,20,23],
                 'All250 typed reset/inactive NULL60/native190 identity required')
            need((abi['actual_frame_begin'], abi['actual_anim_speed'], abi['actual_status_preservation_flags'],
                  abi['actual_motion_flags']) == (0.,1.,0x1000,0), 'Native SetStatus frame/speed/status/motion ABI changed')
            scratch = c.actual_accessibility_scratch_address
            need(scratch == self.labels['Accessibility.ParamMakeEffect.gobj'] and c.read(scratch) == 0,
                 'Exact native Accessibility scratch/clear required')
            need(all(pc not in c.traps for pc in (0x800E07D4,0x800E0830)), 'Ordinary native player must execute')
            updates = []
            for update in range(2):
                start = len(c.reads)
                c.run(0x800E07D4, a0=O, limit=160000)
                nulls = c.actual_null_rest_slots
                need(not any(AOBJS+i*10*0x24 <= address < AOBJS+(i+1)*10*0x24
                             for i in nulls for address in c.reads[start:]), 'Native player read an inactive NULL AObj bank')
                need(all(c.read(NODES+i*0x100+0x74) == 0xFF7FFFFF and c.read(PARTS+i*0x80+0xE,1) == 0 and
                         all(c.read(AOBJS+(i*10+t)*0x24+5,1) == 2 and c.float_at(AOBJS+(i*10+t)*0x24+0x10) == 9999.
                             for t in range(10)) and
                         max(abs(c.float_at(NODES+i*0x100+off)-expected) for off,expected in
                             zip(TRS,descriptor_rest_TRS(self.descriptor,i))) <= 1e-5 for i in nulls),
                     'Ordinary player changed NULL sentinel/rest/exact60 poison')
                updates.append(dict(update=update+1, actual_clock=c.float_at(O+0x78),
                                    inactive_NULL_AObj_reads=0, all60_exact_poison_preserved=True))
            rows.append(dict(actual_facing=c.read(FP+0x44), actual_loader_ABI=abi,
                actual_event_resource_checks=verify_event_resources(self,c),
                actual_texture_part_checks=verify_texture_parts(self,c),actual_startup_checks=verify_startup(self,c),
                actual_collision_lookup_checks=verify_lookup_playback(self,c),
                exact_native_scratch_cleared=True, actual_ordinary_NULL_skip_controls=updates))
        return dict(pass_all=True, schema='cu-production-native-context-v7', actual_positive_overload_contexts=rows,
            adopted_overload4_sha256=ADOPTED_OVERLOAD4['sha256'], adopted_case05_sha256=ADOPTED_CASE05['sha256'],
            original_six_method_AST_sha256=SIX_METHODS_AST_SHA256,
            actual_event_resource_materialization=self.actual_event_resource_records,
            actual_texture_part_resource=self.actual_texture_part_resource,
            actual_startup_static_audit=self.actual_v7_startup_audit,
            independent_actual_native_LCG_controls=self.actual_v7_native_LCG_controls,
            actual_ovl0_lookup_definition=self.actual_v7_lookup_definition,
            independent_actual_native_lookup_controls=self.actual_v7_lookup_controls,
            declared_zero_capacity_AV_allocators=True,actual_particle_or_effect_objects_allocated=0,
            particle_GPU_acceptance=False,
            new_full_public35_resource_heap_boot_qualification_still_required=True,
            live_gameplay_verified=False)
