"""Check the captured Mises ROM/hash and native boot prerequisites offline."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz.boot_check import audit


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--capture',type=Path,required=True)
    args=parser.parse_args();capture=args.capture.resolve()
    build=json.loads((capture/'build.json').read_text(encoding='utf-8-sig'))
    if build['character']!='Mises' or build['custom_moves']!='pending':
        raise ValueError('Expected an honestly labeled Mises baseline capture')
    if build.get('superseded') or build['status']!='baseline_build_passed_runtime_unverified':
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
    package=ROOT/'extra_characters/Mises'
    exported=json.loads((package/'export-manifest.json').read_text())
    source_hash=hashlib.sha256((package/'mises.blend').read_bytes()).hexdigest()
    if source_hash!=exported['source_blend_sha256']:raise ValueError('Authored source/export are not matched')
    for name,entry in exported['files'].items():
        if hashlib.sha256((package/name).read_bytes()).hexdigest()!=entry['sha256']:
            raise ValueError('Local export input changed: '+name)
    inputs=dict(source_blend_sha256=source_hash,model_sha256=exported['files']['character.bin']['sha256'],
                idle_sha256=exported['files']['animations/IDLE.bin']['sha256'],
                export_manifest_sha256=hashlib.sha256((package/'export-manifest.json').read_bytes()).hexdigest())
    build.update(inputs);(capture/'build.json').write_text(json.dumps(build,indent=2)+'\n')
    result.update(character='Mises',fighter_id=build['fighter_id'],
                  matches_build_manifest=True,custom_moves='pending',verified_export_inputs=inputs)
    (capture/'verify.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
