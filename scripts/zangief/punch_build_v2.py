"""Future standard scoped51 build, held behind actual install/full repetition.

Complete physical snapshots and actual31 unique cases (old26 plus5) are
required. Public-wrapper exit is observed separately; this child cannot claim
its parent already returned0. Existing outer resource helper owns the lease.
"""
import argparse,ast
from datetime import datetime,timezone
import json,os
from pathlib import Path
import re,shutil,subprocess,sys,traceback
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.zangief import punch_contract_v2 as C
from scripts.zangief import punch_public_contract_v2 as B
from scripts.unittest_success_log import parse_text


def helper_paths():
    paths=set((ROOT/'scripts/zangief').glob('*.py'))|set((ROOT/'scripts/blitz_humanoid').glob('*.py'))|set((ROOT/'scripts/ssb64_model').glob('*.py'))|set(p for p in (ROOT/'smashremix_extra').rglob('*')if p.is_file()and '__pycache__'not in p.parts and p.suffix!='.pyc')
    paths|={ROOT/n for n in('character_appender.py','SSB.py','scripts/heavy_resource.py','scripts/unittest_success_log.py','scripts/zangief_pipeline.py','scripts/build-zangief.ps1','scripts/rodman/kit_native_fixture.py','scripts/rodman/kit_compiled_fixture.py','scripts/rodman/kit_compiled_resources.py','scripts/rodman/kit_data.py','scripts/rodman/kit_contract.py','scripts/rodman/signature_data.py','scripts/rodman/kit_runtime.py','scripts/rodman/kit_moves.py','tests/blitz_mips.py','tests/test_zangief_package.py','tests/test_zangief_signatures.py','scripts/blitz/boot_check.py','scripts/blitz/projectile.py')}
    css=C.read(C.E.CSS)
    if C.sha(C.E.CSS)!=C.E.CSS_SHA or any(C.sha(ROOT/p)!=h for p,h in css['six_checkpoint_working_RAW'].items()):raise ValueError('Actual final-CSS build provenance changed')
    paths|={ROOT/p for p in css['six_checkpoint_working_RAW']}|{C.E.CSS,ROOT/'smashremix/src/CharacterSelect.asm'}
    # Appender plugins can load dynamically; the whole local plugin package
    # above is included. Follow static transitive imports for all other seeds.
    found=set();pending=[p.resolve()for p in paths if p.is_file()]
    roots=[ROOT,ROOT/'scripts/ssb64_model',ROOT/'tests',ROOT/'scripts']
    def resolve(name):
        for root in roots:
            base=root.joinpath(*name.split('.'))
            for p in(base.with_suffix('.py'),base/'__init__.py'):
                if p.is_file():return p.resolve()
    while pending:
        path=pending.pop()
        if path in found:continue
        found.add(path)
        if path.suffix!='.py':continue
        for node in ast.walk(ast.parse(path.read_bytes())):
            names=[]
            if isinstance(node,ast.Import):names=[n.name for n in node.names]
            elif isinstance(node,ast.ImportFrom):
                parts=list(path.relative_to(ROOT).with_suffix('').parts[:-1]);prefix='.'.join(parts[:len(parts)-node.level+1])if node.level else ''
                module='.'.join(x for x in(prefix,node.module or '')if x);names=[module]+[module+'.'+n.name for n in node.names if n.name!='*']
            for name in names:
                hit=resolve(name)
                if hit is not None and hit not in found:pending.append(hit)
    # Missing future literal authority is never omitted from the real capture:
    # main's dictionary hashing fails closed if any actual proof is absent.
    return sorted(found|C.E.authority_paths())


def case_sets():
    def names(path,classes):
        tree=ast.parse((ROOT/path).read_bytes());return [c.name+'.'+n.name for c in tree.body if isinstance(c,ast.ClassDef)and c.name in classes for n in c.body if isinstance(n,ast.FunctionDef)and n.name.startswith('test_')]
    data=names('tests/test_zangief_package.py',{'ZangiefSourceTests','ZangiefExportTests','ZangiefInstallTests'})+names('tests/test_zangief_signatures.py',{'ZangiefDataTests'})
    callbacks=names('tests/test_zangief_signatures.py',{'ZangiefCompiledTests'});ground=names('scripts/zangief/ground_kit_native_checks.py',{'ZangiefGroundKitNativeTests'});newdata=names('scripts/zangief/punch_data_checks_v2.py',{'ZangiefPunchDataTests'});newnative=names('scripts/zangief/punch_native_checks_v3.py',{'ZangiefPunchCapturedTests'})
    if tuple(map(len,(data,callbacks,ground,newdata,newnative)))!=(7,13,6,2,3):raise ValueError('Exact old26 plus new5 case declarations required')
    if C.digest(json.dumps(sorted(data+callbacks+ground),separators=(',',':')).encode())!=B.LEGACY26_CASE_IDS_SHA256:raise ValueError('An original26 case identity changed')
    return {'unit':data+newdata,'callbacks':callbacks,'ground-kit-native':ground,'punch-native':newnative}


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--skip-export',action='store_true');p.add_argument('--install-record',type=Path,default=ROOT/'artifacts/zangief/jabs-20261128/install51-A0C-final-css-v2/install.json');p.add_argument('--repeat-record',type=Path,default=ROOT/'artifacts/zangief/jabs-20261128/repeat51-A0C-final-css-v2/punch-export.json');a=p.parse_args();package=ROOT/'extra_characters/Zangief';proof,raw=B.build_guard(package,a.install_record,a.repeat_record)
    started=datetime.now(timezone.utc);folder=ROOT/'artifacts/zangief/builds'/started.strftime('%Y%m%d-%H%M%S-%f');folder.mkdir(parents=True);shutil.copytree(package,folder/'source-inputs');helper_hashes={str(q.relative_to(ROOT)).replace('\\','/'):C.sha(q)for q in helper_paths()}
    for n,h in helper_hashes.items():q=folder/'helpers'/n;q.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/n,q)
    declared=case_sets();result=dict(character='Zangief',state='RUNNING_ACTUAL51',source51_RAW=raw,helpers_RAW=helper_hashes,started_utc=started.isoformat(),source_manifest_sha256=C.sha(package/'export-manifest.json'),source_proof_sha256=C.sha(package/'jab-source.json'),signature_spd_lariat='implemented_offline_runtime_unverified',live_gameplay_verified=False,public_wrapper_exit_observed=False,phase_results={},executed_case_ids=[],declared_cases=declared)
    def save():(folder/'build.json').write_bytes(C.encode(result))
    def step(name,command,timeout=1200,cases=None):
        begin=datetime.now(timezone.utc);env=dict(os.environ,PYTHONUNBUFFERED='1');flags=getattr(subprocess,'CREATE_NO_WINDOW',0)
        with(folder/(name+'.stdout.log')).open('w',encoding='utf-8',newline='\n')as stdout,(folder/(name+'.stderr.log')).open('w',encoding='utf-8',newline='\n')as stderr:done=subprocess.run(command,cwd=ROOT,env=env,stdout=stdout,stderr=stderr,creationflags=flags,timeout=timeout)
        row=dict(argv=command,exit_code=done.returncode,started_utc=begin.isoformat(),finished_utc=datetime.now(timezone.utc).isoformat(),stdout_sha256=C.sha(folder/(name+'.stdout.log')),stderr_sha256=C.sha(folder/(name+'.stderr.log')));result['phase_results'][name]=row;save()
        if done.returncode:raise RuntimeError('Actual Zangief51 '+name+' failed; preserve '+str(folder))
        if cases is not None:
            parsed=parse_text((folder/(name+'.stderr.log')).read_text(encoding='utf-8-sig'),cases,declared[name]);row['ordered_case_ids']=parsed['case_ids'];row['ordered_full_ids']=parsed['full_ids']
            for key in parsed['case_ids']:
                if key in result['executed_case_ids']:raise ValueError('Duplicate actual public case identity: '+key)
                result['executed_case_ids'].append(key)
        if C.inventory(package)!=raw or any(C.sha(ROOT/n)!=h for n,h in helper_hashes.items()):raise ValueError('Frozen source51/helper changed during scoped job')
        save()
    save()
    try:
        if not a.skip_export:
            target=folder/'canonical-export51'
            step('canonical-repeat',['C:/Program Files/Blender Foundation/Blender 5.2/blender.exe','--disable-autoexec','--python-exit-code','1','--background','--threads','2','--python','scripts/zangief/export_punch_kit_v2.py','--','--package',str(package),'--donor-dir','artifacts/zangief/exports/20261128-080155-500188/donor','--output',str(target),'--canonical'],1200)
            repeated=C.read(target/'punch-export.json')
            if not repeated['pass_all']or not repeated['canonical_only']or not repeated['full51_RAW_repeat_exact']or C.inventory(target/'package')!=raw:raise ValueError('Actual full51 canonical source regeneration required before append')
        step('unit',[sys.executable,'-m','unittest','-v','tests.test_zangief_package','tests.test_zangief_signatures.ZangiefDataTests','scripts.zangief.punch_data_checks_v2'],600,9)
        step('append',[sys.executable,'character_appender.py','--single_character','Zangief'],1200)
        step('assemble',['cmd.exe','/d','/c',str(ROOT/'patch_extra.bat')],1200)
        shutil.copyfile(ROOT/'src/File.asm',folder/'File.asm');shutil.copytree(ROOT/'build/extra_characters/Zangief',folder/'package')
        for source,name in((ROOT/'ssb64asm_extra.z64','Zangief-punch51.z64'),(ROOT/'output.log','output.log'),(ROOT/'logfile.log','symbols.log')):
            if datetime.fromtimestamp(source.stat().st_mtime,timezone.utc)<started:raise ValueError('Stale assembly artifact')
            shutil.copyfile(source,folder/name)
        output=(folder/'output.log').read_text();ids=re.findall(r'^ZANGIEF ID:\s*(0x[0-9A-Fa-f]+)',output,re.M)
        if len(ids)!=1 or not re.search(r'Added Character:\s*ZANGIEF\b',output):raise ValueError('Unique fresh Zangief identity missing')
        result.update(fighter_id=ids[0],rom=str(folder/'Zangief-punch51.z64'),rom_sha256=C.sha(folder/'Zangief-punch51.z64'),symbols=str(folder/'symbols.log'),symbols_sha256=C.sha(folder/'symbols.log'),file_definitions_sha256=C.sha(folder/'File.asm'));save()
        step('callbacks',[sys.executable,'tests/test_zangief_signatures.py','--rom',result['rom'],'--symbols',result['symbols'],'-v','ZangiefCompiledTests'],1800,13)
        step('ground-kit-native',[sys.executable,'scripts/zangief/ground_kit_native_checks.py','--capture',str(folder),'--baseline',str(ROOT/'artifacts/zangief/builds/20261128-091155-578304'),'--output',str(folder/'ground-kit-native')],1800,6)
        step('punch-native',[sys.executable,'scripts/zangief/punch_native_checks_v3.py','--capture',str(folder),'--baseline',str(ROOT/'artifacts/zangief/builds/20261128-091155-578304'),'--output',str(folder/'punch-native')],3600,3)
        step('animation-heap',[sys.executable,'scripts/zangief/verify_punch_heap_v2.py','--capture',str(folder)],600)
        step('boot',[sys.executable,'scripts/zangief/check_build.py','--capture',str(folder)],300)
        if len(result['executed_case_ids'])!=31:raise ValueError('All31 distinct actual checks required')
        result.update(state='ACTUAL31_NATIVE_RESOURCES_HEAP_BOOT_COMPLETE_WRAPPER_EXIT_UNOBSERVED',finished_utc=datetime.now(timezone.utc).isoformat(),actual_unique_cases=31,actual_data_cases=9,actual_native_cases=22,actual_resources=25,all51_inputs_and_helpers_exact=True,qualification_pending_actual_public_wrapper_exit0=True);save();print(C.encode(result).decode())
    except BaseException:result.update(state='FAILED',exception=traceback.format_exc(),finished_utc=datetime.now(timezone.utc).isoformat());save();raise


if __name__=='__main__':main()
