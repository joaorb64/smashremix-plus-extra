"""Read-only32 actual packed cleaver/fist/body/landing contact views."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.drmundo import preview_native_recovery as review
from scripts.drmundo.combat_data import COMBAT

if __name__=='__main__':
    review.SAMPLES=tuple([(slot,(on+off)//2)for slot,row in COMBAT.items()for on,off in row['windows']]+[(slot,3)for slot in COMBAT if slot.startswith('LANDING_')])
    review.main()
