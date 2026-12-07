"""Complete saved-source TRS movies on the unchanged packed presentation model.

This is a source/packed motion comparison, not an original-source material film.
The direct source-matrix565 audit remains a separate subject.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT)]
from scripts.bomberman import render_preview as R
from scripts.bomberman.grab_data import TAKES


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--package', type=Path, required=True)
    p.add_argument('--model-export', type=Path, required=True)
    p.add_argument('--source-export', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    a = p.parse_args()
    if a.out.exists():
        raise ValueError('Fresh source movie output required')
    receipt = json.loads((a.source_export / 'export.json').read_bytes())
    audit = json.loads((a.source_export / 'source-packed-audit.json').read_bytes())
    metadata = json.loads((a.package / 'source-manifest.json').read_bytes())
    if receipt['source_mode'] != 'grabs53' or receipt['source_sha256'] != metadata['blend_sha256'] or not audit['passed']:
        raise ValueError('Actual passed source53 extraction required')
    stage = Path(receipt['stage'])
    for name in ('main.bin', 'character.bin', 'sprites.bin'):
        if (stage / name).read_bytes() != (a.package / name).read_bytes():
            raise ValueError('Same presentation pair and sprites required')
    source_file = a.source_export / 'work/owned-actions.json'
    source = json.loads(source_file.read_bytes())
    original = R.clip_data
    def source_clips(package, fighter, selected):
        packed = original(package, fighter, selected)
        result = {}
        for slot, (meta, _poses) in packed.items():
            row = source[slot]
            if row['flags'] != meta['flags'] or row['frames'] != meta['frames'] or row['loop'] != meta['loop']:
                raise ValueError('Source and encoded resource domains differ')
            result[slot] = (meta, R.poses(fighter, row))
        return result
    R.clip_data = source_clips
    R.LIMITS = [
        'Saved-source sampled TRS on unchanged packed presentation geometry; not original-source-material film.',
        'Actual source53 extraction drives body transforms; native packets are comparison identities only.',
        *[line for line in R.LIMITS if not line.startswith('Native figatree bytes')],
    ]
    args = argparse.Namespace(package=a.package, model_export=a.model_export, out=a.out,
                              size=200, fps=30, costume=0, clips=list(TAKES), audit_only=False)
    R.run(args)
    path = a.out / 'manifest.json'
    report = json.loads(path.read_bytes())
    report.update(schema='bomberman-saved-source53-TRS-presentation-movies-v1',
                  source_actions_sha256=sha(source_file), source_blend_sha256=receipt['source_sha256'],
                  source_export_receipt_sha256=sha(a.source_export / 'export.json'),
                  evidence='CPU source sampled TRS comparison; not native GPU or gameplay')
    for clip in report['clips'].values():
        clip['native_comparison_animation_sha256'] = clip.pop('animation_sha256')
    path.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    R.review_index(report, a.out)
    index = a.out / 'index.html'
    index.write_text(index.read_text(encoding='utf-8').replace('packed CPU', 'saved-source TRS CPU').replace('native integer poses', 'saved-source integer poses'), encoding='utf-8')
    readme = a.out / 'README.txt'
    readme.write_text(readme.read_text(encoding='utf-8').replace('complete packed CPU', 'complete saved-source TRS CPU').replace('all native integer ticks', 'all saved-source integer ticks'), encoding='utf-8')
    print(json.dumps(dict(source_movies_complete=True, frames=report['rendered_frames'],
                          source_sha256=receipt['source_sha256'])), flush=True)


if __name__ == '__main__':
    main()
