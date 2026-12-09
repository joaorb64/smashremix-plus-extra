"""Host equivalence of the exact Blender-only owned280 guard facade."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman import owned_captured_source56_v1 as ORIGINAL
from scripts.bomberman import owned56_source_guard_blender_v1 as FACADE


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--source-package',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    source=ORIGINAL.chain(a.source_package.absolute());out=ORIGINAL.chain(a.output.absolute(),missing=True)
    ORIGINAL.need(not out.exists()and not out.is_relative_to(source),'Fresh own equivalence report required')
    expected=ORIGINAL.guard(source);actual,context=FACADE.load_guard();checked=actual.guard(source)
    ORIGINAL.need(ORIGINAL.SAFE is actual.SAFE,'The original filesystem safety implementation must be identical')
    ORIGINAL.need(dict(expected['files'])==dict(checked['files'])and expected['profile']==checked['profile']
        and expected['manifest']==checked['manifest']and expected['required_core_files']==checked['required_core_files']==280,
        'Full actual source280 guard parity differs')
    for name in('PROFILE','SCENE','PACKET','SCENE_SHA','PACKET_SHA','CORE_MAP_SHA','SCHEMA'):
        ORIGINAL.need(getattr(ORIGINAL,name)==getattr(actual,name),'Exact guard role differs: '+name)
    ORIGINAL.need(not hasattr(actual,'replay_packet')and not hasattr(actual,'packet_metadata'),
        'Unused codec API must be absent, never a fake implementation')
    ORIGINAL.need(dict(ORIGINAL.guard(source)['files'])==dict(expected['files']),'Protected source changed')
    digest=lambda raw:hashlib.sha256(raw).hexdigest()
    report=dict(schema='bomberman-owned280-Blender-source-guard-equivalence-v1',passed=True,
        source_required_files=280,source_physical_files=len(checked['files']),
        full_source_RAW={n:digest(v)for n,v in checked['files'].items()},
        exact_original_SAFE_module_identity=True,all_guard_roles_and_payloads_equal=True,
        facade_context=context,helpers={str(Path(m.__file__)):digest(Path(m.__file__).read_bytes())for m in(ORIGINAL,FACADE)},
        source_or_Blender_or_native_or_image_service_executed=False)
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('xb')as stream:stream.write(ORIGINAL.encode(report))
    print(json.dumps(dict(passed=True,required=280,physical=len(checked['files']))))


if __name__=='__main__':main()
