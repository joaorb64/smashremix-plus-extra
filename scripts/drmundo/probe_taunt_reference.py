"""Read-only qualified classic-Mundo taunt/resource/audio/lifecycle inventory.

Native resource decoding and the inherited main callback execute. Animation
playback, move-event scheduling, finish/status loading and AV output remain
explicit boundaries for this first bounded reference, not new taunt proof.
"""
import argparse,hashlib,json,math,os,struct,sys,traceback
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts/ssb64_model')]
from tests import test_drmundo_recovery_runtime as recovery
from tests import test_drmundo_dash_runtime as dash
from SSB import N64,SSBtbl
import model_files as MF
import figatree as FT
from tests.blitz_mips import word_float
PACKAGE=ROOT/'extra_characters/DrMundo'
SOURCE='4381cd310a0ef2ae29ab565e85a21ef369aa750597c17545520f9f9f9373be0a'
ROM='795404c47a687e5e0ac89894e917ff8eab751fa897f745e51941a2fdb9fb671e'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing single outer lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--capture',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);args=p.parse_args();capture=args.capture.resolve();out=args.output_dir.resolve()
    if out.exists():raise FileExistsError('Preserve every reference attempt')
    out.mkdir(parents=True);result=dict(pass_all=False,source_saved=False,production_changed=False,main_callback_rows=[]);cpu=None
    def save():(out/'reference.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    try:
        build=json.loads((capture/'build.json').read_text(encoding='utf-8-sig'));rom_path=Path(build['rom']);symbol_path=Path(build['symbols']);q=json.loads((capture/'air-qualification.json').read_text(encoding='utf-8'))
        if rom_path.parent.resolve()!=capture or symbol_path.parent.resolve()!=capture or sha(rom_path)!=ROM or sha(rom_path)!=build['rom_sha256'].lower()or sha(symbol_path)!=build['symbols_sha256'].lower()or not q['all_gates_passed']or(q['unique_checks'],q['source_actions'],q['native_clips'])!=(117,54,53):raise ValueError('Use own qualified117 classic250/53/54 air capture')
        manifest=json.loads((PACKAGE/'source-manifest.json').read_text(encoding='utf-8'));names=set(manifest['generated_files'])|{'source-manifest.json'};baseline={n:sha(PACKAGE/n)for n in names}
        if len(baseline)!=250 or len(manifest['animations'])!=53 or not manifest.get('own_air_motions')or sha(PACKAGE/'drmundo.blend')!=SOURCE or any(sha(capture/'source-inputs'/n)!=h for n,h in baseline.items()):raise ValueError('All250 own current/captured inputs must match')
        recovery.CONFIG=dash.CONFIG=SimpleNamespace(rom=rom_path,symbols=symbol_path);dash.MundoDashCompiledTests.setUpClass();case=dash.MundoDashCompiledTests();rom=case.rom;labels=case.labels;profile=case.profile
        table=SSBtbl.fromROM(N64(rom.data));own=labels['Character.DRMUNDO_character_struct'];action=0xBD;row=0x80128DD8+action*20;words=[rom.word(row+i*4)for i in range(5)];index=words[0]>>22;parameter=labels['Character.DRMUNDO_param_array']+index*12;file,command,flags=[rom.word(parameter+i*4)for i in range(3)];resource=table[file];binary=bytes(resource.extract('data'));mainmotion=bytes(table[rom.word(own+4)].extract('data'))
        fighter=MF.load(PACKAGE/'main.bin',PACKAGE/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head']);decoded=FT.load(fighter,binary,resource.tbl,flags);array,unused=FT.pointer_array(binary,resource.tbl)
        if not 0<=command<len(mainmotion)and command!=0x80000000:raise ValueError('Inherited taunt event pointer is not a measured motion offset')
        event_span=mainmotion[command:command+128]if command<len(mainmotion)else b''
        audio=[p.relative_to(PACKAGE).as_posix()for p in PACKAGE.rglob('*')if p.is_file()and p.suffix.lower()in('.wav','.mp3','.ogg','.aifc','.flac','.wem','.bnk')]
        arms={j['name']:dict(engine_id=j['engine_id'],descriptor_index=j['index'],bind_local=j['bind_local'])for j in profile['joints']if any(j['name'].startswith(n)for n in('upper_arm','forearm','hand','spine','head'))}
        result.update(schema='drmundo-classic-taunt-reference-v1',capture=str(capture),rom_sha256=sha(rom_path),symbols_sha256=sha(symbol_path),qualification_sha256=sha(capture/'air-qualification.json'),source_sha256=SOURCE,canonical250_RAW_sha256=baseline,profile_sha256=sha(PACKAGE/'profile.json'),model_sha256=sha(PACKAGE/'character.bin'),owned_idle_sha256=sha(PACKAGE/'animations/IDLE.bin'),owned_idle_binding=json.loads((PACKAGE/'animation_sources.json').read_text(encoding='utf-8'))['bindings']['IDLE'],source_actions=54,owned_clips=53,source_model_faces=manifest['triangles'],configured_audio_assets=audio,config_text=(PACKAGE/'config.yaml').read_text(encoding='utf-8'),native_taunt=dict(action=action,parameter_index=index,file=file,command=command,flags=flags,callbacks=words[1:],duration_ticks=decoded['frames']-1,loop=decoded['loop'],parser_frames=decoded['frames'],pointer_count=len(array),joint_order=FT.joint_order(fighter,flags),descriptor_note=decoded['note'],bytes=len(binary),sha256=hashlib.sha256(binary).hexdigest(),event128_hex=event_span.hex()),actual_arm_rest=arms,native_main_first96_bytes=rom.block(words[1],96).hex(),native_interrupt_first96_bytes=rom.block(words[2],96).hex()if words[2]else None)
        (out/'inherited-taunt.bin').write_bytes(binary);(out/'inherited-mainmotion.bin').write_bytes(mainmotion);save()
        duration=decoded['frames']-1
        for facing in(-1,1):
            for frame in(0.,1.,float(max(1,duration-1)),float(duration),-1.):
                cpu=case.fixture(facing,1.);cpu.write(recovery.FP+0x24,action);cpu.float_at(recovery.O+0x78,frame);requests=[]
                def finish(c):
                    case.assertEqual(c.r[4],recovery.O);requests.append(dict(actual_finish_target=hex(c.pc),native_return=hex(c.r[31]),actor=hex(c.r[4])))
                cpu.traps[0x800DEE54]=finish;cpu.run(words[1],a0=recovery.O,limit=100000);result['main_callback_rows'].append(dict(facing=facing,resource_clock=frame,native_callback=hex(words[1]),actual_finish_requests=requests,status_resource_body_loading_boundary=True));save()
        if any(sha(PACKAGE/n)!=h for n,h in baseline.items()):raise ValueError('Read-only reference mutated canonical250')
        result.update(pass_all=True,canonical250_RAW_unchanged=True,authentic_audio_claimed=False,proposed_new_audio='quiet owned event placeholder; no verified voice installed',explicit_boundaries=__doc__,live_gameplay_verified=False);save();print(json.dumps(dict(pass_all=True,native_taunt=result['native_taunt'],main_rows=len(result['main_callback_rows']),configured_audio_assets=audio)))
    except BaseException:
        result['failure_context']=dict(pc=None if cpu is None else hex(cpu.pc),ra=None if cpu is None else hex(cpu.r[31]),arguments=None if cpu is None else[hex(v)for v in cpu.r[4:8]]);save();(out/'exception.txt').write_text(traceback.format_exc(),encoding='utf-8');raise


if __name__=='__main__':main()
