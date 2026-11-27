"""Read-only own captured Rodman Down-B/jab contracts before original authoring.

Native tables/resources are decoded, not executed. Callback byte witnesses,
initializer routes, complete old package inventory and actual rest descriptors
are recorded; new mechanics, source poses and runtime behavior remain unproven.
"""
import argparse,hashlib,json,os,struct,sys,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts/ssb64_model')]
from tests.blitz_mips import CompiledRom,symbols
from SSB import N64,SSBtbl
import model_files as MF
import figatree as FT

PACKAGE=ROOT/'extra_characters/Rodman'
SOURCE='51b0456865d039ae18f7e8780d838feac47f6aa24d0d6b4ed6c2fa318ab58e55'
MANIFEST='bc965ce7551a20c48d5bc5f3ee8b08f89b63fc5ad92313e73a2516996274a120'
ROM='d6202c25223bb254ac59c64475527a85ff6fe835a9943e9137853ab8a7ed5856'
SYMBOLS='b5fcdc8758d060def9195492213d2f3bf0c0c4035a743956c7d2e7e5e826d859'
SLOTS={'JAB_1':0xBE,'JAB_2':0xBF,'JAB_3':0xDC,'JAB_LOOP_START':0xDD,'JAB_LOOP':0xDE,'JAB_LOOP_END':0xDF,
       'DOWN_B_GROUND':0xE6,'DOWN_B_FROM_GROUND_AIR':0xE7,'DOWN_B_LANDING':0xE8,'DOWN_B_AIR':0xE9,'DOWN_B_RECOIL':0xEA}


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def digest(data):return hashlib.sha256(data).hexdigest()
def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def inventory(path):return {p.relative_to(path).as_posix():sha(p) for p in sorted(path.rglob('*')) if p.is_file()}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--capture',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args();capture=a.capture.resolve();out=a.output_dir.resolve()
    if out.exists():raise FileExistsError('Preserve every read-only attempt')
    out.mkdir(parents=True);result=dict(pass_all=False,CPU_executed=False,source_saved=False,canonical_changed=False,rows=[])
    def save():(out/'reference.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    try:
        rom_path=capture/'Rodman-pass-dunk.z64';symbol_path=capture/'symbols.log';build=read(capture/'build.json');boot=read(capture/'verification.json')
        if sha(rom_path)!=ROM or sha(symbol_path)!=SYMBOLS or build['status']!='native_jump_fix_callbacks_resources_boot_passed_gameplay_unverified' or build['compiled_checks']!=13 or not boot['offline_boot_checks_passed']:raise ValueError('Exact own corrected jump-fix capture required')
        if sha(PACKAGE/'rodman.blend')!=SOURCE or sha(PACKAGE/'source-manifest.json')!=MANIFEST:raise ValueError('Selected old source/manifest changed')
        baseline=inventory(PACKAGE);snapshot=capture/'source-inputs';captured=inventory(snapshot)
        if baseline!=captured:raise ValueError('All current physical Rodman files must equal own captured source inputs')
        manifest=read(PACKAGE/'source-manifest.json');profile=read(PACKAGE/'profile.json')
        if len(manifest['animations'])!=7 or manifest['triangles']!=1968 or manifest['original_body_head_triangles']!=1744:raise ValueError('Measured original body/held-ball/7 clip contract differs')
        rom=CompiledRom(rom_path);labels=symbols(symbol_path);struct_address=labels['Character.RODMAN_character_struct'];own=rom.fighter_id(struct_address)
        parameter=rom.word(struct_address+0x64);array=labels['Character.RODMAN_action_array'];table=SSBtbl.fromROM(N64(rom.data))
        motion_id=rom.word(struct_address+4);motion=bytes(table[motion_id].extract('data'))
        fighter=MF.load(PACKAGE/'main.bin',PACKAGE/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head'])
        for name,action in SLOTS.items():
            address=0x80128DD8+action*20 if action<0xDC else array+(action-0xDC)*20
            words=[rom.word(address+i*4) for i in range(5)];index=words[0]>>22;params=[rom.word(parameter+index*12+i*4) for i in range(3)];file,command,flags=params
            entry=table[file];binary=bytes(entry.extract('data'));decoded=FT.load(fighter,binary,entry.tbl,flags);pointers,note=FT.pointer_array(binary,entry.tbl)
            if command==0x80000000:events=b'';command_kind='NULL'
            elif 0<=command<len(motion):events=motion[command:command+160];command_kind='captured motion-resource offset'
            else:events=rom.block(command,160);command_kind='captured resident pointer'
            result['rows'].append(dict(slot=name,action=action,actual_action_row=hex(address),action_word0=words[0],parameter_index=index,actual_file=file,command=command,command_kind=command_kind,flags=flags,
                callbacks=words[1:],callback_first64_hex={role:rom.block(pointer,64).hex() if pointer else None for role,pointer in zip(('main','interrupt','physics','map'),words[1:])},
                duration_ticks=decoded['frames']-1,parser_frames=decoded['frames'],loop=decoded['loop'],pointer_count=len(pointers),joint_order=FT.joint_order(fighter,flags),format_note=decoded['note'],binary_bytes=len(binary),binary_sha256=digest(binary),event_prefix_hex=events.hex()))
            (out/(name+'.bin')).write_bytes(binary)
        initializers={}
        for kind in ('ground_dsp','air_dsp'):
            pointer=rom.word(labels['Character.'+kind+'.table']+own*4)
            initializers[kind]=dict(actual_pointer=hex(pointer),first128_hex=rom.block(pointer,128).hex(),inherited_Captain_pointer=hex(rom.word(labels['Character.'+kind+'.table']+7*4)))
        if inventory(PACKAGE)!=baseline:raise ValueError('Read-only reference changed Rodman package')
        result.update(pass_all=True,helper_sha256=sha(__file__),capture=str(capture),rom_sha256=ROM,symbols_sha256=SYMBOLS,fighter_id=hex(own),all_old_physical_inputs_RAW=baseline,physical_file_count=len(baseline),owned_native_clips=7,
            source_sha256=SOURCE,profile_sha256=sha(PACKAGE/'profile.json'),model_sha256=sha(PACKAGE/'character.bin'),manifest_sha256=MANIFEST,all54_current_physical_inputs_match_captured=len(baseline)==54,
            selected_source='Genuine Hangtime photographed head/eight hair references; original athlete and authored224-face basketball, no extracted3D motion',
            donor_motion_resource=motion_id,donor_motion_bytes=len(motion),down_special_initializers=initializers,rig_joints=profile['joints'],authoring_contract=profile['authoring'],
            preserved_jump_fix=dict(runtime_sha256=sha(PACKAGE/'RodmanBasketball.asm'),actual_capture_compiled_checks=13,post_SetAir_maximum_write='Existing commit_dunk_jumps_; no new down-special jump refund planned'),
            configured_audio_assets=[p.relative_to(PACKAGE).as_posix() for p in PACKAGE.rglob('*') if p.suffix.lower() in ('.wav','.aifc','.ogg','.flac','.mp3')],
            boundaries=['Read-only actual tables and FigaTree decode; no initializer/callback/physics executed','Source Action count must be measured in Blender, not inferred from seven native bindings','Source/visual/native contact/finite-state proofs remain required before any installation','No actor audio, game-extracted motion, new physics or live gameplay claim'])
        save();print(json.dumps(dict(pass_all=True,physical_files=len(baseline),resources=len(result['rows']),rows=[{k:r[k] for k in ('slot','action','duration_ticks','flags','callbacks')} for r in result['rows']],output=str(out/'reference.json'))))
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
