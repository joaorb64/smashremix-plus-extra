"""Read-only fourteen actual selected MK4 punch/kick contact views."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.subzero import preview_native_specials as review
from scripts.subzero.attack_data import ATTACKS

if __name__=='__main__':
    review.SAMPLES=tuple((slot,row['on']+1)for slot,row in ATTACKS.items())
    review.main()
