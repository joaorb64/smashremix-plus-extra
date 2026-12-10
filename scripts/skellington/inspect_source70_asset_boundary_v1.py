"""No-save witness for the actual reopened source70 asset guard refusal.

Observe all original asset fields in both preserved65 and saved70, separately
record Python container-type differences and canonical JSON value differences.
No renderer, material preparation, scene export or source repair is invoked.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import traceback

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.skellington import movement_source70_preview_context_v2 as C
from scripts.skellington.import_animation_return import asset_fingerprints, action_fingerprint

AUTHOR_SHA = 'b84332ee19a7524341ee1b30853d890f6dd19dc28e93e35cdd304b4bda9e62c1'


def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()


def differences(actual,expected,path='$'):
    rows = []
    if type(actual) is not type(expected):
        rows.append(dict(path=path,kind='python_type',actual=type(actual).__name__,expected=type(expected).__name__))
    if isinstance(actual,dict) and isinstance(expected,dict):
        if set(actual) != set(expected):
            rows.append(dict(path=path,kind='keys',actual=sorted(actual),expected=sorted(expected)))
        for name in sorted(set(actual)&set(expected)):
            rows.extend(differences(actual[name],expected[name],path+'.'+str(name)))
    elif isinstance(actual,(tuple,list)) and isinstance(expected,(tuple,list)):
        if len(actual) != len(expected):
            rows.append(dict(path=path,kind='length',actual=len(actual),expected=len(expected)))
        for i,(a,b) in enumerate(zip(actual,expected)):
            rows.extend(differences(a,b,path+'['+str(i)+']'))
    elif actual != expected:
        rows.append(dict(path=path,kind='value',actual=actual,expected=expected))
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--study-dir',type=Path,required=True)
    p.add_argument('--output-dir',type=Path,required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    C.need(os.environ.get('BLITZ_HEAVY_LOCK_HELD') == '1','Existing coordinator lease required')
    ctx = C.require_study(a.study_dir,AUTHOR_SHA)
    out = C.fresh_output(ctx,a.output_dir)
    helpers = {str(Path(x).resolve()):C.sha(x) for x in (__file__,C.__file__,
        sys.modules[asset_fingerprints.__module__].__file__)}
    report = dict(schema='skellington-reopened70-complete-asset-boundary-witness-v1',
        diagnostic_completed=False,source_author_sha256=AUTHOR_SHA,source107_RAW=ctx['RAW'],
        helpers_RAW=helpers,snapshots=[],source_saved=False,rendered=False,
        source_native_visual_or_install_accepted=False)
    error = None
    out.mkdir(parents=True)
    try:
        expected = ctx['metadata']['source_assets']
        actuals = []
        for filename,count in (('skellington.blend',65),('movement_feedback.blend',70)):
            bpy.ops.wm.open_mainfile(filepath=str(ctx['package']/filename),load_ui=False)
            actual = asset_fingerprints()
            raw = canonical(actual)
            old65 = {n:action_fingerprint(bpy.data.actions[n]) for n in ctx['metadata']['original65_Actions']}
            delta = differences(actual,expected)
            report['snapshots'].append(dict(source=filename,source_sha256=ctx['RAW'][filename],
                actual_action_count=len(bpy.data.actions),expected_action_count=count,
                original65_Action_fingerprints_exact=old65 == ctx['metadata']['original65_Actions'],
                direct_python_equality=actual == expected,
                complete_canonical_JSON_equality=raw == canonical(expected),
                complete_canonical_JSON_sha256=hashlib.sha256(raw).hexdigest(),
                metadata_canonical_JSON_sha256=hashlib.sha256(canonical(expected)).hexdigest(),
                all_typed_and_value_differences=delta,actual_complete_asset_fingerprints=actual,
                packed_images=[dict(name=i.name,filepath=i.filepath,source=i.source,
                    packed_sha256=hashlib.sha256(i.packed_file.data).hexdigest())
                    for i in bpy.data.images if i.packed_file]))
            C.need(len(bpy.data.actions) == count and old65 == ctx['metadata']['original65_Actions'],
                   'Actual saved Action domains differ')
            actuals.append(raw)
        report.update(diagnostic_completed=True,old65_and_saved70_canonical_assets_exact=actuals[0] == actuals[1],
            proposed_cause_only_JSON_tuple_list_boundary=all(
                x['complete_canonical_JSON_equality'] and x['all_typed_and_value_differences']
                and all(d['kind'] == 'python_type' and d['path'].startswith('$.collections[')
                        and d['actual'] == 'tuple' and d['expected'] == 'list'
                        for d in x['all_typed_and_value_differences']) for x in report['snapshots']))
    except BaseException as exc:
        error = exc
        report.update(exception_type=type(exc).__name__,exception=str(exc),traceback=traceback.format_exc())
    finally:
        try:
            C.unchanged(ctx)
            C.need(all(C.sha(Path(n)) == h for n,h in helpers.items()),'Consumed witness helper changed')
            report['all_source_and_helper_inputs_unchanged'] = True
        except BaseException as exc:
            report.update(diagnostic_completed=False,all_source_and_helper_inputs_unchanged=False,
                preservation_exception=str(exc))
            if error is None:
                error = exc
        (out/'witness.json').write_bytes((json.dumps(report,indent=2,allow_nan=False)+'\n').encode())
    if error is not None:
        raise error.with_traceback(error.__traceback__)
    print(json.dumps(dict(diagnostic_completed=True,
        only_tuple_list_boundary=report['proposed_cause_only_JSON_tuple_list_boundary'],
        report_sha256=C.sha(out/'witness.json'))))


if __name__ == '__main__':
    main()
