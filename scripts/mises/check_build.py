"""Check the captured Mises ROM/hash and native boot prerequisites offline."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import re

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz.boot_check import audit
from scripts.mises.signature_data import IMPLEMENTED,SLOTS
from scripts.mises.verify_package import verify


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--capture',type=Path,required=True)
    args=parser.parse_args();capture=args.capture.resolve()
    build=json.loads((capture/'build.json').read_text(encoding='utf-8-sig'))
    if 'source41_RAW' in build:
        from scripts.mises.normal41_verify import verify as verify_complete41
        print(json.dumps(verify_complete41(capture),indent=2))
        return
    if build['character']!='Mises' or build['custom_moves']!=list(IMPLEMENTED):
        raise ValueError('Expected the complete original Mises signature group')
    if build.get('superseded') or build['status'] not in ('signature_build_passed_runtime_unverified','signature_build_and_captured_callbacks_passed_gameplay_unverified'):
        raise ValueError('Refusing a superseded or unsuccessful Mises capture')
    rom=capture/'ssb64asm_extra.z64';symbols=capture/'logfile.log'
    # This helper checks only the common native boot/CRC contract. No Blitz
    # package, move bindings, fighter ID or presentation defaults are used.
    result=audit(rom,symbols)
    if result['rom_sha256'].lower()!=build['rom_sha256'].lower():
        raise ValueError('Captured ROM differs from the build manifest')
    output=(capture/'output.log').read_text(encoding='utf-8-sig')
    if 'Added Character: MISES' not in output or ('MISES ID: '+build['fighter_id']) not in output:
        raise ValueError('Captured assembly log lacks the expected Mises identity')
    for path,field in ((symbols,'symbols_sha256'),(capture/'File.asm','file_definitions_sha256'),(capture/'source-inputs.json','source_inputs_sha256')):
        if hashlib.sha256(path.read_bytes()).hexdigest()!=build[field].lower():raise ValueError('Captured identity mismatch: '+path.name)
    raw_inputs=json.loads((capture/'source-inputs.json').read_text(encoding='utf-8-sig'));package=capture/'inputs'
    for name,expected in raw_inputs.items():
        if hashlib.sha256((package/name).read_bytes()).hexdigest()!=expected:raise ValueError('Raw captured input changed: '+name)
    exported=verify(package)
    # IDs and processed resources belong to THIS capture. Never inspect the
    # mutable shared build tree or mask arbitrary model-byte ranges.
    from SSB import N64,SSBtbl
    definitions={name:int(value,16) for name,value in re.findall(r'constant\s+(MISES_\w+)\((?:0x)?([0-9A-Fa-f]+)\)',(capture/'File.asm').read_text())}
    expected={'MISES_MAIN':'main.bin','MISES_CHARACTER':'character.bin',**{'MISES_ANIM_'+slot:f'animations/{slot}.bin' for slot in SLOTS}}
    if set(definitions)!=set(expected):raise ValueError('Captured Mises resource inventory is incomplete or unexpected')
    table=SSBtbl.fromROM(N64(rom.read_bytes()));resource_records={}
    for label,relative in expected.items():
        path=capture/'package'/relative
        if not path.is_file():raise ValueError('Missing captured processed resource: '+relative)
        actual=bytes(table[definitions[label]].extract('data'));wanted=path.read_bytes()
        if actual!=wanted:raise ValueError('Captured ROM resource differs byte-for-byte: '+label)
        resource_records[label]=dict(file_id=definitions[label],bytes=len(actual),sha256=hashlib.sha256(actual).hexdigest(),captured_processed_path=str(path))
    source_hash=hashlib.sha256((package/'mises.blend').read_bytes()).hexdigest()
    if source_hash!=exported['source_blend_sha256']:raise ValueError('Authored source/export are not matched')
    inputs=dict(source_blend_sha256=source_hash,model_sha256=exported['files']['character.bin']['sha256'],
                idle_sha256=exported['files']['animations/IDLE.bin']['sha256'],
                export_manifest_sha256=hashlib.sha256((package/'export-manifest.json').read_bytes()).hexdigest())
    build.update(inputs);(capture/'build.json').write_text(json.dumps(build,indent=2)+'\n')
    result.update(character='Mises',fighter_id=build['fighter_id'],
                  matches_build_manifest=True,custom_moves=list(IMPLEMENTED),verified_export_inputs=inputs,
                  captured_raw_input_files=len(raw_inputs),source_inputs_are_captured_not_live_package=True,
                  exact_captured_resources=resource_records,resource_count=len(resource_records))
    (capture/'verify.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
