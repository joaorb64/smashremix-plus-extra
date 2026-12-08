"""Protected six-add/four-change owned280 publication; manifest is last.

This is an in-place per-file transaction, not whole-package atomicity. Every
old regular file, including the original scene and optional backup, is retained
in a complete external backup before publication. Only Root runs this helper.
"""
import argparse
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import traceback
import uuid

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman import owned_captured_source56_v1 as OWN
from scripts.bomberman import hurt_audio_contract_v2 as PREVIOUS
from scripts.bomberman import export_owned_captured_source56_v2 as PRODUCER
from scripts.bomberman import compile_owned_captured_source56_v1 as COMPILER
from scripts.bomberman import compile_lower_grab_matched_trial_v1 as IO

NEW=frozenset(('BombermanCaptureAlignment.asm','animations/GRAB_LOWER_REACH_STUDY_V1.bin',
    'animations/GRAB_PULL_LOWER_REACH_STUDY_V1.bin',OWN.PACKET,OWN.SCENE,OWN.PROFILE))
CHANGED=frozenset(('bomberman.blend','main.asm','animation_sources.json','source-manifest.json'))
ORDER=[*sorted(NEW),'bomberman.blend','main.asm','animation_sources.json','source-manifest.json']


def sha(path):return OWN.sha(OWN.chain(path).read_bytes())


def identity(st):return(st.st_dev,st.st_ino)


def regular(path,missing=False):
    OWN.chain(path,missing)
    if not os.path.lexists(path):return None
    st=os.lstat(path)
    OWN.need(stat.S_ISREG(st.st_mode)and not(st.st_file_attributes&0x400 if hasattr(st,'st_file_attributes')else 0),
        'Regular non-reparse file required: '+str(path))
    return st


class Publication:
    def __init__(self,package,out):
        self.package,self.out=package,out;self.temps=[];self.dirs=[]

    def current(self,path):
        return sha(path)if regular(path,True)is not None else None

    def publish(self,name,raw,prior):
        path=self.package.joinpath(*OWN.SAFE.relative(name));missing=[];parent=path.parent
        while not parent.exists():missing.append(parent);parent=parent.parent
        for parent in reversed(missing):
            OWN.chain(parent,True);parent.mkdir();self.dirs.append((parent,identity(os.lstat(parent))))
        OWN.chain(path.parent)
        OWN.need(self.current(path)==prior,'Concurrent destination edit: '+name)
        temporary=path.parent/('.owned280-install-'+uuid.uuid4().hex+'.tmp')
        with temporary.open('xb')as stream:
            record=dict(path=temporary,identity=identity(os.fstat(stream.fileno())),expected=raw,published=False)
            self.temps.append(record) # Only after exclusive creation succeeds.
            stream.write(raw);stream.flush();os.fsync(stream.fileno())
        st=regular(temporary)
        OWN.need(identity(st)==record['identity']and temporary.read_bytes()==raw
            and self.current(path)==prior,'Owned temporary bytes/identity or destination changed: '+name)
        os.replace(temporary,path);record['published']=True
        st=regular(path)
        OWN.need(identity(st)==record['identity']and self.current(path)==OWN.sha(raw),'Published readback differs: '+name)

    def clean_owned_temporaries(self,conflicts):
        for record in self.temps:
            path=record['path']
            if not os.path.lexists(path):continue
            try:
                st=regular(path);raw=path.read_bytes()
                OWN.need(not record['published']and identity(st)==record['identity']
                    and record['expected'].startswith(raw),'Temporary pathname is no longer ours')
                recovery=self.out/'unpublished-temporaries';recovery.mkdir(exist_ok=True);OWN.chain(recovery)
                destination=recovery/(uuid.uuid4().hex+'-'+path.name)
                OWN.need(not os.path.lexists(destination),'Recovery destination already exists')
                # Preserve partial evidence rather than deleting a pathname.
                os.rename(path,destination)
                OWN.need(identity(regular(destination))==record['identity']and destination.read_bytes()==raw,
                    'Moved partial evidence differs')
            except Exception as error:conflicts.append(str(path)+': '+repr(error))

    def clean_owned_dirs(self,conflicts):
        for path,expected in reversed(self.dirs):
            try:
                OWN.chain(path);st=os.lstat(path)
                OWN.need(stat.S_ISDIR(st.st_mode)and identity(st)==expected,'Created directory identity changed')
                if not any(path.iterdir()):path.rmdir()
                else:conflicts.append(str(path)+': created directory is nonempty; preserved')
            except FileNotFoundError:pass
            except Exception as error:conflicts.append(str(path)+': '+repr(error))


def export_subject(folder,public=False):
    folder=OWN.chain(folder);raw=(folder/'export.json').read_bytes();r=json.loads(raw)
    OWN.need(r['schema']=='bomberman-closed-owned56-required280-export-v2'
        and r['passed']is True and r['installed']is False and r['required280_RAW_exact']is True
        and r['actual199_packets_fresh_RAW_exact']is True and r['final_protection']['all_exact']is True,
        'Actual positive independent closed280 export required')
    OWN.need(set(r['helpers'])==set(PRODUCER.HELPERS)
        and all(sha(ROOT/n)==h for n,h in r['helpers'].items()),'Export helper context changed')
    stage=OWN.chain(r['stage']);OWN.need(stage==OWN.chain(folder/'Bomberman'),'Export stage path differs')
    subject=OWN.guard(stage)
    OWN.need({n:OWN.sha(b)for n,b in subject['core_files'].items()}==r['source_required280_RAW'],'Actual280 source ledger differs')
    if public:
        choice=r['public_producer_selection']
        OWN.need(choice['producer']==PRODUCER.__name__ and choice['producer_sha256']==sha(PRODUCER.__file__)
            and choice['public_dispatch_sha256']==sha(ROOT/'scripts/bomberman/export.py')
            and choice['actual_child_exit_code']==0,'Actual public dispatch selection required')
    return folder,raw,r,subject


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in('first-export','public-repeat','capture','output'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--package',type=Path,default=ROOT/'extra_characters/Bomberman',
        help='Only the real canonical path or an explicit disposable artifact clone')
    p.add_argument('--inject-failure-after',type=int,choices=range(1,11),help='Disposable clone only; never canonical')
    a=p.parse_args();OWN.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing sole root lease required')
    first,first_raw,first_report,one=export_subject(a.first_export)
    repeat,repeat_raw,repeat_report,two=export_subject(a.public_repeat,True)
    OWN.need(first!=repeat and dict(one['core_files'])==dict(two['core_files']),'Two genuinely separate identical full exports required')
    cap=OWN.chain(a.capture);build_raw=(cap/'build.json').read_bytes();build=json.loads(build_raw)
    checks=build['final_protection']
    OWN.need(build['schema']==COMPILER.SCHEMA and build['passed']is True
        and build['phase']=='complete-closed280-parity'and build['whole_ROM_and_symbols_RAW_exact']is True
        and build['steps']==[dict(step='append',exit_code=0),dict(step='assemble',exit_code=0)]
        and checks['all_exact']is True and set(checks['checks'])==COMPILER.PROTECTION
        and all(v is True for v in checks['checks'].values())and not checks['errors'],
        'Actual positive matching closed280 compiled parity required')
    OWN.need(set(build['helpers'])==set(COMPILER.HELPERS)
        and all(sha(ROOT/n)==h for n,h in build['helpers'].items()),'Compiled helper context changed')
    OWN.need((cap/'matched-export.json').read_bytes()==repeat_raw
        and build['matched_export_sha256']==OWN.sha(repeat_raw)
        and dict(OWN.guard(cap/'inputs')['core_files'])==dict(two['core_files'])
        and sha(cap/'ssb64asm_extra.z64')==OWN.QUALIFIED_ROM_SHA
        and sha(cap/'symbols.log')==OWN.QUALIFIED_SYMBOLS_SHA,'Actual compiled/public source subject differs')
    OWN.need({n:OWN.sha(b)for n,b in OWN.source_files(cap/'inputs').items()}==build['source_inputs_RAW'],
        'Actual complete compiled source-input ledger changed')
    for directory,key,limit in(('package','processed_package_RAW',2048),('generated-src','generated_src_RAW',12000)):
        actual=OWN.SAFE.snapshot(cap/directory,limit)
        OWN.need({n:OWN.sha(b)for n,b in actual.items()}==build[key],'Actual compiled '+directory+' ledger changed')
    OWN.need(all((cap/n).read_bytes()==(cap/'generated-src'/n).read_bytes()for n in COMPILER.GENERATED),
        'Actual six generated source copies changed')
    for filename,key in(('compiled-readback.json','compiled_readback_sha256'),('all-File-parity.json','all_File_parity_sha256')):
        OWN.need(sha(cap/filename)==build[key],'Actual compiled static readback changed: '+filename)
    package,out=OWN.chain(a.package),OWN.chain(a.output,True);canonical=OWN.chain(ROOT/'extra_characters/Bomberman')
    if package!=canonical:
        OWN.need(package.is_relative_to(ROOT/'artifacts/bomberman'),'Disposable clone must stay in own artifact tree')
    else:OWN.need(a.inject_failure_after is None,'Failure injection is never permitted on canonical source')
    OWN.need(not out.exists()and out.is_relative_to(ROOT/'artifacts/bomberman'),'Fresh external journal required')
    for protected in(package,first,repeat,cap):
        OWN.need(not(out==protected or out.is_relative_to(protected)or protected.is_relative_to(out)),'Journal overlaps protected input')
    old_subject=PREVIOUS.guard_v2(package);old=dict(old_subject.source_files)
    OWN.need(len(old)==275 and {n:OWN.sha(b)for n,b in old.items()}==build['canonical275_RAW'],
        'Exact complete canonical275 authority changed; preserve unknown files')
    target=dict(two['core_files'])
    if OWN.BACKUP in old:target[OWN.BACKUP]=old[OWN.BACKUP]
    for subject in(one,two):
        OWN.need(OWN.BACKUP not in subject['files']or subject['files'][OWN.BACKUP]==old.get(OWN.BACKUP),
            'Optional ignored backup must be preserved, never replaced')
    delta={n for n,b in target.items()if n not in old or b!=old[n]}
    OWN.need(set(target)==set(old)|NEW and set(target)-set(old)==NEW
        and {n for n in old if target[n]!=old[n]}==CHANGED and delta==set(ORDER),
        'Only the explicit six additions and four changed paths are allowed')
    out.mkdir(parents=True,exist_ok=False);backup=out/'previous275';IO.copy_bytes(old,backup)
    OWN.need(OWN.SAFE.snapshot(backup,275)==old and OWN.SAFE.snapshot(package,275)==old,'Complete fsynced backup/readback differs')
    report=dict(schema='bomberman-owned280-six-add-four-change-install-v1',installed=False,phase='prepared',
        package=str(package),backup=str(backup),before_RAW={n:OWN.sha(b)for n,b in old.items()},
        expected_RAW={n:OWN.sha(b)for n,b in target.items()},ordered_paths=ORDER,operations=[],
        first_export_sha256=OWN.sha(first_raw),public_repeat_sha256=OWN.sha(repeat_raw),
        build_sha256=OWN.sha(build_raw),ROM_sha256=OWN.QUALIFIED_ROM_SHA,symbols_sha256=OWN.QUALIFIED_SYMBOLS_SHA,
        helper_sha256=sha(__file__),whole_package_atomic=False,public_canonical_repeat=False,
        original_scene_and_optional_backup_retained_in_complete_backup=True,
        audible_or_GPU_or_gameplay_acceptance=False)
    publication=Publication(package,out);attempted=[];expected=report['expected_RAW']
    def save():IO.save(out/'installation.json',report)
    try:
        save()
        for name in ORDER:
            report['phase']='publishing';report['operations'].append(dict(path=name,phase='intent'));save()
            attempted.append(name) # Includes a replacement that succeeds then faults on readback.
            publication.publish(name,target[name],OWN.sha(old[name])if name in old else None)
            report['operations'][-1]['phase']='verified';save()
            if a.inject_failure_after==len(attempted):raise RuntimeError('Declared disposable failure after '+str(len(attempted)))
        OWN.need(dict(OWN.guard(package)['files'])==target,'Complete installed owned280 source differs')
        report['phase']='canonical-public-repeat';save()
        argv=[sys.executable,'-B',str(ROOT/'scripts/bomberman/export.py'),
            '--source-package',str(package),'--output',str(out/'canonical-export')]
        with(out/'canonical.stdout.log').open('xb')as stdout,(out/'canonical.stderr.log').open('xb')as stderr:
            subprocess.run(argv,cwd=ROOT,stdout=stdout,stderr=stderr,check=True)
        _folder,receipt_raw,execution,final=export_subject(out/'canonical-export',True)
        OWN.need(dict(final['files'])==target and dict(OWN.guard(package)['files'])==target,
            'Actual canonical public repeat differs from complete installed source')
        report.update(installed=True,phase='complete',public_canonical_repeat=True,
            canonical_export_sha256=OWN.sha(receipt_raw),after_RAW={n:OWN.sha(b)for n,b in target.items()})
        save()
    except BaseException:
        report.update(installed=False,phase='rollback',exception=traceback.format_exc())
        try:save()
        except Exception as error:report.setdefault('journal_errors',[]).append(repr(error))
        conflicts=[]
        for name in reversed([n for n in attempted if n!='source-manifest.json']):
            path=package.joinpath(*OWN.SAFE.relative(name))
            try:
                current=publication.current(path);prior=OWN.sha(old[name])if name in old else None
                if current==prior:continue
                if current!=expected[name]:conflicts.append(name+' concurrent content preserved');continue
                if name in old:publication.publish(name,old[name],expected[name])
                else:
                    # Recheck the actual identity and bytes immediately before unlink.
                    st=regular(path);raw=path.read_bytes()
                    OWN.need(OWN.sha(raw)==expected[name]and identity(regular(path))==identity(st),
                        'Owned addition changed before rollback unlink')
                    path.unlink()
            except Exception as error:conflicts.append(name+': '+repr(error))
        publication.clean_owned_temporaries(conflicts)
        try:
            current=OWN.SAFE.snapshot(package,281)
            OWN.need({n:b for n,b in current.items()if n!='source-manifest.json'}==
                {n:b for n,b in old.items()if n!='source-manifest.json'},'Complete predecessor data domain not restored')
        except Exception as error:conflicts.append('pre-manifest inventory: '+repr(error))
        if 'source-manifest.json'in attempted:
            try:
                current=publication.current(package/'source-manifest.json')
                if current==OWN.sha(old['source-manifest.json']):pass
                elif conflicts or current!=expected['source-manifest.json']:
                    conflicts.append('source-manifest.json concurrent/conflicting content preserved')
                else:publication.publish('source-manifest.json',old['source-manifest.json'],expected['source-manifest.json'])
            except Exception as error:conflicts.append('source-manifest.json: '+repr(error))
        publication.clean_owned_dirs(conflicts)
        try:exact=OWN.SAFE.snapshot(package,281)==old
        except Exception as error:exact=False;conflicts.append('rollback inventory: '+repr(error))
        report.update(phase='rolled-back'if exact and not conflicts else'rollback-conflict',
            rollback_RAW_exact=exact,rollback_conflicts=conflicts)
        try:save()
        except Exception as error:
            report.setdefault('journal_errors',[]).append(repr(error));print(json.dumps(report),file=sys.stderr,flush=True)
        raise
    print(json.dumps(dict(installed=True,public_canonical_repeat=True,ROM_sha256=OWN.QUALIFIED_ROM_SHA)))


if __name__=='__main__':main()
