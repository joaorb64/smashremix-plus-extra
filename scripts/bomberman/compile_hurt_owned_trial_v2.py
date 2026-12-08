"""Compile the repeated owned source and require exact private-ROM equivalence."""
import argparse,json,os,re,shutil,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman import hurt_audio_contract_v1 as V1
from scripts.bomberman import hurt_audio_contract_v2 as V2


def sha(p):return V1.sha(Path(p).read_bytes())


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in('repeat','private-capture','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1'or a.output.exists():raise ValueError('Existing sole lease and fresh owned build required')
    repeat=json.loads((a.repeat/'repeat.json').read_bytes())
    if repeat['schema']!='bomberman-owned-hurt-V13-two-fresh-exports-v1'or not repeat['passed']or repeat['installed']or repeat['actual_independent_source_exports']!=2:raise ValueError('Actual two fresh owned V13 exports required')
    stages=[V2.guard_v2(Path(n))for n in repeat['stages']]
    if len(stages)!=2 or stages[0].source_files!=stages[1].source_files or{n:V1.sha(b)for n,b in stages[0].source_files.items()}!=repeat['source275_RAW']:raise ValueError('Owned repeated source bytes changed')
    old=json.loads((a.private_capture/'build.json').read_bytes());qualification=a.private_capture/'root-hurt-qualification-v1.json'
    if sha(qualification)!='f619deab91e750a4e71ea508bbbf9211a9897bcaba8bf7a501cd7de3db3baa68'or sha(a.private_capture/'ssb64asm_extra.z64')!=old['rom_sha256']or sha(a.private_capture/'symbols.log')!=old['symbols_sha256']:raise ValueError('Exact qualified private ROM/symbols required')
    canonical=ROOT/'extra_characters/Bomberman';before=V1.inventory(canonical)
    if V1.sha(V1.encode(before))!=V1.PREFIX272_SHA:raise ValueError('Canonical source changed before owned-source trial')
    delays=[ROOT/'src/InputDelay.asm',ROOT/'smashremix/src/InputDelay.asm'];delay=sha(delays[0])
    if any(sha(p)!=delay for p in delays):raise ValueError('Canonical InputDelay differs')
    out=V2.chain(a.output.resolve(),missing=True);out.mkdir(parents=True,exist_ok=False);space=out/'workspace';space.mkdir();cap=out/'capture';cap.mkdir()
    package=space/'extra_characters/Bomberman';package.mkdir(parents=True)
    for name,raw in stages[0].source_files.items():
        dest=package.joinpath(*V2.relative(name));dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('xb')as f:f.write(raw)
    V2.guard_v2(package);shutil.copytree(package,cap/'inputs');shutil.copyfile(a.repeat/'repeat.json',cap/'matched-V13-repeat.json')
    for n in('smashremix','extra_resources','extra_imports','extra_graphics','extra_music','extra_toggles','extra_stages'):
        subprocess.run(['cmd.exe','/d','/c','mklink','/J',str((space/n).resolve()),str(ROOT/n)],check=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    started=datetime.now(timezone.utc);steps=[]
    for name,argv in[('append',[sys.executable,'-B',str(ROOT/'character_appender.py'),'--single_character','Bomberman']),('assemble',['cmd.exe','/d','/c',str(ROOT/'patch_extra.bat')])]:
        with(cap/(name+'.stdout.log')).open('wb')as stdout,(cap/(name+'.stderr.log')).open('wb')as stderr:
            q=subprocess.run(argv,cwd=space,stdout=stdout,stderr=stderr,timeout=1200,env=dict(os.environ,PYTHONUNBUFFERED='1',PYTHONDONTWRITEBYTECODE='1'),creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        steps.append(dict(step=name,exit_code=q.returncode));print(json.dumps(steps[-1]),flush=True)
        if q.returncode:raise RuntimeError('Owned-source scoped build failed: '+name)
    log=(space/'output.log').read_text(encoding='utf-8',errors='replace');found=re.search(r'^BOMBERMAN ID: (0x[0-9A-Fa-f]+)',log,re.M)
    if not found:raise ValueError('Actual scoped fighter registration absent')
    for n,d in[('ssb64asm_extra.z64','ssb64asm_extra.z64'),('logfile.log','symbols.log'),('output.log','output.log')]:
        if datetime.fromtimestamp((space/n).stat().st_mtime,timezone.utc)<started:raise ValueError('Stale owned-source build output')
        shutil.copyfile(space/n,cap/d)
    shutil.copytree(space/'build/extra_characters/Bomberman',cap/'package')
    for n in('File.asm','Character.asm','CharacterSelect.asm','TagTeam.asm','FGM.asm'):shutil.copyfile(space/'src'/n,cap/n)
    exact_rom=sha(cap/'ssb64asm_extra.z64')==old['rom_sha256'];exact_symbols=sha(cap/'symbols.log')==old['symbols_sha256']
    if V2.snapshot(package)!=stages[0].source_files or V1.inventory(canonical)!=before or any(sha(p)!=delay for p in delays):raise ValueError('Owned source/build changed protected inputs')
    report=dict(schema='bomberman-owned-hurt-v2-compiled-projection-equivalence',passed=exact_rom and exact_symbols,fighter_id=found[1],rom_sha256=sha(cap/'ssb64asm_extra.z64'),symbols_sha256=sha(cap/'symbols.log'),
      source_manifest_sha256=sha(cap/'inputs/source-manifest.json'),matched_repeat_sha256=sha(cap/'matched-V13-repeat.json'),private_ROM_sha256=old['rom_sha256'],private_qualification_sha256=sha(qualification),
      complete_ROM_byte_parity=exact_rom,complete_symbols_byte_parity=exact_symbols,new_whole_source_input_identity=False,matching_ROM_native_qualification_reused=exact_rom and exact_symbols,
      freshly_reexecuted_native_tests=False,metadata_schema_change_is_explicit=True,canonical_package_unchanged=True,steps=steps,audible_reviewed=False,installed=False)
    (cap/'build.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(report),flush=True)
    if not exact_rom or not exact_symbols:raise ValueError('Owned-schema build differs from private qualification; independent new qualification required')


if __name__=='__main__':main()
