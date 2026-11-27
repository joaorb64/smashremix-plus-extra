"""Audit exact captured native bindings, resident data, boot CRC and voice bytes."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import re

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'tests'))
from SSB import N64,SSBtbl
from scripts.blitz.boot_check import audit as boot_audit
from scripts.blitz_humanoid.profile import chain
from smashremix_extra.audio.vadpcm import decode_aifc
from blitz_mips import CompiledRom,symbols
from scripts.scorpion.verify_specials import verify,slots_for_manifest
from scripts.scorpion.specials_data import ALL_SLOTS
from scripts.scorpion.combat_data import AERIALS


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def audit(capture_path,output=None):
    capture=json.loads(capture_path.read_text());folder=capture_path.parent
    rom_path=Path(capture['rom']);symbol_path=Path(capture['symbols'])
    package=folder/'inputs' if (folder/'inputs').is_dir() else ROOT/'extra_characters/Scorpion';manifest=json.loads((package/'source-manifest.json').read_text())
    for path,key in ((rom_path,'rom_sha256'),(symbol_path,'symbols_sha256'),
        (package/'source-manifest.json','source_manifest_sha256')):
        if sha(path)!=capture[key]:raise ValueError(f'Capture identity differs: {path}')
    boot=boot_audit(rom_path,symbol_path);labels=symbols(symbol_path);rom=CompiledRom(rom_path)
    captured_inputs=package==folder/'inputs'
    if captured_inputs:
        verify(package)
        for path,key in ((folder/'File.asm','file_definitions_sha256'),(folder/'source-inputs.json','source_inputs_sha256')):
            if sha(path)!=capture[key]:raise ValueError('Captured definitions/input snapshot identity differs')
        raw=json.loads((folder/'source-inputs.json').read_text())
        if any(sha(package/name)!=value for name,value in raw.items()):raise ValueError('A captured raw source input changed')
    heap=int(boot['boot_dma']['custom_heap'],16)
    resident={key:value for key,value in labels.items() if key.startswith('Scorpion.') and 0x80400000<=value<0x80800000}
    if not resident or any(value>=heap for value in resident.values()):raise ValueError('Spear code/data not covered by boot residency')
    table=SSBtbl.fromROM(N64(rom.data));own=labels['Character.SCORPION_character_struct']
    bindings={}
    actions=((0xE4,'NSP_GROUND'),(0xE5,'NSP_AIR'))
    if captured_inputs:actions+=((0xEB,'USP_GROUND'),(0xEE,'USP_AIR'),(0xE6,'DSP_GROUND'),(0xE7,'DSP_AIR'),(0x3A,'FALL_SPECIAL'),(0x3B,'LANDING_SPECIAL'))
    if manifest.get('own_mk_normals'):actions+=((0xBE,'JAB_1'),(0xBF,'JAB_2'),(0xC1,'FTILT_HIGH'),(0xC3,'FTILT'),(0xC5,'FTILT_LOW'),(0xC7,'UTILT'),(0xC9,'DTILT'))
    if manifest.get('own_mk_power_and_air'):actions+=((0xCC,'FSMASH'),(0xCF,'USMASH'),(0xD0,'DSMASH'),*zip(range(0xD1,0xD6),AERIALS),*zip(range(0xD6,0xDB),('LANDING_'+s for s in AERIALS)))
    if manifest.get('own_native_grabs'):actions+=((0xA6,'GRAB'),(0xA7,'GRAB_PULL'),(0xA9,'THROW_F'),(0xAA,'THROW_B'))
    if manifest.get('own_native_dash'):actions+=((0xC0,'DASH_ATTACK'),)
    if manifest.get('own_major_motions'):
        from scripts.scorpion.motion_data import MOTIONS
        from scripts.scorpion.motion_contract import json_record
        motion_proof=json.loads((package/'motion-source.json').read_text(encoding='utf-8'));motion_author=json_record(motion_proof,'authoring');motion_offsets=dict(zip(MOTIONS,(0x6C,0x74,0x7C,0x84,0x8C,0xA4,0xE4,0x104)))
        actions+=tuple((r['action'],s)for s,r in MOTIONS.items())
    if manifest.get('own_air_motions'):
        from scripts.scorpion.air_data import AIR_MOTIONS
        from scripts.scorpion.air_contract import json_record
        air_proof=json.loads((package/'air-source.json').read_text(encoding='utf-8'));air_author=json_record(air_proof,'authoring');air_reference={r['action']:r for r in air_author['measured_native_routes']}
        actions+=tuple((action,slot)for slot,row in AIR_MOTIONS.items()for action in row['actions'])
    if manifest.get('own_taunt'):actions+=((0xBD,'TAUNT'),)
    if manifest.get('own_grounded_entry'):
        from scripts.scorpion.entrance_data import ENTRY
        actions+=tuple((action,slot)for slot,row in ENTRY.items()for action in row['slots'])
    for action,slot in actions:
        binding_key='SHIELD_JUMP_SQUAT'if manifest.get('own_air_motions')and slot=='JUMP_SQUAT'and action==0x15 else slot
        if manifest.get('own_grounded_entry')and action in(0xE1,0xE3):binding_key=slot+'_LEFT'
        record=rom.block(labels['Character.SCORPION_action_array']+(action-0xDC)*20,20) if action>=0xDC else rom.data[0xA45D8+action*20:0xA45D8+(action+1)*20]
        parameter=struct.unpack_from('>H',record)[0]>>6
        file_id=rom.word(rom.word(own+0x64)+parameter*12)
        payload=bytes(table[file_id].extract('data'))
        if hashlib.sha256(payload).hexdigest()!=manifest['animations'][slot]['sha256']:
            raise ValueError(f'Compiled native Action does not bind exported {slot}')
        bindings[binding_key]=dict(action=hex(action),file_id=hex(file_id),sha256=hashlib.sha256(payload).hexdigest())
        if slot=='DASH_ATTACK':
            # Independent actual common-C0 record/parameter proof, in addition
            # to the new native execution fixture and resource-byte inventory.
            native_record=struct.unpack('>5I',rom.block(0x80128DD8+0xC0*20,20))
            parameter_address=rom.word(own+0x64)+(native_record[0]>>22)*12
            actual_file,moveset,flags=struct.unpack('>3I',rom.block(parameter_address,12))
            expected_files=re.findall(r'constant\s+SCORPION_ANIM_DASH_ATTACK\((?:0x)?([0-9A-Fa-f]+)\)',(folder/'File.asm').read_text())
            expected_moves=[v for k,v in labels.items()if k.endswith('.ScorpionDashData.dash_attack')]
            if len(expected_files)!=1 or actual_file!=int(expected_files[0],16)or actual_file!=file_id:raise ValueError('Actual C0 does not select captured own dash resource')
            if len(expected_moves)!=1 or moveset!=expected_moves[0]or flags!=0x40000001:raise ValueError('Actual C0 dash moveset/TransN/own flags differ')
            if native_record[1:]!=(0x800D94C4,0,0x800D8C14,0x800DDF44):raise ValueError('Dash replaced preserved native callbacks/physics/map')
            bindings[slot].update(parameter_index=native_record[0]>>22,moveset_pointer=hex(moveset),native_flags=hex(flags),preserved_native_callbacks=[hex(v)for v in native_record[1:]])
        if manifest.get('own_major_motions')and slot in MOTIONS:
            native_record=struct.unpack('>5I',rom.block(0x80128DD8+action*20,20));address=rom.word(own+0x64)+(native_record[0]>>22)*12;actual_file,moveset,flags=struct.unpack('>3I',rom.block(address,12));expected=re.findall(r'constant\s+SCORPION_ANIM_'+slot+r'\((?:0x)?([0-9A-Fa-f]+)\)',(folder/'File.asm').read_text())
            if len(expected)!=1 or actual_file!=int(expected[0],16)or actual_file!=file_id or flags!=1 or moveset!=motion_offsets[slot]:raise ValueError('Actual movement resource/ordinary flags/original event offset differs: '+slot)
            if list(native_record[1:])!=motion_author['captured_native_baseline']['entries'][slot]['callbacks']:raise ValueError('Movement replaced native callbacks/physics/map: '+slot)
            bindings[slot].update(parameter_index=native_record[0]>>22,moveset_pointer=hex(moveset),native_flags=hex(flags),preserved_native_callbacks=[hex(v)for v in native_record[1:]])
        if manifest.get('own_air_motions')and slot in AIR_MOTIONS:
            native_record=struct.unpack('>5I',rom.block(0x80128DD8+action*20,20));address=rom.word(own+0x64)+(native_record[0]>>22)*12;actual_file,moveset,flags=struct.unpack('>3I',rom.block(address,12));expected=re.findall(r'constant\s+SCORPION_ANIM_'+slot+r'\((?:0x)?([0-9A-Fa-f]+)\)',(folder/'File.asm').read_text());reference=air_reference[action]
            if len(expected)!=1 or actual_file!=int(expected[0],16)or actual_file!=file_id or flags!=AIR_MOTIONS[slot]['flags']or moveset!=reference['moveset']or native_record[0]>>22!=reference['motion_index']or list(native_record[1:])!=reference['callbacks']:raise ValueError('Actual air mixed/ordinary file/flags/original events/callbacks differ: '+binding_key)
            bindings[binding_key].update(parameter_index=native_record[0]>>22,moveset_pointer=hex(moveset),native_flags=hex(flags),resource_slot=slot,preserved_native_callbacks=[hex(v)for v in native_record[1:]])
        if slot=='TAUNT':
            native_record=struct.unpack('>5I',rom.block(0x80128DD8+0xBD*20,20));address=rom.word(own+0x64)+(native_record[0]>>22)*12;actual_file,moveset,flags=struct.unpack('>3I',rom.block(address,12));expected=re.findall(r'constant\s+SCORPION_ANIM_TAUNT\((?:0x)?([0-9A-Fa-f]+)\)',(folder/'File.asm').read_text());commands=[v for k,v in labels.items()if k.endswith('.ScorpionTaunt.taunt')]
            if len(expected)!=1 or actual_file!=int(expected[0],16)or actual_file!=file_id or native_record[0]>>22!=0xA4 or flags!=1:raise ValueError('Actual TauntBD own file/parameter/flags differ')
            if len(commands)!=1 or moveset!=commands[0]or native_record[1:]!=(0x800D94C4,0x8014E6A0,0x800D8BB4,0x800DDEE8):raise ValueError('Taunt replaced native callbacks/physics/map or owned event pointer')
            if not 0x80400000<=moveset<moveset+24<=heap:raise ValueError('Owned taunt event stream is outside actual boot residency')
            events=struct.unpack('>6I',rom.block(moveset,24))
            if events!=(0xBC000003,0x0800000C,0x44000609,0x0800003C,0x58000001,0):raise ValueError('Taunt authentic VOICE12/flag60 stream differs')
            bindings[slot].update(parameter_index=0xA4,moveset_pointer=hex(moveset),native_flags=hex(flags),preserved_native_callbacks=[hex(v)for v in native_record[1:]],actual_command_words=[hex(v)for v in events])
        if manifest.get('own_grounded_entry')and slot in ENTRY:
            native_record=struct.unpack('>5I',record);address=rom.word(own+0x64)+parameter*12;actual_file,moveset,flags=struct.unpack('>3I',rom.block(address,12));event='start_moves'if slot=='ENTRY_START'else'end_moves';events=[v for k,v in labels.items()if k.endswith('.ScorpionEntrance.'+event)];expected=re.findall(r'constant\s+SCORPION_ANIM_'+slot+r'\((?:0x)?([0-9A-Fa-f]+)\)',(folder/'File.asm').read_text(encoding='utf-8'))
            callbacks=(0x8013DF7C if slot=='ENTRY_START'else 0x8013DA94,0,0x8013DB2C,0x800DE348)
            if len(events)!=1 or len(expected)!=1 or actual_file!=int(expected[0],16)or actual_file!=file_id or moveset!=events[0]or flags!=0x40000001 or parameter!=0xC7+action-0xE0 or native_record[1:]!=callbacks:raise ValueError('Actual owned entry File/flags/quiet events/native callbacks differ: '+binding_key)
            expected_words=(0x08000001,0x5C000001,0)if slot=='ENTRY_START'else(0,)
            if not 0x80400000<=moveset<moveset+len(expected_words)*4<=heap or tuple(rom.word(moveset+i*4)for i in range(len(expected_words)))!=expected_words:raise ValueError('Actual owned quiet entry stream/residency differs')
            bindings[binding_key].update(parameter_index=parameter,native_flags=hex(flags),moveset_pointer=hex(moveset),preserved_native_callbacks=[hex(v)for v in native_record[1:]],resource_slot=slot,entrance_row=True)
    menu_bindings={};menu_roles=set()
    if manifest.get('own_menu_presentation'):
        from scripts.scorpion.menu_data import MENU
        from scripts.scorpion.motion_contract import json_record
        proof=json.loads((package/'menu-source.json').read_text(encoding='utf-8'));native=json_record(proof,'native_menu');old_rows={r['slot']:r for r in native['actual_menu_rows']};array=rom.word(own+0x68);count=rom.word(rom.word(own+0x70))
        if count!=15:raise ValueError('Actual menu row allocation changed; slotF is not allocated')
        role={0:'IDLE',**{i:s for s,row in MENU.items()for i in row['slots']}};quiet=[v for k,v in labels.items()if k.endswith('.ScorpionMenuData.quiet')]
        if len(quiet)!=1 or not 0x80400000<=quiet[0]<quiet[0]+4<=heap or rom.word(quiet[0])!=0:raise ValueError('Owned quiet menu END is absent/outside actual boot residency')
        definitions={n:int(v,16)for n,v in re.findall(r'constant\s+(SCORPION_ANIM_\w+)\((?:0x)?([0-9A-Fa-f]+)\)',(folder/'File.asm').read_text(encoding='utf-8'))}
        for index in range(15):
            file,event,flags=struct.unpack('>3I',rom.block(array+index*12,12))
            if index>=6:
                if dict(slot=index,file=file,event=event,flags=flags)!=old_rows[index]:raise ValueError('One of nine protected native menu rows changed: '+str(index))
                continue
            slot=role[index];payload=bytes(table[file].extract('data'));expected=manifest['animations'][slot]['sha256']
            if file!=definitions['SCORPION_ANIM_'+slot]or event!=quiet[0]or flags!=1 or hashlib.sha256(payload).hexdigest()!=expected:raise ValueError('Actual menu own file/quiet stream/ordinary flags differ: '+str(index))
            menu_bindings[str(index)]=dict(status=hex(0x10000+index),resource_slot=slot,file_id=hex(file),sha256=expected,event_pointer=hex(event),actual_command_words=['0x0'],native_flags='0x1');menu_roles.add(slot)
        if menu_bindings['3']|{'status':hex(0x10004)}!=menu_bindings['4']:raise ValueError('Actual selected3/4 resource/event alias differs')
    expected_binding_keys=(set(slots_for_manifest(manifest))-menu_roles)|({'IDLE'}if menu_roles else set())|({'SHIELD_JUMP_SQUAT'}if manifest.get('own_air_motions')else set())
    if manifest.get('own_grounded_entry'):
        expected_binding_keys|={'ENTRY_START_LEFT','ENTRY_END_LEFT'};begin=[v for k,v in labels.items()if k.endswith('.ScorpionEntrance.begin_')];fighter=int(capture['fighter_id'],16)
        if len(begin)!=1 or rom.word(labels['Character.entry_script.table']+fighter*4)!=begin[0]or tuple(rom.word(labels['Character.entry_action.table']+fighter*8+i*4)for i in range(2))!=(0xE0,0xE1):raise ValueError('Actual entry script/action table ownership differs')
    if captured_inputs and set(bindings)!=expected_binding_keys:raise ValueError('Compiled binding audit does not cover every owned clip/native alias')
    exact_resources={}
    if captured_inputs:
        definitions={name:int(value,16) for name,value in re.findall(r'constant\s+(SCORPION_\w+)\((?:0x)?([0-9A-Fa-f]+)\)',(folder/'File.asm').read_text())}
        expected={'SCORPION_MAIN':'main.bin','SCORPION_CHARACTER':'character.bin',**{'SCORPION_ANIM_'+slot:f'animations/{slot}.bin' for slot in slots_for_manifest(manifest)}}
        if set(definitions)!=set(expected):raise ValueError('Incomplete/unexpected captured Scorpion resource inventory')
        for name,relative in expected.items():
            resource=bytes(table[definitions[name]].extract('data'));processed=folder/'package'/relative
            if not processed.is_file() or resource!=processed.read_bytes():raise ValueError('Full processed resource bytes differ: '+name)
            exact_resources[name]=dict(file_id=definitions[name],bytes=len(resource),sha256=hashlib.sha256(resource).hexdigest())
    else:
        # Historical pre-capture sets only supplied unprocessed geometry.
        model=bytes(table[rom.word(own+0xC)].extract('data'));source=(package/'character.bin').read_bytes();profile=json.loads((package/'profile.json').read_text())
        if len(model)!=len(source):raise ValueError('Compiled body size differs')
        masked=bytearray(model);expected=bytearray(source)
        for field in chain(source,profile['donor']['character']['resource_head']):masked[field:field+4]=expected[field:field+4]=bytes(4)
        if masked!=expected:raise ValueError('Historical compiled body differs outside exact dependency relocation fields')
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
        fighter_id=capture['fighter_id'],boot=boot,compiled_action_bindings=bindings,compiled_menu_bindings=menu_bindings,compiled_entrance_bindings={n:r for n,r in bindings.items()if r.get('entrance_row')},
        resident_labels=len(resident),resident_min=hex(min(resident.values())),resident_max=hex(max(resident.values())),
        exact_captured_resources=exact_resources,captured_resource_count=len(exact_resources),captured_inputs_used=captured_inputs,
        historical_model_external_relocations_only=not captured_inputs,canonical_input_delay=True,
        voice=dict(aifc_sha256=hashlib.sha256(audio).hexdigest(),rate=rate,samples=len(samples),
            seconds=len(samples)/rate,peak=max(map(abs,samples)),exact_sample_payload_rom_offset=hex(offset)),
        live_gameplay_verified=False)
    destination=Path(output)if output else folder/'native-audit.json'
    destination.write_text(json.dumps(report,indent=2)+'\n')
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,help='Explicit separate receipt to retain earlier audit evidence')
    args=p.parse_args();print(json.dumps(audit(args.capture,args.output),indent=2))
