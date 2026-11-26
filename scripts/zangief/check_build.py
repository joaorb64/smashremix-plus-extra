"""Check the captured Zangief ROM/hash and native boot prerequisites offline."""
import argparse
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
    if build['character']!='Zangief' or build['signature_spd_lariat'] not in ('pending','implemented_offline_runtime_unverified'):
        raise ValueError('Expected an honestly labeled Zangief capture')
    rom=Path(build.get('rom',capture/'ssb64asm_extra.z64'));symbols=Path(build.get('symbols',capture/'logfile.log'))
    # This helper checks only the common native boot/CRC contract. No Blitz
    # package, move bindings, fighter ID or presentation defaults are used.
    result=audit(rom,symbols)
    if result['rom_sha256'].lower()!=build['rom_sha256'].lower():
        raise ValueError('Captured ROM differs from the build manifest')
    output=(capture/'output.log').read_text(encoding='utf-8-sig')
    if 'Added Character: ZANGIEF' not in output or ('ZANGIEF ID: '+build['fighter_id']) not in output:
        raise ValueError('Captured assembly log lacks the expected Zangief identity')
    result.update(character='Zangief',fighter_id=build['fighter_id'],
                  matches_build_manifest=True,signature_spd_lariat=build['signature_spd_lariat'])
    (capture/'verify.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))


if __name__=='__main__':main()
