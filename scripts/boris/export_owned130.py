"""Qualified portable owned130 export route; no source installation or rebuild.

Future Root-owned pipeline calls export_if_owned before the untouched legacy
export body. This module never imports the old private artifact implementation.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import public_owned130 as C
ROOT=C.ROOT
sys.path.insert(0,str(ROOT))


def export_owned(package,donor,output,blender,timeout=1200):
    marker,before=C.guard130(package);package=C.safe(package);donor=C.safe(donor)
    C.need(C.inventory(donor)==marker['donor_RAW'],'Explicit fresh donor is not the qualified exact4 files')
    C.need(0<timeout<=3600,'Bounded export timeout required')
    out=C.fresh(output,(package,donor,HERE));seed=marker['source_contract']
    locked=dict(marker['helper_RAW']);before_donor=C.inventory(donor)
    out.mkdir(parents=True);spec=dict(schema='boris-owned130-public-export-run-spec-v1',
        package=str(package),donor=str(donor),donor_RAW=before_donor,source130_RAW=before,
        intended_outputs=dict(fresh_exports=str(out)),Blender_executable=str(blender))
    spec_path=out/'run-spec.json';spec_path.write_bytes(C.encoded(spec));spec_SHA=C.sha(spec_path)
    env=os.environ.copy();env.pop('PYTHONPATH',None);env.pop('PYTHONOPTIMIZE',None);env['PYTHONDONTWRITEBYTECODE']='1'
    env.update({k:'2'for k in('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS')})
    report=dict(schema='boris-owned130-current-export-v1',passed=False,source130_RAW=before,
        source_scene_SHA256=before['boris.blend'],helper_RAW=locked,donor_RAW=before_donor,
        source130_unchanged=False,source_blend_saved=False,managed97_exact=False,
        generated98_with_separate_AIFC=True,native_or_public_install_or_GPU_accepted=False,steps=[])
    def run(name,argv):
        with(out/(name+'.stdout.log')).open('wb')as so,(out/(name+'.stderr.log')).open('wb')as se:
            done=subprocess.run(argv,cwd=ROOT,env=env,stdout=so,stderr=se,timeout=timeout,
                creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        report['steps'].append(dict(name=name,argv=argv,exit_code=done.returncode))
        C.need(done.returncode==0,'Preserve failed owned export logs: '+name)
    def command(profile,mode,output,role='active'):
        argv=[str(blender),'--factory-startup','--disable-autoexec','--background',str(package/'boris.blend'),
            '--threads','2','--python-exit-code','1','--python',str(HERE/'blender_owned130.py'),'--',
            '--package',str(package),'--mode',mode,'--profile-projection',str(profile),
            '--role',role,'--output',str(output),'--readiness',str(spec_path)]
        if mode=='export':argv+=['--donor',str(donor)]
        return argv
    failure=None
    try:
        history=out/'history-inputs';history.mkdir()
        for n in('profile.json','weapons.json','melee.json','up_special.json','sounds/i_am_invincible.wav','stock_icon.png'):
            target=history/n;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(package/n,target)
        (history/'animation_sources.json').write_bytes(C.encoded(seed['original_bindings']))
        for role,profile in(('history',history/'profile.json'),('active',package/'profile.json')):
            generated=out/('generated98-'+role);run(role,command(profile,'export',generated,role))
            current=json.loads((generated/'report.json').read_bytes())
            C.need(set(current['files'])==set(seed['generated98']),'Complete fresh98 output census differs')
            for n,row in current['files'].items():
                C.need(C.sha(generated/n)==row['sha256']and(generated/n).stat().st_size==row['bytes']>0,
                       'Fresh file/report mismatch: '+n)
            expected=seed['parent129_RAW']if role=='history'else before
            C.need(all(C.sha(generated/n)==expected[n]for n in seed['managed97']),
                   'Fresh all97 managed outputs differ: '+role)
            C.need(C.sha(generated/C.AIFC)==marker['derived_AIFC_RAW'],'Fresh WAV-derived AIFC differs from qualified source-only role')
        C.need(all((out/'generated98-history'/n).read_bytes()==(out/'generated98-active'/n).read_bytes()
                   for n in seed['generated98']if n not in('animations/JAB1.bin','animations/JAB2.bin')),
               'Other96 generated assets changed, including derived audio')
        validation=out/'active33-inputs';validation.mkdir()
        for n in('profile.json','animation_sources.json','weapons.json','up_special.json','sounds/i_am_invincible.wav','stock_icon.png'):
            target=validation/n;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(package/n,target)
        config=json.loads((package/'melee.json').read_bytes())
        for move in config['moves']:
            if move['slot']in seed['aliases']:move['action']=seed['aliases'][move['slot']]['active']
        (validation/'melee.json').write_bytes(C.encoded(config))
        run('active33',command(validation/'profile.json','validate',out/'active33-validation'))
        contexts={role:json.loads((out/name/'owned-validation-context.json').read_bytes())
            for role,name in(('history','generated98-history'),('active','generated98-active'),('active33','active33-validation'))}
        C.need(all(x['passed']is True and x['source_saved']is False and x['all82_recorded_identities_restored']is True
                   for x in contexts.values()),'Whole actual source/validator context did not pass')
        validators=contexts['active33']['validators']
        C.need({v['file']:(v['original_assert_count'],v['original_assert_AST_digest'])for v in validators}==C.EXPECTED_ASSERTS,
               'Original37 numeric/contact/marker assertion authority differs')
        report.update(passed=True,managed97_exact=True,other96_exact=True,
            exporter_report=str(out/'generated98-active/report.json'),
            exporter_report_RAW=C.sha(out/'generated98-active/report.json'),
            derived_AIFC=dict(path=str(out/'generated98-active'/C.AIFC),SHA256=marker['derived_AIFC_RAW']),
            contexts={k:C.sha(out/n/'owned-validation-context.json')for k,n in
                (('history','generated98-history'),('active','generated98-active'),('active33','active33-validation'))},
            original37_assertions_passed=True,original_selector_unmodified_pass_claimed=False,
            full_RNA_identity_claimed=False,complete_source130_inventory=before,
            export_manifest=str(out/'export.json'),status='owned130_fresh_source_repeat_passed_native_matrix_separate')
    except BaseException as error:
        failure=error;report.update(passed=False,error=repr(error))
    finally:
        protections=dict(source130_unchanged=C.inventory(package)==before,
            donor_unchanged=C.inventory(donor)==before_donor,run_spec_unchanged=C.sha(spec_path)==spec_SHA,
            tracked_helpers_unchanged=all(C.sha(ROOT/n)==h for n,h in locked.items()))
        report.update(protections=protections,source130_unchanged=protections['source130_unchanged'],
            passed=report['passed']and all(protections.values()))
        (out/'export.json').write_bytes(C.encoded(report))
    if failure:raise failure
    C.need(report['passed'],'Owned export source/readset changed')
    return report


def export_if_owned(args,package):
    owned=C.preflight(package)
    donor=getattr(args,'owned_donor',None);output=getattr(args,'owned_output',None)
    if owned is None:
        C.need(donor is None and output is None,'Owned-only flags cannot silently alter legacy129 export')
        return None
    C.need(getattr(args,'action',None)is None and C.safe(args.blend)==C.safe(package)/'boris.blend',
           'Owned source/action override refused')
    C.need(donor is not None,'Owned130 export requires an explicit freshly prepared donor directory')
    from scripts.humanoid_pipeline import find_blender
    executable,version=find_blender(args.blender)
    output=output or ROOT/'artifacts/boris/exports'/('owned130-'+str(time.time_ns()))
    return export_owned(package,donor,output,executable,args.timeout_seconds)


def check_processed_audio(package,processed,manifest=None):
    marker,_=C.guard130(package);processed=C.safe(processed)
    C.need(C.sha(processed/C.AIFC)==marker['derived_AIFC_RAW'],'Fresh processed WAV-derived AIFC differs')
    if manifest is not None:
        current=json.loads(C.safe(manifest).read_bytes())
        C.need(current['passed']is True and current['schema']=='boris-owned130-current-export-v1'and
               current['source130_RAW']==C.inventory(package)and
               current['derived_AIFC']['SHA256']==marker['derived_AIFC_RAW'],'Current owned export/build join differs')
    return dict(processed_AIFC_exact=True,source130_unchanged=True)


def prepare_donor(package,original_ROM,output):
    marker,_=C.guard130(package);package=C.safe(package);original_ROM=C.safe(original_ROM)
    out=C.fresh(output,(package,original_ROM,HERE))
    # Existing exact producer, explicit current ROM input, no package defaults.
    from scripts.humanoid_pipeline import read_donor,derive_profile,build_ledge_data
    resources,main,model=read_donor(original_ROM)
    C.need(derive_profile(resources,main,model)==json.loads((package/'profile.json').read_bytes()),
           'Explicit donor does not match complete owned native rig/profile')
    ledge,report=build_ledge_data(original_ROM)
    files={'main.bin':main,'character.bin':model,'BorisLedgeData.asm':ledge,
           'ledge-report.json':C.encoded(report)}
    hashes={n:hashlib.sha256(raw).hexdigest()for n,raw in files.items()}
    C.need(hashes==marker['donor_RAW'],'Newly derived donor bytes differ from accepted exact4-file contract')
    out.mkdir(parents=True)
    for n,raw in files.items():(out/n).write_bytes(raw)
    C.need(C.inventory(out)==hashes,'Complete fresh donor write/readback differs')
    return dict(passed=True,donor=str(out),donor_RAW=hashes,original_ROM_SHA256=C.sha(original_ROM),
                source_profile_SHA256=C.sha(package/'profile.json'))


def main():
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument('--mode',choices=('preflight','donor','export','processed-audio'),required=True)
    parser.add_argument('--package',type=Path,required=True)
    for n in('donor','output','original-rom','processed','manifest'):
        parser.add_argument('--'+n,type=Path)
    parser.add_argument('--blender');parser.add_argument('--timeout-seconds',type=int,default=1200)
    args=parser.parse_args()
    if args.mode=='preflight':
        owned=C.preflight(args.package);print(json.dumps(dict(handled=owned is not None)))
    elif args.mode=='donor':
        C.need(args.original_rom is not None and args.output is not None,'Explicit ROM/fresh donor output required')
        print(json.dumps(prepare_donor(args.package,args.original_rom,args.output)))
    elif args.mode=='processed-audio':
        C.need(args.processed is not None,'Actual processed package required')
        print(json.dumps(check_processed_audio(args.package,args.processed,args.manifest)))
    else:
        C.need(args.donor is not None and args.output is not None,'Explicit donor/fresh output required')
        C.guard130(args.package)
        from scripts.humanoid_pipeline import find_blender
        executable,_=find_blender(args.blender)
        print(json.dumps(export_owned(args.package,args.donor,args.output,executable,args.timeout_seconds)))


if __name__=='__main__':main()
