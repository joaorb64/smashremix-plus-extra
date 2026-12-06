"""RAW-text transport correction over the actual successful60-file export.

Copy-only root job: no Blender, serializer, source save, install or build. V1's
parent failure/source export remain immutable; every SHA predicate is retained.
"""
import argparse
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.drmundo import arrival_resource_contract_v1 as F
from scripts.drmundo import arrival_package_v1 as K
from scripts.drmundo import export_arrival_v2 as R
EXPORT=ROOT/'artifacts/drmundo/exports/20261206-210137-068210/actual-source-export'
EXPORT_SHA='f74beb2aa6661f31054a9b9b0374d844617c3a9562696714fff233fe2e04fe58'


def main():
    K.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing resource helper only')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--readiness',type=Path,required=True)
    parser.add_argument('--output-dir',type=Path,required=True)
    args=parser.parse_args(); ready=F.read(args.readiness); F.frozen(ready)
    K.need(ready['actual_raw_transport_stage'] is None and K.sha(EXPORT/'source-export.json')==EXPORT_SHA,
           'Fresh composition from the exact actual Blender producer output only')
    output=args.output_dir.resolve()
    K.need(output.is_relative_to(ROOT/'artifacts/drmundo/exports') and not output.exists(),
           'Fresh disjoint ignored stage output')
    source,proof=R.first_subjects(F.SOURCE,F.S.PACKAGE,ROOT/K.NATIVE_PATH)
    proof['actual_source_export_text']=(EXPORT/'source-export.json').read_bytes().decode('utf-8')
    records,prior,actual=K.proof_guard(proof)
    before=K.inventory(F.S.PACKAGE)
    report=K.compose(output,F.S.PACKAGE,source,EXPORT,proof)
    K.validate_stage(output)
    K.need(K.inventory(F.S.PACKAGE)==before and len(report['files'])==269,
           'Copy-only complete269 transport must preserve current265')
    F.frozen(ready)
    receipt=dict(schema='drmundo-actual-RAW-text-composed-arrival269-v2',pass_all=True,
        source_export_path=str(EXPORT),source_export_sha256=EXPORT_SHA,source_sha256=K.SOURCE,
        source_actions=61,native_clips=60,physical_files=269,managed_files=265,
        source_export_was_not_rerun=True,no_source_or_serializer_or_numeric_change=True,
        every_subject_text_reencodes_to_original_RAW_SHA=True,stage=str(output),files=K.inventory(output),
        report_sha256=K.sha(output/'report.json'),canonical265_unchanged=True,
        actual_install_repeat_compiled_public_or_GPU=False,helper_sha256=K.sha(__file__))
    (output.parent/(output.name+'-composition.json')).write_bytes(K.encode(receipt))
    print(str(output.parent/(output.name+'-composition.json')))


if __name__=='__main__':main()
