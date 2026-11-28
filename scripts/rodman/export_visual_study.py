"""Export the reviewed visual-study model, twelve clips and held-ball offsets.

Writes an ignored evidence directory only. It does not install a visual layer,
change old kit provenance, or treat source pictures as native GPU evidence.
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
from scripts.rodman.author_visual_study import sha, inventory, rig_record
from scripts.rodman.author_kit import digest, action_record
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_model import export_model
from scripts.blitz_humanoid.export_animation import export_action
from scripts.humanoid.neutral_special import append_bullet_dependency
from scripts.rodman.signature_data import move_data
from scripts.rodman.visual_takes import check_source, CHANGED, metadata

ATTEMPT_OUTPUT = None


def main():
    global ATTEMPT_OUTPUT
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole outer heavy lease required')
    parser = argparse.ArgumentParser(); parser.add_argument('--study', type=Path, required=True)
    parser.add_argument('--donor', type=Path, required=True); parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    study, donor, output = args.study.resolve(), args.donor.resolve(), args.output.resolve()
    if output.exists():
        raise FileExistsError('Fresh ignored source export required')
    ATTEMPT_OUTPUT = output
    proof = json.loads((study/'visual-study.json').read_text()); source = Path(proof['candidate'])
    before = inventory(); package = ROOT/'extra_characters/Rodman'
    if not proof['pass_all'] or sha(source) != proof['candidate_sha256'] or before != proof['canonical62_RAW']:
        raise ValueError('Exact saved study and untouched matched62 required')
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
    rig = bpy.data.objects['HumanoidRig']; profile = load_profile(package/'profile.json')
    bindings, expected_clips, grounded = check_source(proof, study, package)
    if digest(rig_record(rig)) != proof['original_rig_sha256']:
        raise ValueError('Visual study changed original26 rig/13 Actions')
    main, model, report = export_model(profile, rig, (donor/'main.bin').read_bytes(), (donor/'character.bin').read_bytes())
    main, requests, residency = append_bullet_dependency(profile, main)
    if len(model) > 256000:
        raise ValueError('Visual study exceeds existing Rodman model budget')
    clips = {}; files = {'main.bin': main, 'character.bin': model, 'main_reqlist.txt': requests}
    for slot, row in bindings.items():
        data, detail = export_action(profile, rig, bpy.data.actions[row['action']], loop=row['loop'])
        import hashlib
        if hashlib.sha256(data).hexdigest() != expected_clips[slot]:
            raise ValueError('Visual source reexport differs from its actual original/declared grounded clip: '+slot)
        files['animations/'+slot+'.bin'] = data
        clips[slot] = dict(action=row['action'], report=detail,
                           markers=[(m.name, m.frame) for m in bpy.data.actions[row['action']].pose_markers])
    # Old ball mesh/pixels/pose are guarded by the saved-author evidence; the
    # existing native projectile stays exact. New held display offsets are
    # generated with this actual model rather than copied from its predecessor.
    files['basketball.bin'] = (package/'basketball.bin').read_bytes()
    files['character_reqlist.txt'] = (package/'character_reqlist.txt').read_bytes()
    files['moves_data.asm'] = move_data(clips, report)
    output.mkdir(parents=True)
    for name, data in files.items():
        target = output/name; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(data)
    evidence = dict(pass_all=True, installed=False, candidate_sha256=sha(source),
                    visual_author_sha256=sha(study/'visual-study.json'), all12_clip_reexports_RAW_exact=grounded is None,
                    all_actual_active_clip_reexports_exact=True,
                    retained_native_clip_count=8 if grounded else 12,
                    declared_changed_native_slots=sorted(CHANGED) if grounded else [],
                    grounding_author_sha256=sha(study/'grounding-author.json') if grounded else None,
                    active_bindings=bindings, actual_source_Action_count=len(bpy.data.actions),
                    original_ball_projectile_RAW_exact=True, original26_rig_and13_Actions_exact=True,
                    model_report=report, projectile_residency=residency,
                    files={n: dict(bytes=len(v), sha256=sha(output/n)) for n, v in files.items()},
                    source_game_3d_model=False, live_gameplay_verified=False)
    evidence.update(metadata(proof, study))
    (output/'model-report.json').write_text(json.dumps(evidence, indent=2)+'\n')
    if inventory() != before or sha(source) != proof['candidate_sha256']:
        raise ValueError('Read-only visual export changed canonical62 or authored study')
    print(json.dumps(dict(pass_all=True, model_bytes=len(model), triangles=report['triangles'],
                         clip_reexports=12, installed=False)))


if __name__ == '__main__':
    try:
        main()
    except BaseException:
        if ATTEMPT_OUTPUT is not None:
            ATTEMPT_OUTPUT.mkdir(parents=True, exist_ok=True)
            (ATTEMPT_OUTPUT/'exception.txt').write_text(traceback.format_exc(), encoding='utf-8', newline='\n')
        raise
