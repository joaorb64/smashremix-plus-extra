"""Verify immutable Skellington entry inputs, every processed resource and boot."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import struct
import yaml

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from SSB import N64,SSBtbl
from scripts.skellington import entrance_study as base
from scripts.skellington_humanoid.bindings import SLOTS
from scripts.skellington_humanoid.profile import chain,target
from scripts.skellington.entry_native_files import FileRom
from scripts.blitz.boot_check import audit as boot_audit
from test_skellington_humanoid_runtime import symbols


def run(capture,output):
    build=json.loads((capture/'build.json').read_text(encoding='utf-8-sig'));rom_path=Path(build['captured_rom']);sym=capture/'symbols.log';rom=FileRom(rom_path);labels=symbols(sym)
    if base.sha(rom_path).lower()!=build['rom_sha256'].lower()or base.sha(sym).lower()!=build['symbols_sha256'].lower():raise ValueError('Captured ROM/symbol identity changed')
    for name,value in build['package_sha256'].items():
        if base.sha(capture/'inputs'/name).lower()!=value.lower():raise ValueError('Captured raw input differs: '+name)
    if (capture/'InputDelay.asm').read_bytes()!=(capture/'canonical-InputDelay.asm').read_bytes():raise ValueError('Noncanonical InputDelay in candidate build')
    ids={n:int(v,0)for n,v in re.findall(r'constant\s+(SKELLINGTON_\w+)\((0x[\dA-Fa-f]+|\d+)\)',(capture/'File.asm').read_text())}
    table=SSBtbl.fromROM(N64(rom.data));structure=labels['Character.SKELLINGTON_character_struct'];own=rom.fighter_id(structure)
    expected={'SKELLINGTON_MAIN':'main.bin','SKELLINGTON_CHARACTER':'character.bin',**{'SKELLINGTON_ANIM_'+s:'animations/'+s+'.bin'for s in (*SLOTS,'ENTRY_HILL')}}
    # Shield and misc file declaration naming is still checked against actual
    # FTData IDs, without guessing an ID from an older capture.
    for field,path in ((0x10,'shield_pose.bin'),(0x14,'entry_hill.bin')):
        file=rom.word(structure+field);names=[name for name,value in ids.items()if value==file]
        if len(names)!=1:raise ValueError('Custom resource ID is not unique in captured File.asm')
        expected[names[0]]=path
    if set(ids)!=set(expected):raise ValueError('Captured Skellington resource inventory is incomplete or unexpected')
    rows=[]
    for name,path in expected.items():
        actual=bytes(table[ids[name]].extract('data'));source=(capture/'package'/path).read_bytes()
        if actual!=source:raise ValueError('Compiled processed resource mismatch: '+name)
        rows.append(dict(name=name,id=hex(ids[name]),bytes=len(actual),sha256=hashlib.sha256(actual).hexdigest()))
    if len(rows)!=68:raise ValueError('Expected original66 resources plus distinct actor/prop')
    if rom.word(structure)!=ids['SKELLINGTON_MAIN']or rom.word(structure+0xC)!=ids['SKELLINGTON_CHARACTER']:raise ValueError('Native FTData main/model IDs differ')
    # Independently establish the one dependency extension, rather than only
    # compare the compiled file to an appender-produced copy. Existing config
    # attribute patches are outside this structural pointer assertion.
    source_main=(capture/'inputs/main.bin').read_bytes();processed_main=bytes(table[ids['SKELLINGTON_MAIN']].extract('data'))
    profile=json.loads((capture/'inputs/profile.json').read_text());head=profile['donor']['main']['resource_head'];old_fields=chain(source_main,head);new_fields=chain(processed_main,table[ids['SKELLINGTON_MAIN']].res)
    int_head=profile['donor']['main']['table_head'];old_internal=chain(source_main,int_head)
    attributes=rom.word(structure+0x60);sprites=target(source_main,attributes+0x340);palette_slot=sprites+4
    if palette_slot not in old_internal or sprites not in old_fields or sprites+8 not in old_fields:raise ValueError('Expected original stock sprite/internal palette layout')
    source_char=(capture/'inputs/character.bin').read_bytes();processed_char=bytes(table[ids['SKELLINGTON_CHARACTER']].extract('data'));costumes=yaml.safe_load((capture/'inputs/config.yaml').read_text())['num_costumes']
    # Primary hud_icons.build_palette_array appends one32-byte CI4 palette
    # plus8padding per costume, then count+4 native array pointers. Check the
    # exact real target from source size/count, not from the promoted pointer.
    palette_targets=[len(source_char)+40*i for i in range(costumes)];array=len(source_char)+40*costumes;array_targets=palette_targets+[palette_targets[0]]*4
    if len(source_char)%4 or len(processed_char)!=array+4*len(array_targets):raise ValueError('Unexpected HUD appended palette/array byte budget')
    for i,address in enumerate(palette_targets):
        if processed_char[address+32:address+40]!=bytes(8):raise ValueError('Native palette padding changed')
    for i,address in enumerate(array_targets):
        if target(processed_char,array+i*4)!=address:raise ValueError('Captured stock palette array target differs from exact per-costume source layout')
    character_internal=chain(processed_char,table[ids['SKELLINGTON_CHARACTER']].tbl)
    if character_internal[-len(array_targets):]!=[array+i*4 for i in range(len(array_targets))]:raise ValueError('New palette pointers are not the exact appended native internal chain')
    expected_main=bytearray(source_main)
    prev_internal=old_internal[old_internal.index(palette_slot)-1]
    struct.pack_into('>H',expected_main,prev_internal,struct.unpack_from('>H',source_main,palette_slot)[0])
    struct.pack_into('>I',expected_main,palette_slot,struct.unpack_from('>H',source_main,sprites)[0]<<16|array//4)
    struct.pack_into('>H',expected_main,sprites,palette_slot//4)
    struct.pack_into('>H',expected_main,old_fields[-1],len(source_main)//4);expected_main.extend(bytes.fromhex('FFFF0000'))
    expected_external=chain(expected_main,head);expected_internal=chain(expected_main,int_head)
    if len(processed_main)!=len(source_main)+4 or new_fields!=expected_external or chain(processed_main,int_head)!=expected_internal:raise ValueError('Main chains differ outside exact HUD internal-to-external promotion plus one entry footer')
    for field in set(old_fields)|set(old_internal)|{len(source_main)}:
        if processed_main[field:field+4]!=expected_main[field:field+4]:raise ValueError(f'Main relocation field changed outside precise HUD/footer derivation: {field:#x}')
    if struct.unpack_from('>I',processed_main,len(source_main))[0]!=0xFFFF0000:raise ValueError('New Main footer must have sentinel next and zero local offset')
    dependency_ids=[v[0]for v in struct.iter_unpack('>H',table[ids['SKELLINGTON_MAIN']].idx)]
    if len(dependency_ids)!=len(new_fields)or dependency_ids[-1]!=rom.word(structure+0x14)or dependency_ids.count(dependency_ids[-1])!=1:raise ValueError('Exact new Main footer does not bind its own File6 resource')
    source=json.loads((capture/'inputs/entry_sources.json').read_text());entry=(capture/'inputs/animations/ENTRY_HILL.bin').read_bytes();prop=(capture/'inputs/entry_hill.bin').read_bytes()
    if len(entry)!=10304 or hashlib.sha256(entry).hexdigest()!=source['body_native_sha256']or len(prop)!=251216 or hashlib.sha256(prop).hexdigest()!=source['immutable_prop_sha256']:raise ValueError('Actual source actor/prop typed files differ or collide')
    boot=boot_audit(rom_path,sym)
    result=dict(schema='skellington-entry-complete-captured-resources-v1',pass_all=True,rom_sha256=base.sha(rom_path),symbols_sha256=base.sha(sym),fighter_id=hex(own),
        inputs_checked=len(build['package_sha256']),compiled_resources_checked=len(rows),animations_checked=len(SLOTS)+1,all_processed_bytes_exact=True,
        actual_actor_source_bytes=len(entry),actual_separate_prop_bytes=len(prop),canonical_input_delay=True,helper_sha256=base.sha(Path(__file__)),resources=rows,boot=boot,
        main_dependency_extension=dict(source_bytes=len(source_main),processed_bytes=len(processed_main),new_footer_offset=len(source_main),footer_word='FFFF0000',owned_file6_dependency_once=True,
            hud_palette_promotion=dict(slot=palette_slot,old_internal_predecessor=prev_internal,external_predecessor=sprites,exact_array_target=array,palettes=costumes,array_entries=len(array_targets)),
            exact_expected_internal_and_external_chains=True,all_other_relocation_words_exact=True),
        manual_gpu_camera_gameplay_acceptance=False)
    output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items()if k not in ('resources','boot')}));return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path);a=p.parse_args()
    run(a.capture.resolve(),a.output or a.capture/'entry-capture-audit.json')
