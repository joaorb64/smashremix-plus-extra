"""Metadata-only public102 staging; never install or change canonical97."""
import argparse
from pathlib import Path
import shutil
import sys
import traceback
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.subzero import entry_low_ready_public_contract_v1 as P
Q,C=P.Q,P.C


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('package','root-review','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args();source=args.package.resolve();review_path=args.root_review.resolve()
    out=P.fresh_output(args.output,[source,review_path.parent])
    P.complete_pins();review_raw=review_path.read_bytes();P.validate_review(review_raw)
    view=Q.guard(source)
    if view['RAW']['export-manifest.json']!=P.PRIVATE_MANIFEST_SHA:
        raise ValueError('Exact actual compiled private102 source required')
    before=view['RAW'];helpers={str(Path(__file__)):C.sha(Path(__file__)),str(Path(P.__file__)):C.sha(Path(P.__file__))}
    report=dict(schema='subzero-entry-low-ready-public102-stage-v1',passed=False,
        private_source=str(source),output=str(out),root_review_sha256=P.ROOT_REVIEW_SHA,
        install_or_fresh_public_compile_accepted=False)
    failure=None;out.mkdir(parents=True,exist_ok=False)
    try:
        package=out/'stage';package.mkdir()
        for name in before:
            target=package/name;target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(C.safe(source,name),target)
        (package/'animation_sources.json').write_bytes(C.encode(P.bindings(view['profile'])))
        (package/'export-manifest.json').write_bytes(C.encode(P.manifest(package,view['profile'],review_raw)))
        public=P.guard(package)
        changed={n for n,h in before.items()if public['RAW'][n]!=h}
        if changed!=P.METADATA or public['private_RAW']!=before:
            raise ValueError('Only exact two metadata changes/full private102 projection permitted')
        report.update(passed=True,metadata_changed=sorted(changed),all100_other_paths_RAW_exact=True,
            source62_sha256=Q.SOURCE62,private102_manifest_sha256=P.PRIVATE_MANIFEST_SHA,
            stage102_RAW=public['RAW'],private102_RAW=before,
            full_SetStatus_GC_actor_8Mi_GPU_or_manual_accepted=False,
            actual_public_ROM_symbols_parity_required_before_adoption=True)
    except BaseException as error:
        failure=error;report.update(passed=False,error=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc()))
    finally:
        try:
            report['inputs_unchanged']=(Q.guard(source)['RAW']==before and C.sha(review_path)==P.ROOT_REVIEW_SHA
                and all(C.sha(Path(p))==h for p,h in helpers.items()))
            if not report['inputs_unchanged']:raise ValueError('Public staging changed an input')
        except BaseException as error:
            report['passed']=False;report['protection_error']=repr(error)
            if failure is None:failure=error
        report['helpers_RAW']=helpers
        with(out/'stage.json').open('xb')as stream:stream.write(C.encode(report))
    if failure is not None:raise failure
    print(C.encode(dict(passed=True,files=102,metadata_changed=report['metadata_changed'],installed=False)).decode())


if __name__=='__main__':main()
