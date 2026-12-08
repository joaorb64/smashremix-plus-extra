"""Light staged-public refusal controls and optional exact two-repeat review.

Run only after root has created a positive public97 stage. Only a fresh owned
scratch copy is mutated; every stage/repeat/source/helper input stays read-only.
This performs no Blender, native execution, build, install or emulator action.
"""
import argparse
import copy
import json
from pathlib import Path
import shutil
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.subzero import run_articulated_public_contract_v1 as P
C = P.C
PRIVATE_EXPORT_SHA = '3be4b0c68abe5e0b595f92e40330b7180b726d300c0fb8236071d091d88b5c84'


def review_repeat(package,receipt,expected_input,stage):
    view = P.guard(package)
    row = C.read(receipt)
    helper = ROOT/'scripts/subzero/export_run_articulated_public_v1.py'
    expected_bindings = json.loads(stage['profile']['historical_bindings_RAW'])
    slots = [s for s,v in expected_bindings.items() if isinstance(v,dict) and 'action' in v]
    historical = {s:stage['profile']['predecessor95_RAW']['animations/'+s+'.bin'] for s in slots}
    if (row['schema'] != 'subzero-run-articulated-public97-matched-export-v1'
            or row['passed'] is not True or row['mode'] != 'canonical-owned97-public-repeat'
            or row['producer_sha256'] != C.sha(helper)
            or row['contract_sha256'] != P.PRIVATE_CONTRACT_SHA
            or row['public_contract_sha256'] != C.sha(Path(P.__file__))
            or row['root_review_sha256'] != P.ROOT_REVIEW_SHA
            or row['source60_sha256'] != C.SOURCE60 or row['historical_source59_sha256'] != C.SOURCE59
            or row['actual_input_package_RAW'] != expected_input
            or row['generated97_RAW'] != view['RAW'] or view['RAW'] != stage['RAW']
            or row['original95_inputs_RAW'] != stage['profile']['predecessor95_RAW']
            or row['active_slots59'] != slots or len(slots) != 59
            or row['all59_historical_native_exports'] != historical
            or row['canonical97_RAW_repeat_exact'] is not True
            or row['all_other58_packets_RAW_exact'] is not True
            or row['fresh_source_model_Main_RAW_exact'] is not True
            or row['source_helper_donor_readset_unchanged'] is not True
            or row['compiled_native_heap_GPU_public_dispatch_or_install_accepted'] is not False):
        raise ValueError('Fresh public export receipt does not prove this complete actual97 repeat')
    if (C.encode(row['readset_before']) != C.encode(row['readset_after'])
            or row['readset_before']['producer']['sha256'] != C.sha(helper)
            or row['readset_before']['public_contract']['sha256'] != C.sha(Path(P.__file__))):
        raise ValueError('Actual export helper/read-set proof differs')
    expected_report = stage['records']['authoring']['candidate_native']
    if json.dumps(row['new_RUN_report'],sort_keys=True,allow_nan=False) != json.dumps(expected_report,sort_keys=True,allow_nan=False):
        raise ValueError('Actual fresh RUN serializer report differs from the authenticated source authority')
    return dict(package=str(package),receipt=str(receipt),receipt_sha256=C.sha(receipt),
        complete97_RAW=view['RAW'],source59_sha256=C.SOURCE59,source60_sha256=C.SOURCE60,
        all_other58_packets_RAW_exact=True,profile_RAW_exact=True,
        compiled_private_projection_sha256=view['compiled_private_projection_sha256'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stage',type=Path,required=True)
    parser.add_argument('--scratch',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--repeat1',type=Path)
    parser.add_argument('--receipt1',type=Path)
    parser.add_argument('--repeat2',type=Path)
    parser.add_argument('--receipt2',type=Path)
    args = parser.parse_args()
    values = (args.repeat1,args.receipt1,args.repeat2,args.receipt2)
    if any(v is not None for v in values) and not all(v is not None for v in values):
        raise ValueError('Exactly both fresh repeat packages and both receipts, or none')
    stage,scratch,output = (p.resolve() for p in (args.stage,args.scratch,args.output))
    inputs = [stage]+[p.resolve() for p in values if p is not None]
    artifacts = (ROOT/'artifacts/subzero').resolve()
    if (scratch.exists() or output.exists() or not scratch.is_relative_to(artifacts)
            or not output.is_relative_to(artifacts) or output.is_relative_to(scratch)
            or scratch.is_relative_to(output)
            or any(scratch.is_relative_to(p) or p.is_relative_to(scratch) or output.is_relative_to(p)
                   for p in inputs)):
        raise ValueError('Fresh disjoint artifact scratch/report required')
    result = dict(schema='subzero-run-articulated-public97-refusal-repeat-review-v1',passed=False,
        refusal_controls=[],two_fresh_public_repeats_accepted=False,
        new_native_build_install_RSP_GPU_or_manual_execution=False)
    before,helpers,failure = {},{},None
    try:
        view = P.guard(stage)  # A real positive stage is mandatory, never manufactured here.
        before[str(stage)] = view['RAW']
        paths = [Path(__file__),Path(P.__file__),Path(C.__file__),
            ROOT/'scripts/subzero/export_run_articulated_private_v2.py',
            ROOT/'scripts/subzero/export_run_articulated_public_v1.py']
        helpers = {str(p):C.sha(p) for p in paths}
        if C.sha(paths[3]) != PRIVATE_EXPORT_SHA:
            raise ValueError('Historical private producer changed')
        scratch.mkdir(parents=True)
        for name in sorted(view['RAW']):
            target = scratch/name
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(C.safe(stage,name),target)
        if P.guard(scratch)['RAW'] != view['RAW']:
            raise ValueError('Scratch must begin as an exact positive actual97 copy')
        raw = C.safe(scratch,'export-manifest.json').read_bytes()
        original = json.loads(raw)
        mutations = []
        wrong = copy.deepcopy(original)
        wrong[P.MARKER+'_wrong'] = wrong.pop(P.MARKER)
        mutations.append(('wrong_current_marker',wrong))
        stale = copy.deepcopy(original)
        old_review = json.loads(stale[P.MARKER]['root_review_RAW'])
        old_review['integer_sha256'] = '0'*64
        stale_review = C.encode(old_review)
        stale[P.MARKER]['root_review_RAW'] = stale_review.decode()
        stale[P.MARKER]['root_review_sha256'] = C.digest(stale_review)
        mutations.append(('stale_embedded_review_even_with_updated_local_digest',stale))
        rewritten_history = copy.deepcopy(original)
        rewritten_history[C.MARKER]['full_acting_or_native_or_public_accepted'] = True
        mutations.append(('historical_private_approval_cannot_be_rewritten',rewritten_history))
        for name,current in mutations:
            C.safe(scratch,'export-manifest.json').write_bytes(C.encode(current))
            try:
                P.guard(scratch)
            except ValueError as exc:
                result['refusal_controls'].append(dict(name=name,rejected=True,reason=str(exc)))
            else:
                raise AssertionError('Public guard accepted corruption: '+name)
            finally:
                C.safe(scratch,'export-manifest.json').write_bytes(raw)
            if P.guard(scratch)['RAW'] != view['RAW']:
                raise ValueError('A negative control did not restore the actual positive97')
        if values[0] is not None:
            repeat1,receipt1,repeat2,receipt2 = (p.resolve() for p in values)
            if len({stage,repeat1,repeat2}) != 3:
                raise ValueError('Two independently fresh repeat outputs are required')
            before[str(repeat1)],before[str(repeat2)] = C.inventory(repeat1),C.inventory(repeat2)
            helpers[str(receipt1)],helpers[str(receipt2)] = C.sha(receipt1),C.sha(receipt2)
            first = review_repeat(repeat1,receipt1,view['RAW'],view)
            second = review_repeat(repeat2,receipt2,first['complete97_RAW'],view)
            result.update(two_fresh_public_repeats_accepted=True,repeat1=first,repeat2=second)
        result.update(passed=True,mode='refusals_and_two_fresh_repeats' if values[0] is not None else 'stage_refusals_only',
            root_review_sha256=P.ROOT_REVIEW_SHA,integer_sha256=P.INTEGER_SHA,quarter_sha256=P.QUARTER_SHA,
            source_actions=60,active_clips=59,stage97_RAW=view['RAW'],source_profile_sha256=view['RAW'][C.PROFILE],
            original92_physical_paths_exact=True,all_other58_packets_RAW_exact=True,
            historical_private_proof_scope_retained=True,
            compiled_private_projection_sha256=view['compiled_private_projection_sha256'],
            full_acting_actor_File_residency_physics_8Mi_RSP_GPU_or_manual_accepted=False)
    except BaseException as exc:
        failure = exc
        result.update(exception_type=type(exc).__name__,exception=str(exc),
            traceback=''.join(traceback.format_exception(type(exc),exc,exc.__traceback__)))
    finally:
        result['input_packages_unchanged'] = bool(before) and all(C.inventory(Path(p)) == raw for p,raw in before.items())
        result['helpers_receipts_unchanged'] = bool(helpers) and all(C.sha(Path(p)) == h for p,h in helpers.items())
        result['helper_receipt_RAW'] = helpers
        if result['passed'] and not (result['input_packages_unchanged'] and result['helpers_receipts_unchanged']):
            result['passed'] = False
            if failure is None:
                failure = ValueError('Read-only public audit changed a protected input')
        output.parent.mkdir(parents=True,exist_ok=True)
        if output.resolve() != output:
            raise ValueError('Report parent resolution changed')
        with output.open('xb') as stream:
            stream.write(C.encode(result))
    if failure is not None:
        raise failure.with_traceback(failure.__traceback__)
    print(C.encode(dict(passed=True,refusals=len(result['refusal_controls']),
        two_fresh_repeats=result['two_fresh_public_repeats_accepted'])).decode())


if __name__ == '__main__':
    main()
