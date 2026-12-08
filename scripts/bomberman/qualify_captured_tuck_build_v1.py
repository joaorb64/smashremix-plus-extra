"""Qualify the exact existing281 assembly with one five-word relocation gate.

Never assembles, edits shared generated inputs, rewrites build.json or runs a CPU.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import traceback

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman import captured_tuck_compiled_subject_v2 as SUBJECT


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('capture','predecessor-source','study','packets','merged-study','cubic-study','output'):
        p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args(); own=SUBJECT.OWN
    own.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing sole root lease required')
    cap=own.chain(a.capture); out=own.chain(a.output,True)
    own.need(not out.exists() and out==own.chain(cap.parent/'qualification-v1',True),
             'Fresh separate sibling qualification-v1 output required')
    kwargs={n:getattr(a,n)for n in ('predecessor_source','study','packets','merged_study','cubic_study')}
    context=SUBJECT.capture_context(cap,**kwargs)
    helpers={n:own.sha((ROOT/n).read_bytes())for n in SUBJECT.HELPERS}
    canonical=own.SAFE.snapshot(own.chain(a.predecessor_source),275)
    delay={n:own.sha((ROOT/n).read_bytes())for n in ('src/InputDelay.asm','smashremix/src/InputDelay.asm')}
    original_ROM=own.sha((ROOT/'smashremix/roms/original.z64').read_bytes())
    out.mkdir(parents=True,exist_ok=False)
    report=dict(schema=SUBJECT.QUAL_SCHEMA,passed=False,assembled_again=False,
        native_or_GPU_or_public_qualified=False,original_build_passed=False,
        original_build_sha256=SUBJECT.BUILD_SHA,original_expected_exception_preserved=True,
        original_two_assembly_steps=[dict(step='append',exit_code=0),dict(step='assemble',exit_code=0)],
        capture=str(cap),capture_inventory=context['inventory'],helpers=helpers)
    try:
        subject,records=SUBJECT.inspect_compiled(cap,context['checked']['parent'],context['files'])
        readback=own.encode(dict(subject.report)); file_ledger=own.encode(dict(
            schema='bomberman-assembled281-actual-File-correspondence-v2',
            actual_new_table=records,only_native_ID_relocation=subject.report['only_native_File_ID_relocation']))
        for name,raw in (('compiled-readback-v2.json',readback),('all-File-correspondence-v2.json',file_ledger)):
            with (out/name).open('xb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
        report.update(passed=True,compiled_readback_sha256=own.sha(readback),
            all_File_correspondence_sha256=own.sha(file_ledger),
            precise_shared_status_relocation=subject.report['precise_shared_status_relocation'])
    except BaseException:
        report['exception']=traceback.format_exc();raise
    finally:
        primary=sys.exc_info()[1];checks={};errors=[]
        for name,fn in (
            ('original_capture_inventory_exact',lambda:SUBJECT.capture_context(cap,**kwargs)['inventory']==context['inventory']),
            ('original_failed_build_RAW_exact',lambda:own.sha((cap/'build.json').read_bytes())==SUBJECT.BUILD_SHA),
            ('qualification_helpers_RAW_exact',lambda:all(own.sha((ROOT/n).read_bytes())==h for n,h in helpers.items())),
            ('canonical275_RAW_exact',lambda:own.SAFE.snapshot(own.chain(a.predecessor_source),275)==canonical),
            ('both_InputDelay_RAW_exact',lambda:all(own.sha((ROOT/n).read_bytes())==h for n,h in delay.items())),
            ('original_ROM_RAW_exact',lambda:own.sha((ROOT/'smashremix/roms/original.z64').read_bytes())==original_ROM)):
            try:checks[name]=bool(fn())
            except BaseException as e:checks[name]=False;errors.append(name+': '+repr(e))
        report['final_protection']=dict(checks=checks,errors=errors,all_exact=all(checks.values())and not errors)
        report['passed']=report['passed']and report['final_protection']['all_exact']
        with (out/'qualification.json').open('x',encoding='utf-8')as f:
            json.dump(report,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
        if primary is None:own.need(report['passed'],'Read-only qualification/protection failed; preserve the negative')
    print(json.dumps(dict(passed=True,assembled_again=False,rom_sha256=SUBJECT.ROM_SHA,
        symbols_sha256=SUBJECT.SYMBOLS_SHA,qualification=str(out))))


if __name__=='__main__':main()
