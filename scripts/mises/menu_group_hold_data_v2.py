"""Finite-Win hold source29 successor, retaining old four-menu study contracts."""
from scripts.mises.menu_group_data_v1 import *
from scripts.mises import menu_group_data_v1 as OLD
from scripts.mises.menu_group_hold_scene_v2 import causal_guard, WITNESS_SHA, ROOT_REVIEW_SHA

PINS=dict(author=None,strict2208=None,full_source_packed_visual=None,native_menu=None,
          export=None,install=None,repeat=None,public=None,audio=None)


def baseline():
    causal_guard();return OLD.baseline()


def verify_author(folder,source_sha,author_sha):
    causal_guard();result=OLD.verify_author(folder,source_sha,author_sha)
    for slot in('MENU_WIN1_STUDY','MENU_WIN2_STUDY'):
        row=result['clips'][slot];policy=row['report']['finite_Win_exact_hold_policy']
        need(policy['actual_float_witness_sha256']==WITNESS_SHA and
             policy['actual_float_root_review_sha256']==ROOT_REVIEW_SHA and
             policy['runtime_original_group_counterexample_scalars']>0 and
             policy['source_bases_and_all26_held_locals_exact_Idle0']and policy['all121_integer_poses_exact']and
             policy['all22_static_programs_and_pre114_program_bytes_quarters_exact']and
             policy['zero_rate_intervals']==[114,115,116,117,118,119]and
             policy['new_packet_sha256']==row['packet_sha256']and
             policy['Wait_Lose_LOOP_and_root_STEP_WAIT_and_original17_shared_writer_unchanged'],
             'Actual runtime guarded finite-Win hold source29 required')
    return result
