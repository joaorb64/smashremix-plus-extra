"""Create a complete uninstalled source-profile study from qualified evidence."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman.prepare import PACKAGE
from scripts.bomberman.measure_neutral_core_v1 import measure
from scripts.bomberman.physics_contract_v1 import SCHEMA,PROFILE,ATTRIBUTE,sha,json_bytes,configuration,marker,check_source


def snapshot(folder):return {p.relative_to(folder).as_posix():sha(p.read_bytes())for p in folder.rglob('*')if p.is_file()}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);p.add_argument('--native-evidence',type=Path,required=True);p.add_argument('--consumer-audit',type=Path,required=True);a=p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1'or a.output.exists():raise ValueError('Existing sole lease and fresh output required')
    if a.output.resolve().is_relative_to(PACKAGE.resolve()):raise ValueError('Study must remain outside canonical package')
    before=snapshot(PACKAGE);manifest=json.loads((PACKAGE/'source-manifest.json').read_bytes())
    if check_source(PACKAGE,manifest)is not None:raise ValueError('This one-time baseline preparation requires legacy V11')
    measured=measure(PACKAGE);evidence=json.loads(a.native_evidence.read_bytes());consumers=json.loads(a.consumer_audit.read_bytes())
    if not evidence['passed']or evidence['actual_native_cases']!=10 or not consumers['passed']or consumers['primary_commit']!='2a299c082d09df5f01d2f7fbb1bcca53fcfa1f50':raise ValueError('Complete native and primary-consumer evidence required')
    cfg=(PACKAGE/'config.yaml').read_bytes()
    profile=dict(schema=SCHEMA,attribute=ATTRIBUTE,old_value=112.5,reserve_world=1.0,value=72.0,source_core_draw_joints=[2,8],source_sha256={n:sha((PACKAGE/n).read_bytes())for n in('main.bin','character.bin','animations/IDLE.bin','bomberman.blend')},base_config_sha256=sha(cfg),config_newline='CRLF'if b'\r\n'in cfg else'LF',maximum_core_halfextent_hex=measured['maximum_core_halfextent_world'].hex(),measurement_rows_sha256=sha(json_bytes(measured['rows'])),packed_core_geometry=measured['geometry'],native_costume_geometry=evidence['cases'],primary_consumer_audit_sha256=sha(a.consumer_audit.read_bytes()),primary_commit=consumers['primary_commit'],named_processor_field=ATTRIBUTE,scope='Nominal neutral core spacing; native same-kind/contact/compiled regression acceptance pending')
    raw=(json.dumps(profile,indent=2)+'\n').encode('utf-8');a.output.mkdir(parents=True);stage=a.output/'Bomberman';shutil.copytree(PACKAGE,stage)
    if snapshot(stage)!=before:raise ValueError('Study copy changed source bytes')
    (stage/'physics_source').mkdir();(stage/PROFILE).write_bytes(raw)
    (stage/'config.yaml').write_bytes(configuration(cfg,profile))
    manifest['files']['config.yaml']=sha((stage/'config.yaml').read_bytes());manifest['files'][PROFILE]=sha(raw);manifest['owned_physics']=marker(raw)
    (stage/'source-manifest.json').write_bytes((json.dumps(manifest,indent=2)+'\n').encode('utf-8'))
    check_source(stage,manifest)
    after=snapshot(stage)
    if any(after[n]!=h for n,h in before.items()if n not in('config.yaml','source-manifest.json'))or set(after)-set(before)!={PROFILE}:raise ValueError('Study changed an unrelated physical input')
    if snapshot(PACKAGE)!=before:raise ValueError('Canonical source changed during study preparation')
    report=dict(passed=True,installed=False,stage=str(stage.resolve()),baseline_physical_files=len(before),study_physical_files=len(after),managed_files=len(manifest['files']),baseline_RAW=before,study_RAW=after,profile_sha256=sha(raw),named_attribute=ATTRIBUTE,new_value=72.0,source_Main_RAW_unchanged=after['main.bin']==before['main.bin'],measurement=measured)
    (a.output/'preparation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps({k:report[k]for k in('passed','installed','stage','managed_files','new_value','source_Main_RAW_unchanged')}),flush=True)


if __name__=='__main__':main()
