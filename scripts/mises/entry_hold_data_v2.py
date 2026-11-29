"""Named unbound entry source27 zero-rate hold candidate, not native binding."""
from scripts.mises.entry_study_data_v1 import *
from scripts.mises.entry_hold_scene_v2 import WITNESS_SHA


def verify_author(folder,source_sha,author_sha):
    folder=Path(folder);r=read(folder/'authoring.json')
    need(sha(folder/'authoring.json')==author_sha and r['schema']=='mises-source-only-entry-hold-author-v2'and
         r['pass_all']and r['candidate_sha256']==source_sha==sha(r['candidate'])and
         (r['original_Actions'],r['total_Actions'])==(25,27)and r['unbound_source_only']and not r['installed'],
         'Actual saved unbound entry27 verified-hold candidate required')
    raw,current,record=baseline()
    need(r['protected41_RAW']==raw and r['canonical27_RAW']==current and set(r['clips'])==set(STUDY)and
         r['entry_handoff']['source_basis_error']<=2e-5 and r['entry_handoff']['all26_native_format_channels_exact'],
         'Full source25/current27/prospective41 and exact90→0 handoff required')
    for slot,spec in STUDY.items():
        policy=r['entry_hold_export_policies'][slot]
        need(policy==r['saved_readback_hold_export_policies'][slot]and
             policy['actual_selected_causal_witness_sha256']==WITNESS_SHA and policy['duration']==spec['duration']and
             policy['new_packet_sha256']==sha(folder/'animations'/(slot+'.bin'))==r['clips'][slot]['packet_sha256']and
             policy['actual_all_bone_source_Idle_bases_exact']and policy['all26_source_locals_constant']and
             policy['all_original_integer_26x9_words_exact']and policy['all_prehold_program_bytes_and_quarters_exact']and
             policy['all25_held_quarters26x9_Idle0_exact']and policy['shared_source17_writer_and_source_Actions_unchanged'],
             'Actual reconstructed cause/serializer/save-readback hold receipt required for each finite role')
    return r
