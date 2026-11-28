"""Verify actual new compiled identity Files, quiet pointer and native callbacks.

Checks the immutable captured86 source and actual45 table resources. No local
projection of the two new resources can replace complete captured inventories.
Native player behavior is a separate prospective/fresh runtime proof.
"""
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from SSB import N64,SSBtbl
from tests.blitz_mips import CompiledRom,symbols
from scripts.achilles.identity_package import validate_complete
from scripts.achilles.identity_layer import CLIPS,SOURCE
from scripts.achilles.identity_package import inventory


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def verify(folder):
    folder=Path(folder).resolve();build=json.loads((folder/'build.json').read_text())
    rom_path,symbol_path=Path(build['rom']),Path(build['symbols'])
    if sha(rom_path)!=build['rom_sha256']or sha(symbol_path)!=build['symbols_sha256']:
        raise ValueError('Exact immutable fresh captured ROM and symbols required')
    if sha(folder/'File.asm')!=build['file_definitions_sha256']:
        raise ValueError('Exact captured current File definitions required')
    source=folder/'source-inputs';manifest,raw86=validate_complete(source)
    if manifest['blend_sha256']!=SOURCE or raw86!=build['source86_RAW'] or sha(source/'source-manifest.json')!=build['source_manifest_sha256']:
        raise ValueError('Actual immutable complete86 reviewed source capture required')
    definitions=re.findall(r'constant\s+(ACHILLES_[A-Z0-9_]+)\(0x([0-9A-Fa-f]+)\)',(folder/'File.asm').read_text())
    ids={n:int(v,16)for n,v in definitions}
    expected={'ACHILLES_MAIN','ACHILLES_CHARACTER'}|{'ACHILLES_ANIM_'+s for s in manifest['animations']}
    if set(ids)!=expected or len(definitions)!=45 or len(ids)!=45 or len(set(ids.values()))!=45:
        raise ValueError('Actual complete45 distinct compiled File entries required')
    rom=CompiledRom(rom_path);labels=symbols(symbol_path)
    struct_address=labels['Character.ACHILLES_character_struct'];own=rom.fighter_id(struct_address)
    if own!=int(build['fighter_id'],16):raise ValueError('Fresh fighter ID does not match unique captured struct')
    params=labels['Character.ACHILLES_param_array']
    if rom.word(struct_address+0x64)!=params:raise ValueError('Actual own parameter pointer differs')
    if rom.word(struct_address)!=ids['ACHILLES_MAIN']:raise ValueError('Actual native fighter Main File differs')
    quiet=labels['AchillesIdentity.quiet']
    if quiet%4 or rom.word(quiet)!=0:raise ValueError('Actual own quiet event must be aligned END0')
    table=SSBtbl.fromROM(N64(rom_path.read_bytes()));resources=[]
    for name,file_id in ids.items():
        relative=('animations/'+name.removeprefix('ACHILLES_ANIM_')+'.bin'if name.startswith('ACHILLES_ANIM_')else name.removeprefix('ACHILLES_').lower()+'.bin')
        data=bytes(table[file_id].extract('data'))
        if data!=(folder/'package'/relative).read_bytes():raise ValueError('Actual complete45 native resource differs: '+name)
        if relative.startswith('animations/')and hashlib.sha256(data).hexdigest()!=raw86[relative]:
            raise ValueError('Actual compiled animation differs from complete86 captured source')
        resources.append(dict(name=name,file=file_id,bytes=len(data),sha256=hashlib.sha256(data).hexdigest()))
    dependencies=[x[0]for x in struct.iter_unpack('>H',table[ids['ACHILLES_MAIN']].idx)]
    if ids['ACHILLES_CHARACTER']not in dependencies:raise ValueError('Actual compiled Main does not depend on own character File')
    count=rom.word(struct_address+0x6C)
    if not 0<count<=4096:raise ValueError('Actual native parameter count outside bounded table')
    by_file={ids['ACHILLES_ANIM_'+slot]:slot for slot in manifest['animations']}
    all_bindings=[]
    for index in range(count):
        words=[rom.word(params+index*12+4*i)for i in range(3)]
        if words[0]in by_file:
            all_bindings.append(dict(slot=by_file[words[0]],index=index,actual_parameter_words=words))
    if {row['slot']for row in all_bindings}!=set(manifest['animations']):
        raise ValueError('Every actual43 owned animation File must be bound in the actual parameter table')
    from scripts.achilles.identity_processing import verify as verify_processing
    processing=verify_processing(folder,table,ids)
    rows=[]
    for slot,action,index,callbacks in [('IDLE',10,4,[0,0x8013E070,0x800D8BB4,0x800DDEE8]),
                                      ('TAUNT',189,164,[0x800D94C4,0x8014E6A0,0x800D8BB4,0x800DDEE8])]:
        record=[rom.word(0x80128DD8+action*20+4*i)for i in range(5)]
        if record[0]>>22!=index or record[1:]!=callbacks:raise ValueError('Actual identity callback/index changed')
        words=[rom.word(params+index*12+4*i)for i in range(3)]
        if words!=[ids['ACHILLES_ANIM_'+slot],quiet,0]:raise ValueError('Actual compiled File/event/ordinary0 binding differs')
        data=bytes(table[words[0]].extract('data'))
        if hashlib.sha256(data).hexdigest()!=CLIPS[slot]:raise ValueError('New compiled identity payload is not the actually reviewed clip')
        rows.append(dict(slot=slot,action=action,index=index,actual_action_words=record,actual_parameter_words=words,
            actual_File=words[0],actual_payload_sha256=CLIPS[slot],callbacks_preserved=True,flags0=True))
    proof=dict(schema='achilles-actual-fresh86-45File-identity-bindings-v1',pass_all=True,
        fighter_id=own,rom_sha256=sha(rom_path),symbols_sha256=sha(symbol_path),
        actual_full86_captured_source_RAW=raw86,actual45_resources=resources,bindings=rows,
        actual_all43_owned_bindings=all_bindings,actual_Main_dependency_Files=dependencies,
        actual_preserved_qualified_Main_model_stock_processing=processing,
        actual_quiet_END_address=quiet,helper_sha256=sha(__file__),
        boundaries=['Actual compiled tables/Files/full payloads, own quiet END and inherited callbacks verified',
            'Source/packed722 and prospective ordinary25 playback remain separate saved receipts',
            'Native DObj/resource heap/boot, constructor/input/GPU/audio and live gameplay have their own acceptance boundaries'])
    if inventory(source)!=raw86:raise ValueError('Read-only compiled audit changed captured physical86')
    output=folder/'identity-compiled-files.json'
    if output.exists():raise FileExistsError('Preserve prior compiled identity attempts')
    output.write_text(json.dumps(proof,indent=2)+'\n',encoding='utf-8')
    return proof


if __name__=='__main__':
    result=verify(sys.argv[1]);print(json.dumps(dict(pass_all=result['pass_all'],fighter_id=hex(result['fighter_id']),resources=len(result['actual45_resources']))))
