"""Run the actual installer on three disposable275 clones, never canonical.

Requires the real positive closed280 scoped build. Failures are injected only
after verified publication1,9,10. No export, assembly or native CPU is run.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import traceback

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman import owned_captured_source56_v1 as OWN
from scripts.bomberman import hurt_audio_contract_v2 as PREVIOUS
from scripts.bomberman import compile_lower_grab_matched_trial_v1 as IO
from scripts.bomberman import compile_owned_captured_source56_v1 as COMPILER
from scripts.bomberman import install_owned_captured_source56_v1 as INSTALL

INSTALL_SHA='23de49cf7c975ef56b17cc978125613eb8fc9a28df9aa4247d290de8d0a149c4'
COMPILER_SHA='f9d367ec479b42c782ad2ff7c0b7b884124d0c663df5992e55cb7d6fa7ce7cfb'


def file_sha(path):return OWN.sha(OWN.chain(path).read_bytes())


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in('first-export','public-repeat','capture','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();OWN.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Use Root existing sole lease')
    first,repeat,cap=(OWN.chain(getattr(a,n))for n in('first_export','public_repeat','capture'))
    out=OWN.chain(a.output,True);canonical=OWN.chain(ROOT/'extra_characters/Bomberman')
    OWN.need(not out.exists()and out.is_relative_to(ROOT/'artifacts/bomberman'),'Fresh disposable control output required')
    for path in(first,repeat,cap,canonical):
        OWN.need(not(out==path or out.is_relative_to(path)or path.is_relative_to(out)),'Control output overlaps a protected input')
    OWN.need(file_sha(INSTALL.__file__)==INSTALL_SHA and file_sha(COMPILER.__file__)==COMPILER_SHA,
        'Exact reviewed installer/compiler required')
    build_raw=(cap/'build.json').read_bytes();build=json.loads(build_raw)
    OWN.need(build['schema']==COMPILER.SCHEMA and build['passed']is True
        and build['phase']=='complete-closed280-parity'and build['whole_ROM_and_symbols_RAW_exact']is True
        and build['final_protection']['all_exact']is True,'Actual positive f9d3 scoped parity must precede rollback controls')
    one=INSTALL.export_subject(first)[3];two=INSTALL.export_subject(repeat,True)[3]
    OWN.need(first!=repeat and dict(one['core_files'])==dict(two['core_files']),'Actual two-source byte repeat differs')
    old=dict(PREVIOUS.guard_v2(canonical).source_files)
    OWN.need(len(old)==275 and {n:OWN.sha(b)for n,b in old.items()}==build['canonical275_RAW'],
        'Actual current canonical275 changed')
    receipts=[first/'export.json',repeat/'export.json',cap/'build.json',cap/'matched-export.json',
        cap/'source-inputs.json',cap/'processed-inputs.json',cap/'compiled-readback.json',cap/'all-File-parity.json']
    proof_raw={str(path):path.read_bytes()for path in receipts}
    source_before={str(folder):OWN.source_files(folder)for folder in(first/'Bomberman',repeat/'Bomberman',cap/'inputs')}
    tree_before={name:{n:OWN.sha(b)for n,b in OWN.SAFE.snapshot(cap/name,limit).items()}
        for name,limit in(('package',2048),('generated-src',12000))}
    binary_before={n:file_sha(cap/n)for n in('ssb64asm_extra.z64','symbols.log')}
    fixed_before={n:file_sha(ROOT/n)for n in('src/InputDelay.asm','smashremix/src/InputDelay.asm','smashremix/roms/original.z64')}
    helpers={n:file_sha(ROOT/n)for n in dict.fromkeys((*COMPILER.HELPERS,
        'scripts/bomberman/install_owned_captured_source56_v1.py',
        'scripts/bomberman/check_owned_captured_install_rollback_v1.py'))}
    out.mkdir(parents=True,exist_ok=False)
    report=dict(schema='bomberman-actual-installer-three-disposable-rollback-controls-v1',passed=False,
        actual_canonical_transaction_executed=False,actual_export_or_build_or_native_executed=False,
        installer_sha256=INSTALL_SHA,compiler_sha256=COMPILER_SHA,cases=[],helpers=helpers)
    try:
        for count in(1,9,10):
            case=out/('after-'+str(count));case.mkdir();clone=case/'Bomberman';IO.copy_bytes(old,clone)
            transaction=case/'transaction'
            argv=[sys.executable,'-B',str(Path(INSTALL.__file__).absolute()),
                '--first-export',str(first),'--public-repeat',str(repeat),'--capture',str(cap),
                '--package',str(clone),'--inject-failure-after',str(count),'--output',str(transaction)]
            with(case/'stdout.log').open('xb')as stdout,(case/'stderr.log').open('xb')as stderr:
                completed=subprocess.run(argv,cwd=ROOT,stdout=stdout,stderr=stderr)
            receipt_path=transaction/'installation.json';raw=receipt_path.read_bytes();receipt=json.loads(raw)
            OWN.need(completed.returncode==1 and receipt['phase']=='rolled-back'
                and receipt['installed']is False and receipt['rollback_RAW_exact']is True
                and receipt['rollback_conflicts']==[]
                and receipt['exception'].splitlines()[-1]=='RuntimeError: Declared disposable failure after '+str(count),
                'Actual installer did not execute and cleanly roll back declared stage'+str(count))
            OWN.need(receipt['helper_sha256']==INSTALL_SHA and len(receipt['operations'])==count
                and all(x['phase']=='verified'for x in receipt['operations'])
                and [x['path']for x in receipt['operations']]==INSTALL.ORDER[:count],
                'Actual verified publication/injection boundary differs')
            OWN.need(OWN.SAFE.snapshot(clone,281)==old and OWN.SAFE.snapshot(transaction/'previous275',275)==old,
                'Disposable clone or complete275 backup differs')
            OWN.need(not any(clone.rglob('.owned280-install-*.tmp')),'Owned canonical temporary remained in clone')
            report['cases'].append(dict(after_verified_publications=count,child_exit_code=completed.returncode,
                actual_operations=receipt['operations'],installation_receipt_sha256=OWN.sha(raw),
                rollback_all275_RAW_exact=True,complete275_backup_RAW_exact=True,conflicts=[]))
        report['passed']=True
    except BaseException:
        report['exception']=traceback.format_exc();raise
    finally:
        active=sys.exc_info()[1];checks={};errors=[]
        for name,check in(
            ('canonical275_all_files_RAW_exact',lambda:OWN.SAFE.snapshot(canonical,275)==old),
            ('all_source_subjects_all_actual_files_RAW_exact',lambda:source_before=={n:OWN.source_files(Path(n))for n in source_before}),
            ('all_export_build_receipts_RAW_exact',lambda:proof_raw=={n:Path(n).read_bytes()for n in proof_raw}),
            ('processed_and_generated_capture_RAW_exact',lambda:tree_before=={name:{n:OWN.sha(b)for n,b in OWN.SAFE.snapshot(cap/name,limit).items()}
                for name,limit in(('package',2048),('generated-src',12000))}),
            ('actual_compiled_ROM_symbols_RAW_exact',lambda:binary_before=={n:file_sha(cap/n)for n in binary_before}),
            ('both_InputDelay_original_ROM_RAW_exact',lambda:fixed_before=={n:file_sha(ROOT/n)for n in fixed_before}),
            ('all_declared_helpers_RAW_exact',lambda:helpers=={n:file_sha(ROOT/n)for n in helpers})):
            try:checks[name]=bool(check())
            except Exception as error:checks[name]=False;errors.append(name+': '+repr(error))
        report['final_protection']=dict(checks=checks,errors=errors,all_exact=all(checks.values())and not errors)
        report['passed']=report['passed']and len(report['cases'])==3 and report['final_protection']['all_exact']
        with(out/'rollback-controls.json').open('xb')as stream:stream.write(OWN.encode(report))
        if active is None:OWN.need(report['passed'],'Rollback control source/proof protection failed')
    print(json.dumps(dict(passed=True,disposable_cases=3,canonical_changed=False)))


if __name__=='__main__':main()
