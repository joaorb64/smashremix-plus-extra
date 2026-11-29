"""Own source30 reach successor, preserving the original failed ground study."""
from scripts.zangief.ground_motion_data_v1 import *
from scripts.zangief import ground_motion_data_v1 as OLD
WITNESS=ROOT/'artifacts/zangief/ground-reach-diagnosis-v1/witness-v1/first-reach-witness.json'
WITNESS_SHA='71839ccc172ec18bacb1d6137e6c138251994b09cf156822e791315e65f80ed1'
# Reversible visual pelvis defaults, fractions of Zangief's own measured leg.
# This is not a solver epsilon, source scale, physics or reach-cap change.
RESERVE_FRACTION=.00025
MAX_LOWERING_FRACTION=.02


def causal_guard():
    w=read(WITNESS)
    need(sha(WITNESS)==WITNESS_SHA and w['measurement_completed']and w['original_author_failure_reproduced']and
         not w['source_saved']and not w['native_executed']and w['source_sha256']==SOURCE and
         w['canonical43_RAW_unchanged']and w['all23_Actions_assets_unchanged']and w['original_solver_not_substituted']and
         (w['first_failed_pose']['slot'],w['first_failed_pose']['tick'])==('GROUND_WALK_SLOW',1)and
         len(w['solver_calls'])==2 and w['solver_calls'][0]['passed']and not w['solver_calls'][1]['passed']and
         w['solver_calls'][1]['side']=='R'and w['solver_calls'][1]['original_guard_upper_epsilon']==5e-6,
         'Actual unmodified Zangief two-leg first-reach witness required')
    return w


def base():
    causal_guard();return OLD.base()


def require_study(study,author_sha):
    study=Path(study);a=read(study/'authoring.json')
    need(len(author_sha)==64 and sha(study/'authoring.json')==author_sha and a['pass_all']and
         a['schema']=='zangief-source23-original-ground7-reach-v2'and a['base_source_sha256']==SOURCE and
         a['actual_source_Actions']==30 and a['protected23_save_reload_reexports_exact']and sha(a['candidate'])==a['candidate_sha256'],
         'Actual completed fresh measured-reach source30/readback required')
    need(a['data_sha256']==sha(__file__)and a['scene_helper_sha256']==sha(ROOT/'scripts/zangief/ground_reach_scene_v2.py')and
         a['helper_sha256']==sha(ROOT/'scripts/zangief/author_ground_reach_v2.py')and len(a['preserved23_actions'])==23 and
         len(a['new7_actions'])==7 and set(a['new_animation_reports'])==set(MOTIONS)and
         a['actual_causal_witness_sha256']==WITNESS_SHA and a['original_solve_leg_and_epsilon_unchanged']and
         a['declared_reach_reserve_fraction']==RESERVE_FRACTION and a['declared_lowering_bound_fraction']==MAX_LOWERING_FRACTION,
         'Same own source/clock/original solver and explicit reach-pose recipe required')
    base();return a
