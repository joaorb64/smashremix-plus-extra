"""Frozen522 bounds with V4 insertion-only actual keyed-guard provenance."""
import json
import os
from pathlib import Path
import sys
import traceback
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.zangief import audit_punches as A
from scripts.zangief import punch_visual_v2 as D
BASE_AUDIT='202d6575dad7f2cfd8032e8e6577634a8c608e428fc79a18dac5b736de155ca4'

def main():
    argv=sys.argv[sys.argv.index('--')+1:];study=Path(argv[argv.index('--study')+1]).resolve();out=Path(argv[argv.index('--output')+1]).resolve()
    try:
        author=json.loads((study/'authoring.json').read_bytes());v=author['visual_refinement_v2'];g=author['actual_keyed_guard_precision'];fix=author['key_insertion_adapter_v4']
        if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1'or A.contract.sha(A.__file__)!=BASE_AUDIT or not author['pass_all']or author['helper_sha256']!=A.contract.sha(ROOT/'scripts/zangief/author_punches_v4.py')or v['source_revision']!=4 or v['data_sha256']!=A.contract.sha(D.__file__)or v['negative_root_review_sha256']!=D.NEGATIVE_ROOT_REVIEW or set(v['changed_basis_domain'])!=D.CHANGED or not g['all_guard_rows_use_this_one_reference']or not g['no_join_tolerance_change']or not fix['guard_design_timing_joins_geometry_bounds_unchanged']:raise ValueError('Exact actual V4 source/keyed guard/insertion receipt and unchanged frozen strict522 required')
        A.ARMS=set(D.CHANGED);A.main();path=out/'source-native-punch-audit.json';result=json.loads(path.read_bytes());result.update(helper_sha256=A.contract.sha(__file__),frozen_base_audit_helper_sha256=BASE_AUDIT,visual_source_revision=4,single_actual_keyed_guard_reference=True,raw_guard_roundtrip_recorded_in_author_receipt=True,insertion_adapter_recorded_in_author_receipt=True,actual_changed_basis_domain=sorted(D.CHANGED),all_original_bounds_envelopes_and_ready_joins_unchanged=True,full_source_packed_visual_acceptance_pending=True);path.write_bytes(A.contract.encode(result))
    except BaseException:
        out.mkdir(parents=True,exist_ok=True);failure=traceback.format_exc();(out/'exception-v4.txt').write_text(failure,encoding='utf-8',newline='\n');path=out/'source-native-punch-audit.json'
        if path.exists():
            result=json.loads(path.read_bytes());result.update(pass_all=False,visual_V4_exception=failure);path.write_bytes(A.contract.encode(result))
        raise
if __name__=='__main__':main()
