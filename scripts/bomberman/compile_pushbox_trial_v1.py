"""Compile the repeated, uninstalled named push-range study and audit Main."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman.physics_contract_v1 import check_source,audit_processed_main
from scripts.bomberman.probe_native_source_throw_v1 import InitRom
from tests.blitz_mips import symbols
from SSB import SSBtbl,N64


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def inventory(folder):return {p.relative_to(folder).as_posix():sha(p)for p in sorted(folder.rglob('*'))if p.is_file()}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in('export-repeat','baseline-capture','output'):p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1'or a.output.exists():raise ValueError('Existing sole lease and fresh capture required')
    repeat=json.loads((a.export_repeat/'repeat.json').read_bytes());source=Path(repeat['study_source']);stage=Path(repeat['stage'])
    if not repeat['passed']or repeat['installed']or repeat['profile_managed_files']!=229:raise ValueError('Complete uninstalled public229 repeat required')
    manifest=json.loads((source/'source-manifest.json').read_bytes());contract=check_source(source,manifest)
    if contract is None:raise ValueError('Explicit derived physics source required')
    if any((stage/n).read_bytes()!=(source/n).read_bytes()for n in[*manifest['files'],'source-manifest.json']):raise ValueError('Repeated producer/source bytes differ')
    old=json.loads((a.baseline_capture/'build.json').read_bytes())
    if sha(a.baseline_capture/'ssb64asm_extra.z64')!=old['rom_sha256']:raise ValueError('Exact immutable baseline ROM required')
    base=a.baseline_capture/'inputs';old_manifest=json.loads((base/'source-manifest.json').read_bytes())
    if any((source/n).read_bytes()!=(base/n).read_bytes()for n in old_manifest['files']if n!='config.yaml'):raise ValueError('Physics changed a protected baseline payload')
    canonical=ROOT/'extra_characters/Bomberman';before=inventory(canonical);source_before=inventory(source)
    delays=[ROOT/'src/InputDelay.asm',ROOT/'smashremix/src/InputDelay.asm']
    if len({sha(q)for q in delays})!=1:raise ValueError('Canonical InputDelay mismatch')
    a.output.mkdir(parents=True);space=a.output/'workspace';capture=a.output/'capture';space.mkdir();capture.mkdir()
    package=space/'extra_characters/Bomberman';shutil.copytree(source,package)
    for name in('smashremix','extra_resources','extra_imports','extra_graphics','extra_music','extra_toggles','extra_stages'):
        subprocess.run(['cmd.exe','/d','/c','mklink','/J',str((space/name).resolve()),str(ROOT/name)],check=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    inputs=inventory(package);shutil.copytree(package,capture/'inputs');(capture/'source-inputs.json').write_text(json.dumps(inputs,indent=2)+'\n',encoding='utf-8')
    shutil.copyfile(a.export_repeat/'repeat.json',capture/'public-export-repeat.json');started=datetime.now(timezone.utc);steps=[]
    for name,argv in [('append',[sys.executable,'-B',str(ROOT/'character_appender.py'),'--single_character','Bomberman']),('assemble',['cmd.exe','/d','/c',str(ROOT/'patch_extra.bat')])]:
        print(json.dumps(dict(step=name,argv=argv,cwd=str(space))),flush=True)
        with(capture/(name+'.stdout.log')).open('wb')as out,(capture/(name+'.stderr.log')).open('wb')as err:
            result=subprocess.run(argv,cwd=space,stdout=out,stderr=err,timeout=1200,env=dict(os.environ,PYTHONUNBUFFERED='1',PYTHONDONTWRITEBYTECODE='1'),creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        steps.append(dict(step=name,exit_code=result.returncode))
        if result.returncode:raise RuntimeError('Scoped physics build failed: '+name)
    log=(space/'output.log').read_text(encoding='utf-8',errors='replace');found=re.search(r'^BOMBERMAN ID: (0x[0-9A-Fa-f]+)',log,re.M)
    if not found or not re.search(r'Added Character:\s*BOMBERMAN\b',log):raise ValueError('Fresh Bomberman registration absent')
    for name,dest in [('ssb64asm_extra.z64','ssb64asm_extra.z64'),('logfile.log','symbols.log'),('output.log','output.log')]:
        path=space/name
        if datetime.fromtimestamp(path.stat().st_mtime,timezone.utc)<started:raise ValueError('Stale compiled output')
        shutil.copyfile(path,capture/dest)
    shutil.copytree(space/'build/extra_characters/Bomberman',capture/'package')
    for name in('File.asm','Character.asm','CharacterSelect.asm','TagTeam.asm','FGM.asm'):shutil.copyfile(space/'src'/name,capture/name)
    old_rom=InitRom(a.baseline_capture/'ssb64asm_extra.z64');new_rom=InitRom(capture/'ssb64asm_extra.z64');old_syms=symbols(a.baseline_capture/'symbols.log');new_syms=symbols(capture/'symbols.log')
    old_struct=old_syms['Character.BOMBERMAN_character_struct'];new_struct=new_syms['Character.BOMBERMAN_character_struct']
    old_table=SSBtbl.fromROM(N64(old_rom.data));new_table=SSBtbl.fromROM(N64(new_rom.data));old_main=old_table[old_rom.word(old_struct)].extract('data');new_main=new_table[new_rom.word(new_struct)].extract('data')
    attr=old_rom.word(old_struct+0x60)
    if attr!=new_rom.word(new_struct+0x60)or len(old_table)!=len(new_table):raise ValueError('Physics changed Main layout or native File inventory')
    byte_audit=audit_processed_main(old_main,new_main,attr);(capture/'processed-Main-one-field-audit.json').write_text(json.dumps(byte_audit,indent=2)+'\n')
    if inventory(package)!=inputs or inventory(source)!=source_before or inventory(canonical)!=before:raise ValueError('Source/canonical package changed during isolated build')
    if any(sha(q)!=sha(space/'src/InputDelay.asm')for q in delays):raise ValueError('Canonical InputDelay changed')
    report=dict(schema='bomberman-scoped-named-push-range-trial-v1',fighter_id=found[1],rom=str((capture/'ssb64asm_extra.z64').resolve()),rom_sha256=sha(capture/'ssb64asm_extra.z64'),symbols=str((capture/'symbols.log').resolve()),symbols_sha256=sha(capture/'symbols.log'),baseline_ROM_sha256=old['rom_sha256'],source_inputs_sha256=sha(capture/'source-inputs.json'),source_manifest_sha256=sha(capture/'inputs/source-manifest.json'),physics_profile=contract['marker'],processed_Main_byte_audit=byte_audit,canonical_package_unchanged=True,canonical_input_delay_sha256=sha(delays[0]),all196_packets_RAW_exact=True,steps=steps,installed=False,compiled_native_or_render_or_gameplay_accepted=False)
    (capture/'build.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(report),flush=True)


if __name__=='__main__':main()
