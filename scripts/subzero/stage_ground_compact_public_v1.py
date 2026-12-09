"""Pending metadata-only public104 stage; never install or change canonical102."""
import argparse
from pathlib import Path
import shutil
import sys
import traceback

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.subzero import ground_compact_public_contract_v1 as P
Q,C=P.Q,P.C


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('package','integer','quarter','root-review','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    P.complete_pins()  # Pending actual native/root authorities stop before output exists.
    source=args.package.resolve();review_path=args.root_review.resolve()
    integer,quarter=args.integer.resolve(),args.quarter.resolve()
    out=P.fresh_output(args.output,[source,review_path.parent,integer.parent,quarter.parent])
    review_raw=review_path.read_bytes();review=P.validate_review(review_raw)
    observations=P.require_native_files(integer,quarter)
    if not Q.equal(observations,review['native_observations']):
        raise ValueError('Actual two native reports do not match the compact root review')
    view=Q.guard(source);before=view['RAW']
    if before['export-manifest.json']!=P.PRIVATE_MANIFEST_SHA:
        raise ValueError('Exact actually compiled private104 source required')
    if C.encode(P.private_manifest_projection(source,view['profile']))!=C.safe(source,'export-manifest.json').read_bytes():
        raise ValueError('Read-only private-manifest projection differs from frozen actual source')
    protected={str(path.resolve()):C.sha(path) for path in (
        Path(__file__),Path(P.__file__),Path(Q.__file__),integer,quarter,review_path)}
    protected.update({str((ROOT/name).resolve()):digest for name,digest in P.NATIVE_HELPERS.items()})
    report=dict(schema='subzero-ground-compact-public104-stage-v1',passed=False,
        private_source=str(source),output=str(out),root_review_sha256=P.ROOT_REVIEW_SHA,
        fresh_public_compile_install_RSP_GPU_or_manual_accepted=False)
    failure=None;out.mkdir(parents=True,exist_ok=False)
    try:
        package=out/'stage';package.mkdir()
        for name in before:
            target=package/name;target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(C.safe(source,name),target)
        (package/'animation_sources.json').write_bytes(C.encode(P.bindings(view['profile'])))
        (package/'export-manifest.json').write_bytes(C.encode(P.manifest(package,view['profile'],review_raw)))
        public=P.guard(package)
        changed={name for name,digest in before.items() if public['RAW'][name]!=digest}
        if changed!=P.METADATA or public['private_RAW']!=before:
            raise ValueError('Only two metadata changes and exact private104 reverse projection permitted')
        report.update(passed=True,metadata_changed=sorted(changed),all102_other_private_paths_RAW_exact=True,
            stage104_RAW=public['RAW'],private104_RAW=before,source65_sha256=Q.SOURCE,
            actual_native_integer_sha256=P.INTEGER_SHA,actual_native_quarter_sha256=P.QUARTER_SHA,
            native_observations=observations,canonical102_not_modified=True,
            actual_public_ROM_symbols_parity_required_before_adoption=True)
    except BaseException as error:
        failure=error;report.update(passed=False,error=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc()))
    finally:
        try:
            report['inputs_unchanged']=(Q.guard(source)['RAW']==before
                and all(C.sha(Path(name))==digest for name,digest in protected.items()))
            if not report['inputs_unchanged']:raise ValueError('Public stage changed a consumed input')
        except BaseException as error:
            report['passed']=False;report['protection_error']=repr(error)
            if failure is None:failure=error
        report['protected_readset_RAW']=protected
        with (out/'stage.json').open('xb') as stream:stream.write(C.encode(report))
    if failure is not None:raise failure
    print(C.encode(dict(passed=True,files=104,metadata_changed=report['metadata_changed'],installed=False)).decode())


if __name__=='__main__':main()
