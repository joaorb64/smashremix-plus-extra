"""Public matched Bomberman export; Hero fireballs are the selected default."""
import sys
from pathlib import Path
import argparse
import hashlib
import json
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from scripts.bomberman.export_v5 import *
from scripts.bomberman import export_v5 as _producer


def main():
    selection=argparse.ArgumentParser(add_help=False)
    selection.add_argument('--source-package',type=Path,default=PACKAGE)
    selection.add_argument('--output',type=Path)
    args,_=selection.parse_known_args()
    source=args.source_package.resolve()
    marker=source/'jet_source/provenance.json'
    scene=hashlib.sha256((source/'bomberman.blend').read_bytes()).hexdigest()
    manifest_path=source/'source-manifest.json'
    manifest=json.loads(manifest_path.read_bytes()) if manifest_path.exists() else {}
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
