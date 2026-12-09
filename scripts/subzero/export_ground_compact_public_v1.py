"""Owned public104 repeat through frozen private serializers; no installation.

Only package/donor/output arguments exist. Embedded compact review plus exact
owned private104 projection replace external study/native/archive dependencies.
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
from scripts.subzero import ground_compact_public_contract_v1 as P
from scripts.subzero import export_ground_compact_private_v1 as E
Q,C=P.Q,P.C


def main():
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':
        raise ValueError('Existing coordinator sole heavy-resource lease required')
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('package','donor-dir','output-dir'):
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    source,donor=args.package.resolve(),args.donor_dir.resolve()
    out=P.fresh_output(args.output_dir,[source,donor]);view=P.guard(source);before=view['RAW']
    protected={str(path.resolve()):C.sha(path) for path in (
        Path(__file__),Path(P.__file__),Path(E.__file__),Path(Q.__file__),donor/'main.bin',donor/'character.bin')}
    report=dict(schema='subzero-ground-compact-public104-matched-export-v1',passed=False,
        input_package=str(source),output=str(out),mode='owned-public104-repeat',
        fresh_native_or_public_compile_RSP_GPU_install_manual_accepted=False)
    failure=None;out.mkdir(parents=True,exist_ok=False)
    try:
        projection=out/'owned-private104-projection'
        P.project_private104(source,projection,view)
        private_out=out/'private-regenerated';argv=sys.argv[:]
        try:
            sys.argv=[argv[0],'--','--package',str(projection),'--donor-dir',str(donor),'--output-dir',str(private_out)]
            E.main()
        finally:sys.argv[:]=argv
        regenerated=Q.guard(private_out/'package');private_receipt=C.read(private_out/'export.json')
        if (regenerated['RAW']!=view['private_RAW'] or private_receipt['passed'] is not True
                or private_receipt['mode']!='owned-source65-private104-repeat'
                or private_receipt['complete_package_RAW']!=view['private_RAW']
                or private_receipt['other58_active_packet_bytes_exact'] is not True
                or private_receipt['fresh_model_Main_dependency_RAW_exact'] is not True
                or not Q.equal(private_receipt['typed_packets'],{slot:Q.report_for(slot) for slot in Q.MOTIONS})):
            raise ValueError('Complete fresh owned private104/source65 regeneration failed')
        for name,digest in private_receipt['protected_readset_RAW'].items():
            if name in protected and protected[name]!=digest:
                raise ValueError('Nested export disagrees with a previously consumed input identity')
            protected[name]=digest
        package=out/'package';package.mkdir()
        for name in regenerated['RAW']:
            target=package/name;target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(C.safe(private_out/'package',name),target)
        (package/'animation_sources.json').write_bytes(C.encode(P.bindings(view['profile'])))
        (package/'export-manifest.json').write_bytes(C.encode(P.manifest(package,view['profile'],view['review_RAW'])))
        final=P.guard(package)
        if final['RAW']!=before or final['private_RAW']!=view['private_RAW']:
            raise ValueError('Canonical-only public repeat must reproduce all104 physical files')
        report.update(passed=True,producer_sha256=C.sha(Path(__file__)),public_contract_sha256=C.sha(Path(P.__file__)),
            private_producer_sha256=C.sha(Path(E.__file__)),private_contract_sha256=C.sha(Path(Q.__file__)),
            root_review_sha256=P.ROOT_REVIEW_SHA,private104_manifest_sha256=P.PRIVATE_MANIFEST_SHA,
            input104_RAW=before,complete104_RAW=final['RAW'],private104_RAW=final['private_RAW'],
            complete104_RAW_repeat_exact=True,private_source65_fresh_regeneration=True,
            original62_Actions_assets_and_all61_historical_packets_fresh_exact=True,
            other58_active_packets_model_Main_dependencies_preserved=True,
            actual_nested_private_receipt=str(private_out/'export.json'),
            actual_nested_private_receipt_sha256=C.sha(private_out/'export.json'),
            actual_public_ROM_symbols_parity_required_before_adoption=True)
    except BaseException as error:
        failure=error;report.update(passed=False,error=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc()))
    finally:
        try:
            report['inputs_unchanged']=(P.guard(source)['RAW']==before
                and all(C.sha(Path(name))==digest for name,digest in protected.items()))
            if not report['inputs_unchanged']:raise ValueError('Owned public export changed a protected input')
        except BaseException as error:
            report['passed']=False;report['protection_error']=repr(error)
            if failure is None:failure=error
        report['protected_readset_RAW']=protected
        with (out/'export.json').open('xb') as stream:stream.write(C.encode(report))
    if failure is not None:raise failure
    print(C.encode(dict(passed=True,files=104,owned_public_repeat=True,build_or_install=False)).decode())


if __name__=='__main__':main()
