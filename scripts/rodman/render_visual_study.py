"""Read-only motion previews of the photographed Rodman 3D study."""
import argparse
import json
import os
from pathlib import Path
import sys
import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.rodman.author_visual_study import sha, inventory, render_preview
from scripts.rodman.visual_takes import check_source, metadata


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole outer lease required')
    p = argparse.ArgumentParser(); p.add_argument('--study', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--action', choices=('IDLE', 'PASS_GROUND', 'DUNK_GROUND', 'LANDING_SPECIAL', 'BOXOUT_GROUND'), required=True)
    p.add_argument('--view', choices=('front', 'side', 'three-quarter'), default='three-quarter')
    p.add_argument('--step', type=int, default=1)
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    a.study = a.study.resolve(); a.output = a.output.resolve()
    if a.output.exists() or a.step < 1:
        raise ValueError('Fresh motion output and positive step required')
    proof = json.loads((a.study/'visual-study.json').read_text())
    source = Path(proof['candidate']); before = inventory()
    if not proof['pass_all'] or sha(source) != proof['candidate_sha256']:
        raise ValueError('Saved visual study authority changed')
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
    bindings, _, _ = check_source(proof, a.study, ROOT/'extra_characters/Rodman')
    a.output.mkdir(parents=True)
    duration = {'IDLE': 96, 'PASS_GROUND': 34, 'DUNK_GROUND': 42, 'LANDING_SPECIAL': 12, 'BOXOUT_GROUND': 44}[a.action]
    ticks = sorted(set(range(0, duration+1, a.step)) | {duration})
    rows = render_preview(bpy.data.objects['HumanoidRig'], a.output, bindings[a.action]['action'], ticks, (a.view,))
    if inventory() != before or sha(source) != proof['candidate_sha256']:
        raise ValueError('Read-only motion preview changed canonical inputs or study')
    result = dict(pass_all=True, source_sha256=sha(source), study_sha256=sha(a.study/'visual-study.json'),
                  source_fps=60, duration_ticks=duration, frames=rows, canonical62_RAW_unchanged=True,
                  actor_and_phase_held_ball_only=True, live_gameplay_verified=False)
    result['active_source_Action'] = bindings[a.action]['action']
    result['loop'] = bindings[a.action]['loop']
    result.update(metadata(proof, a.study))
    (a.output/'preview.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(dict(pass_all=True, action=a.action, view=a.view, frame_count=len(rows))))


if __name__ == '__main__':
    main()
