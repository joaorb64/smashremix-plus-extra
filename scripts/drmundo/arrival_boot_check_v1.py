"""Bounded child for the unchanged existing offline boot audit; no emulator."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz.boot_check import audit

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in('rom','symbols','output'):p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args()
    if a.output.exists():raise FileExistsError('Preserve first boot audit')
    result=audit(a.rom,a.symbols)
    a.output.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
