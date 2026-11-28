"""Draft kit extension for the existing Rodman build.py/locked PS wrapper.

No standalone entry, launcher or lease. Coordinator promotes the two new test
modules only after actual stage/source-control review. This module is then
called by the existing scoped builder for an installed guarded62-file layer.
"""
import argparse,json,os,re,shutil,subprocess,sys,time
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.rodman.kit_contract import guard,sha,inventory,encode
from scripts.rodman.kit_case_reconcile import inventory as case_inventory,reconcile

HELPERS=('scripts/rodman/kit_build.py','scripts/rodman/kit_case_reconcile.py','scripts/rodman/kit_contract.py','scripts/rodman/kit_data.py','scripts/rodman/kit_moves.py','scripts/rodman/kit_runtime.py','scripts/rodman/kit_native_fixture.py','scripts/rodman/kit_compiled_fixture.py','scripts/rodman/kit_compiled_resources.py','scripts/rodman/audit_kit_capture.py','scripts/rodman/verify_animation_heap.py','scripts/rodman/kit_pipeline.py','scripts/rodman/export_kit_source.py','scripts/rodman_pipeline.py','scripts/rodman/build.py','scripts/build-rodman.ps1','tests/blitz_mips.py','scripts/blitz/boot_check.py')

def run():
    parser=argparse.ArgumentParser();parser.add_argument('--skip-export',action='store_true');args=parser.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Existing standard Rodman wrapper must own the sole lease')
    package=ROOT/'extra_characters/Rodman';visual=(package/'visual-source.json').is_file()
    if visual:
        from scripts.rodman.visual_contract import guard as package_guard
    else:package_guard=guard
    package_guard(package)
    canonical='a7bf31d8878f167f6038b6847d9a2f455515e92d619d2f78a7e4752cfe4f80d6'
    if sha(ROOT/'src/InputDelay.asm')!=canonical or sha(ROOT/'smashremix/src/InputDelay.asm')!=canonical:raise ValueError('Canonical InputDelay required')
    declared=case_inventory(ROOT/'tests');tests={p.relative_to(ROOT).as_posix():sha(p)for p in sorted((ROOT/'tests').glob('test_rodman*.py'))};helper_names=HELPERS+(('scripts/rodman/visual_contract.py','scripts/rodman/visual_pipeline.py','scripts/rodman/export_visual_source.py')if visual else());helpers={n:sha(ROOT/n)for n in helper_names}
    started=datetime.now(timezone.utc);folder=ROOT/'artifacts/rodman/builds'/started.strftime('%Y%m%d-%H%M%S-%f');folder.mkdir(parents=True)
    env=dict(os.environ,PYTHONUNBUFFERED='1');steps=[]
    def save_steps():(folder/'kit-build-steps.json').write_bytes(encode(dict(steps=steps)))
    def step(name,argv,timeout=900):
        begin=time.monotonic()
        with(folder/(name+'.stdout.log')).open('w',encoding='utf-8')as stdout,(folder/(name+'.stderr.log')).open('w',encoding='utf-8')as stderr:
            completed=subprocess.run(argv,cwd=ROOT,env=env,stdout=stdout,stderr=stderr,timeout=timeout,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        steps.append(dict(name=name,argv=argv,returncode=completed.returncode,seconds=time.monotonic()-begin,stdout_sha256=sha(folder/(name+'.stdout.log')),stderr_sha256=sha(folder/(name+'.stderr.log'))));save_steps()
        if completed.returncode:raise RuntimeError('Rodman '+name+' failed; preserve immutable capture '+str(folder))
    if not args.skip_export:step('export',[sys.executable,str(ROOT/'scripts/rodman_pipeline.py')])
    package_guard(package);raw=inventory(package);shutil.copytree(package,folder/'source-inputs')
    (folder/'case-inventory.json').write_bytes(encode(declared))
    step('unit',[sys.executable,'-m','unittest','discover','-s','tests','-p','test_rodman*.py','-v'])
    if inventory(package)!=raw:raise ValueError('Actual source-data discovery changed installed matched inputs')
    step('append',[sys.executable,str(ROOT/'character_appender.py'),'--single_character','Rodman'])
    step('assemble',['cmd.exe','/d','/c',str(ROOT/'patch_extra.bat')])
    outputs=((ROOT/'ssb64asm_extra.z64','Rodman-pass-dunk.z64'),(ROOT/'output.log','output.log'),(ROOT/'logfile.log','symbols.log'))
    for source,name in outputs:
        if datetime.fromtimestamp(source.stat().st_mtime,timezone.utc)<started:raise ValueError('Stale scoped build output: '+str(source))
        shutil.copyfile(source,folder/name)
    text=(folder/'output.log').read_text(encoding='utf-8');ids=re.findall(r'^RODMAN ID:\s*(0x[0-9A-Fa-f]+)',text,re.M)
    if len(ids)!=1 or not re.search(r'Added Character:\s*RODMAN\b',text):raise ValueError('Fresh own assembly ID is absent or ambiguous')
    shutil.copyfile(ROOT/'src/File.asm',folder/'File.asm');shutil.copytree(ROOT/'build/extra_characters/Rodman',folder/'package')
    result=dict(character='Rodman',fighter_id=ids[0],rom=str(folder/'Rodman-pass-dunk.z64'),rom_sha256=sha(folder/'Rodman-pass-dunk.z64'),symbols=str(folder/'symbols.log'),symbols_sha256=sha(folder/'symbols.log'),file_definitions_sha256=sha(folder/'File.asm'),source_manifest_sha256=sha(folder/'source-inputs/source-manifest.json'),started_utc=started.isoformat(),status='original_boxout_jabs_fresh_native_pending',own_physical_kit=True,custom_basketball_moves_implemented=True,live_gameplay_verified=False,canonical_inputdelay_sha256=canonical,runtime_sources={p.relative_to(ROOT).as_posix():sha(p)for p in sorted(package.rglob('*.asm'))},tests_sha256=tests,frozen_helpers=helpers,physical_input_count=len(raw),own_photo_visual_layer=visual)
    result['source63_RAW'if visual else'source62_RAW']=raw
    (folder/'build.json').write_bytes(encode(result))
    step('callbacks',[sys.executable,str(ROOT/'tests/test_rodman_signatures.py'),'--rom',result['rom'],'--symbols',result['symbols'],'-v'],180)
    step('kit-callbacks',[sys.executable,str(ROOT/'tests/test_rodman_kit_runtime.py'),'--capture',str(folder),'--output-dir',str(folder/'kit-native')],1800)
    step('kit-audit',[sys.executable,str(ROOT/'scripts/rodman/audit_kit_capture.py'),'--capture',str(folder),'--output',str(folder/'kit-resource-audit.json')],180)
    step('heap',[sys.executable,str(ROOT/'scripts/rodman/verify_animation_heap.py'),'--rom',result['rom'],'--symbols',result['symbols'],'--output',str(folder/'animation-heap.json')],300)
    actual=reconcile(ROOT/'tests',folder,declared)
    if any(sha(ROOT/n)!=h for n,h in tests.items())or any(sha(ROOT/n)!=h for n,h in helpers.items())or inventory(package)!=raw:raise ValueError('Frozen source/helpers changed during actual fresh checks')
    result.update(status='original_boxout_delayed_jabs_fresh_checks_passed_pending_qualification',compiled_callback_checks='passed',physical_kit_compiled_checks='passed',actual_resources_and_boot_checks='passed',actual_native_animation_heap_checks='passed',actual_named_cases=actual,finished_utc=datetime.now(timezone.utc).isoformat())
    (folder/'build.json').write_bytes(encode(result));(folder.parent/'latest-build.json').write_bytes(encode(result))
    print(json.dumps(dict(capture=str(folder),fighter_id=ids[0],actual_unique=actual['unique_checks'],actual_data=actual['data_checks'],actual_native=actual['native_checks'],qualification='pending receipt-only four-way RAW reconciliation')),flush=True)
    return result
