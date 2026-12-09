"""C33 actual23 readback plus native sizing/malloc requests; not physical8Mi."""
import argparse
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.rodman import crouch33_contract_v1 as C
from scripts.rodman import crouch33_public_contract_v1 as PUBLIC
from scripts.rodman import crouch33_public_codec_v1 as CODEC
from scripts.rodman.crouch33_public_compiled_v1 import CapturedCrouch33Public75
from scripts.rodman.verify_animation_heap import verify


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Existing sole root lease required before public proof validation')
    CODEC.complete_pins()
    args.output = args.output.absolute()
    PUBLIC.safe(args.output.parent)
    if not args.output.is_relative_to(ROOT/'artifacts/rodman'):
        raise ValueError('Native sizing report belongs in Rodman artifacts')
    if os.path.lexists(args.output):
        raise FileExistsError('Preserve each actual C33 sizing attempt')
    context = CapturedCrouch33Public75(args.capture)
    if any(args.output.is_relative_to(p) for p in (context.package, context.processed)):
        raise ValueError('Sizing receipt must not enter captured source/processed inputs')
    build = context.build
    if (build['schema'] != 'rodman-source33-public75-scoped-compiled-capture-v1' or
            build['passed'] is not True or build['final_protection']['passed'] is not True or
            build['source_sha256'] != C.SOURCE or
            (build['source_Actions'], build['native_clips']) != (33, 20)):
        raise ValueError('Actual protected current public75 scoped capture required')
    start, end = (context.labels[k] for k in ('Character.SEGMENT_SIZE_TABLE', 'Character.SEGMENT_SIZE_TABLE_END'))
    extent = end-start
    if extent <= 0 or extent % 12 or not context.own_id < extent//12:
        raise ValueError('Matching compiled fighter sizing extent invalid')
    result = verify(context.rom_path, context.symbol_path)
    expected = {file for name, file in context.files.items() if name.startswith('RODMAN_ANIM_')}
    motion_routes = {r['resource'] for r in result['animation_routes'] if r['kind'] == 'motion'}
    if len(expected) != 20 or not expected <= motion_routes or result['native_fighters_scanned'] != extent//12:
        raise ValueError('All20 actual animation Files/native derived roster scan required')
    result.update(schema='rodman-source33-public75-native-sizing-requests-v1',
        source_sha256=C.SOURCE, source_Actions=33, actual_native_clips=20,
        actual_resource_count=23, actual_parameter_bindings=22, source75_RAW=build['source75_RAW'],
        build_sha256=C.sha(Path(args.capture)/'build.json'), all23_resources=context.resource_rows,
        all20_owned_motion_Files_scanned=True, roster_extent_derived_from_compiled_symbols=True,
        segment_table_start=hex(start), segment_table_end=hex(end),
        sizing_helper_sha256=C.sha(ROOT/'scripts/rodman/verify_animation_heap.py'),
        compiled_reader_sha256=C.sha(ROOT/'scripts/rodman/crouch33_public_compiled_v1.py'),
        helper_sha256=C.sha(__file__), request_only_supplied_arena='0x81400000',
        physical8Mi_or_native_File_residency_or_actor_AObj_pools_verified=False,
        GPU_or_manual_gameplay_verified=False)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('xb') as stream:
        stream.write(C.encode(result))
    print(C.encode(dict(passed=True, native_fighters_scanned=result['native_fighters_scanned'],
        motion_heap_bytes=result['complete_motion_heap_bytes'], menu_heap_bytes=result['menu_and_motion_heap_bytes'],
        request_only=True, physical8Mi_verified=False)).decode(), flush=True)


if __name__ == '__main__':
    main()
