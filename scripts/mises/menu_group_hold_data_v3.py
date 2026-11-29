"""Own static Python-int transport plus unchanged finite-Win hold proof."""
from scripts.mises.menu_group_hold_data_v2 import *
from scripts.mises import menu_group_hold_data_v2 as OLD
from scripts.mises.menu_group_static_scene_v3 import static_api_causal_guard, FAILURE_SHA

PINS=dict(author=None,strict2208=None,full_source_packed_visual=None,native_menu=None,
          export=None,install=None,repeat=None,public=None,audio=None)


def baseline():
    static_api_causal_guard();return OLD.baseline()


def verify_author(folder,source_sha,author_sha):
    static_api_causal_guard();result=OLD.verify_author(folder,source_sha,author_sha)
    for slot,spec in STUDY.items():
        report=result['clips'][slot]['report'];rows=report['static_packed_integer_API']
        need(report['actual_prior_static_API_failure_sha256']==FAILURE_SHA and len(rows)==22 and
             len({r['joint']for r in rows})==22 and rows[0]['joint']==0 and rows[0]['name']=='root',
             'Actual own22 static-track API records including first root required')
        for row in rows:
            need(row['source_action']==spec['action']and(row['duration'],row['loop'],row['frames'])==
                 (spec['duration'],spec['loop'],spec['duration']+1)and
                 row['actual_raw_Python_type']=='float'and
                 row['original_strict_writer_rejection']=='Packed channels must be signed 16-bit integers'and
                 row['all_finite_integral_int16_before_conversion']and row['every_sampled_value_exact_after_conversion']and
                 row['no_rounding_clamping_or_value_change']and
                 row['actual_first_raw_sample']==row['actual_first_typed_sample'],
                 'Own static endpoints require actual float-type counterexample and exact signed16 Python-int transport')
    return result
