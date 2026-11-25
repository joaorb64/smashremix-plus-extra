"""Fetch the pinned Dr. Mundo source model and textures into ignored storage."""
from __future__ import annotations

import argparse
import hashlib
import json
from io import BytesIO
from pathlib import Path
from urllib.request import Request, urlopen
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
BASE = 'https://raw.communitydragon.org/15.8/game/assets/characters/drmundo/skins/base/'
SOURCES = {
    name: BASE + name for name in (
        'drmundo_base.skn', 'drmundo_base_tx_cm.png',
        'drmundo_base_weapon_tx_cm.png', 'drmundo_base_ult_tx_cm.png',
        'drmundo_base_toetag_tx_cm.png',
    )
}
SOURCES['skin0.bin.json'] = (
    'https://raw.communitydragon.org/15.8/game/data/characters/drmundo/skins/skin0.bin.json')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'artifacts/drmundo/source')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    lock_path = Path(__file__).with_name('source-lock.json')
    expected = json.loads(lock_path.read_text())['files'] if lock_path.exists() else {}
    records = {}
    for name, url in SOURCES.items():
        path = args.output / name
        if path.exists():
            data = path.read_bytes()
        else:
            with urlopen(Request(url, headers={'User-Agent': 'SmashRemixAssetResearch/1.0'}), timeout=30) as response:
                data = response.read(16 * 1024 * 1024 + 1)
        if len(data) > 16 * 1024 * 1024:
            raise ValueError(f'Unexpected source size: {name}')
        if name.endswith('.skn') and data[:4] != bytes.fromhex('33221100'):
            raise ValueError('Downloaded model is not an SKN')
        if name.endswith('.png') and not data.startswith(b'\x89PNG\r\n\x1a\n'):
            raise ValueError(f'Downloaded texture is not PNG: {name}')
        if name.endswith('.json'):
            json.loads(data)
        digest = hashlib.sha256(data).hexdigest()
        image_identity = {}
        if name.endswith('.png'):
            # CommunityDragon can re-encode PNGs while retaining identical pixels.
            with Image.open(BytesIO(data)) as image:
                pixels = image.convert('RGBA')
                image_identity = dict(pixel_size=list(pixels.size),
                                      rgba_sha256=hashlib.sha256(pixels.tobytes()).hexdigest())
        if name in expected:
            same = (all(image_identity[k] == expected[name].get(k) for k in image_identity)
                    if image_identity and 'rgba_sha256' in expected[name]
                    else digest == expected[name]['sha256'])
            if not same:
                raise ValueError(f'Source differs from the pinned identity: {name}')
        if not path.exists():
            path.write_bytes(data)
        records[name] = dict(url=url, bytes=len(data), sha256=digest, **image_identity)
    manifest = dict(character='Dr. Mundo', source_game='League of Legends', patch='15.8',
                    source_archive='CommunityDragon extracted game assets',
                    model_status='source SKN obtained; native conversion not yet performed', files=records)
    (args.output / 'source-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(json.dumps(manifest, indent=2))


if __name__ == '__main__':
    main()
