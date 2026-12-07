"""Packed original-Jet CPU review: all53 poses, three cameras, C0/C4."""
import argparse
import math
from pathlib import Path
import sys
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.bomberman import render_preview as R


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--capture', type=Path, required=True)
    p.add_argument('--decode', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if a.output.exists():
        raise ValueError('Fresh visual review required')
    R.VIEWS = dict(front=0., side=math.pi / 2, rear_quarter=math.pi * .75)
    R.LIMITS = [s for s in R.LIMITS if not s.startswith('Jet pods are')]
    R.LIMITS.append('Recovered Hero Jet prop; authored mounting/exhaust placement and destination lighting adaptation. Original gameplay mounting/shading unproved.')
    for costume in (0, 4):
        R.run(SimpleNamespace(package=a.capture / 'inputs', model_export=a.decode,
            out=a.output / f'c{costume}', size=224, fps=60, costume=costume,
            clips=['USP_AIR'], audit_only=False))


if __name__ == '__main__':
    main()
