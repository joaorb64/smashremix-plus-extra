"""Verify actual new compiled identity Files, quiet pointer and native callbacks.

Checks the immutable captured86 source and actual45 table resources. No local
projection of the two new resources can replace complete captured inventories.
Native player behavior is a separate prospective/fresh runtime proof.
"""
import argparse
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



COMPILED_SCHEMA='achilles-actual-fresh86-45File-43payload-42binding-heldGrabWait-v2'
BASELINE=ROOT/'artifacts/achilles/builds/20261126-203715-210491'
BASELINE_ROM='872b01ee5a920b691c3ac05ae75158b656f52c16f6a7b34876fae8ac3cb5c459'
BASELINE_SYMBOLS='824166d3d2c429bc22793558756c3ad7c215f1fd6af4a1ae63a69f2e7164ce76'


def require_binding_inventory(proof, manifest):
    """Distinct physical resources, parameter bindings and descriptorless state."""
    slots=set(manifest['animations'])
    payloads=proof['actual43_owned_payloads']
    bound=proof['actual42_parameter_bound_clips']
    held=proof['actual_descriptorless_native_contracts']
    if (proof['schema']!=COMPILED_SCHEMA or len(slots)!=43 or set(payloads)!=slots or
            len(proof['actual45_resources'])!=45 or set(bound)!=slots-{'GRAB_WAIT'} or
            len(bound)!=42 or any(not rows for rows in bound.values()) or
            set(held)!={'GRAB_WAIT'} or held['GRAB_WAIT']['native_motion_descriptor_index']!=0x3FE or
            held['GRAB_WAIT']['native_loads_GRAB_WAIT_File'] is not False or
            held['GRAB_WAIT']['held_packet_channels_BITEXACT'] is not True or
            held['GRAB_WAIT']['actual_same_capture_native_hold_case_passed'] is not True or
            proof['all41_original_payloads_RAW_exact'] is not True):
        raise ValueError('Actual45 Files/43 payloads/42 parameter-bound clips and descriptorless native GrabWait required')
    if any(row['slot']!=slot for slot, rows in bound.items() for row in rows):
        raise ValueError('Every actual parameter binding must retain its real slot')
    if any(payloads[slot]['sha256']!=proof['actual_full86_captured_source_RAW']['animations/'+slot+'.bin'] for slot in slots):
        raise ValueError('All43 actual payloads must remain complete captured-source exact')


def held_grab_contract(folder, build, manifest, raw86, rom, labels, ids, all_bindings):
    from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose
    from scripts.unittest_success_log import read_successful_cases
    source=folder/'source-inputs'
    original=manifest['quiet_identity']['original83_RAW']
    old_slots={name[11:-4] for name in original if name.startswith('animations/') and name.endswith('.bin')}
    if len(old_slots)!=41 or any(raw86['animations/'+s+'.bin']!=original['animations/'+s+'.bin'] for s in old_slots):
        raise ValueError('All41 original owned payloads must remain RAW exact')
    old_build=json.loads((BASELINE/'build.json').read_text())
    if sha(old_build['rom'])!=BASELINE_ROM or sha(old_build['symbols'])!=BASELINE_SYMBOLS:
        raise ValueError('Actual qualified83 ROM/symbols required for inherited descriptorless contract')
    old_rom=CompiledRom(old_build['rom']);old_labels=symbols(old_build['symbols'])
    old_defs=re.findall(r'constant\s+(ACHILLES_[A-Z0-9_]+)\(0x([0-9A-Fa-f]+)\)',(BASELINE/'File.asm').read_text())
    old_ids={n:int(v,16) for n,v in old_defs}
    if len(old_defs)!=43 or {n.removeprefix('ACHILLES_ANIM_') for n in old_ids if n.startswith('ACHILLES_ANIM_')}!=old_slots:
        raise ValueError('Actual original41 resource inventory differs')
    def bound_inventory(native, mapping, params, count, slots):
        return {s:[dict(index=i,flags=native.word(params+i*12+8)) for i in range(count)
                   if native.word(params+i*12)==mapping['ACHILLES_ANIM_'+s]] for s in slots}
    old_params=old_labels['Character.ACHILLES_param_array']
    old_count=old_rom.word(old_labels['Character.ACHILLES_character_struct']+0x6C)
    new_count=rom.word(labels['Character.ACHILLES_character_struct']+0x6C)
    old_bound=bound_inventory(old_rom,old_ids,old_params,old_count,old_slots)
    new_bound=bound_inventory(rom,ids,labels['Character.ACHILLES_param_array'],new_count,old_slots)
    if old_bound!=new_bound or old_bound['GRAB_WAIT'] or any(not rows for s,rows in old_bound.items() if s!='GRAB_WAIT'):
        raise ValueError('All original40 parameter-bound clip indices/flags and descriptorless GrabWait must remain exact')
    row_address=0x80128DD8+0xA8*20
    row=[rom.word(row_address+4*i) for i in range(5)]
    old_row=[old_rom.word(row_address+4*i) for i in range(5)]
    expected=[0xFF800000,0,0x80149FCC,0x800D8BB4,0x80149B78]
    if row!=old_row or row!=expected or row[0]>>22!=0x3FE:
        raise ValueError('Actual inherited native GrabWait row must retain descriptorless -2 and callbacks')
    # Primary ftMainSetStatus skips descriptor loading for motion_id -2.
    # These are the actual resident branch words, not a fabricated parameter row.
    loader={0x800E7534:0x2401FFFF,0x800E7538:0x1041012C,
            0x800E7540:0x2401FFFE,0x800E7544:0x10410129}
    if any(rom.word(pc)!=word or old_rom.word(pc)!=word for pc,word in loader.items()):
        raise ValueError('Actual native -1/-2 descriptor bypass differs from qualified primary path')
    wait=decode_tracks((source/'animations/GRAB_WAIT.bin').read_bytes(),26)
    pull=decode_tracks((source/'animations/GRAB_PULL.bin').read_bytes(),26)
    if any(unpack_pose(wait[j].sample(t))!=unpack_pose(pull[j].sample(12)) for t in range(25) for j in range(26)):
        raise ValueError('All25 saved GrabWait samples must exactly hold terminal Pull across26 native tracks')
    native_case='AchillesRecoveryCompiledTests.test_real_native_capture_pulled_hold_and_hand_attachment_restore'
    successes=read_successful_cases(folder/'recovery-callbacks.stderr.log')
    if not any(case.endswith(native_case) for case in successes) or not any(
            step['name']=='recovery-callbacks' and step['exit_code']==0 for step in build['steps']):
        raise ValueError('Same captured ROM must actually pass native pull-to-GrabWait held-state case')
    primary=ROOT/'artifacts/scorpion/motions-20261127/native-reference/ftmain.c'
    if 'if ((motion_id != -1) && (motion_id != -2))' not in primary.read_text():
        raise ValueError('Actual primary descriptorless policy evidence missing')
    return dict(action=0xA8,actual_action_words=row,native_motion_descriptor_index=0x3FE,
        native_signed_motion_id=-2,native_loads_GRAB_WAIT_File=False,held_source_slot='GRAB_PULL',held_source_tick=12,
        actual_present_GRAB_WAIT_File=ids['ACHILLES_ANIM_GRAB_WAIT'],
        actual_present_GRAB_WAIT_sha256=raw86['animations/GRAB_WAIT.bin'],
        held_packet_channels_BITEXACT=True,verified_held_samples=25,verified_native_tracks=26,
        native_descriptor_bypass_words={hex(pc):word for pc,word in loader.items()},
        actual_descriptor_bypass_target=0x800E79EC,
        primary_ftMainSetStatus_sha256=sha(primary),baseline_ROM_sha256=BASELINE_ROM,
        original40_parameter_indices_flags_exact=True,actual_same_capture_native_hold_case=native_case,
        actual_same_capture_native_hold_case_passed=True,
        native_hold_case_log_sha256=sha(folder/'recovery-callbacks.stderr.log'))


def verify(folder, output_dir=None):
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
    if {row['slot']for row in all_bindings}!=set(manifest['animations'])-{'GRAB_WAIT'}:
        raise ValueError('Every actual42 parameter-bound clip required; only native descriptorless GrabWait may be absent')
    held=held_grab_contract(folder,build,manifest,raw86,rom,labels,ids,all_bindings)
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
    proof=dict(schema=COMPILED_SCHEMA,pass_all=True,
        fighter_id=own,rom_sha256=sha(rom_path),symbols_sha256=sha(symbol_path),
        actual_full86_captured_source_RAW=raw86,actual45_resources=resources,bindings=rows,
        actual43_owned_payloads={s:next(dict(slot=s,**r)for r in resources if r['name']=='ACHILLES_ANIM_'+s)for s in manifest['animations']},
        actual42_parameter_bound_clips={s:[r for r in all_bindings if r['slot']==s]for s in manifest['animations']if s!='GRAB_WAIT'},
        actual_descriptorless_native_contracts={'GRAB_WAIT':held},all41_original_payloads_RAW_exact=True,
        actual_Main_dependency_Files=dependencies,
        actual_preserved_qualified_Main_model_stock_processing=processing,
        actual_quiet_END_address=quiet,helper_sha256=sha(__file__),
        boundaries=['Actual compiled tables/Files/full payloads, own quiet END and inherited callbacks verified',
            'Source/packed722 and prospective ordinary25 playback remain separate saved receipts',
            'Native DObj/resource heap/boot, constructor/input/GPU/audio and live gameplay have their own acceptance boundaries'])
    if inventory(source)!=raw86:raise ValueError('Read-only compiled audit changed captured physical86')
    require_binding_inventory(proof,manifest)
    destination=folder if output_dir is None else Path(output_dir).resolve()
    if output_dir is not None:destination.mkdir(parents=True,exist_ok=False)
    output=destination/'identity-compiled-files-v2.json'
    if output.exists():raise FileExistsError('Preserve prior compiled identity attempts')
    output.write_text(json.dumps(proof,indent=2)+'\n',encoding='utf-8')
    return proof


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('capture',type=Path);p.add_argument('--output-dir',type=Path)
    a=p.parse_args();result=verify(a.capture,a.output_dir)
    print(json.dumps(dict(pass_all=result['pass_all'],fighter_id=hex(result['fighter_id']),resources=len(result['actual45_resources']),
                         owned_payloads=len(result['actual43_owned_payloads']),parameter_bound_clips=len(result['actual42_parameter_bound_clips']),descriptorless=['GRAB_WAIT'])))
