"""Existing actual2383-face/16-tile decoder; unbound new packets, full14views."""
import argparse,json,os,sys
from pathlib import Path
sys.path[:0]=[str(Path(__file__).parent),str(Path.cwd())]
import ground_drive_data_v3 as D
from scripts.achilles import preview_identity_native as P


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole lease')
    p=argparse.ArgumentParser();p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--author-sha256',required=True)
    p.add_argument('--audit-sha256',required=True);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--size',type=int,default=384)
    a=p.parse_args();author=D.require_study(a.study_dir,a.author_sha256,a.audit_sha256)
    D.need(not a.output_dir.exists(),'Fresh complete packed movie frames')
    P.IDENTITY=D.MOTIONS;sys.argv=[sys.argv[0],'--study-dir',str(a.study_dir),'--output-dir',str(a.output_dir),'--size',str(a.size)]
    P.main();report=D.read(a.output_dir/'packed-preview.json')
    D.need(len(report['records'])==2*D.EXPECTED_INTEGER_LABELS and report['candidate_sha256']==author['candidate_sha256'],
           'All670 packed frames required')
    report.update(schema='achilles-unbound-ground-body-drive-packed-movie-v3',actual_author_sha256=a.author_sha256,actual_audit_sha256=a.audit_sha256,
        unbound_source_study=True,native_binding_or_gameplay=False,original_decoder_preview_sha256=D.sha(Path(P.__file__)),
        helper_sha256=D.sha(__file__))
    (a.output_dir/'packed-preview.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':main()
