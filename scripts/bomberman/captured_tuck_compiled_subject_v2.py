"""Read-only requalification of the immutable assembled281/V1 negative.

Only the five actual labelled fast-fall status callback relocations replace
V1's blanket shared-status byte comparison. No assembly or native run occurs.
"""
import ast
from dataclasses import replace
import inspect
import json
from pathlib import Path
import struct
import textwrap
from types import MappingProxyType

from scripts.bomberman import captured_tuck_compiled_subject_v1 as V1
from scripts.bomberman import compile_captured_tuck_trial_v1 as COMPILER

OWN = V1.OWN
SCHEMA = 'bomberman-private-owned56-cubic-capture281-ROM-readback-v2'
QUAL_SCHEMA = 'bomberman-assembled281-precise-shared-status-qualification-v1'
V1_SHA = '2e1d5109886cd1c4c21ddcb3cedb35c45208e96cd4b02c3264b5cde4847dc41b'
COMPILER_SHA = '2794a4c33809965e2bf514786c778955682e27580e803bdcd70afb73e6dfa3ef'
BUILD_SHA = 'e9990256f2df768af9e8c592794cacac22809e13a86a1a8583dfbddb17ed71c5'
ROM_SHA = '922e11ab57b45d564744f44a1245b463a024c35edfcd5b812cafbe909a080a0e'
SYMBOLS_SHA = '5771c1cd0b6d879dd97c2b6453c6acf932994c0e1dfc438e0b1ec10bbf270a80'
FAILURE = 'Native shared status records changed, including original171/177'
FAST_FALL = 'AerialAttackFastFall.fast_fall_check'
HELPERS = ('scripts/bomberman/captured_tuck_compiled_subject_v2.py',
           'scripts/bomberman/qualify_captured_tuck_build_v1.py')
QUAL_CHECKS = frozenset(('original_capture_inventory_exact','original_failed_build_RAW_exact',
    'qualification_helpers_RAW_exact','canonical275_RAW_exact','both_InputDelay_RAW_exact','original_ROM_RAW_exact'))


def shared_status_gate(parent, rom, labels):
    old_label, new_label = parent.labels[FAST_FALL], labels[FAST_FALL]
    OWN.need(old_label == 0x8051CBD4 and new_label == 0x8051CBF4,
             'Only the actually witnessed +32 fast-fall relocation is allowed')
    old = struct.unpack('>1100I', parent.rom.block(0x80128DD8, 220*20))
    new = struct.unpack('>1100I', rom.block(0x80128DD8, 220*20))
    differences = [dict(action=i//5, word=i%5, old=a, new=b)
                   for i,(a,b) in enumerate(zip(old,new)) if a != b]
    expected = [dict(action=a, word=3, old=old_label, new=new_label) for a in range(209,214)]
    OWN.need(differences == expected, 'Shared status delta exceeds the exact five actual fast-fall callback words')
    OWN.need(all(rom.block(0x80128DD8+a*20,20) == parent.rom.block(0x80128DD8+a*20,20)
                 for a in (171,177)), 'Original shared171/177 must remain RAW exact')
    return dict(passed=True, label=FAST_FALL, differences=differences,
        all_other_shared_status_words_RAW_exact=True, original171_177_RAW_exact=True)


def inspector():
    OWN.need(OWN.sha(Path(V1.__file__).read_bytes()) == V1_SHA
        and OWN.sha(Path(COMPILER.__file__).read_bytes()) == COMPILER_SHA, 'Frozen executed V1 source changed')
    tree = ast.parse(textwrap.dedent(inspect.getsource(V1.inspect_compiled)))
    before = ast.parse("need(rom.block(0x80128DD8, 220*20) == parent.rom.block(0x80128DD8, 220*20), '"+FAILURE+"')").body[0]
    changes=[]
    class Gate(ast.NodeTransformer):
        def visit_Expr(self,node):
            if ast.dump(node,include_attributes=False) == ast.dump(before,include_attributes=False):
                changes.append(node.lineno)
                return ast.copy_location(ast.parse('_SHARED_STATUS_GATE(parent, rom, labels)').body[0],node)
            return self.generic_visit(node)
    tree=ast.fix_missing_locations(Gate().visit(tree))
    OWN.need(len(changes)==1, 'Exactly the one blanket shared220 assertion may change')
    ns=dict(V1.__dict__, _SHARED_STATUS_GATE=shared_status_gate)
    exec(compile(tree,'<private exact V1 inspector with five-word status gate>','exec'),ns)
    return ns['inspect_compiled'], dict(exact_replaced_assertions=1,
        all_remaining_V1_inspector_AST_unchanged=True,
        adapted_AST_sha256=OWN.sha(ast.dump(tree,include_attributes=False).encode()))


def capture_context(capture, *, predecessor_source, study, packets, merged_study, cubic_study):
    """Authenticate the actual failed build and seal its existing capture."""
    cap=OWN.chain(capture); build_raw=(cap/'build.json').read_bytes(); build=json.loads(build_raw)
    OWN.need(OWN.sha(build_raw)==BUILD_SHA and build['schema']==V1.BUILD_SCHEMA
        and build['passed'] is False and build['installed'] is False
        and build['phase']=='capture-actual281-outputs'
        and build['steps']==[dict(step='append',exit_code=0),dict(step='assemble',exit_code=0)]
        and build['exception'].splitlines()[-1]=='ValueError: '+FAILURE,
        'Only the exact retained two-successful-step V1 readback failure may qualify')
    protection=build['final_protection']
    OWN.need(not protection['errors'] and set(protection['checks'])==COMPILER.PROTECTION
        and len(protection['checks'])==12 and all(v is True for v in protection['checks'].values()),
        'All original twelve build/protection checks must have passed')
    OWN.need(set(build['helpers'])==set(COMPILER.HELPERS) and len(build['helpers'])==77
        and all(OWN.sha((OWN.ROOT/n).read_bytes())==h for n,h in build['helpers'].items()),
        'All77 executed helpers must remain byte exact')
    checked=OWN.guard(cap/'inputs',build['parent_capture'],predecessor_source,study,packets,merged_study,cubic_study)
    files=dict(checked['files']); source_map={n:OWN.sha(b)for n,b in files.items()}
    OWN.need(source_map==build['source_inputs_RAW']
        and json.loads((cap/'source-inputs.json').read_bytes())==source_map,
        'Actual source281 and original source-input ledger differ')
    matched_path=OWN.chain(build['matched_export'])/'export.json'; matched_raw=matched_path.read_bytes()
    matched=json.loads(matched_raw)
    OWN.need(matched_raw==(cap/'matched-export.json').read_bytes()
        and OWN.sha(matched_raw)==build['matched_export_sha256']
        and matched['passed'] is True and matched['installed'] is False
        and matched['schema']=='bomberman-private-parent278-owned56-cubic-matched281-export-v2'
        and matched['full281_RAW_exact'] is True and matched['final_protection']['all_exact'] is True
        and OWN.SAFE.snapshot(OWN.chain(matched['stage']),281)==files,
        'Actual positive full281 export and captured matched receipt differ')
    OWN.need((cap/'parent-build.json').read_bytes()==(checked['parent'].capture/'build.json').read_bytes()
        and OWN.sha((cap/'parent-build.json').read_bytes())==build['parent_build_sha256'], 'Actual parent-build provenance changed')
    processed=OWN.SAFE.snapshot(cap/'package',2048); generated=OWN.SAFE.snapshot(cap/'generated-src',12000)
    processed_map={n:OWN.sha(b)for n,b in processed.items()}; generated_map={n:OWN.sha(b)for n,b in generated.items()}
    OWN.need(json.loads((cap/'processed-inputs.json').read_bytes())==processed_map,
             'Actual processed package and existing processor ledger differ')
    OWN.need(all((cap/n).read_bytes()==generated[n]for n in V1.UTIL.GENERATED),
             'All six selected generated source copies must equal the actual captured generated tree')
    rom_raw=(cap/'ssb64asm_extra.z64').read_bytes(); symbols_raw=(cap/'symbols.log').read_bytes()
    OWN.need(OWN.sha(rom_raw)==ROM_SHA and OWN.sha(symbols_raw)==SYMBOLS_SHA,
             'Exact existing assembled ROM/symbol pair required; no reassembly')
    inventory=dict(rom_sha256=ROM_SHA,symbols_sha256=SYMBOLS_SHA,
        source_inputs_RAW=source_map,processed_package_RAW=processed_map,generated_src_RAW=generated_map,
        selected_generated_RAW={n:OWN.sha((cap/n).read_bytes())for n in V1.UTIL.GENERATED},
        source_input_ledger_sha256=OWN.sha((cap/'source-inputs.json').read_bytes()),
        processed_input_ledger_sha256=OWN.sha((cap/'processed-inputs.json').read_bytes()),
        generated_main_sha256=OWN.sha((cap/'generated-main.asm').read_bytes()),
        output_log_sha256=OWN.sha((cap/'output.log').read_bytes()),
        append_stdout_sha256=OWN.sha((cap/'append.stdout.log').read_bytes()),
        append_stderr_sha256=OWN.sha((cap/'append.stderr.log').read_bytes()),
        assemble_stdout_sha256=OWN.sha((cap/'assemble.stdout.log').read_bytes()),
        assemble_stderr_sha256=OWN.sha((cap/'assemble.stderr.log').read_bytes()),
        matched_export_sha256=OWN.sha(matched_raw),original_build_sha256=BUILD_SHA,
        original_build_passed=False,original_two_assembly_exit_codes=[0,0])
    return dict(capture=cap,build=build,build_raw=build_raw,checked=checked,
                files=files,inventory=inventory)


def inspect_compiled(capture,parent,source):
    fn,adaptation=inspector(); subject,records=fn(capture,parent,source)
    shared=shared_status_gate(parent,subject.rom,subject.labels)
    report=dict(subject.report,schema=SCHEMA,original_V1_build_passed=False,
        precise_shared_status_relocation=shared,V1_inspector_adaptation=adaptation,
        reassembled=False,native_parser_actor_AObj_or_GPU_qualified=False)
    return replace(subject,report=MappingProxyType(report)),records


def read_subject(capture, *, predecessor_source, study, packets, merged_study, cubic_study,
                 expected_rom_sha256, expected_symbols_sha256, qualification=None):
    context=capture_context(capture,predecessor_source=predecessor_source,study=study,packets=packets,
        merged_study=merged_study,cubic_study=cubic_study)
    cap=context['capture']; folder=OWN.chain(qualification if qualification is not None else cap.parent/'qualification-v1')
    receipt_raw=(folder/'qualification.json').read_bytes(); receipt=json.loads(receipt_raw)
    final=receipt['final_protection']
    OWN.need(receipt['schema']==QUAL_SCHEMA and receipt['passed'] is True
        and receipt['assembled_again'] is False and receipt['original_build_sha256']==BUILD_SHA
        and receipt['original_build_passed'] is False and receipt['original_expected_exception_preserved'] is True
        and receipt['original_two_assembly_steps']==[dict(step='append',exit_code=0),dict(step='assemble',exit_code=0)]
        and receipt['capture_inventory']==context['inventory']
        and final['all_exact'] is True and not final['errors'] and set(final['checks'])==QUAL_CHECKS
        and all(v is True for v in final['checks'].values())
        and set(receipt['helpers'])==set(HELPERS)
        and all(OWN.sha((OWN.ROOT/n).read_bytes())==h for n,h in receipt['helpers'].items()),
        'Exact separate read-only qualification and helper context required')
    OWN.need(expected_rom_sha256==ROM_SHA and expected_symbols_sha256==SYMBOLS_SHA,
             'Caller expected a different actual281 subject')
    subject,records=inspect_compiled(cap,context['checked']['parent'],context['files'])
    readback_raw=(folder/'compiled-readback-v2.json').read_bytes()
    file_raw=(folder/'all-File-correspondence-v2.json').read_bytes()
    OWN.need(OWN.sha(readback_raw)==receipt['compiled_readback_sha256']
        and json.loads(readback_raw)==dict(subject.report)
        and OWN.sha(file_raw)==receipt['all_File_correspondence_sha256']
        and json.loads(file_raw)['actual_new_table']==records,
        'Independent V2 full inspection/File ledger differs from qualification')
    return replace(subject,report=MappingProxyType(dict(subject.report,
        build_sha256=BUILD_SHA,original_build_passed=False,
        compiled_qualification_sha256=OWN.sha(receipt_raw),
        compiled_capture_context=context['inventory'])))
