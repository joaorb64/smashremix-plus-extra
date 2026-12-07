"""Public matched Bomberman export; Hero fireballs are the selected default."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from scripts.bomberman.export_v5 import *
from scripts.bomberman import export_v5 as _producer


def main():
    if not any(arg=='--bomb-profile' or arg.startswith('--bomb-profile=') for arg in sys.argv[1:]):
        sys.argv.extend(['--bomb-profile','hero'])
    return _producer.main()


if __name__=='__main__':main()
