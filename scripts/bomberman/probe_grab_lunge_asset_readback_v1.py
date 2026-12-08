"""Compare actual original53/saved55 assets at immediate-open and matching Idle0."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import traceback

ROOT=Path(__file__).absolute().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
site=ROOT/'.venv/Lib/site-packages'
if str(site)not in sys.path:sys.path.append(str(site))
import bpy
from scripts.bomberman import author_grabs_v8 as A
from scripts.bomberman import inspect_grab_source_reach_v1 as I
from scripts.bomberman import hurt_audio_contract_v2 as V2
from scripts.bomberman.prepare import REFERENCE
from blend_gamespace import _GameSpace

HELPERS=('scripts/bomberman/probe_grab_lunge_asset_readback_v1.py',
         'scripts/bomberman/study_grab_lunge_ik_v4.py','scripts/bomberman/author_grabs_v8.py',
         'scripts/bomberman/inspect_grab_source_reach_v1.py','scripts/bomberman/hurt_audio_contract_v1.py',
         'scripts/bomberman/hurt_audio_contract_v2.py','scripts/bomberman/prepare.py',
         'scripts/ssb64_model/blend_gamespace.py')


def sha(raw):return hashlib.sha256(raw).hexdigest()
def need(ok,message):
    if not ok:raise ValueError(message)
def path(value,missing=False):
    value=Path(value)
    return V2.chain(value if value.is_absolute()else Path.cwd()/value,missing=missing)


def differences(left,right):
    rows=[];count=0;categories={}
    def add(at,a,b):
        nonlocal count
        count+=1;category=at.split('.',2)[1].split('[')[0] if at.startswith('assets.') else at
        categories[category]=categories.get(category,0)+1
        if len(rows)<256:rows.append(dict(path=at,before=a,after=b))
    def walk(at,a,b):
        if A.canonical(a)==A.canonical(b):return
        if isinstance(a,dict)and isinstance(b,dict):
            for key in sorted(a.keys()|b.keys()):
                if key not in a:add(at+'.'+key,dict(missing=True),b[key])
                elif key not in b:add(at+'.'+key,a[key],dict(missing=True))
                else:walk(at+'.'+key,a[key],b[key])
        elif isinstance(a,list)and isinstance(b,list):
            if len(a)!=len(b):add(at+'.length',len(a),len(b))
            for index in range(min(len(a),len(b))):walk(at+f'[{index}]',a[index],b[index])
        else:add(at,a,b)
    walk('assets',left,right)
    return dict(exact=count==0,different_leaf_count=count,categories=categories,
                first_differences=rows,examples_truncated=count>len(rows))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in('source-package','study','output'):parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing root sole lease required')
    source,study,out=path(args.source_package),path(args.study),path(args.output,True)
    need(not out.exists()and out.is_relative_to(ROOT/'artifacts/bomberman'),'Fresh own witness output required')
    for protected in(source,study):
        need(not(out==protected or out.is_relative_to(protected)or protected.is_relative_to(out)),
             'Witness output overlaps frozen source/study')
    author_path=path(study/'source-lunge-study.json');author_raw=author_path.read_bytes();author=json.loads(author_raw)
    need(author['passed']is False and 'Saved55 assets readback differs'in author.get('exception',''),
         'Exact retained readback-negative study required')
    before=V2.snapshot(source,276)
    need({n:sha(b)for n,b in before.items()}==author['source276_RAW'],'Actual original private276 differs')
    candidate=path(study/'bomberman-grab-lunge-source55.blend');candidate_before=candidate.read_bytes()
    helpers={n:sha(path(ROOT/n).read_bytes())for n in HELPERS}
    reference=path(Path(REFERENCE)/'model.gltf');reference_raw=reference.read_bytes()
    out.mkdir(parents=True,exist_ok=False)
    report=dict(schema='bomberman-original53-saved55-asset-readback-witness-v1',passed=False,
                source55_qualified=False,source_or_candidate_saved_or_exported=False,
                original_scene_sha256=sha(before['bomberman.blend']),candidate_sha256=sha(candidate_before),
                failed_author_receipt_sha256=sha(author_raw),helpers=helpers,subjects={})
    records={};action_hashes={}
    try:
        for subject,scene in(('original53',source/'bomberman.blend'),('saved55',candidate)):
            bpy.ops.wm.open_mainfile(filepath=str(scene),load_ui=False)
            rig=bpy.data.objects['fighter'];gs=_GameSpace.make(REFERENCE)
            need(gs is not None and gs.arm==rig,'Actual unchanged G-space rig required')
            need(len(bpy.data.actions)==(53 if subject=='original53' else 55),'Actual Action count differs')
            report['subjects'][subject]=dict(opened_action=rig.animation_data.action.name
                if rig.animation_data and rig.animation_data.action else None,
                opened_frame=bpy.context.scene.frame_current,opened_subframe=bpy.context.scene.frame_subframe)
            records[subject]={}
            for phase in('immediate_open','matched_Idle0'):
                if phase=='matched_Idle0':
                    gs.use(bpy.data.actions['BOMBERMAN_IDLE'])
                    bpy.context.scene.frame_set(0,subframe=0.)
                    bpy.context.view_layer.update()
                value=A.plain(I.asset_records(rig))
                records[subject][phase]=value
                report['subjects'][subject][phase]=dict(asset_record_sha256=A.digest(value),
                    objects=len(value['objects']),bones=len(value['bones']),images=len(value['images']),
                    materials=len(value['materials']))
                with(out/(subject+'-'+phase+'.json')).open('x',encoding='utf-8')as stream:
                    json.dump(value,stream,sort_keys=True,separators=(',',':'),allow_nan=False);stream.write('\n')
            action_hashes[subject]={a.name:A.digest(A.record(a))for a in bpy.data.actions}
        old=action_hashes['original53'];new=action_hashes['saved55']
        need(all(new.get(name)==digest for name,digest in old.items()),'Original53 Actions changed')
        report['old53_Action_records_exact']=True
        report['extra_saved_Action_names']=sorted(new.keys()-old.keys())
        report['action_record_sha256']=action_hashes
        report['comparisons']={
            'original_immediate_vs_matched':differences(records['original53']['immediate_open'],records['original53']['matched_Idle0']),
            'saved_immediate_vs_matched':differences(records['saved55']['immediate_open'],records['saved55']['matched_Idle0']),
            'original_vs_saved_immediate':differences(records['original53']['immediate_open'],records['saved55']['immediate_open']),
            'original_vs_saved_matched_Idle0':differences(records['original53']['matched_Idle0'],records['saved55']['matched_Idle0'])}
        report['passed']=True  # Comparison completed; never source55 qualification.
    except BaseException:
        report['exception']=traceback.format_exc();raise
    finally:
        primary=sys.exc_info()[1];checks={};errors=[]
        for name,fn in(
            ('original276_RAW_exact',lambda:V2.snapshot(source,276)==before),
            ('saved55_scene_RAW_exact',lambda:candidate.read_bytes()==candidate_before),
            ('failed_author_receipt_RAW_exact',lambda:author_path.read_bytes()==author_raw),
            ('declared_helpers_RAW_exact',lambda:helpers=={n:sha(path(ROOT/n).read_bytes())for n in HELPERS}),
            ('reference_RAW_exact',lambda:reference.read_bytes()==reference_raw)):
            try:checks[name]=fn()
            except Exception as error:errors.append(name+': '+repr(error))
        report['final_protection']=dict(checks=checks,errors=errors)
        if primary is not None or errors or not all(checks.values()):report['passed']=False
        try:
            path(out)
            with(out/'asset-readback-witness.json').open('x',encoding='utf-8')as stream:
                json.dump(report,stream,indent=2,allow_nan=False);stream.write('\n')
        except Exception:
            if primary is None:raise
            print('Asset readback witness receipt unavailable',file=sys.stderr)
        if primary is None and not report['passed']:raise ValueError('Read-only asset witness protection failed')
    print(json.dumps(dict(passed=True,source55_qualified=False,
                         matched_Idle0_exact=report['comparisons']['original_vs_saved_matched_Idle0']['exact'])),flush=True)


if __name__=='__main__':main()
