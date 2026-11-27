"""Read-only sixteen actual packed search/pull/throw contact views."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.subzero import preview_native_specials as review

if __name__=='__main__':
    review.SAMPLES=(('GRAB',7),('GRAB',11),('GRAB_PULL',0),('GRAB_PULL',14),('THROW_F',0),('THROW_F',16),('THROW_B',0),('THROW_B',18))
    review.main()
