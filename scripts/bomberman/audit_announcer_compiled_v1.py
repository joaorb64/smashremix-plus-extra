"""Verify the compiled Bomberman CSS pose and announcer payload."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'tests')]
from scripts.bomberman.probe_native_suit_materials_v9 import LocalRom
from smashremix_extra.audio.vadpcm import decode_aifc
from tests.blitz_mips import symbols
from tests.test_css_preview_runtime import CssRom


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    cap = args.capture
    rom_path = cap/'EXTRA29-BOMBERMAN-R8-SRAM96.z64'
    if not rom_path.is_file():
        rom_path = cap/'ssb64asm_extra.z64'
    source = cap/'source-snapshot-Bomberman'
    if not source.is_dir():
        source = cap/'inputs'
    css_path = cap/'CharacterSelect.asm'
    if not css_path.is_file():
        css_path = ROOT/'src/CharacterSelect.asm'
    rom = LocalRom(rom_path)
    compiled = CssRom(rom_path)
    labels = symbols(cap/'symbols.log')
    build = json.loads((cap/'build.json').read_bytes())
    if sha(rom.data) != build['rom_sha256']:
        raise ValueError('ROM identity differs')

    def word(at):
        return struct.unpack_from('>I', rom.data, at)[0]

    match = re.search(r'add_to_css\(Character\.id\.BOMBERMAN, (0x[0-9A-Fa-f]+),', css_path.read_text())
    if not match:
        raise ValueError('Compiled Bomberman CSS entry is missing')
    fgm = int(match.group(1), 16)
    fgm_map, sfx_map, ctl, raw_base = [word(x) for x in (0x3D798, 0x3D790, 0x3D750, 0x3D754)]
    music = word(0x3D768)
    midi_count = struct.unpack_from('>H', rom.data, music+2)[0]
    difference = (((midi_count+1)*8+15)&0xFFF0)-0x35C0
    ctl_pc, fgm_pc, sfx_pc = 0x8004D9F0, 0x80076D50+difference, 0x80073F80+difference
    if not 0 < fgm < word(fgm_map):
        raise ValueError('Announcer FGM is outside the compiled table')
    script_at = fgm_pc+word(fgm_map+4*(fgm+1))
    script = rom.block(script_at, 17)
    if script[:3] != bytes.fromhex('DE00D1') or script[-1] != 0xD0:
        raise ValueError('Announcer voice script differs')
    sfx = ((script[3]&0x7F)<<8)|script[4]
    sfx_at = sfx_pc+word(sfx_map+4*(sfx+1))
    articulation = rom.block(sfx_at, 13)
    if articulation[0] != 0x60 or articulation[3] != 0x20 or articulation[7] != 40:
        raise ValueError('Announcer rate or reverb differs')
    sample = ((articulation[1]&0x7F)<<8)|articulation[2]
    params_at = ctl_pc+word(ctl+0x28+sample*4)
    params = struct.unpack('>4I', rom.block(params_at, 16))
    descriptor_at = ctl_pc+params[2]
    raw_offset, length, flags, loop, book, _ = struct.unpack('>6I', rom.block(descriptor_at, 24))
    aifc = (source/'sounds/announcer.aifc').read_bytes()
    payload = rom.data[raw_base+raw_offset:raw_base+raw_offset+length]
    if payload != aifc[0x100:] or rom.block(ctl_pc+book+8, 128) != aifc[0x70:0xF0]:
        raise ValueError('Compiled announcer ADPCM or predictor book differs')
    samples, rate = decode_aifc(aifc)
    rms = math.sqrt(sum(x*x for x in samples)/len(samples))
    if rate != 16000 or len(samples) != 16880 or not 1000 < rms < 10000:
        raise ValueError('Decoded announcer audio differs')

    struct_at = labels['Character.BOMBERMAN_character_struct']
    menu = compiled.word(struct_at+0x68)
    ids = {n: int(v, 16) for n, v in re.findall(
        r'constant BOMBERMAN_ANIM_(\w+)\(0x([0-9A-Fa-f]+)\)', (cap/'File.asm').read_text())}
    taunt = compiled.word(menu+4*12)
    if taunt != ids['TAUNT'] or taunt == ids['VICTORY']:
        raise ValueError('CSS pose4 does not use the owned taunt')
    report = dict(schema='bomberman-compiled-css-announcer-v1', passed=True,
        ROM_sha256=build['rom_sha256'], FGM=hex(fgm), script=script.hex(),
        articulation=articulation.hex(), ADPCM_bytes=length, ADPCM_sha256=sha(payload),
        predictor_book_sha256=sha(aifc[0x70:0xF0]), decoded_sample_rate=rate,
        decoded_PCM_samples=len(samples), decoded_duration_seconds=len(samples)/rate,
        decoded_RMS=round(rms, 3), menu4_TAUNT=hex(taunt), select_pose=4,
        synthetic_speech=True, live_CSS_or_RSP_or_mixed_audio_accepted=False)
    args.output.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report, indent=2), flush=True)


if __name__ == '__main__':
    main()
