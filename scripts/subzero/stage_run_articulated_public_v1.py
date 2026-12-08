"""Stage the exact private97 as an incrementally reviewed public97; never install."""
import argparse
from pathlib import Path
import shutil
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.subzero import run_articulated_private_contract_v1 as C
from scripts.subzero import run_articulated_public_contract_v1 as P


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package',type=Path,required=True)
    parser.add_argument('--root-review',type=Path,required=True)
    parser.add_argument('--output-dir',type=Path,required=True)
    parser.add_argument('--report',type=Path,required=True)
    args = parser.parse_args()
    package,review_path,output,report_path = (p.resolve() for p in
        (args.package,args.root_review,args.output_dir,args.report))
    artifacts = (ROOT/'artifacts/subzero').resolve()
    if (output.exists() or report_path.exists() or not output.is_relative_to(artifacts)
            or not report_path.is_relative_to(artifacts) or report_path.is_relative_to(output)
            or output.is_relative_to(report_path)
            or output.is_relative_to(package) or package.is_relative_to(output)
            or report_path.is_relative_to(package) or output == review_path
            or review_path.is_relative_to(output) or report_path == review_path):
        raise ValueError('Fresh disjoint artifact stage/report; preserve every input')
    result = dict(schema='subzero-run-articulated-public97-staging-v1',passed=False,
        installed=False,actor_File_residency_physics_8Mi_RSP_GPU_or_manual_accepted=False)
    failure = None
    before = None
    hashes = {}
    try:
        P.complete_pins()
        view = C.guard(package)
        before = view['RAW']
        if C.sha(C.safe(package,'export-manifest.json')) != P.COMPILED_SOURCE97_MANIFEST_SHA:
            raise ValueError('First stage must use the exact actual compiled private97 source subject')
        review_raw = review_path.read_bytes()
        P.validate_review(review_raw)
        hashes = {str(p):C.sha(p) for p in (Path(__file__),Path(C.__file__),Path(P.__file__),review_path)}
        output.mkdir(parents=True)
        for name in sorted(before):
            target = output/name
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(C.safe(package,name),target)
        (output/'animation_sources.json').write_bytes(C.encode(P.bindings(view['profile'])))
        (output/'export-manifest.json').write_bytes(C.encode(P.manifest(output,view['profile'],
            view['historical95_manifest'],review_raw)))
        final = P.guard(output)
        changed = sorted(n for n in before if final['RAW'][n] != before[n])
        if changed != ['animation_sources.json','export-manifest.json']:
            raise ValueError('Public staging must change exactly the current binding status/manifest')
        result.update(passed=True,helper_sha256=C.sha(Path(__file__)),readset_RAW=hashes,
            private97_RAW=before,public97_RAW=final['RAW'],changed_from_private97=changed,
            source60_sha256=C.SOURCE60,original_source59_sha256=C.SOURCE59,
            active_clips=59,source_actions=60,original92_physical_paths_exact=True,
            root_review_sha256=C.digest(review_raw),output=str(output),
            compiled_private97_manifest_sha256=P.COMPILED_SOURCE97_MANIFEST_SHA,
            original_private_proof_retained_as_history=True,canonical_public_repeat_still_required=True)
    except BaseException as exc:
        failure = exc
        result.update(exception_type=type(exc).__name__,exception=str(exc),
            traceback=''.join(traceback.format_exception(type(exc),exc,exc.__traceback__)))
    finally:
        result['input_package_unchanged'] = before is not None and C.inventory(package) == before
        result['helpers_review_unchanged'] = bool(hashes) and all(C.sha(Path(p)) == h for p,h in hashes.items())
        if result['passed'] and not (result['input_package_unchanged'] and result['helpers_review_unchanged']):
            result['passed'] = False
            if failure is None:
                failure = ValueError('Public staging changed a protected input')
        report_path.parent.mkdir(parents=True,exist_ok=True)
        if (report_path.resolve() != report_path or report_path.is_relative_to(package)
                or report_path.is_relative_to(output)):
            raise ValueError('Report parent resolution changed into an input/output')
        with report_path.open('xb') as stream:
            stream.write(C.encode(result))
    if failure is not None:
        raise failure.with_traceback(failure.__traceback__)
    print(C.encode(dict(passed=True,files=len(result['public97_RAW']),installed=False)).decode())


if __name__ == '__main__':
    main()
