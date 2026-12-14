"""Public matched Bomberman export; Hero fireballs are the selected default."""
import sys
from pathlib import Path
import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from scripts.bomberman.export_v5 import *
from scripts.bomberman import export_v5 as _producer


def main():
    selection=argparse.ArgumentParser(add_help=False)
    selection.add_argument('--source-package',type=Path,default=PACKAGE)
    selection.add_argument('--output',type=Path)
    args,_=selection.parse_known_args()
    source=args.source_package.resolve()
    if (source/'movement_source/profile.json').exists():
        from scripts.bomberman import bm64_package
        return bm64_package.dispatch(source)
    if (source/'finishing_source/profile.json').exists():
        from scripts.bomberman import export_owned_finishing80_v1 as owned80
        return owned80.dispatch(source)
    if (source/'run_followthrough_source/profile.json').exists():
        from scripts.bomberman import export_owned_run69_v1 as owned69
        return owned69.dispatch(source)
    marker=source/'jet_source/provenance.json'
    scene=hashlib.sha256((source/'bomberman.blend').read_bytes()).hexdigest()
    manifest_path=source/'source-manifest.json'
    manifest=json.loads(manifest_path.read_bytes()) if manifest_path.exists() else {}
    if 'playtest_feedback' in manifest:
        from scripts.bomberman import playtest_feedback_v1 as feedback
        if manifest['playtest_feedback']['schema']=='bomberman-playtest-feedback-package-v2':
            from scripts.bomberman import playtest_feedback_v2 as feedback
        elif manifest['playtest_feedback']['schema']!='bomberman-playtest-feedback-package-v1':
            raise ValueError('Unknown feedback package schema')
        parser=argparse.ArgumentParser(description='Matched Bomberman playtest feedback export',allow_abbrev=False)
        parser.add_argument('--source-package',type=Path,default=PACKAGE)
        parser.add_argument('--output',type=Path)
        parser.add_argument('--bomb-profile',choices=('hero',),default='hero')
        selected=parser.parse_args()
        out=(selected.output.resolve() if selected.output else
            Path(__file__).resolve().parents[2]/'artifacts/bomberman/playtest-public-exports'/
            datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f'))
        result=feedback.export(selected.source_package.resolve(),out)
        print(json.dumps(result),flush=True)
        return 0
    if 'owned_captured_tuck_source' in manifest:
        from scripts.bomberman import owned_captured_source56_v1 as owned
        from scripts.bomberman import export_owned_captured_source56_v2 as closed
        if manifest['owned_captured_tuck_source'].get('schema') != owned.SCHEMA:
            raise ValueError('Unknown owned captured source schema')
        parser=argparse.ArgumentParser(description='Matched owned Hero source56 export',allow_abbrev=False)
        parser.add_argument('--source-package',type=Path,default=PACKAGE)
        parser.add_argument('--output',type=Path)
        parser.add_argument('--bomb-profile',choices=('hero',),default='hero')
        owned_args=parser.parse_args()
        source=owned.chain(owned_args.source_package)
        checked=owned.guard(source)
        out=(owned.chain(owned_args.output,True) if owned_args.output else
             Path(__file__).resolve().parents[2]/'artifacts/bomberman/owned56-public-exports'/
             datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f'))
        decision=dict(source_package=str(source),active_scene=owned.SCENE,
            scene_sha256=owned.SCENE_SHA,producer=closed.__name__,
            producer_sha256=hashlib.sha256(Path(closed.__file__).read_bytes()).hexdigest(),
            public_dispatch_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            owned_source_contract=manifest['owned_captured_tuck_source'],
            required_core_files=checked['required_core_files'],physical_source_files=checked['physical_files'],
            default_operation='fresh uninstalled export')
        print(json.dumps(dict(public_producer_selection=decision)),flush=True)
        argv=[sys.executable,'-B',str(Path(closed.__file__).resolve()),
              '--source-package',str(source),'--output',str(out)]
        completed=subprocess.run(argv,check=True)
        decision.update(actual_child_argv=argv,actual_child_exit_code=completed.returncode)
        receipt=out/'export.json'
        execution=json.loads(receipt.read_bytes())
        stage=Path(execution['stage'])
        if (not execution['passed'] or execution['installed'] or
                not execution['required280_RAW_exact'] or
                owned.guard(stage)['files'] != checked['files'] or
                owned.guard(source)['files'] != checked['files']):
            raise ValueError('Actual public owned56 export differs from its selected source')
        execution['public_producer_selection']=decision
        execution['files']=len(json.loads((stage/'source-manifest.json').read_bytes())['files'])
        receipt.write_text(json.dumps(execution,indent=2)+'\n',encoding='utf-8')
        if owned_args.output is None:
            latest=Path(__file__).resolve().parents[2]/'artifacts/bomberman/latest-export.json'
            latest.write_bytes(receipt.read_bytes())
        return 0
    if 'owned_hurt_audio' in manifest:
        # This named source has an authenticated full predecessor. Do not pass
        # its hurt overlay to the older explosion/physics whole-source guards.
        from scripts.bomberman import hurt_audio_contract_v2 as hurt
        from scripts.bomberman import export_v13
        if manifest['owned_hurt_audio'].get('schema') != hurt.SCHEMA:
            raise ValueError('Unknown owned hurt source; private V1 trials are not public sources')
        parser=argparse.ArgumentParser(description='Matched owned Hero hurt source export')
        parser.add_argument('--source-package',type=Path,default=PACKAGE)
        parser.add_argument('--output',type=Path)
        parser.add_argument('--bomb-profile',choices=('hero',),default='hero')
        owned_args=parser.parse_args()
        checked=hurt.guard_v2(source)
        out=(owned_args.output.resolve() if owned_args.output else
             Path(__file__).resolve().parents[2]/'artifacts/bomberman/hurt-public-exports'/
             datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f'))
        decision=dict(source_package=str(source),scene_sha256=scene,
            producer=export_v13.__name__,producer_sha256=hashlib.sha256(Path(export_v13.__file__).read_bytes()).hexdigest(),
            owned_hurt_source_contract=manifest['owned_hurt_audio'],
            full_source_files=len(checked.source_files),default_operation='fresh uninstalled export')
        print(json.dumps(dict(public_producer_selection=decision)),flush=True)
        argv=[sys.executable,'-B',str(Path(export_v13.__file__).resolve()),
              '--source-package',str(source),'--output',str(out)]
        completed=subprocess.run(argv,check=True)
        decision.update(actual_child_argv=argv,actual_child_exit_code=completed.returncode)
        receipt=out/'export.json'
        execution=json.loads(receipt.read_bytes())
        stage=Path(execution['stage'])
        if (not execution['passed'] or execution['installed'] or
                hurt.guard_v2(stage).source_files != checked.source_files or
                hurt.guard_v2(source).source_files != checked.source_files):
            raise ValueError('Actual public owned hurt export differs from its selected source')
        execution['public_producer_selection']=decision
        execution['files']=len(json.loads((stage/'source-manifest.json').read_bytes())['files'])
        receipt.write_text(json.dumps(execution,indent=2)+'\n',encoding='utf-8')
        if owned_args.output is None:
            latest=Path(__file__).resolve().parents[2]/'artifacts/bomberman/latest-export.json'
            latest.write_bytes(receipt.read_bytes())
        return 0
    profile=manifest.get('bomb',{}).get('owned_Hero_fireball',{}).get('schema')
    r6='bomberman-owned-Hero-round-fireball-resource-v6'
    r7='bomberman-owned-Hero-round-fireball-resource-v7'
    r8='bomberman-owned-Hero-round-fireball-resource-v8'
    producer=_producer
    aux_contract=None
    from scripts.bomberman.audio_contract_v1 import check_source
    audio_contract=check_source(source,manifest)
    from scripts.bomberman.physics_contract_v1 import check_source as check_physics
    physics_contract=check_physics(source,manifest)
    if profile in (r7,r8) and not (source/'jet_source').is_dir():
        raise ValueError('Six-phase source package is missing original Jet provenance')
    if (source/'jet_source').exists():
        editor=source/'jet_source/JetQuick-component2-editor.png'
        if not marker.is_file() or not editor.is_file():
            raise ValueError('Incomplete original Jet source package')
        provenance=json.loads(marker.read_bytes())
        if (provenance.get('schema')!='Bomberman-uninstalled-original-Jet-source-v2'
                or not provenance.get('passed') or provenance.get('candidate_scene_sha256')!=scene
                or not provenance.get('protected_body_base0_rig53Actions_original_images_exact')
                or hashlib.sha256(editor.read_bytes()).hexdigest()!=provenance['editor_preparation']['editor_png_sha256']):
            raise ValueError('Original Jet source provenance does not match the saved scene')
        if profile==r6:
            from scripts.bomberman import export_v6
            producer=export_v6
        elif profile==r7:
            from scripts.bomberman.aux_root_contract_v1 import select_aux_contract
            aux_contract=select_aux_contract(source,manifest)
            if aux_contract['producer']=='export_v9':
                from scripts.bomberman import export_v9
                producer=export_v9
            else:
                from scripts.bomberman import export_v7
                producer=export_v7
        elif profile==r8:
            from scripts.bomberman.aux_root_contract_v1 import select_aux_contract
            aux_contract=select_aux_contract(source,manifest)
            tree=manifest['bomb']['owned_Hero_fireball'].get('native_Item_tree',{})
            if aux_contract['pending_stock_processor_anchor_slots']!=2 or tree.get('schema')!='native-disposable-parent-visible-child-v1':
                raise ValueError('Native Item tree requires its explicit owned-root and parent/child source contracts')
            from scripts.bomberman import export_v10
            producer=export_v10
        else:
            raise ValueError('Unknown original Jet fireball producer profile')
    if audio_contract is not None:
        if profile!=r8 or producer.__name__!='scripts.bomberman.export_v10':
            raise ValueError('Hero audio requires the matched native Item tree producer')
        from scripts.bomberman import export_v11
        producer=export_v11
    if physics_contract is not None:
        if producer.__name__!='scripts.bomberman.export_v11':
            raise ValueError('Push-range profile requires the matched Hero audio producer')
        from scripts.bomberman import export_v12
        producer=export_v12
    decision=dict(source_package=str(source),scene_sha256=scene,fireball_schema=profile,
        owned_aux_source_contract=aux_contract,
        owned_audio_source_contract=audio_contract['marker'] if audio_contract else None,
        owned_physics_source_contract=physics_contract['marker'] if physics_contract else None,
        provenance_sha256=hashlib.sha256(marker.read_bytes()).hexdigest() if marker.is_file() else None,
        producer=producer.__name__,producer_sha256=hashlib.sha256(Path(producer.__file__).read_bytes()).hexdigest())
    print(json.dumps(dict(public_producer_selection=decision)),flush=True)
    if not any(arg=='--bomb-profile' or arg.startswith('--bomb-profile=') for arg in sys.argv[1:]):
        sys.argv.extend(['--bomb-profile','hero'])
    result=producer.main()
    if args.output is not None:
        receipt=args.output.resolve()/'export.json'
        execution=json.loads(receipt.read_bytes())
        stage=Path(execution['stage'])
        if json.loads((stage/'source-manifest.json').read_bytes())['blend_sha256']!=scene:
            raise ValueError('Actual producer receipt differs from selected source')
        decision['outputs']={name:hashlib.sha256((stage/name).read_bytes()).hexdigest()
            for name in ('bomb.bin','bomb_fx_layout.asm','BombermanSpecial.asm','config.yaml','main.bin','main_reqlist.txt') if (stage/name).exists()}
        execution['public_producer_selection']=decision
        receipt.write_text(json.dumps(execution,indent=2)+'\n',encoding='utf-8')
    return result


if __name__=='__main__':main()
