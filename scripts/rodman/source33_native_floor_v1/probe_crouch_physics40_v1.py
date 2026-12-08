"""Fresh bounded source33 physics/map control-flow diagnostic only."""
import argparse,importlib.util,json,os,sys,traceback
from pathlib import Path
LOCAL=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('_rodman_floor_map_driver',LOCAL/'probe_crouch_native75_v16.py');D=importlib.util.module_from_spec(spec);spec.loader.exec_module(D)
def main():
 p=argparse.ArgumentParser()
 for name in('capture','export','reference','output'):p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--source-export-sha256',required=True);a=p.parse_args()
 if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise ValueError('Existing sole lease required')
 a.output.mkdir(parents=True,exist_ok=False);proof=D.C.read(a.export/'crouch-proof-base.json');D.C.validate_base(proof);before=D.C.inventory(D.ROOT/'extra_characters/Rodman');frozen=D.helper_map()
 x=D.CrouchPlayback(a.capture,a.export,proof,a.reference,a.output,a.source_export_sha256);case=D.GateCase(x,{},{});report=dict(schema='rodman-source33-fresh-physics40-floor-map-v1',passed=False,rows=case.rows,frozen_helpers=frozen,complete1690_or_compiled75=False)
 try:
  D.CHECK.all_physics_map(case)
  if len(case.rows)!=40 or D.C.inventory(D.ROOT/'extra_characters/Rodman')!=before or D.helper_map()!=frozen:raise ValueError('Fresh40 scope/source/helpers differs')
  report['passed']=True
 except BaseException:
  report['exception']=traceback.format_exc()
  if case.cpu is not None:report['fault']=D.fault_context(case.cpu,'fresh40 map diagnostic')
  raise
 finally:(a.output/'physics40.json').write_bytes(D.C.encode(report))
 print(json.dumps(dict(passed=True,rows=40,complete1690_or_compiled75=False)),flush=True)
if __name__=='__main__':main()
