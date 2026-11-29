"""Actual two-static numeric evidence; all old source29 guards retained."""
from scripts.mises.menu_group_hold_data_v3 import *
from scripts.mises import menu_group_hold_data_v3 as OLD
from scripts.mises.menu_group_static_scene_v4 import numerical_causal_guard,NUMERIC_WITNESS_SHA,NUMERIC_ROOT_SHA

PINS=dict(author=None,strict2208=None,full_source_packed_visual=None,native_menu=None,
          export=None,install=None,repeat=None,public=None,audio=None)

def baseline():
    numerical_causal_guard();return OLD.baseline()

def verify_author(folder,source_sha,author_sha):
    numerical_causal_guard();result=OLD.verify_author(folder,source_sha,author_sha)
    for slot,spec in STUDY.items():
        rows=result['clips'][slot]['report']['two_static_guarded_Float64']
        need(len(rows)==2 and{r['joint']for r in rows}=={12,13},'Actual both-joint runtime eligibility for EACH saved take')
        for row in rows:
            need(row['source_action']==spec['action']and row['duration']==spec['duration']and
                 row['quarters']==spec['duration']*4+1 and row['actual_diagnostic_sha256']==NUMERIC_WITNESS_SHA and
                 row['actual_root_sha256']==NUMERIC_ROOT_SHA and row['unchanged_limit']==1e-4 and
                 row['Float64_derived_local_variation']<=1e-4 and row['all_quarter_evaluated_basis_exact']and
                 row['maximum_actual_pose_chain_reconstruction_error']<=row['reconstruction_limit']==2e-7 and
                 row['inherit_scale']=='FULL'and row['inherit_rotation']and row['local_location']and not row['constraints']and
                 row['original_desired_array_for_four_authored_joints_and_other20_static_untouched']and
                 not row['global_SourceScene_sampler_or_source_pose_changed']and row['output_signed16_integer_words_unchanged']and
                 row['all_output_quarter_scalars_exact_original_packed_initial']and
                 row['preguard_static_writer_program_sha256']==row['actual_static_writer_program_sha256'],
                 'Exact guarded numerical eligibility/static output scalar+byte contract')
    return result
