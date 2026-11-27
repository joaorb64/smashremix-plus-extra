"""Read actual qualified classic Mundo C0 callbacks/resource/tree/cubic root, without authoring."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
from SSB import N64, SSBtbl
import figatree as FT
import model_files as MF

PACKAGE = ROOT/'extra_characters/DrMundo'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def probe(capture, output):
    if output.exists():
        raise FileExistsError('Preserve earlier reference evidence')
    build = json.loads((capture/'build.json').read_text(encoding='utf-8-sig'))
    rom = Path(build['rom']); symbols = Path(build['symbols'])
    if rom.parent.resolve() != capture.resolve() or symbols.parent.resolve() != capture.resolve():
        raise ValueError('Use the immutable own captured ROM/symbol pair')
    if sha(rom) != build['rom_sha256'].lower() or sha(symbols) != build['symbols_sha256'].lower():
        raise ValueError('Qualified own capture identity changed')
    manifest = json.loads((PACKAGE/'source-manifest.json').read_text())
    if build.get('status') != 'classic_grabs_combat_A_recovery_callbacks_resources_heap_boot_passed_gameplay_unverified':
        raise ValueError('Use the fully qualified current classic grab capture')
    if not manifest.get('own_grabs') or len(manifest['animations']) != 35:
        raise ValueError('Expected accepted35-clip source package')
    frozen = capture/'source-inputs'
    names = set(manifest['generated_files']) | {'source-manifest.json'}
    canonical = {name: sha(PACKAGE/name) for name in names}
    if len(canonical) != 229 or any(sha(frozen/n) != value for n, value in canonical.items()):
        raise ValueError('Complete current229file package must match its own qualified capture')
    raw = rom.read_bytes(); labels = {line.split()[1]: int(line.split()[0], 16)
                                    for line in symbols.read_text().splitlines() if len(line.split()) == 2}
    def word(address):
        offset = 0x2C00000+address-0x80400000 if address >= 0x80400000 else address-0x80084800
        return struct.unpack_from('>I', raw, offset)[0]
    status = 0x80128DD8+0xC0*20
    parameter = labels['Character.DRMUNDO_param_array']+(word(status) >> 22)*12
    file_id, script, flags = [word(parameter+i*4) for i in range(3)]
    callbacks = [word(status+i*4) for i in range(1, 5)]
    if callbacks != [0x800D94C4, 0, 0x800D8C14, 0x800DDF44]:
        raise ValueError('Actual inherited C0 main/interrupt/physics/map differs')
    profile = json.loads((PACKAGE/'profile.json').read_text())
    table = SSBtbl.fromROM(N64(raw)); resource = table[file_id]; animation = bytes(resource.extract('data'))
    fighter = MF.load(PACKAGE/'main.bin', PACKAGE/'character.bin',
                      main_int_head=profile['donor']['main']['table_head'],
                      main_ext_head=profile['donor']['main']['resource_head'],
                      char_int_head=profile['donor']['character']['table_head'])
    array, unused = FT.pointer_array(animation, resource.tbl)
    order = FT.joint_order(fighter, flags)
    if order != [1, *range(4, 29)] or len(array) != 26 or array[0] is None:
        raise ValueError('Actual C0 native hidden TransN/body order differs')
    start = array[0]
    # The calibrated bank preserves native TransN after the transported body
    # scripts. A final script ends at the resource boundary, not at another
    # necessarily higher pointer-array entry.
    end = min((p for p in array if p is not None and p > start), default=len(animation))
    if not 0 <= start < end <= len(animation):
        raise ValueError('Actual native root range lies outside its resource')
    root = animation[start:end]; decoded = FT.load(fighter, animation, resource.tbl, flags)
    if decoded['frames'] != 41 or decoded['loop'] or decoded['note'] or flags != 0x40000000:
        raise ValueError('Current inherited C0 requires explicit finite40tick TransN interpretation')
    reference = dict(file_id=file_id, file_id_hex=hex(file_id), original_flags=flags, owned_flags=flags | 1,
                     callbacks=callbacks, moveset_pointer=script, duration_ticks=decoded['frames']-1,
                     resource_bytes=len(animation), resource_sha256=hashlib.sha256(animation).hexdigest(),
                     root_bytes=len(root), root_sha256=hashlib.sha256(root).hexdigest(),
                     root_source_range=[start, end], joint_order=order, pointer_count=len(array),
                     root_keys=decoded['keys']['TransN'], root_values=decoded['values']['TransN'])
    output.mkdir(parents=True)
    (output/'original-dash.bin').write_bytes(animation)
    (output/'original-transn-script.bin').write_bytes(root)
    result = dict(schema='drmundo-classic-own-captured-dash-reference-v1', source_sha256=sha(PACKAGE/'drmundo.blend'),
                  profile_sha256=sha(PACKAGE/'profile.json'), model_sha256=sha(PACKAGE/'character.bin'),
                  canonical229_files=canonical, rom_sha256=sha(rom), symbols_sha256=sha(symbols),
                  capture=str(capture.resolve()), native_dash=reference, source_saved=False,
                  source_game_animation_imported=False, no_world_carry_baked_into_body=True)
    (output/'reference.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(reference, indent=2))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    probe(args.capture.resolve(), args.output_dir.resolve())
