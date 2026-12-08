"""Qualify the fixed capture scenarios, install spacing, and repeat public export."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman.prepare import PACKAGE
from scripts.bomberman.export_v12 import install
from scripts.bomberman.physics_contract_v1 import PROFILE,check_source


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--capture',type=Path,required=True)
    p.add_argument('--stage',type=Path,required=True)
    p.add_argument('--neutral-receipt',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1'or a.output.exists():raise ValueError('Sole existing lease and fresh output required')
    capture=a.capture.resolve();stage=a.stage.resolve();out=a.output.resolve()
    if out.is_relative_to(PACKAGE.resolve())or stage.is_relative_to(PACKAGE.resolve()):raise ValueError('Diagnostic paths must remain outside package')
    build=json.loads((capture/'build.json').read_bytes());qualification=json.loads((capture/'audio-qualification.json').read_bytes())
    expected=['callbacks','sprites','grab-bindings','resource-boot','motion-heap','gfx-state','native25-local','owned-graph','CSS-budget','native-suit-assets','native-materials','fresh-actor','source-throw','owner-cap','owner-self-hit']
    if not qualification['passed']or qualification['rom_sha256']!=build['rom_sha256']or[step['step']for step in qualification['steps']]!=expected or any(step['exit_code']or not step['helper_unchanged']for step in qualification['steps']):raise ValueError('All fifteen matching regression groups required')
    for name,key in [('ssb64asm_extra.z64','rom_sha256'),('symbols.log','symbols_sha256'),('source-inputs.json','source_inputs_sha256')]:
        if sha(capture/name)!=build[key]:raise ValueError('Captured subject changed: '+name)
    manifest=json.loads((stage/'source-manifest.json').read_bytes())
    contract=check_source(stage,manifest,PACKAGE/'bomberman.blend')
    if contract is None or contract['marker']!=build['physics_profile']or sha(stage/'source-manifest.json')!=build['source_manifest_sha256']:raise ValueError('Stage and compiled physics subjects differ')
    inputs=json.loads((capture/'source-inputs.json').read_bytes())
    managed=set(manifest['files'])|{'source-manifest.json'}
    actual={x.relative_to(stage).as_posix()for x in stage.rglob('*')if x.is_file()}
    # Existing producers retain these two diagnostic exhibits beside products.
    # They cannot stand in for a missing managed payload or source input.
    if actual!=managed|{'bomb-report.json','sprites-layout.json'}:raise ValueError('Complete managed stage and only declared producer exhibits required')
    archival={'bomberman.blend','bomberman.blend1','model_sources.json','suit-source.json','README.md','jet_source/JetQuick-component2-editor.png','jet_source/provenance.json'}
    for name,wanted in inputs.items():
        if name in managed:path=stage/name
        elif name in archival or name.startswith('source/')or name in{'palettes/suit-c'+str(i)+'.png'for i in range(1,5)}:path=PACKAGE/name
        else:raise ValueError('Unclassified archival source input: '+name)
        if sha(path)!=wanted or sha(capture/'inputs'/name)!=wanted:raise ValueError('Stage/source differs from immutable build input: '+name)
    neutral=json.loads(a.neutral_receipt.read_bytes());contact=neutral['native_neutral_contact']
    if not neutral['passed']or neutral['rom_sha256']!=build['rom_sha256']or not contact['passed']or contact['updates']!=64 or contact['actual_actor_halfwidths']!=[72.0,72.0]or contact['stable_suffix_updates']!=8 or not contact['depth_restored_zero']or contact['host_position_or_physics_or_attribute_write']:raise ValueError('Actual fixed native neutral-spacing receipt required')
    if contact['settled_root_X_separation']<2*contract['measurement']['maximum_core_halfextent_world']:raise ValueError('Native neutral cores overlap')
    out.mkdir(parents=True);helper=ROOT/'scripts/bomberman/probe_native_capture_hold_v1.py';helper_hash=sha(helper)
    shutil.copyfile(helper,out/'capture-helper-snapshot.py')
    result=dict(schema='bomberman-fixed-native-physics-integration-v1',passed=False,installed=False,rom_sha256=build['rom_sha256'],fighter_id=build['fighter_id'],native_helper_sha256=helper_hash,neutral_receipt_sha256=sha(a.neutral_receipt),cases=[])
    def save():(out/'qualification.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    save()
    for name,extra in [('abort-release',['--release-held']),('throw-forward',['--throw-direction','forward']),('throw-backward',['--throw-direction','backward'])]:
        dest=out/name
        argv=[sys.executable,'-B',str(helper),'--capture',str(capture),'--target-x-offset','32','--stage','6','--incoming-target',*extra,'--output',str(dest)]
        subprocess.run(argv,cwd=ROOT,check=True,timeout=900)
        row=json.loads((dest/'actor.json').read_bytes())
        if not row['passed']or row['rom_sha256']!=build['rom_sha256']or sha(helper)!=helper_hash:raise ValueError('Fixed native capture/exit scenario did not pass unchanged')
        result['cases'].append(dict(name=name,passed=True,receipt_sha256=sha(dest/'actor.json'),seconds=row['seconds'],argv=argv));save()
    installation=out/'installation';installation.mkdir()
    # This makes only the protected config/profile/manifest transition, with
    # full physical backup and conflict-preserving rollback in the installer.
    install(stage,PACKAGE,installation);result['installed']=True;save()
    repeated=out/'canonical-public-repeat'
    subprocess.run([sys.executable,'-B',str(ROOT/'scripts/bomberman/export.py'),'--output',str(repeated)],cwd=ROOT,check=True,timeout=1800)
    exported=json.loads((repeated/'export.json').read_bytes());repeated_stage=Path(exported['stage'])
    for name in[*manifest['files'],'source-manifest.json']:
        if(stage/name).read_bytes()!=(PACKAGE/name).read_bytes()or(stage/name).read_bytes()!=(repeated_stage/name).read_bytes():raise ValueError('Installed public RAW repeat differs: '+name)
    if exported['public_producer_selection']['producer']!='scripts.bomberman.export_v12':raise ValueError('Canonical public routing omitted physics')
    manual=ROOT/'artifacts/bomberman/SmashRemix-EXTRA-Bomberman-v10.z64'
    if manual.exists()and sha(manual)!=build['rom_sha256']:raise ValueError('Preserve existing different manual candidate')
    if not manual.exists():shutil.copyfile(capture/'ssb64asm_extra.z64',manual)
    result.update(passed=True,managed_files=229,canonical_public_manifest_RAW_exact=True,manual_candidate=str(manual),manual_candidate_sha256=sha(manual),rendered_or_user_gameplay_accepted=False)
    save();print(json.dumps(result),flush=True)


if __name__=='__main__':main()
