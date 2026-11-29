"""Existing faithful source renderer; complete combined335-pose front or side."""
import argparse,json,os,sys
from pathlib import Path
import bpy
sys.path[:0]=[str(Path(__file__).parent),str(Path.cwd())]
import ground_reach_data_v4 as D
from scripts.achilles import ground_word_export_contract_v3 as C
from scripts.achilles import render_signatures as R


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole lease')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--author-sha256',required=True)
    p.add_argument('--derived-dir',type=Path,required=True);p.add_argument('--derived-sha256',required=True);p.add_argument('--audit',type=Path,required=True)
    p.add_argument('--audit-sha256',required=True);p.add_argument('--view',choices=('front','side'),required=True)
    p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--size',type=int,default=384)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);study=a.study_dir.resolve();out=a.output_dir.resolve()
    D.need(study==C.P.STUDY and a.author_sha256==C.P.AUTHOR,'Original source55 author/path required')
    author,derived,audit=C.require_audit(a.derived_dir,a.derived_sha256,a.audit,a.audit_sha256);D.need(not out.exists(),'Fresh complete source movie frames')
    source=a.derived_dir/'achilles-ground-study.blend';bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    D.need((bpy.context.scene.render.fps,bpy.context.scene.render.fps_base)==(60,1.),'Verify saved60/1; never repair FPS during preview')
    timeline=[(slot,t)for slot,row in D.MOTIONS.items()for t in range(row['duration']+1)]
    named_timeline=[(D.ACTIONS[slot].removeprefix('ACHILLES_'),t) for slot,t in timeline]
    R.SEQUENCES=('ground-study-all',);R.timeline=lambda unused:named_timeline
    sys.argv=sys.argv[:sys.argv.index('--')+1]+['--blend',str(source),'--sequence','ground-study-all','--output-dir',str(out),
        '--step','1','--size',str(a.size),'--view',a.view]
    R.main()
    report=D.read(out/'preview-manifest.json')
    D.need([(r['slot'],r['source_frame'])for r in report['records']]==named_timeline and D.sha(source)==author['candidate_sha256'],
           'All335 actual saved frames, source unchanged')
    for record,(slot,tick) in zip(report['records'],timeline):
        record['source_action']=D.ACTIONS[slot];record['slot']=slot
    report.update(schema='achilles-ground-word-source-movie-v1',actual_author_sha256=a.author_sha256,actual_audit_sha256=a.audit_sha256,
        actual_derived_export_sha256=a.derived_sha256,unbound_source_study=True,source_gameplay_velocity_omitted=True,live_foot_synchronization_verified=False,
        timing='Seven independent in-place studies; unbound original Actions, normal60Hz, finite EOF has no extra pause',
        original_renderer_sha256=D.sha(Path(R.__file__)),helper_sha256=D.sha(__file__))
    (out/'preview-manifest.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':main()
