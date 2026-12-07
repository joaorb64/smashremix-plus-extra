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
    args,_=selection.parse_known_args()
    marker=args.source_package/'jet_source/provenance.json'
    producer=_producer
    if marker.exists():
        provenance=json.loads(marker.read_bytes())
        scene=hashlib.sha256((args.source_package/'bomberman.blend').read_bytes()).hexdigest()
        if (provenance.get('schema')!='Bomberman-uninstalled-original-Jet-source-v2'
                or not provenance.get('passed') or provenance.get('candidate_scene_sha256')!=scene
                or not provenance.get('protected_body_base0_rig53Actions_original_images_exact')):
            raise ValueError('Original Jet source provenance does not match the saved scene')
        from scripts.bomberman import export_v6
        producer=export_v6
    if not any(arg=='--bomb-profile' or arg.startswith('--bomb-profile=') for arg in sys.argv[1:]):
        sys.argv.extend(['--bomb-profile','hero'])
    return producer.main()


if __name__=='__main__':main()
