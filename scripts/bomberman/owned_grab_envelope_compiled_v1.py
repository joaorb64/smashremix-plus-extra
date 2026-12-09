"""Typed current-owned280-parent R46 subject; static readback only.

The source is a distinct private281-core envelope study. Neither an old275
guard nor a prior native receipt is applied to it.
"""
import json
from pathlib import Path
from types import MappingProxyType

from scripts.bomberman import owned_captured_source56_v1 as OWN
from scripts.bomberman import owned_grab_envelope_trial_v1 as SOURCE
from scripts.bomberman import compile_owned_grab_envelope_v1 as BUILD
from scripts.bomberman.lower_grab_compiled_subject_v2 import LowerGrabSubject
from tests.blitz_mips import CompiledRom,symbols
from tests.css_native_files import compiled_file_table

SCHEMA='bomberman-private-owned280-R46-typed-subject-v1'
BUILD_SHA='34e325fb28225b97814c53f8509a6db520590a24f0aff90d22174f82a6d87fcd'
SOURCE_SHA='0e41c9186b8baedce49a05dab5c5ee598d5518a7791aec0aa85479710ca76702'


def read_subject(capture,*,expected_rom_sha256,expected_symbols_sha256):
    cap=OWN.chain(capture);raw=(cap/'build.json').read_bytes();build=json.loads(raw)
    OWN.need(OWN.sha(Path(BUILD.__file__).read_bytes())==BUILD_SHA
        and OWN.sha(Path(SOURCE.__file__).read_bytes())==SOURCE_SHA,'Frozen R46 source/compiler changed')
    final=build['final_protection']
    OWN.need(build['schema']==BUILD.SCHEMA and build['passed']is True and build['installed']is False
        and build['phase']=='complete-private-owned46'
        and build['steps']==[dict(step='append',exit_code=0),dict(step='assemble',exit_code=0)]
        and final['all_exact']is True and set(final['checks'])==BUILD.PROTECTION
        and all(v is True for v in final['checks'].values())and not final['errors'],
        'Actual complete R46 build and all12 protections required')
    OWN.need(set(build['helpers'])==set(BUILD.HELPERS)
        and all(OWN.sha(OWN.chain(OWN.ROOT/n).read_bytes())==h for n,h in build['helpers'].items()),
        'Executed R46 compiler helper context changed')
    checked=SOURCE.guard(cap/'inputs',cap/'parent-inputs');source=dict(checked['files'])
    OWN.need({n:OWN.sha(b)for n,b in source.items()}==build['source_inputs_RAW']
        and json.loads((cap/'source-inputs.json').read_bytes())==build['source_inputs_RAW'],
        'Actual complete private R46 source ledger changed')
    parent=OWN.chain(build['parent_capture'])
    parent_raw,_parent_build=SOURCE.parent_capture(parent,checked['parent_files'])
    OWN.need(parent_raw==(cap/'parent-build.json').read_bytes()
        and OWN.sha(parent_raw)==build['parent_build_sha256'],'Actual parent build metadata changed')
    prepare_raw=(cap/'trial-prepare.json').read_bytes();prepare=json.loads(prepare_raw)
    OWN.need(OWN.sha(prepare_raw)==build['trial_prepare_sha256']and prepare['passed']is True
        and prepare['actual_trial_RAW']==build['source_inputs_RAW']and prepare['final_protection']['all_exact']is True,
        'Actual source-only preparation receipt changed')
    for folder,key,limit in(('generated-src','generated_src_RAW',12000),('package','processed_package_RAW',2048)):
        files=OWN.SAFE.snapshot(cap/folder,limit)
        OWN.need({n:OWN.sha(b)for n,b in files.items()}==build[key],'Actual '+folder+' capture changed')
    OWN.need(all((cap/n).read_bytes()==(cap/'generated-src'/n).read_bytes()for n in BUILD.GENERATED),
        'Selected six generated files differ from complete captured tree')
    report,records=BUILD.inspect(cap,parent,source)
    stored=(cap/'compiled-readback.json').read_bytes()
    OWN.need(OWN.sha(stored)==build['compiled_readback_sha256']and stored==OWN.encode(report),
        'Independent whole static R46 readback differs')
    table_raw=(cap/'all-File-parity.json').read_bytes()
    OWN.need(OWN.sha(table_raw)==build['all_File_parity_sha256']
        and json.loads(table_raw)['actual_File_table']==records,'Actual complete same-ID File ledger changed')
    OWN.need(report['rom_sha256']==build['rom_sha256']==expected_rom_sha256
        and report['symbols_sha256']==build['symbols_sha256']==expected_symbols_sha256==OWN.QUALIFIED_SYMBOLS_SHA,
        'Caller expected a different actual R46 ROM/symbol pair')
    rom=CompiledRom(cap/'ssb64asm_extra.z64');labels=symbols(cap/'symbols.log');table=compiled_file_table(rom)
    bindings={int(k):MappingProxyType(v)for k,v in report['bindings'].items()}
    report.update(schema=SCHEMA,build_sha256=OWN.sha(raw),source_required_core_files=281,
        source_physical_files=len(source),source_parent_required_core_files=280,
        radius_runtime_word_expected=0x42380000,actual_native_radius_consumption_qualified=False,
        current_parent_all199_packets_model_Main_RAW_unchanged=True,
        no_old275_guard_or_native_receipt_projection=True)
    return LowerGrabSubject(cap,cap/'ssb64asm_extra.z64',cap/'symbols.log',rom,
        MappingProxyType(labels),table,MappingProxyType(source),MappingProxyType(bindings),
        MappingProxyType(report['mathematical_heap_expectation']),MappingProxyType(report['current_Main_graph']),
        MappingProxyType(report))
