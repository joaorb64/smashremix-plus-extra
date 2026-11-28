"""Audit captured ice-shot routes, resident resources and native boot checks."""
import argparse
import hashlib
import json
import re
from pathlib import Path
import struct
import sys
import traceback
import yaml

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from SSB import N64,SSBtbl
from scripts.blitz.boot_check import audit
from scripts.blitz_humanoid.profile import chain
from tests.blitz_mips import CompiledRom,symbols
from smashremix_extra.character import hud_icons


def sha(data):return hashlib.sha256(data).hexdigest()


def expected_body_with_hud(package):
    """Reproduce the appender's exact stock transform from package inputs.

    Never derive expected bytes from the ROM or mask mutable HUD regions.
    Native diffuse payloads are checked independently after this full match.
    """
    config=yaml.safe_load((package/'config.yaml').read_text(encoding='utf-8'))
    source=(package/'character.bin').read_bytes();body=bytearray(source)
    main=(package/'main.bin').read_bytes();offsets=config['offsets']
    icons=hud_icons.HudIcons(main,int(offsets['main'][0],16),int(offsets['main'][1],16),
        (package/'main_reqlist.txt').read_text(encoding='utf-8').splitlines(keepends=True))
    report=dict(raw_export_bytes=len(source),raw_export_sha256=sha(source),
        helper_sha256=sha(Path(hud_icons.__file__).read_bytes()),hud_layout_valid=icons.ok)
    if not icons.ok:
        report.update(skipped_reason=icons.reason,added_bytes=0,processed_bytes=len(body),processed_sha256=sha(body))
        return bytes(body),report
    if any((package/name).is_file() for name in ('series_logo.obj','series_logo.gltf','series_logo.glb','series_logo.bin')):
        raise ValueError('New series-logo input needs an explicit expected HUD render audit')
    hud=package/'hud.png'
    if hud.is_file():hud_icons.replace_emblem(icons,body,int(offsets['character'][0],16),str(hud))
    count=config.get('num_costumes',8);paths=hud_icons.stock_icon_paths(str(package),count)
    palettes=hud_icons.replace_stock_icon(icons,body,int(offsets['character'][0],16),paths) if paths else None
    luts=icons.luts;array=None
    if palettes is not None or count>len(luts):
        array,luts=hud_icons.build_palette_array(icons,body,int(offsets['character'][0],16),count,palettes)
    fixed=hud_icons.fix_transparent_colors(body,luts)
    report.update(costumes=count,palette_array_offset=array,palette_offsets=luts,
        input_stock_icons={str(Path(path).name):sha(Path(path).read_bytes()) for path in paths or []},
        transparent_entries_fixed=fixed,added_bytes=len(body)-len(source),
        processed_bytes=len(body),processed_sha256=sha(body))
    return bytes(body),report


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--capture',type=Path,required=True)
    args=parser.parse_args();capture=args.capture.resolve();package=capture/'source-inputs'
    if not package.is_dir():package=ROOT/'extra_characters/SubZero' # historical capture format
    build=json.loads((capture/'build.json').read_text(encoding='utf-8-sig'))
    if build.get('source_manifest_sha256') and sha((package/'export-manifest.json').read_bytes())!=build['source_manifest_sha256']:raise ValueError('Captured source manifest changed')
    rom_path=capture/'ssb64asm_extra.z64';symbols_path=capture/'logfile.log'
    report=audit(rom_path,symbols_path)
    if report['rom_sha256'].lower()!=build['rom_sha256'].lower():raise ValueError('Captured ROM hash changed')
    if build.get('symbols_sha256') and report['symbols_sha256'].lower()!=build['symbols_sha256'].lower():raise ValueError('Captured symbols hash changed')
    rom=CompiledRom(rom_path);labels=symbols(symbols_path);table=SSBtbl.fromROM(N64(rom.data))
    files=[rom.word(labels['Character.SUBZERO_character_struct']+i*4) for i in range(9)]
    manifest=json.loads((package/'export-manifest.json').read_text())
    if manifest.get('own_original_menus'):
        from scripts.subzero.menu_contract import outer_guard as menu_guard
        menu_guard(package)
    processed=[]
    if (capture/'package').is_dir():
        definitions=capture/'File.asm'
        if sha(definitions.read_bytes())!=build['file_definitions_sha256']:raise ValueError('Captured File definitions changed')
        ids={name.upper():int(value,16)for name,value in re.findall(r'constant\s+(SUBZERO_[A-Za-z0-9_]+)\(0x([0-9A-Fa-f]+)\)',definitions.read_text())}
        expected={'SUBZERO_MAIN':'main.bin','SUBZERO_CHARACTER':'character.bin','SUBZERO_FILE_ICE_SHOT':'ice_shot.bin',
            **{'SUBZERO_ANIM_'+slot:'animations/'+slot+'.bin'for slot in manifest['animations']}}
        if set(ids)!=set(expected):raise ValueError('Captured owned File set differs: '+str(set(ids)^set(expected)))
        for name,path in expected.items():
            actual=bytes(table[ids[name]].extract('data'));reference=(capture/'package'/path).read_bytes()
            if actual!=reference:raise ValueError('Actual injected resource differs from captured processed package: '+name)
            processed.append(dict(name=name,file_id=hex(ids[name]),bytes=len(actual),sha256=sha(actual)))
    if sha((package/'subzero.blend').read_bytes())!=manifest['source_blend_sha256']:raise ValueError('Source/export mismatch')
    body=bytes(table[files[3]].extract('data'));expected_body,hud_report=expected_body_with_hud(package)
    if len(body)!=len(expected_body):raise ValueError('Captured body byte length differs from actual exported mesh')
    profile=json.loads((package/'profile.json').read_text())
    masked=bytearray(body);expected_masked=bytearray(expected_body)
    for field in chain(expected_body,profile['donor']['character']['resource_head']):
        masked[field:field+4]=expected_masked[field:field+4]=bytes(4)
    if masked!=expected_masked:raise ValueError('Captured body differs outside native dependency relocation words')
    textures=manifest['model'].get('textures',[])
    for texture in textures:
        payload=body[texture['offset']:texture['offset']+texture['bytes']]
        if len(payload)!=texture['bytes'] or sha(payload)!=texture['sha256']:
            raise ValueError('Captured diffuse texture differs from matched export')
    # Native file_6 is the sixth entry in the one-based naming convention.
    projectile=bytes(table[files[5]].extract('data'))
    if processed and files[5]!=ids['SUBZERO_FILE_ICE_SHOT']:raise ValueError('Native file_6 slot differs from exact captured custom-file resource')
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
    if manifest.get('own_specials'):
        for action,slot in ((0xE6,'SLIDE_GROUND'),(0xE7,'SLIDE_AIR_WHIFF'),(0xEB,'USP_GROUND'),(0xEE,'USP_AIR'),(0x3A,'FALL_SPECIAL'),(0x3B,'LANDING_SPECIAL')):
            row=(0x80128DD8+action*20)if action<0xDC else labels['Character.SUBZERO_action_array']+(action-0xDC)*20
            if action>=0xDC and [rom.word(row+i*4)for i in range(1,5)]!=[labels['SubZeroSpecials.main_'],0,labels['SubZeroSpecials.physics_'],labels['SubZeroSpecials.map_']]:raise ValueError('Compiled physical-special callbacks differ')
            params=labels['Character.SUBZERO_param_array']+(rom.word(row)>>22)*12
            file_id,commands,flags=[rom.word(params+i*4)for i in range(3)]
            payload=bytes(table[file_id].extract('data'))
            if sha(payload)!=manifest['files']['animations/'+slot+'.bin']['sha256']or commands!=labels['SubZeroSpecialData.'+slot.lower()]or flags!=1:raise ValueError('Compiled owned physical-special source/commands differ: '+slot)
            routes[slot]=dict(action=hex(action),file_id=hex(file_id),sha256=sha(payload),command_pointer=hex(commands))
    if manifest.get('own_attacks'):
        params=labels['Character.SUBZERO_param_array']+(rom.word(0x80128DD8+0xA*20)>>22)*12
        idle,commands,flags=[rom.word(params+i*4)for i in range(3)]
        payload=bytes(table[idle].extract('data'))
        if sha(payload)!=manifest['files']['animations/IDLE.bin']['sha256']or flags!=1:raise ValueError('Compiled preserved owned idle differs')
        routes['IDLE']=dict(action='0xa',file_id=hex(idle),sha256=sha(payload),command_pointer=hex(commands))
        for action,slot in ((0xBE,'JAB_1'),(0xBF,'JAB_2'),(0xC1,'FTILT_HIGH'),(0xC2,'FTILT_HIGH'),(0xC3,'FTILT'),(0xC4,'FTILT_LOW'),(0xC5,'FTILT_LOW'),(0xC7,'UTILT'),(0xC9,'DTILT')):
            row=0x80128DD8+action*20;params=labels['Character.SUBZERO_param_array']+(rom.word(row)>>22)*12
            file_id,commands,flags=[rom.word(params+i*4)for i in range(3)];payload=bytes(table[file_id].extract('data'))
            if sha(payload)!=manifest['files']['animations/'+slot+'.bin']['sha256']or commands!=labels['SubZeroAttacksData.'+slot.lower()]or flags!=1:raise ValueError('Compiled owned A source/commands differ: '+slot)
            routes['A_'+hex(action)]=dict(action=hex(action),slot=slot,file_id=hex(file_id),sha256=sha(payload),command_pointer=hex(commands))
    if manifest.get('own_combat'):
        from scripts.subzero.combat_data import AERIALS
        combat_routes={0xCA:'FSMASH_HIGH',0xCB:'FSMASH_HIGH',0xCC:'FSMASH',0xCD:'FSMASH_LOW',0xCE:'FSMASH_LOW',0xCF:'USMASH',0xD0:'DSMASH',
            **dict(zip(range(0xD1,0xD6),AERIALS)),**dict(zip(range(0xD6,0xDB),('LANDING_'+s for s in AERIALS)))}
        for action,slot in combat_routes.items():
            params=labels['Character.SUBZERO_param_array']+(rom.word(0x80128DD8+action*20)>>22)*12
            file_id,commands,flags=[rom.word(params+i*4)for i in range(3)];payload=bytes(table[file_id].extract('data'))
            if sha(payload)!=manifest['files']['animations/'+slot+'.bin']['sha256']or commands!=labels['SubZeroCombatData.'+slot.lower()]or flags!=1:raise ValueError('Compiled owned combat source/commands differ: '+slot)
            routes['COMBAT_'+hex(action)]=dict(action=hex(action),slot=slot,file_id=hex(file_id),sha256=sha(payload),command_pointer=hex(commands))
    if manifest.get('own_grabs'):
        from scripts.subzero.grab_data import ACTIONS
        for action,slot in ACTIONS.items():
            params=labels['Character.SUBZERO_param_array']+(rom.word(0x80128DD8+action*20)>>22)*12
            file_id,commands,flags=[rom.word(params+i*4)for i in range(3)];payload=bytes(table[file_id].extract('data'))
            if sha(payload)!=manifest['files']['animations/'+slot+'.bin']['sha256']or commands!=labels['SubZeroGrabsData.'+slot.lower()]or flags!=0x10000001:raise ValueError('Compiled owned native grab source/commands/hidden29 differ: '+slot)
            routes['GRAB_'+hex(action)]=dict(action=hex(action),slot=slot,file_id=hex(file_id),sha256=sha(payload),command_pointer=hex(commands),flags=hex(flags))
        if rom.word(0x80128DD8+0xA8*20)>>22!=0x3FE:raise ValueError('Native held-wait sentinel replaced')
        if rom.word(labels['Character.on_action_changed.table']+rom.fighter_id(labels['Character.SUBZERO_character_struct'])*4)!=labels['SubZeroGrabs.on_action_changed_']:raise ValueError('Owned native grab hook missing')
    if manifest.get('own_dash'):
        action=0x80128DD8+0xC0*20;params=labels['Character.SUBZERO_param_array']+(rom.word(action)>>22)*12
        file_id,commands,flags=[rom.word(params+i*4)for i in range(3)];payload=bytes(table[file_id].extract('data'))
        if sha(payload)!=manifest['files']['animations/DASH_ATTACK.bin']['sha256']or commands!=labels['SubZeroDashData.dash_attack']or flags!=0x40000001:raise ValueError('Compiled own dash source/commands/hiddenTransN differ')
        if [rom.word(action+i*4)for i in range(1,5)]!=manifest['dash_authoring']['native_reference']['callbacks']:raise ValueError('Dash changed native C0 callbacks')
        routes['DASH_ATTACK']=dict(action='0xc0',slot='DASH_ATTACK',file_id=hex(file_id),sha256=sha(payload),command_pointer=hex(commands),flags=hex(flags))
    if manifest.get('own_motions'):
        mainmotion=bytes(table[rom.word(labels['Character.SUBZERO_character_struct']+4)].extract('data'))
        for slot,tuning in manifest['motion_authoring']['motion_tuning'].items():
            action=0x80128DD8+tuning['action']*20
            params=labels['Character.SUBZERO_param_array']+(rom.word(action)>>22)*12
            file_id,commands,flags=[rom.word(params+i*4)for i in range(3)]
            payload=bytes(table[file_id].extract('data'))
            if file_id!=ids['SUBZERO_ANIM_'+slot]or sha(payload)!=manifest['files']['animations/'+slot+'.bin']['sha256']or commands!=tuning['command']or flags!=1:
                raise ValueError('Compiled own ground motion resource/retained commands/ordinary flags differ: '+slot)
            if [rom.word(action+i*4)for i in range(1,5)]!=tuning['callbacks']:
                raise ValueError('Ground motion changed native callback/physics/input routes: '+slot)
            preview=bytes.fromhex(tuning['command_preview_hex'])
            if mainmotion[commands:commands+len(preview)]!=preview:
                raise ValueError('Retained native movement/footstep/Turn command bytes differ: '+slot)
            routes['GROUND_'+slot]=dict(action=hex(tuning['action']),slot=slot,file_id=hex(file_id),sha256=sha(payload),command_pointer=hex(commands),flags=hex(flags))
    if manifest.get('own_air_motions'):
        from scripts.subzero.air_stage import outer_guard,record_json
        from scripts.subzero.air_data import SLOTS
        from scripts.subzero.air_layout import split_body
        proof,prior=outer_guard(package)
        author,reference=record_json(proof,'authoring'),record_json(proof,'reference')
        mainmotion=bytes(table[rom.word(labels['Character.SUBZERO_character_struct']+4)].extract('data'))
        added=0
        for slot in SLOTS:
            tuning=author['motion_tuning'][slot]
            for action_id in tuning['native_actions']:
                original=reference['routes']['SHIELD_JUMP_SQUAT']if action_id==0x15 else reference['routes'][slot]
                action=0x80128DD8+action_id*20
                index=rom.word(action)>>22
                params=labels['Character.SUBZERO_param_array']+index*12
                file_id,commands,flags=[rom.word(params+i*4)for i in range(3)]
                payload=bytes(table[file_id].extract('data'))
                if (index,commands,flags)!=(original['index'],original['command'],original['flags']|1)or file_id!=ids['SUBZERO_ANIM_'+slot]or sha(payload)!=manifest['files']['animations/'+slot+'.bin']['sha256']:
                    raise ValueError('Compiled own air resource/retained commands/mixed-root flags differ: '+slot)
                if [rom.word(action+i*4)for i in range(1,5)]!=original['callbacks']:
                    raise ValueError('Air motion changed native callback/physics/input routes: '+slot)
                # Original commands include phase flags, actual model-part and
                # sound events. Compare their captured bytes, never suppress them.
                preview_hex=original['original_command_preview_hex']
                if preview_hex is None:
                    if commands!=0x80000000:raise ValueError('Measured native no-command sentinel differs: '+slot)
                else:
                    preview=bytes.fromhex(preview_hex)
                    if mainmotion[commands:commands+len(preview)]!=preview:
                        raise ValueError('Retained native air event bytes differ: '+slot)
                split_body(slot,payload,bytes.fromhex(proof['strict_body_hex'][slot]),reference)
                routes['AIR_'+hex(action_id)]=dict(action=hex(action_id),slot=slot,file_id=hex(file_id),sha256=sha(payload),command_pointer=hex(commands),flags=hex(flags),original_native_callbacks_and_commands_verified=True,opaque_root_span_and_mixed_tree_verified=True)
                added+=1
        if added!=11 or len(routes)!=58 or len(processed)!=(62 if manifest.get('own_original_menus')else 57 if manifest.get('own_taunt')else 56):
            raise ValueError('Actual complete air/old resource-binding inventory differs')
    if manifest.get('own_taunt'):
        from scripts.subzero.taunt_stage import outer_guard as taunt_guard
        from scripts.subzero.taunt_data import WORDS,NATIVE
        taunt_guard(package)
        action=0x80128DD8+0xBD*20;index=rom.word(action)>>22
        params=labels['Character.SUBZERO_param_array']+index*12
        file_id,commands,flags=[rom.word(params+i*4)for i in range(3)]
        payload=bytes(table[file_id].extract('data'))
        if (index,file_id,commands,flags)!=(0xA4,ids['SUBZERO_ANIM_TAUNT'],labels['SubZeroTauntData.taunt'],1)or sha(payload)!=NATIVE or payload!=(package/'animations/TAUNT.bin').read_bytes():
            raise ValueError('Actual compiled quiet TAUNT File/commands/flags/source differs')
        if [rom.word(action+i*4)for i in range(1,5)]!=[0x800D94C4,0x8014E6A0,0x800D8BB4,0x800DDEE8]or[rom.word(commands+i*4)for i in range(4)]!=list(WORDS):
            raise ValueError('Quiet TAUNT changed native callbacks or retained donor voice/model-part events')
        routes['TAUNT']=dict(action='0xbd',slot='TAUNT',file_id=hex(file_id),sha256=sha(payload),command_pointer=hex(commands),flags=hex(flags),quiet_four_words_verified=True,original_native_callbacks_verified=True)
        if len(routes)!=59 or len(processed)!=(62 if manifest.get('own_original_menus')else 57):
            raise ValueError('Actual complete quiet-taunt/old binding-resource inventory differs')
    if manifest.get('own_original_menus'):
        from scripts.subzero.menu_file_contract import verify_current_menu_files
        menus=verify_current_menu_files(capture,rom,labels,table)
        for row in menus['actual_menu_rows'][:6]:
            key='MENU_'+str(row['slot'])
            payload=bytes(table[row['file']].extract('data'))
            routes[key]=dict(menu_slot=row['slot'],file_id=hex(row['file']),command_pointer=hex(row['event']),flags=hex(row['flags']),sha256=sha(payload),actual_fresh_menu_parameter=True)
        if len(routes)!=65 or len(processed)!=62:raise ValueError('Actual59 preserved gameplay bindings plus6 menu rows/62 resources required')
        report['actual_original_menu_parameters']=menus
    for address,name in ((0x800D79F0,'init_fighter_'),(0x80141560,'damage_status_start_'),(0x800E642C,'damage_processed_')):
        if rom.word(address)!=0x08000000|((labels['Freeze.'+name]>>2)&0x3FFFFFF):raise ValueError('Missing real Freeze hook')
    loads=[rom.word(labels['Freeze.load_files_']+offset) for offset in range(0,48,4)]
    freeze_id=next(word&0xFFFF for word in loads if word>>26 in (9,13) and (word>>21&31)==0 and (word>>16&31)==4)
    freeze_texture=bytes(table[freeze_id].extract('data'))
    freeze_reference=capture/'freeze-textures.bin'
    if not freeze_reference.is_file():raise FileNotFoundError('Capture must retain its own Freeze texture bank; shared build is not a verification reference')
    if build.get('freeze_texture_reference_sha256') and sha(freeze_reference.read_bytes())!=build['freeze_texture_reference_sha256']:raise ValueError('Captured Freeze reference changed')
    if freeze_texture!=freeze_reference.read_bytes():raise ValueError('Freeze texture bank absent/different')
    report.update(character='Sub-Zero',fighter_id=build['fighter_id'],signature_ice_shot='implemented_offline_runtime_unverified',processed_owned_resources=processed,
        source_blend_sha256=manifest['source_blend_sha256'],projectile_file_id=hex(files[5]),
        body_geometry_matches_except_dependency_words=True,body_bytes=len(body),
        body_comparison_reference='Full package model with exact package-input HUD/stock processing; only dependency relocation words excluded',
        stock_hud_processing=hud_report,
        native_texture_payload_count=len(textures),native_texture_payload_bytes=sum(item['bytes'] for item in textures),
        compiled_diffuse_payload_hashes_verified=True,
        projectile_sha256=sha(projectile),main_dependency_residency=True,animations=routes,
        freeze_hooks_verified=True,freeze_texture_file_id=hex(freeze_id),freeze_texture_sha256=sha(freeze_texture),
        freeze_texture_reference=str(freeze_reference),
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
