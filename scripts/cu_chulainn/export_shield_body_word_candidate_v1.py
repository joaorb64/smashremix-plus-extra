"""Fresh derived export from immutable body29 using the explicit source policy.

Coordinator-only Blender job. Reexports each new clip twice from source and
all protected16 with the unchanged default writer. It never saves the scene.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import traceback

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
from scripts.cu_chulainn import inspect_weapon_source as inspect
from scripts.cu_chulainn import shield_body_word_codec_v1 as C
from scripts.cu_chulainn.shield_body_data_v1 import STUDY, verify_author, reference_inventory, require_mapping
from scripts.blitz_humanoid.export_animation import export_action


def main():
    C.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator existing sole lease required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--readiness', type=Path, required=True)
    p.add_argument('--readiness-sha256', required=True)
    p.add_argument('--output-dir', type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    C.need(C.sha(a.readiness) == a.readiness_sha256, 'Actual reviewed export readiness changed')
    ready = C.read(a.readiness)
    C.need(ready['schema'] == 'cu-new2-source-word-policy-ready-v1'
           and ready['actual_derived_export_positive'] is None
           and ready['actual_point_root_review_sha256'] == C.ROOT_WITNESS_REVIEW_SHA
           and C.sha(C.ROOT_WITNESS_REVIEW) == C.ROOT_WITNESS_REVIEW_SHA,
           'Literal actual point/root causal proof required; no anticipated export')
    frozen = {**ready['helper_sha256'], **ready['actual_input_RAW_sha256']}
    C.need(all(C.sha(ROOT/n) == h for n, h in frozen.items()), 'Frozen source/input/helper changed')
    out = a.output_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)
    result = dict(schema='cu-one-word-shield-body-codec-candidate-v1', pass_export_integrity=False,
                  installed=False, strict642_7062_joins_accepted=False, native_or_visual_accepted=False,
                  source_sha256=C.SOURCE_SHA, original_author_sha256=C.AUTHOR_SHA,
                  actual_point_witness_sha256=C.WITNESS_SHA,
                  actual_point_root_review_sha256=C.ROOT_WITNESS_REVIEW_SHA,
                  codec_helper_sha256=C.sha(C.__file__), producer_sha256=C.sha(__file__),
                  source_writer_sha256=C.sha(ROOT/'scripts/cu_chulainn/export_shield_body_words_v1.py'),
                  readiness_sha256=a.readiness_sha256, native_motion_flags=1,
                  actual_body_order=list(range(4,29)), pointer_count=26,
                  unused_compatibility_slot25_preserved=True, source_not_saved=True,
                  source_rounding_policy=dict(slot=C.COMPACT, joint=10, bone='upper_arm.R',
                                              tick=20, channel='rz', nearest_code=-18,
                                              chosen_neighbor_code=-19, scale=512), clips={})

    def save():
        (out/'codec-candidate.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n',
                                               encoding='utf-8', newline='\n')
    try:
        author = verify_author(C.STUDY, C.SOURCE_SHA, C.AUTHOR_SHA)
        bpy.ops.wm.open_mainfile(filepath=author['candidate'], load_ui=False)
        rig = bpy.data.objects['HumanoidRig']
        profile = C.read(inspect.PACKAGE/'profile.json')
        require_mapping(profile)
        C.need(profile['joints'][10]['name'] == 'upper_arm.R', 'Actual native/source joint10 contract changed')
        actions = {**author['old27_actions'], **author['new2_actions']}
        C.need(len(bpy.data.actions) == 29
               and inspect.digest(inspect.assets()) == author['source_assets_sha256']
               and all(inspect.digest(inspect.action_record(bpy.data.actions[n])) == h for n,h in actions.items()),
               'Exact actual source29/old27 assets and Actions required')
        bindings = C.read(inspect.PACKAGE/'animation_sources.json')
        C.need(len(bindings) == 16, 'All protected16 sources required')
        for slot, row in bindings.items():
            actual = (inspect.PACKAGE/'animations'/(slot+'.bin')).read_bytes()
            again, report = export_action(profile, rig, bpy.data.actions[row['action']], loop=row['loop'])
            C.need(actual == again and C.sha(inspect.PACKAGE/'animations'/(slot+'.bin')) ==
                   author['original16_native_SHA256'][slot], 'Protected16 default source export changed: '+slot)
        (out/'animations').mkdir()
        for slot, row in STUDY.items():
            action = bpy.data.actions[row['action']]
            first, report = C.export_adjusted(profile, rig, action, loop=False)
            repeat, repeat_report = C.export_adjusted(profile, rig, action, loop=False)
            C.need(first == repeat and report == repeat_report
                   and report['duration_ticks'] == row['duration'] and not report['loop'],
                   'Two actual deterministic source exports required: '+slot)
            path = out/'animations'/(slot+'.bin')
            path.write_bytes(first)
            result['clips'][slot] = dict(action=row['action'], sha256=C.sha(path), bytes=len(first),
                report=report, two_source_reexports_RAW_equal=True,
                old_nearest_packet_sha256=C.RAW[slot], finite_duration=row['duration'])
        result['saved_point_controls'] = C.point_controls({slot:(out/'animations'/(slot+'.bin')).read_bytes()
                                                           for slot in STUDY})
        C.need(inspect.digest(inspect.assets()) == author['source_assets_sha256']
               and all(inspect.digest(inspect.action_record(bpy.data.actions[n])) == h for n,h in actions.items())
               and reference_inventory() == author['rejected_reference_RAW']
               and all(C.sha(ROOT/n) == h for n,h in frozen.items()),
               'Protected source/Actions/old16/current42/rejected studies changed during export')
        result.update(pass_export_integrity=True, all_old16_default_reexports_exact=True,
                      source29_27old_actions_and_assets_unchanged=True,
                      current42_unchanged=True, wide_packet_RAW_exact=True,
                      all_other_integer_and_quarter_channels_exact=True,
                      initial_final_and_finite_hold_channels_exact=True,
                      immutable_input_RAW_sha256=frozen)
        save()
        print(json.dumps(dict(pass_export_integrity=True,
                              new_packet_sizes={s:r['bytes'] for s,r in result['clips'].items()},
                              full_strict_geometry_and_native_accepted=False)), flush=True)
    except BaseException:
        result['exception'] = traceback.format_exc()
        save()
        (out/'exception.txt').write_text(result['exception'], encoding='utf-8', newline='\n')
        raise


if __name__ == '__main__':
    main()
