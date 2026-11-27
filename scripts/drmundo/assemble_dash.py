"""Encode only verified dash frames at60Hz, with one terminal tick and no editorial hold."""
import argparse
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def assemble(folder):
    outputs = []; font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 14)
    for name in ('source-side-full', 'packed-side-full', 'packed-front-full'):
        path = folder/name/'preview-manifest.json'; manifest = json.loads(path.read_text())
        records = manifest['records']; ticks = [r['frame'] for r in records]
        if ticks != list(range(0, 41, 2)) or manifest['source_fps'] != 60 or not manifest['native_world_motion_omitted']:
            raise ValueError('Use the complete original41-tick actor manifest')
        frames = []; sources = []
        for row in records:
            image = Path(row['image'])
            if sha(image) != row['sha256']:
                raise ValueError('Rendered image identity changed')
            with Image.open(image) as raw:
                raw = raw.convert('RGB'); canvas = Image.new('RGB', (raw.width, raw.height+69), (17, 23, 36)); canvas.paste(raw, (0, 0))
            draw = ImageDraw.Draw(canvas)
            draw.text((10, raw.height+3), 'Classic Mundo dash attack: Cleaver / shoulder', font=font, fill=(238, 245, 255))
            draw.text((10, raw.height+24), ('Saved source' if name.startswith('source') else 'Actual packed body')+' | '+manifest['view']+' | 1x / 60Hz', font=font, fill=(185, 205, 230))
            draw.text((10, raw.height+45), 'Native world carry omitted | Not game footage', font=font, fill=(185, 205, 230))
            frames.append(canvas); sources.append(dict(frame=row['frame'], image=str(image), sha256=sha(image)))
        palette_image = Image.new('RGB', (frames[0].width*7, frames[0].height))
        for i, index in enumerate((0, 3, 6, 9, 12, 16, 20)):
            palette_image.paste(frames[index], (i*frames[0].width, 0))
        palette = palette_image.quantize(colors=224)
        indexed = [f.quantize(palette=palette, dither=Image.Dither.NONE) for f in frames]
        boundaries = [round(t*100/60)*10 for t in [*ticks, 41]]
        durations = [b-a for a, b in zip(boundaries, boundaries[1:])]
        output = folder/(name+'.gif')
        indexed[0].save(output, save_all=True, append_images=indexed[1:], duration=durations, loop=0, disposal=2, optimize=False)
        encoded = []; encoded_durations = []; encoded_times = []
        with Image.open(output) as gif:
            total = 0
            for i in range(gif.n_frames):
                gif.seek(i); encoded_times.append(total); encoded.append(gif.convert('RGB').copy()); encoded_durations.append(gif.info['duration']); total += gif.info['duration']
        # GIF merges adjacent identical pixels even with optimize=False. Prove
        # the full10ms visual timeline instead of inventing changing pixels to
        # force duplicate frames into the file.
        expected_timeline=[hashlib.sha256(image.convert('RGB').tobytes()).hexdigest()for image,duration in zip(indexed,durations)for unused in range(duration//10)]
        actual_timeline=[hashlib.sha256(image.tobytes()).hexdigest()for image,duration in zip(encoded,encoded_durations)for unused in range(duration//10)]
        if total != 680 or actual_timeline != expected_timeline:
            raise ValueError('Actual encoded GIF visual/timing timeline differs')
        for kind, images in (('raw', frames), ('encoded', encoded)):
            board = Image.new('RGB', (7*224, 3*264), (17, 23, 36))
            for i, item in enumerate(images):
                thumbnail = item.copy(); thumbnail.thumbnail((224, 246)); x = i%7*224; y = i//7*264
                board.paste(thumbnail, (x, y)); ImageDraw.Draw(board).text((x+5, y+246), f'tick{ticks[i]}'if kind=='raw'else f'{encoded_times[i]}ms', font=font, fill='white')
            board.save(folder/(name+'-'+kind+'-all-frames.png'))
        receipt = dict(output=str(output), gif_sha256=sha(output), manifest_sha256=sha(path), source_sha256=manifest['source_sha256'],
                       rendered_frames=len(frames), encoded_frames=len(encoded), exact_10ms_visual_timeline=True, duration_ms=total, source_duration_ticks=41, source_fps=60, speed=1,
                       terminal_tick_count=1, editorial_terminal_hold=False, gif_centisecond_quantization_ms=-10/3,
                       native_world_carry_omitted=True, game_footage=False, sources=sources)
        output.with_suffix('.json').write_text(json.dumps(receipt, indent=2)+'\n', encoding='utf-8'); outputs.append(receipt)
    (folder/'verified-dash-gifs.json').write_text(json.dumps(dict(outputs=outputs), indent=2)+'\n', encoding='utf-8')
    return [r['output'] for r in outputs]


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('--study-dir', type=Path, required=True)
    print(json.dumps(assemble(parser.parse_args().study_dir.resolve())))
