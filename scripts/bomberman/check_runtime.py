"""Run both captured-code suites serially inside one existing heavy lease."""
from pathlib import Path
import argparse
import json
import os
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--with-entry',action='store_true');a=p.parse_args()
if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use heavy_resource.py')
capture=a.capture.resolve();results={}
manifest=json.loads((capture/'inputs/source-manifest.json').read_text(encoding='utf-8'))
hero=bool(manifest.get('bomb',{}).get('owned_Hero_fireball'))
for name,script,outputarg in [('specials','test_bomberman_runtime.py','--output'),('sprites','test_bomberman_sprite_runtime.py','--out')]:
    helper=ROOT/'scripts/bomberman/runtime/check_hero_fireball_v2.py' if name=='specials' and hero else ROOT/'tests'/script
    args=[sys.executable,str(helper),'--rom',str(capture/'ssb64asm_extra.z64'),
          '--symbols',str(capture/'symbols.log'),outputarg,str(capture/(name+'-runtime.json'))]
    if name=='specials' and hero:args.extend(['--layout',str(capture/'inputs/bomb_fx_layout.asm')])
    elif name=='specials'and a.with_entry:args.append('--with-entry')
    with(capture/(name+'.stdout.log')).open('w')as out,(capture/(name+'.stderr.log')).open('w')as err:
        result=subprocess.run(args,cwd=ROOT,stdout=out,stderr=err,timeout=600)
    results[name]=result.returncode;print(name, result.returncode,flush=True)
(capture/'runtime-exits.json').write_text(json.dumps(results,indent=2)+'\n')
raise SystemExit(int(any(results.values())))
