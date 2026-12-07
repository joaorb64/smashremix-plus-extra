"""Read only the proven Hero Jet Quick demo record from the user's local ROM.

This acquires an authentic named-demo bank, not gameplay-form1 identity or an
adopted fighter asset. Component roles and native draw consumers remain open.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[2]


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Existing lease and fresh ignored acquisition required')
    research = ROOT / 'artifacts/bomberman/hero-motion-research'
    identity = json.loads((research / 'rom-identity.json').read_bytes())
    source_path = Path(identity['path'])
    rom = source_path.read_bytes()
    if sha(rom) != identity['sha256'] or hashlib.md5(rom).hexdigest() != 'ef2453bff7ad0c4bfa9ab0bd6324ebf3':
        raise ValueError('Known user-local US revision0 source required')
    # Pinned primary types.h defines Jet Quick2. Demo_Start maps it to
    # D_80100720[5]; native data maps801008D8 to ROM F2DF8, stride0x58.
    record_at = 0xF2DF8
    raw_record = rom[record_at:record_at + 0x58]
    words = struct.unpack('>22I', raw_record)
    begin, end = words[:2]
    if (begin, end, words[2], words[3]) != (0x5C4040, 0x5CD580, 0, 0):
        raise ValueError('Named Jet Quick record source range differs')
    offsets, kinds = words[5:13], words[13:21]
    if offsets != (0x240, 0x10370, 0x1A860, 0x1B670, 0x1CA50, 0x1D170, 0xFFFFFFFF, 0xFFFFFFFF):
        raise ValueError('Named demo component offsets differ')
    parser_path = research / 'inspect_hero.py'
    spec = importlib.util.spec_from_file_location('original_hero_readonly_lzss', parser_path)
    parser = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(parser)
    compressed = rom[begin:end]
    decoded, stats = parser.lzss(compressed)
    if stats['consumed'] != stats['compressed_payload']:
        raise ValueError('Incomplete LZSS payload consumption')
    components = []
    for i, (offset, kind) in enumerate(zip(offsets, kinds)):
        # Demo_ChangeScene admits a component only when BOTH fields != -1.
        registered = offset != 0xFFFFFFFF and kind != 0xFFFFFFFF
        row = dict(index=i, offset=offset, type=kind, registered_by_primary_scene_predicate=registered)
        if offset != 0xFFFFFFFF:
            if offset + 12 > len(decoded):
                raise ValueError('Recorded component header outside bank')
            row['header_words'] = list(struct.unpack_from('>3I', decoded, offset))
            row['header_hex'] = decoded[offset:offset + 48].hex()
        components.append(row)
    a.output.mkdir(parents=True)
    (a.output / 'compressed-original.bin').write_bytes(compressed)
    (a.output / 'decoded-source-bank.bin').write_bytes(decoded)
    (a.output / 'native-demo-record.bin').write_bytes(raw_record)
    report = dict(schema='bomberman-authentic-Jet-Quick-demo-bank-acquisition-v1',
        source_ROM_sha256=sha(rom), source_ROM_never_modified=sha(source_path.read_bytes()) == identity['sha256'],
        primary_commit='a07c57e1ee9bd20d054a7180017d30f5aa86d70f',
        named_demo_id=2, named_table='D_80100720', table_index=5, record_ROM_offset=record_at,
        record_sha256=sha(raw_record), compressed_range=[begin, end],
        compressed_sha256=sha(compressed), decoded_sha256=sha(decoded), compression=stats,
        decoder_path=str(parser_path), decoder_sha256=sha(parser_path.read_bytes()),
        components=components, source_CPU_decoder_not_native_loader_execution=True,
        gameplay_form1_identity_or_component_roles_or_visual_fit_or_fighter_adoption=False)
    (a.output / 'acquisition.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
