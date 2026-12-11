"""Disabled-until-qualified owned69 routine export, fresh reference/support77."""
import argparse,json,os,subprocess,sys,traceback
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman import owned_run69_v1 as O
SUPPORT_SHA='4bec26bfc16a1db73d54b457c1104a3cf6a9b3feb9560b8a443e5ab9fbb059e9'
def dispatch(source):
    """Exact public CLI branch; no marker falls through here implicitly."""
    p=argparse.ArgumentParser(description='Matched owned69 Bomberman export',allow_abbrev=False);p.add_argument('--source-package',type=Path,default=source);p.add_argument('--output',type=Path);p.add_argument('--bomb-profile',choices=('hero',),default='hero');a=p.parse_args()
    O.need(a.source_package.resolve()==Path(source).resolve(),'Owned69 selection/source differs');O.guard(source)
    out=a.output.resolve()if a.output else ROOT/'artifacts/bomberman/owned69-public-exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    argv=[sys.executable,'-B',str(Path(__file__).resolve()),'--source-package',str(Path(source).resolve()),'--output',str(out),'--bomb-profile','hero'];r=subprocess.run(argv,cwd=ROOT);O.need(r.returncode==0,'Actual owned69 child export failed');return 0
def main():
    p=argparse.ArgumentParser(allow_abbrev=False);p.add_argument('--source-package',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--bomb-profile',choices=('hero',),default='hero');a=p.parse_args()
    O.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole lease required');source=O.safe(a.source_package);checked=O.guard(source);before=checked['files'];out=O.safe(a.output);O.need(not out.exists()and out.is_relative_to(ROOT/'artifacts/bomberman')and not out.is_relative_to(source),'Fresh disjoint owned69 output')
    from scripts.bomberman import prepare_owned_export_support_v1 as S,qualify_owned_export_support_v2 as Q
    delay=(ROOT/'src/InputDelay.asm').read_bytes();O.need(delay==(ROOT/'smashremix/src/InputDelay.asm').read_bytes(),'Canonical InputDelay required');original=ROOT/'smashremix/roms/original.z64';original_SHA=O.sha(original.read_bytes());O.need(original_SHA=='cf2e1875a9b136975e03799feb1ef38d1c351ec153017ce077e3092c72627846','Locked original native donor ROM')
    out.mkdir(parents=True);report=dict(schema='bomberman-owned69-closed285-normal13-export-v1',passed=False,installed=False,source_package=str(source),required_core_files=285,source286_if_optional_backup=O.BACKUP in before,phase='fresh-native-support77',no_historical_study_reference_or_receipt_dependency=True)
    try:
        generated=S.generate(out/'support',False);projection=Q.fingerprints(out/'support');O.need(generated['passed']and len(projection)==77 and O.sha((json.dumps(projection,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode())==SUPPORT_SHA,'Exact earned fresh support77 projection required')
        reference=out/'support/authoring-reference';argv=['C:/Program Files/Blender Foundation/Blender 5.2/blender.exe','--background','--factory-startup','--threads','2','--python-exit-code','1','--python',str(ROOT/'scripts/bomberman/extract_owned_run69_v1.py'),'--','--source-package',str(source),'--reference',str(reference),'--output',str(out/'replay')];report['actual_child_argv']=argv
        with(out/'replay.stdout.log').open('xb')as so,(out/'replay.stderr.log').open('xb')as se:r=subprocess.run(argv,cwd=ROOT,stdout=so,stderr=se,timeout=600)
        O.need(r.returncode==0,'Fresh owned69 replay failed; preserve logs');replay=json.loads((out/'replay/replay.json').read_bytes());O.need(replay['passed']and replay['actual_fresh_clips']==13 and replay['complete69_records_exact']and replay['source_quality']['exact58_live_baseline_keys'],'Actual complete69/normal13/source quality required')
        stage=out/'Bomberman';stage.mkdir()
        for n,b in before.items():f=stage/n;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
        for s in O.SLOTS:raw=(out/'replay/animations'/f'{s}.bin').read_bytes();O.need(raw==before[f'animations/{s}.bin'],'Fresh normal packet differs: '+s);(stage/'animations'/f'{s}.bin').write_bytes(raw)
        O.need(O.guard(stage)['files']==before==O.guard(source)['files'],'Complete source/output map must replay exact')
        report.update(passed=True,phase='complete',stage=str(stage),source_profile_SHA=O.sha(before[O.PROFILE]),source_input_RAW={n:O.sha(b)for n,b in before.items()},output_RAW={n:O.sha(b)for n,b in O.source_files(stage).items()},all199_motion_RAW={n:O.sha(b)for n,b in before.items()if n.startswith('animations/')and n.endswith('.bin')},actual_fresh_normal_packets=13,copied_unmodified_motion_packets=186,all285_required_RAW_exact=True,all69_scene_records_exact=True,replay_SHA=O.sha((out/'replay/replay.json').read_bytes()),fresh_support77=projection,compiled_native_visual_or_install_acceptance=False)
    except BaseException:report['exception']=traceback.format_exc();raise
    finally:
        active=sys.exc_info()[1];checks={};errors=[]
        for n,fn in [('source_all_files_RAW_exact',lambda:O.source_files(source)==before),('InputDelay_exact',lambda:(ROOT/'src/InputDelay.asm').read_bytes()==delay==(ROOT/'smashremix/src/InputDelay.asm').read_bytes()),('locked_original_ROM_exact',lambda:O.sha(original.read_bytes())==original_SHA),('routine_code_exact',lambda:all((ROOT/n).is_file()and O.sha((ROOT/n).read_bytes())==h for n,h in checked['profile']['routine_code_SHA256'].items())),('fresh_support77_unchanged',lambda:report.get('fresh_support77')is None or Q.fingerprints(out/'support')==report['fresh_support77'])]:
            try:checks[n]=bool(fn())
            except BaseException as e:checks[n]=False;errors.append(dict(check=n,error=repr(e)))
        report.update(protections=checks,protection_errors=errors);report['passed']=report['passed']and all(checks.values());(out/'export.json').write_bytes(O.encoded(report))
        if not all(checks.values())and active is None:raise ValueError('Owned69 routine export protection failed')
if __name__=='__main__':main()
