"""Audit exact captured native bindings, resident data, boot CRC and voice bytes."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tests'))
from SSB import N64,SSBtbl
from scripts.blitz.boot_check import audit as boot_audit
from scripts.blitz_humanoid.profile import chain
from smashremix_extra.audio.vadpcm import decode_aifc
from blitz_mips import CompiledRom,symbols


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def audit(capture_path):
    capture=json.loads(capture_path.read_text());folder=capture_path.parent
    rom_path=Path(capture['rom']);symbol_path=Path(capture['symbols'])
    package=ROOT/'extra_characters/Scorpion';manifest=json.loads((package/'source-manifest.json').read_text())
    for path,key in ((rom_path,'rom_sha256'),(symbol_path,'symbols_sha256'),
        (package/'source-manifest.json','source_manifest_sha256')):
        if sha(path)!=capture[key]:raise ValueError(f'Capture identity differs: {path}')
    boot=boot_audit(rom_path,symbol_path);labels=symbols(symbol_path);rom=CompiledRom(rom_path)
    heap=int(boot['boot_dma']['custom_heap'],16)
    resident={key:value for key,value in labels.items() if key.startswith('Scorpion.') and 0x80400000<=value<0x80800000}
    if not resident or any(value>=heap for value in resident.values()):raise ValueError('Spear code/data not covered by boot residency')
    table=SSBtbl.fromROM(N64(rom.data));own=labels['Character.SCORPION_character_struct']
    bindings={}
    for action,slot in ((0xE4,'NSP_GROUND'),(0xE5,'NSP_AIR')):
        record=rom.block(labels['Character.SCORPION_action_array']+(action-0xDC)*20,20)
        parameter=struct.unpack_from('>H',record)[0]>>6
        file_id=rom.word(rom.word(own+0x64)+parameter*12)
        payload=bytes(table[file_id].extract('data'))
        if hashlib.sha256(payload).hexdigest()!=manifest['animations'][slot]['sha256']:
            raise ValueError(f'Compiled native Action does not bind exported {slot}')
        bindings[slot]=dict(action=hex(action),file_id=hex(file_id),sha256=hashlib.sha256(payload).hexdigest())
    model=bytes(table[rom.word(own+0xC)].extract('data'));source=(package/'character.bin').read_bytes()
    profile=json.loads((package/'profile.json').read_text())
    if len(model)!=len(source):raise ValueError('Compiled body size differs')
    masked=bytearray(model);expected=bytearray(source)
    for field in chain(source,profile['donor']['character']['resource_head']):
        masked[field:field+4]=expected[field:field+4]=bytes(4)
    if masked!=expected:raise ValueError('Compiled body geometry differs outside dependency relocation words')
    encoded=folder/'get_over_here.aifc'
    if sha(encoded)!=capture['encoded_voice_sha256']:raise ValueError('Captured voice identity differs')
    audio=encoded.read_bytes();samples,rate=decode_aifc(audio)
    if rate!=16000 or len(samples)!=22496 or not max(map(abs,samples)):raise ValueError('Native voice encoding differs')
    if hashlib.sha256(audio).hexdigest()!='2fec33f78cc4783b426d21adfeaf375890031432f4acbb3a5953faae45f4ae3f':
        raise ValueError('Encoded voice differs from inspected native playback asset')
    payload=audio[0x100:];offset=rom.data.find(payload)
    if offset<0:raise ValueError('Exact native callout sample bytes not found in captured ROM')
    if (ROOT/'src/InputDelay.asm').read_bytes()!=(ROOT/'smashremix/src/InputDelay.asm').read_bytes():
        raise ValueError('InputDelay differs from canonical')
    report=dict(schema='scorpion-native-spear-audit-v1',rom_sha256=capture['rom_sha256'],
        fighter_id=capture['fighter_id'],boot=boot,compiled_action_bindings=bindings,
        resident_labels=len(resident),resident_min=hex(min(resident.values())),resident_max=hex(max(resident.values())),
        model_geometry_match_except_external_dependency_words=True,canonical_input_delay=True,
        voice=dict(aifc_sha256=hashlib.sha256(audio).hexdigest(),rate=rate,samples=len(samples),
            seconds=len(samples)/rate,peak=max(map(abs,samples)),exact_sample_payload_rom_offset=hex(offset)),
        live_gameplay_verified=False)
    (folder/'native-audit.json').write_text(json.dumps(report,indent=2)+'\n')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True)
    print(json.dumps(audit(p.parse_args().capture),indent=2))
