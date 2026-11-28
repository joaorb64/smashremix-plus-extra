"""Encode the two complete saved-source sequences at ordinary60Hz timing."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from scripts.achilles.identity_data import IDENTITY


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study-dir', type=Path, required=True)
    args = parser.parse_args()
    study = args.study_dir.resolve()
    author = json.loads((study / 'authoring.json').read_text())
    output = study / 'source-timed-v1'
    output.mkdir(exist_ok=False)
    movies = []
    for slot, definition in IDENTITY.items():
        manifest = study / ('source-' + slot.lower() + '-side-v1') / 'preview-manifest.json'
        preview = json.loads(manifest.read_text())
        records = preview['records']
        if preview['source_sha256'] != author['candidate_sha256'] or preview['step'] != 1 or preview['view'] != 'side' or [r['sequence_tick'] for r in records] != list(range(definition['duration'] + 1)):
            raise ValueError('Actual full saved-source side sequence required: ' + slot)
        frames = []
        for row in records:
            if sha(row['image']) != row['image_sha256']:
                raise ValueError('Actual rendered source PNG changed')
            with Image.open(row['image']) as frame:
                frames.append(frame.convert('RGB'))
        timed = frames[:-1] if definition['loop'] else frames
        boundaries = [round(i * 100 / 60) * 10 for i in range(len(timed) + 1)]
        durations = [b - a for a, b in zip(boundaries, boundaries[1:])]
        width, height = frames[0].size
        palette_sheet = Image.new('RGB', (width * 6, height))
        for i in range(6):
            palette_sheet.paste(timed[round(i * (len(timed) - 1) / 5)], (width * i, 0))
        palette = palette_sheet.quantize(colors=224)
        indexed = [frame.quantize(palette=palette, dither=Image.Dither.NONE) for frame in timed]
        movie = output / ('achilles-' + slot.lower() + '-source-side.gif')
        indexed[0].save(movie, save_all=True, append_images=indexed[1:], duration=durations,
                        loop=0, disposal=2, optimize=False)
        with Image.open(movie) as decoded:
            actual = 0
            for i in range(decoded.n_frames):
                decoded.seek(i)
                actual += decoded.info['duration']
            if actual != sum(durations):
                raise ValueError('Actual encoded source timing differs')
        palette_sheet.save(movie.with_suffix('.sheet.png'))
        movies.append(dict(slot=slot, gif=str(movie), sha256=sha(movie),
                           actual_duration_ms=actual, raw_resource_labels=len(frames),
                           timed_samples=len(timed), extra_terminal_hold_ms=0,
                           actual_render_manifest_sha256=sha(manifest)))
    (output / 'source-timing.json').write_text(json.dumps(dict(
        candidate_sha256=author['candidate_sha256'], movies=movies,
        game_footage=False, full_source_visual_review_pending=True), indent=2) + '\n')
    print(json.dumps(movies))


if __name__ == '__main__':
    main()
