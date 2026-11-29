"""Fresh complete51 candidate only after actual movie/export/native proofs."""
import argparse
import os
from pathlib import Path
import shutil
import sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.zangief import punch_contract_v2 as C


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--package',type=Path,default=ROOT/'extra_characters/Zangief');p.add_argument('--export',dest='export_dir',type=Path,required=True);p.add_argument('--native',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();package,export,out=map(lambda p:p.resolve(),(a.package,a.export_dir,a.output));before=C.inventory(package)
    if out.exists():raise FileExistsError('Preserve every matched candidate')
    base=C.read(export/'punch-proof-base.json');C.validate_base(base)
    if before!=base['predecessor43_RAW']:raise ValueError('Exact original43 must remain unchanged before candidate stage')
    proof=C.complete_proof(base,export/'punch-export.json',a.native);receipt=C.read(export/'punch-export.json')
    if any(C.sha(export/n)!=row['sha256']for n,row in receipt['files'].items()):raise ValueError('Actual source/native export changed')
    shutil.copytree(package,out)
    for name in receipt['files']:
        target=out/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(export/name,target)
    (out/'jab-source.json').write_bytes(C.encode(proof));(out/'main.asm').write_bytes(C.main_source(proof));(out/'animation_sources.json').write_bytes(C.source_bindings(proof));(out/'export-manifest.json').write_bytes(C.encode(C.manifest(out,proof)));C.guard(out,require_first=False)
    if C.inventory(package)!=before:raise ValueError('Candidate staging changed canonical43')
    report=dict(pass_all=True,installed=False,physical_inputs=51,source_Actions=23,native_clips=23,all51_RAW=C.inventory(out),original43_RAW=before,protected39_RAW_exact=True,source_proof_sha256=C.sha(out/'jab-source.json'),helper_sha256=C.sha(__file__),new_compiled_native_qualification_pending=True)
    (out.parent/(out.name+'-stage-report.json')).write_bytes(C.encode(report));print(C.encode(dict(pass_all=True,physical_inputs=51,installed=False)).decode())


if __name__=='__main__':main()
