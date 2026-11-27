"""Read-only32actual packed combat/landing contact views."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.subzero import preview_native_specials as review
from scripts.subzero.combat_data import COMBAT

if __name__=='__main__':
    review.SAMPLES=tuple((s,on+1)for s,r in COMBAT.items()for on,off in r['windows'])+tuple((s,3)for s in COMBAT if s.startswith('LANDING_'))
    review.main()
