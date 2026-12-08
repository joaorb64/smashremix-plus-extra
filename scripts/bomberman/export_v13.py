"""Fresh matched hurt-source export through authenticated272 and frozen V12."""
import argparse,json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman import hurt_audio_contract_v1 as V1
from scripts.bomberman import hurt_audio_contract_v2 as V2


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source-package',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise ValueError('Existing sole heavy lease required')
    source=a.source_package.resolve();checked=V2.guard_v2(source);out=V2.chain(a.output.resolve(),missing=True)
    if out.exists()or out.is_relative_to(source)or source.is_relative_to(out):raise ValueError('Fresh disjoint public export required')
    # The established producer uses these original-ROM-derived support roles.
    # Require their current presence; this operation must not regenerate them
    # through an implicit fallback or touch the canonical source package.
    for n in('artifacts/bomberman/native_fit/Bomberman/profile.json','artifacts/bomberman/authoring-reference/model.gltf','artifacts/bomberman/native-mario/manifest.json'):
        if not(ROOT/n).is_file():raise ValueError('Required existing native support is absent: '+n)
    helpers={n:V1.sha((ROOT/'scripts/bomberman'/n).read_bytes())for n in('export_v10.py','export_v11.py','export_v12.py','hurt_audio_contract_v1.py','hurt_audio_contract_v2.py','export_v13.py','inspect_hurt_source_images_v1.py')}
    out.mkdir(parents=True,exist_ok=False);(out/'predecessor').mkdir();view=V2.materialize_predecessor(checked,out/'predecessor/Bomberman',forbidden_roots=(out/'Bomberman',out/'base-export'))
    V1.validate_prefix(view)
    image_args=['C:/Program Files/Blender Foundation/Blender 5.2/blender.exe','--threads','2','--background','--factory-startup','--disable-autoexec','--python-exit-code','1','--python',str(ROOT/'scripts/bomberman/inspect_hurt_source_images_v1.py'),'--','--blend',str(view/'bomberman.blend'),'--selected-source',str(source),'--output',str(out/'packed-image-preflight.json')]
    with(out/'images.stdout.log').open('wb')as stdout,(out/'images.stderr.log').open('wb')as stderr:
        subprocess.run(image_args,cwd=ROOT,check=True,stdout=stdout,stderr=stderr,timeout=180)
    argv=[sys.executable,'-B',str(ROOT/'scripts/bomberman/export_v12.py'),'--source-package',str(view),'--output',str(out/'base-export'),'--bomb-profile','hero']
    with(out/'base.stdout.log').open('wb')as stdout,(out/'base.stderr.log').open('wb')as stderr:
        subprocess.run(argv,cwd=ROOT,check=True,stdout=stdout,stderr=stderr,timeout=2600)
    execution=json.loads((out/'base-export/export.json').read_bytes());stage=Path(execution['stage'])
    if execution['installed']or execution['files']!=229 or stage.resolve()!=(out/'base-export/Bomberman').resolve():raise ValueError('Actual uninstalled V12 export stage differs')
    V1.validate_export(stage,view)
    files=dict(checked.source_files);base_manifest=json.loads((stage/'source-manifest.json').read_bytes())
    for n in base_manifest['files']:files[n]=(stage/n).read_bytes()
    private=V2.unpack_profile(files[V1.PROFILE]);files['config.yaml']=V1.configuration(bytes.fromhex(private['prefix_config_RAW_hex']))
    files['source-manifest.json']=V2.manifest(private,files[V1.PROFILE],files['config.yaml'],files[V1.ORIGINAL])
    public=out/'Bomberman';public.mkdir()
    for n,b in files.items():
        dest=public.joinpath(*V2.relative(n));dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('xb')as f:f.write(b)
    repeated=V2.guard_v2(public)
    if dict(repeated.source_files)!=checked.source_files or V2.snapshot(source)!=checked.source_files:raise ValueError('Fresh full owned-source export differs RAW or source changed')
    if V1.inventory(view)!={n:V1.sha(b)for n,b in checked.predecessor_files.items()}:raise ValueError('Frozen export changed reconstructed predecessor')
    if helpers!={n:V1.sha((ROOT/'scripts/bomberman'/n).read_bytes())for n in helpers}:raise ValueError('Producer closure changed during fresh export')
    report=dict(schema='bomberman-owned-Hero-hurt-matched-public-v13',passed=True,stage=str(public),installed=False,source_physical_inputs=275,managed_inputs=232,
      authenticated_predecessor_inputs=272,fresh_base_managed_inputs=229,all275_and_manifest_RAW_exact=True,manifest_sha256=V1.sha(files['source-manifest.json']),
      helpers=helpers,predecessor_view_is_actual_separate_subject=True,packed_image_preflight_sha256=V1.sha((out/'packed-image-preflight.json').read_bytes()),
      external_texture_availability_independence_qualified=False,canonical_or_source_mutated=False,audible_or_native_build_or_gameplay_accepted=False)
    (out/'export.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(report),flush=True)


if __name__=='__main__':main()
