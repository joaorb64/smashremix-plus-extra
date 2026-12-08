"""Strict private278 runtime-only overlay over the real matched277 parent."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import traceback
from types import MappingProxyType

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman import lower_grab_compiled_subject_v2 as PARENT

SAFE=PARENT.SOURCE.PREDECESSOR
SCHEMA='bomberman-private-capture-wait-alignment-source278-v1'
PARENT_BUILD_SHA='f20f99ea952955964c7f18dcaf172bc28b40af073b99a0143db0cb16d8eb1859'
PARENT_ROM_SHA='6791f59f996d974666e2474e4467f25ba770bd5e2adaa586ca25c552b2441313'
PARENT_SYMBOLS_SHA='88aa0dfa4ee4c9fffbdc3ca52f90a551ec13abf0dc41167b0f62f4dbb0fe2e86'
WRAPPER=ROOT/'scripts/bomberman/runtime/capture_wait_alignment_v1.asm'
WRAPPER_SHA='5bedfb7b084a813fb676f1bb007a94731e19337801ba8bac16c6204f5924c85b'
NEW_FILE='BombermanCaptureAlignment.asm'
CHANGED=frozenset(('main.asm','source-manifest.json'))


def sha(raw):return hashlib.sha256(raw).hexdigest()


def need(ok,message):
    if not ok:raise ValueError(message)


def chain(path,missing=False):
    p=Path(path)
    return SAFE.chain(p if p.is_absolute()else Path.cwd()/p,missing=missing)


def encode(value):return (json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()


def rewrite_main(raw):
    lines=['scope action_changed_: {','lw a0,4(a0)','j BombermanSprites.ensure_','nop','}']
    found=[]
    for nl in(b'\r\n',b'\n'):
        old=nl.join(x.encode()for x in lines)+nl
        if raw.count(old):found.append((nl,old))
    need(len(found)==1 and raw.count(found[0][1])==1,'Exact original callback block required')
    need(b'BombermanCaptureAlignmentV1'not in raw and b'BombermanCaptureAlignment.asm'not in raw,
         'Alignment overlay already present')
    nl,old=found[0]
    new=nl.join(x.encode()for x in('include "BombermanCaptureAlignment.asm"',
        'scope action_changed_: {','j BombermanCaptureAlignmentV1.action_changed_','nop','}'))+nl
    return raw.replace(old,new)


def proposal(parent_files,wrapper_raw):
    parent=dict(parent_files)
    need(len(parent)==277 and NEW_FILE not in parent,'Actual complete277 parent required')
    need(sha(wrapper_raw)==WRAPPER_SHA,'Exact reviewed private wrapper required')
    manifest=json.loads(parent['source-manifest.json'])
    need(len(manifest['files'])==234 and 'owned_capture_wait_alignment'not in manifest,
         'Actual matched277 managed domain differs')
    need(all(n in parent and sha(parent[n])==h for n,h in manifest['files'].items()),
         'Parent managed hashes differ')
    files=dict(parent);files['main.asm']=rewrite_main(parent['main.asm']);files[NEW_FILE]=wrapper_raw
    manifest['files']['main.asm']=sha(files['main.asm']);manifest['files'][NEW_FILE]=sha(wrapper_raw)
    manifest['owned_capture_wait_alignment']=dict(schema=SCHEMA,parent_build_sha256=PARENT_BUILD_SHA,
        parent_rom_sha256=PARENT_ROM_SHA,wrapper_sha256=WRAPPER_SHA,
        previous_action=171,new_action=172,private_runtime_only=True,
        native_qualification_accepted=False,captured_posture_binding_changed=False)
    files['source-manifest.json']=encode(manifest)
    need(len(files)==278 and set(files)==set(parent)|{NEW_FILE},'Full private278 inventory differs')
    need({n for n in parent if files[n]!=parent[n]}==CHANGED,'Unexpected parent source change')
    need(all(files[n]==b for n,b in parent.items()if n not in CHANGED),'Protected parent source bytes differ')
    return MappingProxyType(files)


def parent_subject(capture,predecessor,study,packets):
    cap=chain(capture)
    need(sha(chain(cap/'build.json').read_bytes())==PARENT_BUILD_SHA,'Actual parent build receipt required')
    return PARENT.read_subject(cap,predecessor_source=chain(predecessor),study=chain(study),packets=chain(packets),
        expected_rom_sha256=PARENT_ROM_SHA,expected_symbols_sha256=PARENT_SYMBOLS_SHA)


def guard(source,capture,predecessor,study,packets):
    parent=parent_subject(capture,predecessor,study,packets)
    wrapper=chain(WRAPPER).read_bytes()
    files=proposal(parent.source_files,wrapper)
    actual=SAFE.snapshot(chain(source),278)
    need(actual==dict(files),'Actual full278 is not the exact runtime-only overlay')
    return parent,files


def materialize(files,destination):
    out=chain(destination,True)
    need(not out.exists() and out.is_relative_to(ROOT/'artifacts/bomberman'),'Fresh own private path required')
    out.mkdir(parents=True,exist_ok=False)
    for name,raw in sorted(files.items()):
        p=out.joinpath(*SAFE.relative(name));chain(p.parent,True);p.parent.mkdir(parents=True,exist_ok=True);chain(p.parent)
        with p.open('xb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
    need(SAFE.snapshot(out,278)==dict(files),'Materialized full278 differs')
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in('base-capture','predecessor-source','study','packets','output'):p.add_argument('--'+n,type=Path,required=True)
    args=p.parse_args()
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing root lease required for artifact preparation')
    cap,canonical,study,packets=map(chain,(args.base_capture,args.predecessor_source,args.study,args.packets))
    out=chain(args.output,True)
    need(not out.exists() and out.is_relative_to(ROOT/'artifacts/bomberman'),'Fresh artifact output required')
    for protected in(cap,canonical,study,packets,ROOT/'extra_characters/Bomberman'):
        need(not(out==protected or out.is_relative_to(protected)or protected.is_relative_to(out)),'Output overlaps a protected subject')
    parent=parent_subject(cap,canonical,study,packets)
    wrapper=chain(WRAPPER).read_bytes();files=proposal(parent.source_files,wrapper)
    consumed=PARENT.SOURCE.proposal(canonical,study,packets)['consumed']
    canonical_before=SAFE.snapshot(canonical,275)
    helpers={str(chain(ROOT/n)):sha(chain(ROOT/n).read_bytes())for n in(
        'scripts/bomberman/capture_alignment_source_v1.py','scripts/bomberman/lower_grab_compiled_subject_v2.py',
        'scripts/bomberman/lower_grab_matched_contract_v1.py','scripts/bomberman/runtime/capture_wait_alignment_v1.asm')}
    watched={cap/'build.json':chain(cap/'build.json').read_bytes(),cap/'matched-export.json':chain(cap/'matched-export.json').read_bytes()}
    out.mkdir(parents=True,exist_ok=False)
    report=dict(schema=SCHEMA,passed=False,installed=False,phase='prepare-private278-overlay',
        base_capture=str(cap),predecessor_source=str(canonical),study=str(study),packets=str(packets),
        parent_build_sha256=PARENT_BUILD_SHA,parent_ROM_sha256=PARENT_ROM_SHA,parent_symbols_sha256=PARENT_SYMBOLS_SHA,
        parent_source277_RAW={n:sha(b)for n,b in parent.source_files.items()},
        source_inputs_RAW={n:sha(b)for n,b in files.items()},helpers=helpers,
        changed_parent_paths=sorted(CHANGED),added_path=NEW_FILE,
        source55_and_all198_packet_bytes_preserved=True,posture_binding_changed=False,
        compiled_or_native_or_GPU_accepted=False)
    try:
        dest=materialize(files,out/'inputs')
        guard(dest,cap,canonical,study,packets)
        report.update(passed=True,phase='complete-private278-overlay',stage=str(dest),
            actual_full278_RAW_exact=True,managed_file_count=len(json.loads(files['source-manifest.json'])['files']))
    except BaseException:
        report['exception']=traceback.format_exc()
        raise
    finally:
        checks=dict(parent_source277_exact=SAFE.snapshot(cap/'inputs',277)==dict(parent.source_files),
            canonical275_exact=SAFE.snapshot(canonical,275)==canonical_before,
            actual_parent_receipts_exact=all(chain(n).read_bytes()==b for n,b in watched.items()),
            original_proof_inputs_exact=all(sha(chain(n).read_bytes())==h for n,h in consumed.items()),
            helpers_exact=all(sha(chain(n).read_bytes())==h for n,h in helpers.items()))
        report['final_protection']=dict(checks=checks,all_exact=all(checks.values()))
        report['passed']=report['passed']and all(checks.values())
        with(out/'overlay.json').open('x',encoding='utf-8')as f:json.dump(report,f,indent=2);f.write('\n')
        need(all(checks.values()),'Overlay parent/proof inputs changed')
    print(json.dumps(dict(passed=report['passed'],source_count=278,compiled_or_native_accepted=False)))


if __name__=='__main__':main()
