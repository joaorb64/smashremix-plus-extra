"""Audit captured ice-shot routes, resident resources and native boot checks."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import traceback

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from SSB import N64,SSBtbl
from scripts.blitz.boot_check import audit
from tests.blitz_mips import CompiledRom,symbols


def sha(data):return hashlib.sha256(data).hexdigest()


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--capture',type=Path,required=True)
    args=parser.parse_args();capture=args.capture.resolve();package=ROOT/'extra_characters/SubZero'
    build=json.loads((capture/'build.json').read_text(encoding='utf-8-sig'))
    rom_path=capture/'ssb64asm_extra.z64';symbols_path=capture/'logfile.log'
    report=audit(rom_path,symbols_path)
    if report['rom_sha256'].lower()!=build['rom_sha256'].lower():raise ValueError('Captured ROM hash changed')
    rom=CompiledRom(rom_path);labels=symbols(symbols_path);table=SSBtbl.fromROM(N64(rom.data))
    files=[rom.word(labels['Character.SUBZERO_character_struct']+i*4) for i in range(9)]
    manifest=json.loads((package/'export-manifest.json').read_text())
    if sha((package/'subzero.blend').read_bytes())!=manifest['source_blend_sha256']:raise ValueError('Source/export mismatch')
    # Native file_6 is the sixth entry in the one-based naming convention.
    projectile=bytes(table[files[5]].extract('data'))
    if projectile!=(package/'ice_shot.bin').read_bytes():raise ValueError('Compiled ice bank differs from export')
    dependencies=[int.from_bytes(table[files[0]].idx[i:i+2],'big') for i in range(0,len(table[files[0]].idx),2)]
    if dependencies[-1]!=files[5]:raise ValueError('Ice bank is not resident through main dependency graph')
    routes={}
    for action,slot in ((0xE4,'ICE_SHOT_GROUND'),(0xE5,'ICE_SHOT_AIR')):
        row=labels['Character.SUBZERO_action_array']+(action-0xDC)*0x14
        if [rom.word(row+offset) for offset in (4,8,12,16)]!=[
            labels['SubZeroIce.main_'],0,labels['SubZeroIce.physics_'],labels['SubZeroIce.collision_']]:
            raise ValueError('Compiled ice action callbacks differ')
        index=(rom.word(row)>>16)>>6
        params=labels['Character.SUBZERO_param_array']+index*12
        file_id,commands,flags=[rom.word(params+i*4) for i in range(3)]
        payload=bytes(table[file_id].extract('data'))
        if sha(payload)!=manifest['files']['animations/'+slot+'.bin']['sha256'] or commands!=labels['SubZeroIce.empty_moveset'] or flags!=1:
            raise ValueError('Compiled cast animation/commands differ from authored export')
        routes[slot]=dict(action=hex(action),file_id=hex(file_id),sha256=sha(payload))
    for address,name in ((0x800D79F0,'init_fighter_'),(0x80141560,'damage_status_start_'),(0x800E642C,'damage_processed_')):
        if rom.word(address)!=0x08000000|((labels['Freeze.'+name]>>2)&0x3FFFFFF):raise ValueError('Missing real Freeze hook')
    loads=[rom.word(labels['Freeze.load_files_']+offset) for offset in range(0,48,4)]
    freeze_id=next(word&0xFFFF for word in loads if word>>26 in (9,13) and (word>>21&31)==0 and (word>>16&31)==4)
    freeze_texture=bytes(table[freeze_id].extract('data'))
    if freeze_texture!=(ROOT/'build/extra_imports/Freeze/textures.bin').read_bytes():raise ValueError('Freeze texture bank absent/different')
    report.update(character='Sub-Zero',fighter_id=build['fighter_id'],signature_ice_shot='implemented_offline_runtime_unverified',
        source_blend_sha256=manifest['source_blend_sha256'],projectile_file_id=hex(files[5]),
        projectile_sha256=sha(projectile),main_dependency_residency=True,animations=routes,
        freeze_hooks_verified=True,freeze_texture_file_id=hex(freeze_id),freeze_texture_sha256=sha(freeze_texture),
        compiled_callback_tests='Separate tests/test_subzero_ice.py invocation; not run or certified by this audit',
        limitation='Native engine services/stage geometry and effect allocation remain explicit test boundaries; no emulator gameplay')
    (capture/'ice-verification.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))


if __name__=='__main__':
    try:main()
    except Exception:
        if '--capture' in sys.argv:
            folder=Path(sys.argv[sys.argv.index('--capture')+1]);folder.mkdir(parents=True,exist_ok=True)
            (folder/'ice-audit-error.log').write_text(traceback.format_exc())
        raise
