"""Run frozen strict522 math on measured visual V2's declared spine/arm domain.

All geometry, region envelopes, floor/sole, ready/loop joins and original17
preservation checks come from the unchanged successful audit. Changing the
acting domain does not change an acceptance bound.
"""
import json
import os
from pathlib import Path
import sys
import traceback

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.zangief import audit_punches as A
from scripts.zangief import punch_visual_v2 as D

BASE_AUDIT='202d6575dad7f2cfd8032e8e6577634a8c608e428fc79a18dac5b736de155ca4'
V1_SOURCE='d94919bc25c662f05c9c9331aa9115214a4fba613c5d0eee6df1427caa30e45b'


def main():
    argv=sys.argv[sys.argv.index('--')+1:];study=Path(argv[argv.index('--study')+1]).resolve();out=Path(argv[argv.index('--output')+1]).resolve()
    try:
        if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1' or A.contract.sha(Path(A.__file__))!=BASE_AUDIT:raise ValueError('Exact frozen strict522 helper and sole lease required')
        author=json.loads((study/'authoring.json').read_bytes());v2=author['visual_refinement_v2']
        if not author['pass_all'] or author['helper_sha256']!=A.contract.sha(ROOT/'scripts/zangief/author_punches_v2.py') or v2['data_sha256']!=A.contract.sha(Path(D.__file__)) or v2['negative_root_review_sha256']!=D.NEGATIVE_ROOT_REVIEW or v2['preserved_V1_source_sha256']!=V1_SOURCE or set(v2['changed_basis_domain'])!=D.CHANGED or not v2['pelvis_feet_hand_finger_bases_exact']:raise ValueError('Actual measured source V2 receipt and declared only-spine/four-arm acting required')
        A.ARMS=set(D.CHANGED);A.main();path=out/'source-native-punch-audit.json';result=json.loads(path.read_bytes())
        result.update(helper_sha256=A.contract.sha(__file__),frozen_base_audit_helper_sha256=BASE_AUDIT,visual_refinement_v2=dict(author_data_sha256=v2['data_sha256'],negative_root_review_sha256=D.NEGATIVE_ROOT_REVIEW,preserved_V1_source_sha256=V1_SOURCE,actual_changed_basis_domain=sorted(D.CHANGED),pelvis_feet_hand_finger_bases_unchanged=True,all522_geometry_5742_original_hurt_regions_92_hands_204_ready_joins_same_bounds=True,full_source_packed_visual_review_pending=True))
        path.write_bytes(A.contract.encode(result))
    except BaseException:
        out.mkdir(parents=True,exist_ok=True);failure=traceback.format_exc();(out/'exception-v2.txt').write_text(failure,encoding='utf-8',newline='\n')
        path=out/'source-native-punch-audit.json'
        if path.exists():
            result=json.loads(path.read_bytes());result.update(pass_all=False,visual_V2_exception=failure);path.write_bytes(A.contract.encode(result))
        raise


if __name__=='__main__':main()
