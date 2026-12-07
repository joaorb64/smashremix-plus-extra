"""Read real emitted Jet variants; reject the old texture-loaded/prim-shaded Body."""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
from scripts.bomberman import render_preview as R
import export_model as EX


def triangles(primitives):
    result = []
    for pr in primitives:
        for indices in pr.triangles:
            values = [pr.points[indices], pr.normals[indices], pr.uv[indices],
                      pr.colors[indices], pr.owners[indices, None]]
            # Ordered corner attributes/winding retained; only triangle order
            # may differ when new prop materials split the emission groups.
            result.append(np.concatenate(values, axis=1).astype('>f8').tobytes())
    return Counter(result)


def inspect(package, out):
    EX.main([str(package), str(out), '--no-preview', '--no-animations', '--no-reference'])
    fighter = R.native_fighter(package)
    reports = []
    for costume in (0, 4):
        model = R.AnimatedModel(package, out, fighter, costume)
        base = [p for p in model.primitives if p.draw_joint == 2 and p.variant == 0]
        if len(base) != 1 or len(base[0].triangles) != 42 or base[0].appearance[0] is None:
            raise ValueError('Expected actual42-triangle base torso and texture')
        pixels = base[0].appearance[0]
        state = model.model.man['materials'][base[0].material]['state']
        fc = next((a, b) for a, b in state if a.startswith('FC'))
        if fc != ('FC127E05', 'FF17F3FF'):
            raise ValueError('Base Body textured shader differs')
        expected = triangles(base)
        for variant in (1, 2):
            body = [p for p in model.primitives if p.draw_joint == 2 and p.variant == variant
                    and p.appearance[0] is not None and np.array_equal(p.appearance[0], pixels)]
            if triangles(body) != expected:
                raise ValueError(f'C{costume} variant{variant} changes base Body geometry/UV/normals/colors/owners')
            shaders = [next((a, b) for a, b in model.model.man['materials'][p.material]['state'] if a.startswith('FC')) for p in body]
            correct = all(s == fc for s in shaders)
            # Non-white source texel under white shade/env: selected pointer
            # alone is insufficient; actual observed combiner must use TEXEL0.
            texels = pixels.reshape(-1, 4) / 255
            colored = texels[np.ptp(texels[:, :3], axis=1) > .3]
            if not len(colored):
                raise ValueError('Body lost its blue/nonwhite source rejection witnesses')
            for shader in shaders:
                actual = R.PV.combine(tuple(int(x, 16) for x in shader), colored,
                    np.ones((len(colored), 3)), np.ones(4), np.ones(4))
                correct &= bool(np.allclose(actual, colored))
            reports.append(dict(costume=costume, variant=variant, body_triangles=42,
                base_ordered_corner_multiset_exact=True, selected_texture_pixels_exact=True,
                effective_combiner_words=shaders, blue_texel_shader_correct=correct))
    return reports


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--candidate', type=Path, required=True)
    p.add_argument('--old', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Existing sole lease and fresh regression readback required')
    a.output.mkdir(parents=True)
    current = inspect(a.candidate, a.output / 'candidate-decode')
    old = inspect(a.old, a.output / 'old-decode')
    passed = all(r['blue_texel_shader_correct'] for r in current) and all(not r['blue_texel_shader_correct'] for r in old)
    for name in ['bomb.bin', 'sprites.bin', 'moves_data.asm', 'animation_sources.json', 'profile.json']:
        if (a.candidate / name).read_bytes() != (a.old / name).read_bytes():
            raise ValueError('Unrelated runtime/resource changed: ' + name)
    for path in (a.old / 'animations').glob('*.bin'):
        if path.read_bytes() != (a.candidate / 'animations' / path.name).read_bytes():
            raise ValueError('Motion packet changed: ' + path.name)
    report = dict(schema='Bomberman-actual-Jet-Body-native-data-regression-v1', passed=passed,
        candidate=current, old_rejection=old, image_pointer_alone_does_not_satisfy_gate=True,
        candidate_model_sha256=hashlib.sha256((a.candidate / 'character.bin').read_bytes()).hexdigest(),
        old_model_sha256=hashlib.sha256((a.old / 'character.bin').read_bytes()).hexdigest(),
        no_global_exporter_patch=True, submitted_GPU_or_gameplay_accepted=False)
    (a.output / 'body-state.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report), flush=True)
    raise SystemExit(0 if passed else 1)


if __name__ == '__main__':
    main()
