"""Actual source33/model/ball/native20 export and canonical-only75 repeat.

First export requires actual840/full852-RAW unique-pose/timing review plus exact source29/native20 history. Repetition
uses the installed scene and compact proof only; no study/model fallback exists.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import traceback
import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.rodman import crouch33_contract_v1 as C
from scripts.rodman.tilt_data import TILTS
from scripts.rodman.crouch33_contract_v1 import TAKES
from scripts.rodman.tilt_branch_export import export_action
from scripts.rodman.author_visual_study import rig_record
from scripts.rodman.author_kit import assets, action_record, digest
from scripts.rodman.signature_data import move_data
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_model import export_model
from scripts.humanoid.neutral_special import append_bullet_dependency


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole outer lease required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--package', type=Path, default=ROOT / 'extra_characters/Rodman')
    p.add_argument('--donor', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--canonical', action='store_true')
    for name in ('study', 'audit', 'review', 'parent-export'):
        p.add_argument('--' + name, type=Path)
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    package, donor, out = map(lambda path: path.resolve(), (a.package, a.donor, a.output))
    out.mkdir(parents=True, exist_ok=False)
    result = dict(pass_all=False, installed=False, source_saved=False, canonical_only=a.canonical)
    def save():
        (out / 'crouch-export.json').write_bytes(C.encode(result))
    try:
        before = C.inventory(package)
        if a.canonical:
            if any((a.study, a.audit, a.review, a.parent_export)):
                raise ValueError('Canonical repeat refuses external study/source/review override')
            proof, _ = C.guard(package)
            source = package / 'rodman.blend'
        else:
            if not all((a.study, a.audit, a.review, a.parent_export)):
                raise ValueError('Actual source/strict/full movie/qualified63 inputs required')
            proof = C.prepare(package, a.study, a.audit, a.review, a.parent_export)
            source = Path(json.loads(proof['author_RAW'])['candidate'])
        if C.sha(source) != C.SOURCE:
            raise ValueError('Exact actual saved source33 required')
        bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
        rig = bpy.data.objects['HumanoidRig']
        tilt_base = json.loads(proof['tilt_base_RAW'])
        old_author = json.loads(json.loads(tilt_base['visual_source_RAW'])['author_RAW'])
        profile = load_profile(package / 'profile.json')
        def source_guard():
            if ({x.name: digest(action_record(x)) for x in bpy.data.actions} != proof['all33_Actions']
                    or len(bpy.data.actions) != 33 or digest(assets(rig)) != proof['source_asset_sha256']
                    or digest(rig_record(rig)) != old_author['original_rig_sha256']):
                raise ValueError('Actual protected29/new4 Actions/photographic assets/rig changed')
        source_guard()
        main, model, model_report = export_model(profile, rig, (donor / 'main.bin').read_bytes(), (donor / 'character.bin').read_bytes())
        main, requests, _ = append_bullet_dependency(profile, main)
        old = proof['predecessor63_RAW']
        if len(model) > 256000 or C.digest(main) != old['main.bin'] or C.digest(model) != old['character.bin']:
            raise ValueError('Actual source33 model/Main changed from qualified photographed63')
        files = {'main.bin': main, 'character.bin': model, 'main_reqlist.txt': requests,
                 'character_reqlist.txt': (package / 'character_reqlist.txt').read_bytes(),
                 'basketball.bin': (package / 'basketball.bin').read_bytes(), 'rodman.blend': source.read_bytes()}
        clips = {}
        for slot, row in proof['animations'].items():
            action = bpy.data.actions[row['action']]
            binary, report = export_action(profile, rig, action, loop=row['loop'])
            repeated, repeated_report = export_action(profile, rig, action, loop=row['loop'])
            if repeated != binary or repeated_report != report:raise ValueError('Current saved-source active20 export is not deterministic: '+slot)
            if C.digest(binary) != row['sha256']:
                raise ValueError('Actual saved source33 export differs: ' + slot)
            markers = [(m.name, m.frame) for m in action.pose_markers]
            if slot in TAKES:
                if ((report['duration_ticks'],report['loop'],report['source_fps']) != (TAKES[slot]['duration'],TAKES[slot]['loop'],60)
                        or dict(markers) != TAKES[slot]['markers']):
                    raise ValueError('Actual new8/160/10/31 source clock/marker changed: '+slot)
            elif slot in TILTS:
                if ((report['duration_ticks'],report['loop'],report['source_fps']) != (TILTS[slot]['duration'],False,60)
                        or dict(markers) != TILTS[slot]['markers']):
                    raise ValueError('Retained original4 tilt clock/marker changed: '+slot)
            elif C.digest(binary) != old['animations/'+slot+'.bin']:
                raise ValueError('Old12 source-native clip changed: '+slot)
            files['animations/' + slot + '.bin'] = binary
            clips[slot] = dict(action=action.name, report=report, markers=markers)
        files['moves_data.asm'] = move_data(clips, model_report)
        files['crouch_data.asm'] = C.validate_base(proof)[1]
        files['tilt_data.asm'] = C.T.validate_base(tilt_base)[1]
        files['tilt-source.json'] = proof['tilt_base_RAW'].encode()
        for name, data in files.items():
            if name in old and name != 'rodman.blend' and C.digest(data) != old[name]:
                raise ValueError('Actual source export changed protected model/ball/move/clip RAW: ' + name)
            target = out / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        source_guard()
        (out / 'crouch-proof-base.json').write_bytes(C.encode(proof))
        if a.canonical:
            complete = out / 'package'
            shutil.copytree(package, complete)
            for name, data in files.items():
                (complete / name).write_bytes(data)
            (complete / 'main.asm').write_bytes(C.main_source(proof))
            (complete / 'animation_sources.json').write_bytes(C.source_bindings(proof))
            (complete / 'source-manifest.json').write_bytes(C.encode(C.manifest(complete, proof)))
            C.guard(complete)
            if C.inventory(complete) != before:
                raise ValueError('Complete canonical75 repeat differs RAW')
        if C.inventory(package) != before or C.sha(source) != C.SOURCE:
            raise ValueError('Read-only source export changed package/source')
        result.update(pass_all=True, source_sha256=C.SOURCE, source_Actions=33, native_clips=20,
                      active_packet_bytes={slot:len(files['animations/'+slot+'.bin'])for slot in clips},
                      maximum_encoded_active_packet_bytes=max(len(files['animations/'+slot+'.bin'])for slot in clips),
                      native_heap_budget_or_compiled_File_qualification=False,
                      all_protected29_Actions_assets_and_retained16_clips_model_ball_moves_RAW_exact=True,
                      source_base_proof_sha256=C.sha(out / 'crouch-proof-base.json'), current_inputs_RAW=before,
                      model_report=model_report, animations=clips,
                      files={n: dict(bytes=len(data), sha256=C.digest(data)) for n, data in files.items()},
                      donor_RAW={n: C.sha(donor / n) for n in ('main.bin', 'character.bin')},
                      helper_sha256=C.sha(__file__), branch_export_sha256=C.sha(ROOT / 'scripts/rodman/tilt_branch_export.py'),
                      full75_RAW_repeat_exact=True if a.canonical else None,
                      new_compiled_native_qualification_pending=True, live_gameplay_verified=False)
        save()
        print(json.dumps(dict(pass_all=True, source_Actions=33, native_clips=20, canonical_only=a.canonical, installed=False)))
    except BaseException:
        result['exception'] = traceback.format_exc()
        save()
        (out / 'exception.txt').write_text(result['exception'], encoding='utf-8', newline='\n')
        raise


if __name__ == '__main__':
    main()
