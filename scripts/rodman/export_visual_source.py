"""Read-only actual model/ball/twelve-clip export from a matched63 source.

All authority comes from this package and its compact reviewed source record;
no ignored study, donor scene, fallback Action or source save is used.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import traceback

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.rodman import visual_contract as contract
from scripts.rodman.author_visual_study import rig_record
from scripts.rodman.author_kit import assets, action_record, digest
from scripts.rodman.signature_data import move_data
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_model import export_model
from scripts.blitz_humanoid.export_animation import export_action
from scripts.humanoid.neutral_special import append_bullet_dependency

ATTEMPT_OUTPUT = None


def main():
    global ATTEMPT_OUTPUT
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole outer lease required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--package', type=Path, required=True)
    p.add_argument('--donor', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    package, donor, output = args.package.resolve(), args.donor.resolve(), args.output.resolve()
    if output.exists():
        raise FileExistsError('Preserve every actual matched-source export attempt')
    output.mkdir(parents=True)
    ATTEMPT_OUTPUT = output
    proof, _ = contract.guard(package)
    before = contract.inventory(package)
    author = json.loads(proof['author_RAW'])
    source = package / 'rodman.blend'
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
    rig = bpy.data.objects['HumanoidRig']
    if ({a.name: digest(action_record(a)) for a in bpy.data.actions} != author['all_source_Actions']
            or digest(rig_record(rig)) != author['original_rig_sha256']
            or digest(assets(rig)) != proof['evidence']['source_asset_sha256']):
        raise ValueError('Actual canonical twenty-one Actions/17 references/V6 assets/26-rig differ')
    profile = load_profile(package / 'profile.json')
    main, model, model_report = export_model(profile, rig, (donor / 'main.bin').read_bytes(), (donor / 'character.bin').read_bytes())
    main, requests, _ = append_bullet_dependency(profile, main)
    if len(model) > 256000:
        raise ValueError('Actual visual model exceeds unchanged Rodman working budget')
    files = {'main.bin': main, 'character.bin': model, 'main_reqlist.txt': requests,
             'character_reqlist.txt': (package / 'character_reqlist.txt').read_bytes(),
             'basketball.bin': (package / 'basketball.bin').read_bytes()}
    clips = {}
    for slot, binding in author['active_bindings'].items():
        action = bpy.data.actions[binding['action']]
        data, report = export_action(profile, rig, action, loop=binding['loop'])
        files['animations/' + slot + '.bin'] = data
        clips[slot] = dict(action=binding['action'], report=report,
                           markers=[(m.name, m.frame) for m in action.pose_markers])
    files['moves_data.asm'] = move_data(clips, model_report)
    if set(files) != set(proof['evidence']['source_export_files']):
        raise ValueError('All18 actual matched model/ball/move/clip exports required')
    for name, data in files.items():
        if data != (package / name).read_bytes():
            raise ValueError('Canonical-only actual source reexport differs RAW: ' + name)
        target = output / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    if contract.inventory(package) != before:
        raise ValueError('Read-only matched source reexport changed canonical inputs')
    result = dict(pass_all=True, installed=False, source_not_saved=True, source_authority=str(source),
        source_sha256=contract.SOURCE, actual_source_Action_count=len(bpy.data.actions),
        original17_reference_Actions_exact=True, actual_clip_reexports=12,
        all12_V7_native_BINs_exact=True, actual_model_ball_moves_and_all12_RAW_exact=True,
        visual_source_record_sha256=contract.sha(package / 'visual-source.json'),
        helper_sha256=contract.sha(__file__), files={n: dict(sha256=contract.sha(output/n), bytes=len(v)) for n,v in files.items()},
        fractional_source_world_paths_changed=True, live_gameplay_verified=False)
    (output / 'visual-reexport.json').write_bytes(contract.encode(result))
    print(json.dumps(dict(pass_all=True, actual_source_Actions=21, actual_native_clips=12, all18_exports_RAW_exact=True)))


if __name__ == '__main__':
    try:
        main()
    except BaseException:
        if ATTEMPT_OUTPUT is not None:
            (ATTEMPT_OUTPUT / 'exception.txt').write_text(traceback.format_exc(), encoding='utf-8', newline='\n')
        raise
