"""Encode actual Rodman study frames at60Hz with no extra terminal pause."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw


def pixels(image):
    return hashlib.sha256(image.convert('RGB').tobytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(); p.add_argument('--preview', type=Path, action='append', required=True)
    p.add_argument('--output', type=Path, required=True); a = p.parse_args()
    if a.output.exists():
        raise FileExistsError('Preserve prior preview encodes')
    a.output.mkdir(parents=True); movies = []
    for manifest in a.preview:
        proof = json.loads(manifest.read_text())
        if not proof['pass_all'] or proof['source_fps'] != 60:
            raise ValueError('Actual passed60Hz preview required')
        rows = proof['frames']; images = []
        for row in rows:
            path = manifest.parent/row['image']
            if hashlib.sha256(path.read_bytes()).hexdigest() != row['sha256']:
                raise ValueError('Rendered source frame changed')
            with Image.open(path) as im:
                images.append(im.convert('RGB'))
        if [r['tick'] for r in rows] != list(range(proof['duration_ticks']+1)):
            raise ValueError('Every native integer sample required, including ordinary terminal sample')
        width, height = images[0].size; strip = Image.new('RGB', (width, height*len(images)))
        for i, im in enumerate(images):
            strip.paste(im, (0, i*height))
        palette = strip.quantize(colors=256, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        indexed_raw = [im.quantize(palette=palette, dither=Image.Dither.NONE) for im in images]
        looping = proof.get('loop', False)
        indexed = indexed_raw[:-1] if looping else indexed_raw
        # Native preview headers contain the actual tick number. Loop pose
        # joins are source/native gates, not whole-bitmap equality of headers.
        starts = [round(i*1000/60/10)*10 for i in range(len(indexed)+1)]
        durations = [right-left for left, right in zip(starts, starts[1:])]
        name = rows[0]['action'].lower()+'-'+rows[0]['view']; output = a.output/(name+'.gif')
        indexed[0].save(output, save_all=True, append_images=indexed[1:], loop=0,
                        duration=durations, disposal=1, optimize=False)
        expected = [pixels(im) for im, duration in zip(indexed, durations) for _ in range(duration//10)]
        actual = []; decoded = []
        with Image.open(output) as im:
            for i in range(im.n_frames):
                im.seek(i); decoded.append(im.convert('RGB').copy())
                duration = im.info['duration']
                if duration < 10 or duration%10:
                    raise ValueError('Actual GIF timing departed10ms grid')
                actual.extend([pixels(im)]*(duration//10))
        if actual != expected:
            raise ValueError('Actual GIF decoded pixels/timeline differ from encoded source')
        # Full RAW and actual decode boards support review without skipping
        # poses; GIF quantization is lossy, so raw-vs-GIF equality is not claimed.
        for label, frames in [('RAW', images), ('ACTUAL-decoded', decoded)]:
            board = Image.new('RGB', (6*160, ((len(frames)+5)//6)*190), (24, 30, 40)); draw = ImageDraw.Draw(board)
            for i, frame in enumerate(frames):
                thumb = frame.copy(); thumb.thumbnail((160, 160))
                x, y = (i%6)*160, (i//6)*190
                board.paste(thumb, (x+(160-thumb.width)//2, y)); draw.text((x+4, y+163), label+' '+str(i), fill='white')
            board.save(a.output/(name+'-'+label+'.png'))
        movies.append(dict(GIF=str(output.resolve()), source_manifest=str(manifest.resolve()),
                           samples=len(images), actual_decoded_frames=len(decoded), duration_ms=starts[-1],
                           source_sha256=proof['source_sha256'], indexed_to_decoded_timeline_exact=True,
                           encoded_samples=len(indexed), loop_duplicate_EOF_omitted=looping,
                           terminal_pause_added=False, GIF_sha256=hashlib.sha256(output.read_bytes()).hexdigest()))
    (a.output/'encoding.json').write_text(json.dumps(dict(pass_all=True, movies=movies,
        gameplay_evidence=False, endpoint_policy='One ordinary60Hz finite terminal sample; loop duplicateEOF omitted; no extra hold'), indent=2)+'\n')
    print(json.dumps(dict(pass_all=True, movies=len(movies), output=str(a.output))))


if __name__ == '__main__':
    main()
