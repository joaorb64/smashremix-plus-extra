"""Canonical-only owned public102 repeat via unchanged private serializers.

No study, external native receipt, proof override or source filtering. The
owned private102 projection is verified, freshly regenerated and restamped
with the exact compact coordinator review. No installation or build occurs.
"""
import argparse
import os
from pathlib import Path
import shutil
import sys
import traceback
import bpy
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.subzero import entry_low_ready_public_contract_v1 as P
from scripts.subzero import export_entry_low_ready_private_v1 as E
Q,C=P.Q,P.C


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':
        raise ValueError('Coordinator existing sole heavy-resource lease only')
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('package','donor-dir','output-dir'):
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    source,donor=args.package.resolve(),args.donor_dir.resolve()
    out=P.fresh_output(args.output_dir,[source,donor]);view=P.guard(source);before=view['RAW']
    protected={str(path.resolve()):C.sha(path)for path in (Path(__file__),Path(P.__file__),Path(E.__file__),
        Path(Q.__file__),donor/'main.bin',donor/'character.bin')}
    report=dict(schema='subzero-entry-low-ready-public102-matched-export-v1',passed=False,
        input_package=str(source),output=str(out),mode='owned-public102-repeat',
        native_or_fresh_public_compile_or_install_accepted=False)
    failure=None;out.mkdir(parents=True,exist_ok=False)
    try:
        projection=out/'owned-private102-projection'
        P.project_private102(source,projection,view)
        private_out=out/'private-regenerated';argv=sys.argv[:]
        try:
            sys.argv=[argv[0],'--','--package',str(projection),'--donor-dir',str(donor),'--output-dir',str(private_out)]
            E.main()
        finally:sys.argv[:]=argv
        regenerated=Q.guard(private_out/'package')
        private_receipt=C.read(private_out/'export.json')
        if (regenerated['RAW']!=view['private_RAW']or private_receipt['passed']is not True
                or private_receipt['mode']!='owned-source62-private-repeat'):
            raise ValueError('Complete fresh owned private102 regeneration failed')
        package=out/'package';package.mkdir()
        for name in regenerated['RAW']:
            target=package/name;target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(C.safe(private_out/'package',name),target)
        (package/'animation_sources.json').write_bytes(C.encode(P.bindings(view['profile'])))
        (package/'export-manifest.json').write_bytes(C.encode(P.manifest(package,view['profile'],view['review_RAW'])))
        final=P.guard(package)
        if final['RAW']!=before or final['private_RAW']!=view['private_RAW']:
            raise ValueError('Canonical-only public repeat must reproduce all102 physical files')
        report.update(passed=True,producer_sha256=C.sha(Path(__file__)),public_contract_sha256=C.sha(Path(P.__file__)),
            private_producer_sha256=C.sha(Path(E.__file__)),root_review_sha256=P.ROOT_REVIEW_SHA,
            original_private102_manifest_sha256=P.PRIVATE_MANIFEST_SHA,
            input102_RAW=before,complete102_RAW=final['RAW'],private102_RAW=final['private_RAW'],
            complete102_RAW_repeat_exact=True,private_source62_fresh_regeneration=True,
            original97_full_fresh_regeneration=True,all60_original_Actions_preserved=True,
            all59_current_packets_and_model_Main_RUN_RAW_exact=True,
            actual_nested_private_receipt=str(private_out/'export.json'),
            actual_nested_private_receipt_sha256=C.sha(private_out/'export.json'),
            full_SetStatus_GC_actor_8Mi_GPU_or_manual_accepted=False,
            actual_public_ROM_symbols_parity_required_before_adoption=True)
    except BaseException as error:
        failure=error;report.update(passed=False,error=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc()))
    finally:
        try:
            report['inputs_unchanged']=P.guard(source)['RAW']==before and all(C.sha(Path(p))==h for p,h in protected.items())
            if not report['inputs_unchanged']:raise ValueError('Owned public export changed a protected input')
        except BaseException as error:
            report['passed']=False;report['protection_error']=repr(error)
            if failure is None:failure=error
        report['protected_readset_RAW']=protected
        with(out/'export.json').open('xb')as stream:stream.write(C.encode(report))
    if failure is not None:raise failure
    print(C.encode(dict(passed=True,files=102,owned_public_repeat=True,build_or_install=False)).decode())


if __name__=='__main__':main()
