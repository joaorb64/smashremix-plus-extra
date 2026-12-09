"""Run the existing native heap scanner with explicit matched full-ROM metadata."""
from pathlib import Path
import argparse,json,os,sys
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[3];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from scripts.bomberman.runtime import verify_native_heap as H
from scripts.bomberman.probe_native_suit_materials_v9 import LocalRom
from tests.css_native_files import compiled_file_table

def main():
    p=argparse.ArgumentParser()
    for n in ('rom','symbols','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();assert os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1'
    H.NativeRom=LocalRom
    H.SSBtbl=SimpleNamespace(fromROM=lambda image:compiled_file_table(SimpleNamespace(data=bytes(image.rom))))
    result=H.verify(a.rom,a.symbols)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n')

if __name__=='__main__':main()
