"""Repeat exact original Jet texture recovery with added CI/cache-scale predicates."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
from scripts.bomberman import extract_jet_demo_textures_v1 as previous
from scripts.bomberman.hero_source_textures_v2 import Reader

previous.Reader = Reader

if __name__ == '__main__':
    previous.main()
