"""Prepare a separate reproducible owned source after the qualified private trial."""
import argparse,json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman import hurt_audio_contract_v1 as V1
from scripts.bomberman import hurt_audio_contract_v2 as V2
QUALIFIED_PRIVATE='f619deab91e750a4e71ea508bbbf9211a9897bcaba8bf7a501cd7de3db3baa68'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in('private-source','qualification','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1'or a.output.exists():raise ValueError('Existing sole lease and fresh preparation required')
    raw=a.qualification.read_bytes();qualification=json.loads(raw)
    if V1.sha(raw)!=QUALIFIED_PRIVATE or not all(qualification[k]is True for k in('passed','source_fidelity','compiled_allocation','native_hurt_request','small_hit_negative'))or qualification['installed']:raise ValueError('Actual qualified private hurt trial required')
    V1.validate_candidate(a.private_source);before=V2.snapshot(a.private_source.resolve());old_profile=before[V1.PROFILE];private=json.loads(old_profile)
    if V1.sha(old_profile)!=V2.PRIVATE_PROFILE_SHA:raise ValueError('Actual private role profile changed')
    profile=V1.encode(V2.source_profile(old_profile));files=dict(before);files[V1.PROFILE]=profile
    files['source-manifest.json']=V2.manifest(private,profile,files['config.yaml'],files[V1.ORIGINAL])
    changed={n for n in files if files[n]!=before[n]}
    if changed!={V1.PROFILE,'source-manifest.json'}:raise ValueError('Owned schema transition changed a protected compiled input')
    out=V2.chain(a.output.resolve(),missing=True);source=a.private_source.resolve()
    if out.is_relative_to(source)or source.is_relative_to(out):raise ValueError('Source/preparation roots overlap')
    out.mkdir(parents=True,exist_ok=False);package=out/'Bomberman';package.mkdir()
    for n,b in files.items():
        dest=package.joinpath(*V2.relative(n));dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('xb')as f:f.write(b)
    checked=V2.guard_v2(package)
    if dict(checked.source_files)!=files or V2.snapshot(source)!=before:raise ValueError('Owned source preparation readback/protected private source changed')
    report=dict(schema='bomberman-owned-hurt-source-v2-preparation',passed=True,package=str(package),physical_files=len(files),managed_files=len(json.loads(files['source-manifest.json'])['files']),
      changed_private_paths=sorted(changed),source275_RAW={n:V1.sha(b)for n,b in files.items()},private_qualification_sha256=QUALIFIED_PRIVATE,
      model_config_motion_audio_payloads_RAW_unchanged=True,fresh_ROM_byte_parity_verified=False,owned_schema_fresh_export_or_build_or_native_qualified=False,audible_reviewed=False,installed=False)
    (out/'preparation.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in report.items()if k!='source275_RAW'}),flush=True)


if __name__=='__main__':main()
