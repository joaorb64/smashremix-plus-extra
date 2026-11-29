"""Named selected120 zero-rate hold candidate; original source study preserved."""
from pathlib import Path
from scripts.mises.menu_study_data_v1 import *
from scripts.mises.selected_hold_scene_v2 import WITNESS_SHA


def verify_author(folder,source_sha,author_sha):
    folder=Path(folder);r=read(folder/'authoring.json')
    need(sha(folder/'authoring.json')==author_sha and r['schema']=='mises-source-only-selected-menu-hold-author-v2'and
         r['pass_all']and r['candidate_sha256']==source_sha==sha(r['candidate'])and
         (r['original_Actions'],r['total_Actions'])==(25,26)and r['unbound_source_only']and not r['installed']and
         r['final6tick_held_quarters']==25,'Actual saved source26 selected-only hold candidate required')
    raw,current,record=baseline();policy=r['selected_hold_export_policy']
    need(r['protected41_RAW']==raw and r['canonical27_RAW']==current and
         policy['actual_causal_witness_sha256']==WITNESS_SHA and policy['new_packet_sha256']==sha(folder/'animations'/(SLOT+'.bin'))and
         policy['all_pre114_program_bytes_and_quarters_exact']and policy['all121_integer_poses26x9_exact']and
         policy['held_quarters25_all26x9_exact_Idle0']and policy['unchanged_shared_source17_writer']and
         policy==r['saved_readback_export_policy'],'Complete source/serializer/readback/preserved17 policy receipt required')
    return r
