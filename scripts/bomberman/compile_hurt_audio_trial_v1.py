"""Compile the exact repeated hurt-only candidate without installing it."""
import argparse,hashlib,json,os,re,shutil,struct,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman import hurt_audio_contract_v1 as C
from scripts.bomberman.probe_native_source_throw_v1 import InitRom
from tests.blitz_mips import symbols
from SSB import SSBtbl,N64
from scripts.bomberman.runtime.verify_native_heap import relocation_size


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in('trial','baseline-capture','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1'or a.output.exists():raise ValueError('Existing sole lease and fresh trial build required')
    repeat=json.loads((a.trial/'repeat.json').read_bytes())
    if not repeat['passed']or repeat['installed']or repeat['actual_independent_source_exports']!=2:raise ValueError('Actual repeated uninstalled successor required')
    source=Path(repeat['candidates'][0]);other=Path(repeat['candidates'][1]);contract=C.validate_candidate(source)
    if C.inventory(source)!=repeat['candidate275_RAW']or C.inventory(other)!=C.inventory(source):raise ValueError('Two exact candidate exports changed')
    canonical=ROOT/'extra_characters/Bomberman';before=C.inventory(canonical);C.validate_prefix(canonical)
    old=json.loads((a.baseline_capture/'build.json').read_bytes())
    if sha(a.baseline_capture/'ssb64asm_extra.z64')!=old['rom_sha256']:raise ValueError('Exact compiled physical272 predecessor required')
    if C.inventory(a.baseline_capture/'inputs')!=before:raise ValueError('Baseline compiled inputs differ from qualified predecessor272')
    delays=[ROOT/'src/InputDelay.asm',ROOT/'smashremix/src/InputDelay.asm'];delay_sha=sha(delays[0])
    if any(sha(p)!=delay_sha for p in delays):raise ValueError('Canonical InputDelay differs')
    a.output.mkdir(parents=True);space=a.output/'workspace';capture=a.output/'capture';space.mkdir();capture.mkdir()
    package=space/'extra_characters/Bomberman';shutil.copytree(source,package)
    for n in('smashremix','extra_resources','extra_imports','extra_graphics','extra_music','extra_toggles','extra_stages'):
        subprocess.run(['cmd.exe','/d','/c','mklink','/J',str((space/n).resolve()),str(ROOT/n)],check=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    inputs=C.inventory(package);shutil.copytree(package,capture/'inputs');shutil.copyfile(a.trial/'repeat.json',capture/'matched-hurt-trial.json')
    (capture/'source-inputs.json').write_text(json.dumps(inputs,indent=2)+'\n',encoding='utf-8');started=datetime.now(timezone.utc);steps=[]
    for n,argv in[('append',[sys.executable,'-B',str(ROOT/'character_appender.py'),'--single_character','Bomberman']),('assemble',['cmd.exe','/d','/c',str(ROOT/'patch_extra.bat')])]:
        print(json.dumps(dict(step=n,argv=argv,cwd=str(space))),flush=True)
        with(capture/(n+'.stdout.log')).open('wb')as out,(capture/(n+'.stderr.log')).open('wb')as err:
            q=subprocess.run(argv,cwd=space,stdout=out,stderr=err,timeout=1200,env=dict(os.environ,PYTHONUNBUFFERED='1',PYTHONDONTWRITEBYTECODE='1'),creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        steps.append(dict(step=n,exit_code=q.returncode))
        if q.returncode:raise RuntimeError('Scoped hurt trial failed: '+n)
    log=(space/'output.log').read_text(encoding='utf-8',errors='replace');found=re.search(r'^BOMBERMAN ID: (0x[0-9A-Fa-f]+)',log,re.M)
    if not found or not re.search(r'Added Character:\s*BOMBERMAN\b',log):raise ValueError('Fresh native fighter registration absent')
    for n,d in[('ssb64asm_extra.z64','ssb64asm_extra.z64'),('logfile.log','symbols.log'),('output.log','output.log')]:
        path=space/n
        if datetime.fromtimestamp(path.stat().st_mtime,timezone.utc)<started:raise ValueError('Stale candidate output')
        shutil.copyfile(path,capture/d)
    shutil.copytree(space/'build/extra_characters/Bomberman',capture/'package')
    for n in('File.asm','Character.asm','CharacterSelect.asm','TagTeam.asm','FGM.asm'):shutil.copyfile(space/'src'/n,capture/n)
    oldrom=InitRom(a.baseline_capture/'ssb64asm_extra.z64');rom=InitRom(capture/'ssb64asm_extra.z64');oldsyms=symbols(a.baseline_capture/'symbols.log');syms=symbols(capture/'symbols.log')
    oldst=oldsyms['Character.BOMBERMAN_character_struct'];st=syms['Character.BOMBERMAN_character_struct']
    ot=SSBtbl.fromROM(N64(oldrom.data));nt=SSBtbl.fromROM(N64(rom.data));oldmain=ot[oldrom.word(oldst)].extract('data');newmain=nt[rom.word(st)].extract('data')
    attr=rom.word(st+0x60)
    if attr!=oldrom.word(oldst+0x60)or len(ot)!=len(nt)or len(oldmain)!=len(newmain):raise ValueError('Hurt trial changed Main/native File layout')
    aliases=re.findall(r'constant HERO_HURT_0\((0x[0-9A-Fa-f]+)\)',(capture/'package/main.asm').read_text(encoding='utf-8'))
    if len(aliases)!=1:raise ValueError('Unique actual generated hurt alias required')
    actual_fgm=int(aliases[0],16);off=attr+0xBA
    if int.from_bytes(oldmain[off:off+2],'big')!=0x2B7 or int.from_bytes(newmain[off:off+2],'big')!=actual_fgm:raise ValueError('Actual compiled Main damaged field did not resolve generated hurt FGM')
    expected=bytearray(oldmain);expected[off:off+2]=actual_fgm.to_bytes(2,'big')
    if bytes(expected)!=newmain:raise ValueError('Compiled Main changed beyond its one declared hurt field')
    closure=[];visiting=set()
    def walk(fid):
        if fid in visiting:raise ValueError('Native Main dependency cycle')
        if fid in closure:return
        if not 0<=fid<len(nt):raise ValueError('Main dependency outside native File table')
        visiting.add(fid);idx=nt[fid].idx
        if len(idx)%2:raise ValueError('Odd native request list')
        for(child,)in struct.iter_unpack('>H',idx):walk(child)
        visiting.remove(fid);closure.append(fid)
    main_id=rom.word(st);walk(main_id)
    for fid in closure:
        if nt[fid].idx!=ot[fid].idx or(fid!=main_id and nt[fid].extract('data')!=ot[fid].extract('data')):raise ValueError('Hurt role changed protected native model/motion/aux dependency')
    graph=dict(schema='bomberman-hurt-only-compiled-native-closure-v1',passed=True,rom_sha256=sha(capture/'ssb64asm_extra.z64'),baseline_rom_sha256=old['rom_sha256'],main_file_id=hex(main_id),
      forward_closure_ids=[hex(i)for i in closure],forward_closure_files=len(closure),new_aligned_closure_bytes=relocation_size(nt,main_id),
      all_nonMain_closure_payloads_and_request_lists_RAW_exact=True,Main_only_declared_damaged_field_changed=True,native_publication_or_cache_or_GPU_or_gameplay_accepted=False)
    (capture/'owned-aux-graph-v1.json').write_text(json.dumps(graph,indent=2)+'\n',encoding='utf-8')
    if C.inventory(package)!=inputs or C.inventory(source)!=inputs or C.inventory(canonical)!=before or any(sha(p)!=delay_sha for p in delays):raise ValueError('Candidate build changed protected source/package/InputDelay')
    report=dict(schema='bomberman-scoped-Hero-hurt-only-trial-v1',fighter_id=found[1],rom=str((capture/'ssb64asm_extra.z64').resolve()),rom_sha256=sha(capture/'ssb64asm_extra.z64'),symbols_sha256=sha(capture/'symbols.log'),
      baseline_ROM_sha256=old['rom_sha256'],source_manifest_sha256=sha(capture/'inputs/source-manifest.json'),source_inputs_sha256=sha(capture/'source-inputs.json'),matched_trial_sha256=sha(capture/'matched-hurt-trial.json'),
      exact_candidate_contract=contract,compiled_Main=dict(attribute_offset=attr,damaged_field_offset=off,actual_global_FGM=hex(actual_fgm),proposed_source_key='7FF1',only_damaged_field_changed=True,all_other_attributes_RAW_exact=True,native_File_count=len(nt)),
      canonical_package_unchanged=True,canonical_input_delay_sha256=delay_sha,steps=steps,source_fidelity=True,compiled_allocation_pending=True,native_hurt_request=False,audible_reviewed=False,installed=False)
    (capture/'build.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(report),flush=True)


if __name__=='__main__':main()
