"""Fresh complete42 candidate only, gated by actual passed native/source proof."""
import argparse
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.cu_chulainn import hurley_contract as C


def main():
    p=argparse.ArgumentParser();p.add_argument('--study',type=Path,required=True);p.add_argument('--source-fit',type=Path,required=True)
    p.add_argument('--physical',type=Path,required=True);p.add_argument('--routes',type=Path,required=True);p.add_argument('--victim',type=Path,required=True);p.add_argument('--callback-binding',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();package=ROOT/'extra_characters/CuChulainn';out=a.output.resolve()
    if out.exists():raise FileExistsError('Preserve every staged matched candidate')
    proof=C.prepare(package,a.study,a.source_fit,a.physical,a.routes,a.victim,a.callback_binding)
    before=C.inventory(package);shutil.copytree(package,out)
    shutil.copyfile(C.read(a.study/'authoring.json')['candidate'],out/'cu_chulainn.blend')
    export=C.read(a.source_fit/'source-reexport.json')
    for name in export['files']:
        path=out/name;path.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(a.source_fit/name,path)
    (out/'hurley-source.json').write_bytes(C.encode(proof))
    (out/'animation_sources.json').write_bytes(C.bindings(proof));(out/'main.asm').write_bytes(C.main_bytes(proof))
    runtime,events=C.generated_gameplay(proof,(out/'character.bin').read_bytes(),C.read(out/'profile.json'))
    (out/'CuHurley.asm').write_bytes(runtime);(out/'hurley_data.asm').write_bytes(events)
    (out/'source-manifest.json').write_bytes(C.source_manifest(proof));(out/'export-manifest.json').write_bytes(C.export_manifest(out,proof))
    _,after=C.guard(out,require_first_proof=False)
    if C.inventory(package)!=before:raise ValueError('Staging changed original35 canonical package')
    report=dict(pass_all=True,installed=False,source_Actions=27,native_clips=16,physical_inputs=42,all42_RAW=after,source_proof_sha256=C.sha(out/'hurley-source.json'),
        original35_RAW=before,protected29_unchanged=True,declared_overlays=sorted(C.OVERLAYS),actual_additions=sorted(set(after)-set(before)),
        actual_first_proof_must_be_pinned_before_installation=True,canonical_only_source_reexport_and_new_compiled_qualification_pending=True)
    out.with_name(out.name+'-stage-report.json').write_bytes(C.encode(report))
    print(C.encode(dict(pass_all=True,installed=False,physical_inputs=42,source_proof_sha256=report['source_proof_sha256'])).decode())


if __name__=='__main__':main()
