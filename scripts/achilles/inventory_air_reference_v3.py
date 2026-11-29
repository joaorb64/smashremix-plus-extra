"""Read actual qualified Achilles46 ordinary-air resources; execute no native code."""
import argparse
import hashlib
import json
import re
from pathlib import Path
import struct
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts/ssb64_model')]
from SSB import N64,SSBtbl
from tests.blitz_mips import symbols
from scripts.achilles.verify_animation_heap import NativeRom
from scripts.achilles.identity_processing import compare as compare_processed
import model_files as MF
import figatree as FT

PACKAGE=ROOT/'extra_characters/Achilles'
CAPTURE=ROOT/'artifacts/achilles/builds/20261129-051922-939092'
QUALIFICATION=ROOT/'artifacts/achilles/identity-20261128/root-public46-review-v1/qualification.json'
QUALIFICATION_SHA='c919804822442f4f0ad680de7c668d7994db441f7bb07381e38161e247a3a172'
ROUTES={0x14:'AIR_SQUAT',0x15:'SHIELD_AIR_SQUAT',0x16:'AIR_JUMP_F',0x17:'AIR_JUMP_B',
        0x18:'AIR_DOUBLE_JUMP_F',0x19:'AIR_DOUBLE_JUMP_B',0x1A:'AIR_FALL',0x1B:'AIR_FALL_AERIAL',
        0x1F:'AIR_LANDING_LIGHT',0x20:'AIR_LANDING_HEAVY'}


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def need(ok,message):
    if not ok:raise ValueError(message)
def inventory(folder):return{p.relative_to(folder).as_posix():sha(p)for p in sorted(folder.rglob('*'))if p.is_file()}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args()
    out=a.output_dir.resolve();need(not out.exists(),'Preserve every actual static inspection')
    need(sha(QUALIFICATION)==QUALIFICATION_SHA,'Actual root observed public46 qualification required')
    q,build=read(QUALIFICATION),read(CAPTURE/'build.json')
    need(q['offline_qualification_passed']and q['actual_public_parent_exit']==0 and
         (q['unique_checks'],q['data_checks'],q['native_checks'],q['resources'],q['owned_payloads'])==(46,18,28,45,43),
         'Keep actual complete46/45Files/43-payload scope')
    rom_path,symbol_path=Path(q['rom']),CAPTURE/'symbols.log'
    need(sha(rom_path)==q['rom_sha256']==build['rom_sha256']and sha(symbol_path)==q['symbols_sha256']==build['symbols_sha256'],
         'Use own exact immutable ROM/symbols')
    before=inventory(PACKAGE);need(len(before)==86 and inventory(CAPTURE/'source-inputs')==before,'Complete canonical/captured86 required')
    manifest=read(PACKAGE/'source-manifest.json');need(manifest['blend_sha256']==before['achilles.blend']and len(manifest['animations'])==43,
         'Actual current source44/native43 ledger required')
    new_names=set(ROUTES.values())-{'SHIELD_AIR_SQUAT'}
    need(not new_names&set(manifest['animations']),'Do not duplicate already owned ordinary air motions')
    old_roles={'FALL_SPECIAL','LANDING_SPECIAL',*('LANDING_'+x for x in('NAIR','FAIR','BAIR','UAIR','DAIR'))}
    need(old_roles<=set(manifest['animations']),'Existing recovery and five aerial-attack landing clips must remain owned')
    profile=read(PACKAGE/'profile.json');fighter=MF.load(PACKAGE/'main.bin',PACKAGE/'character.bin',
        main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],
        char_int_head=profile['donor']['character']['table_head'])
    rom,labels=NativeRom(rom_path),symbols(symbol_path);actor=labels['Character.ACHILLES_character_struct'];own_id=rom.fighter_id(actor)
    need(hex(own_id).lower()==q['fighter_id'].lower()==build['fighter_id'].lower(),'Discover actual unique fighter kind')
    params=rom.word(actor+0x64);table=SSBtbl.fromROM(N64(rom.data))
    definitions=re.findall(r'constant\s+(ACHILLES_[A-Z0-9_]+)\(0x([0-9A-Fa-f]+)\)',(CAPTURE/'File.asm').read_text())
    ids={name:int(value,16)for name,value in definitions}
    need(len(definitions)==len(ids)==45 and rom.word(actor)==ids['ACHILLES_MAIN']and rom.word(actor+0x0C)==ids['ACHILLES_CHARACTER'],
         'Actual complete45 resource definitions and Main/model selectors required')
    main_entry,model_entry=table[ids['ACHILLES_MAIN']],table[ids['ACHILLES_CHARACTER']]
    processing=compare_processed(PACKAGE,bytes(main_entry.extract('data')),bytes(model_entry.extract('data')),
        [x[0]for x in struct.iter_unpack('>H',main_entry.idx)],
        [x[0]for x in struct.iter_unpack('>H',model_entry.idx)],ids)
    out.mkdir(parents=True);original=out/'original-resources';original.mkdir();rows={}
    for action,role in ROUTES.items():
        words=[rom.word(0x80128DD8+action*20+i*4)for i in range(5)];index=words[0]>>22
        need(index!=0x3FE,'No descriptorless state may be fabricated as a resource')
        file,event,flags=[rom.word(params+index*12+i*4)for i in range(3)];need(file!=0,'Every ordinary air role needs its actual nonzero File')
        entry=table[file];binary=bytes(entry.extract('data'));decoded=FT.load(fighter,binary,entry.tbl,flags)
        array,relocations=FT.pointer_array(binary,entry.tbl);order=FT.joint_order(fighter,flags)
        need(decoded['note']is None and decoded['frames']>1 and len(array)==len(order),'Actual complete parser header/tree required')
        target=original/(role+'.bin');target.write_bytes(binary);hidden=[]
        for joint in(1,2,3):
            if joint not in order:continue
            start=array[order.index(joint)]
            if start is None:hidden.append(dict(engine_joint=joint,null=True));continue
            stop=min([x for x in array if x is not None and x>start]or[len(binary)])
            span=binary[start:stop]
            hidden.append(dict(engine_joint=joint,null=False,slot=order.index(joint),start=start,bytes=len(span),
                               exact_span_hex=span.hex(),exact_span_sha256=hashlib.sha256(span).hexdigest(),native_execution_accepted=False))
        rows[role]=dict(action=action,index=index,actual_record=words,callbacks=words[1:],File=file,event=event,flags=flags,
            sha256=sha(target),bytes=len(binary),internal_head=entry.tbl,external_head=entry.res,
            parser_duration=decoded['frames']-1,parser_loop=decoded['loop'],pointer_count=len(array),native_order=order,
            NULL_slots=[i for i,x in enumerate(array)if x is None],original_hidden_programs=hidden,
            source_or_native_runtime_playback_qualified=False)
    squat=rows['AIR_SQUAT'];shield=rows['SHIELD_AIR_SQUAT']
    need(all(squat[k]==shield[k]for k in('File','sha256','flags','parser_duration','native_order'))and squat['event']!=shield['event'],
         'Actual squat resource shared with shield squat, distinct event rows')
    attr=profile['engine']['attribute_offset'];kneebend=struct.unpack_from('>f',fighter.main,attr+0x34)[0]
    hook=labels['Size.adjust_player_jump_squat_'];size_table=labels['Size.multiplier_table']
    guards={0x8013F308:0x08000000|((hook>>2)&0x3FFFFFF),hook+0x28:0xC4640034,
            hook+0x2C:0x46062100,hook+0x34:0x4612203E,
            0x8013F31C:0x0C04FE20,0x80142DC8:0x3C073F00,
            0x80142DE4:0x24050020,0x80142DF8:0x0C050B51,0x80142DFC:0x3C073F80}
    need(all(rom.word(a)==w for a,w in guards.items()),'Own captured knee/landing constructor word contracts differ')
    need(kneebend==4.,'Own captured kneebend attribute must be measured, not borrowed')
    need(inventory(PACKAGE)==before,'Static inspection changed current86')
    result=dict(schema='achilles-own46-ordinary-air-static-reference-v1',static_completed=True,native_code_executed=False,
        qualification_sha256=QUALIFICATION_SHA,rom_sha256=sha(rom_path),symbols_sha256=sha(symbol_path),fighter_id=own_id,
        canonical86_RAW=before,source44_sha256=before['achilles.blend'],protected43_packets={s:before['animations/'+s+'.bin']for s in manifest['animations']},
        existing_owned_recovery_and_attack_landings=sorted(old_roles),rows=rows,distinct_actual_original_Files=len({r['File']for r in rows.values()}),
        exact_qualified_processed_Main_model_and_ordered_dependencies=processing,
        actual_default_Size=struct.unpack_from('>f',fighter.main,attr)[0],actual_maximum_jumps=struct.unpack_from('>I',fighter.main,attr+0x64)[0],
        actual_kneebend_attribute=4.,actual_landing_requested_speeds=dict(light=1.,heavy=.5),
        actual_Size_kneebend_hook=dict(address=hex(hook),exact56bytes_sha256=hashlib.sha256(rom.block(hook,56)).hexdigest(),
            multiplier_table=hex(size_table),captured_initial_four_multipliers=list(struct.unpack('>4f',rom.block(size_table,16))),
            primary='smashremix/src/Size.asm:681; add1 frame only when match Size multiplier>1; not the model defaultSize field',
            future_runtime_multiplier_and_visible_clock_still_require_actual_native_probe=True),
        own_captured_primary_word_guards={hex(a):hex(w)for a,w in guards.items()},
        private_native_visible_squat_cut_jump_and_landing_game_tick_proof=None,
        original_hidden_XRotN_controls_retained_not_replaced_by_source_body=True,
        new_source_or_package_or_binding=False,helper_sha256=sha(__file__))
    (out/'reference.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps(dict(static_completed=True,rows=len(rows),distinct_Files=result['distinct_actual_original_Files'],kneebend=4.,native_execution=False)))


if __name__=='__main__':main()
