"""Read-only next A-group metadata from the qualified photographic63 capture.

No MIPS/Blender, source save, export, bindings or package edits. Existing jabs
and box-out remain owned; historical jab/reset scouts are context only.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import traceback

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts/ssb64_model')]
from tests.blitz_mips import CompiledRom,symbols
from SSB import N64,SSBtbl
import model_files as MF
import figatree as FT
from scripts.rodman import visual_contract as V

QUALIFICATION='591fb47a13e12d0608ca34c6db33c5a6752c20627d8773a9e569d2c7e914fe75'
ROM='8a1d928733cfdf2f65691957f6561209593c2347dfff992bd138678feea1e6b4'
SYMBOLS='20b43c8904cfa0e688953ef544cbc9b0971f61b75f093f87821ff243fa69b5ba'
SLOTS={'CROUCH_DOWN':0x1C,'CROUCH_WAIT':0x1D,'CROUCH_UP':0x1E,'JAB_1':0xBE,'JAB_2':0xBF,
       'FTILT_HIGH':0xC1,'FTILT_MID_HIGH':0xC2,'FTILT':0xC3,'FTILT_MID_LOW':0xC4,'FTILT_LOW':0xC5,'UP_TILT':0xC7,'DOWN_TILT':0xC9,'JAB_3':0xDC}


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_bytes())


def main():
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();capture,out=a.capture.resolve(),a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(pass_all=False,CPU_executed=False,Blender_executed=False,canonical_changed=False,source_saved=False,rows=[])
    def save():(out/'regular-A-contract.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        qualification=read(capture/'visual-qualification.json');build=read(capture/'build.json');package=ROOT/'extra_characters/Rodman'
        proof,manifest=V.guard(package);before=V.inventory(package)
        if sha(capture/'visual-qualification.json')!=QUALIFICATION or not qualification['all_gates_passed']or (qualification['unique_checks'],qualification['source_Actions'],qualification['native_clips'],qualification['actual_resources'])!=(34,21,12,15):raise ValueError('Actual photographed63/34/21/12/15 qualification required')
        if before!=qualification['raw_captured_inputs']or before!=build['source63_RAW']or before!=V.inventory(capture/'source-inputs'):raise ValueError('Complete current/captured63 RAW must match actual qualified subject')
        if (sha(build['rom']),sha(build['symbols']))!=(ROM,SYMBOLS)or qualification['rom_sha256']!=ROM:raise ValueError('Exact actual081437 ROM/symbols required')
        rom=CompiledRom(build['rom']);labels=symbols(build['symbols']);character=labels['Character.RODMAN_character_struct'];own=rom.fighter_id(character)
        if own!=int(build['fighter_id'],16)or own!=int(qualification['fighter_id'],16):raise ValueError('Own actual printed/native fighter identity differs')
        parameter=rom.word(character+0x64);array=labels['Character.RODMAN_action_array'];table=SSBtbl.fromROM(N64(rom.data))
        motion_id=rom.word(character+4);motion=bytes(table[motion_id].extract('data'));profile=read(package/'profile.json')
        fighter=MF.load(package/'main.bin',package/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head'])
        for slot,action in SLOTS.items():
            address=0x80128DD8+action*20 if action<0xDC else array+(action-0xDC)*20
            words=struct.unpack('>5I',rom.block(address,20));index=words[0]>>22;file,event,flags=struct.unpack('>3I',rom.block(parameter+index*12,12))
            entry=table[file];data=bytes(entry.extract('data'));decoded=FT.load(fighter,data,entry.tbl,flags)
            if event==0x80000000:commands=b'';kind='NULL'
            elif event<len(motion):commands=motion[event:event+160];kind='actual original motion-resource offset'
            else:commands=rom.block(event,160);kind='actual resident pointer'
            result['rows'].append(dict(slot=slot,action=action,actual_row=hex(address),native_word0=words[0],staling_id=(words[0]>>16)&63,index=index,actual_File=file,
                events=event,event_kind=kind,event_prefix_hex=commands.hex(),flags=flags,native_duration=decoded['frames']-1,loop=decoded['loop'],entries=decoded['entries'],native_joint_order=FT.joint_order(fighter,flags),
                native_callbacks=list(words[1:]),callback_first96_hex={role:rom.block(pointer,96).hex()if pointer else None for role,pointer in zip(('main','interrupt','physics','map'),words[1:])},
                native_binary_sha256=hashlib.sha256(data).hexdigest(),already_owned=slot.startswith('JAB_'),source_pose_or_gameplay_accepted=False))
        rows={r['slot']:r for r in result['rows']}
        if any(rows[s]['native_duration']!=30 or rows[s]['flags']!=0 or rows[s]['loop']for s in ('FTILT_HIGH','FTILT_MID_HIGH','FTILT','FTILT_MID_LOW','FTILT_LOW'))or rows['UP_TILT']['native_duration']!=40 or rows['UP_TILT']['flags']!=0:raise ValueError('Revisit actual own forward/up clocks/ordinary contract before proposing source takes')
        for slot in ('JAB_1','JAB_2','JAB_3'):
            if rows[slot]['native_binary_sha256']!=sha(package/'animations'/(slot+'.bin')):raise ValueError('Do not replace/reclassify already-owned current jabs')
        selectors={name:dict(value=rom.word(labels['Character.'+name+'.table']+own*4),actual_table=hex(labels['Character.'+name+'.table']+own*4))for name in ('jab_3','rapid_jab','jab_3_timer','jab_3_action')}
        author=json.loads(proof['author_RAW']);bindings=read(package/'animation_sources.json')['bindings']
        historical=ROOT/'artifacts/rodman/kit-20261127/native-jab-reset-v6/native-jab-contract-union.json'
        result.update(pass_all=True,qualified63_receipt_sha256=QUALIFICATION,rom_sha256=ROM,symbols_sha256=SYMBOLS,fighter_id=hex(own),source_sha256=V.SOURCE,
            all63_RAW=before,all21_reference_Actions=author['all_source_Actions'],all12_native_clips={s:dict(action=v['action'],loop=v['loop'],sha256=sha(package/'animations'/(s+'.bin')))for s,v in bindings.items()},
            native_selectors=selectors,existing_jabs_and_boxout_preserved=True,existing_rapid_disabled_contract_unchanged=True,
            historical_jab_reset_scout=dict(path=str(historical),sha256=sha(historical),scope='Historical inherited dispatch/reset context only; qualification authority is current photographic63 receipt591fb47a'),
            prospective_source_group=dict(new_take_count=4,total_source_Actions_if_saved=25,aliases={'FTILT_HIGH':[0xC1,0xC2],'FTILT':[0xC3],'FTILT_LOW':[0xC4,0xC5],'UP_TILT':[0xC7]},
                corrected_current_Idle_join=True,DownTilt_deferred_until_measured_owned_crouch_endpoint=True,original_basketball_melee_not_extracted_game_motion=True,
                new_held_ball_or_projectile=False,new_special_input_or_armor=False),
            original_prop_display_code=dict(basketball_runtime_sha256=sha(package/'RodmanBasketball.asm'),kit_runtime_sha256=sha(package/'RodmanKit.asm'),policy='Existing held ball remains confined to original pass/dunk/box-out actions; new tilt source studies are actor-only'),
            helper_sha256=sha(__file__),source_foot_anatomy_guides_and_strict_geometry_full_movies_still_pending=True)
        if V.inventory(package)!=before:raise ValueError('Read-only own A metadata inspection changed package')
        save();print(json.dumps(dict(pass_all=True,rows=len(result['rows']),current_physical_files=63,new_source_takes_proposed=4,CPU_executed=False)))
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
