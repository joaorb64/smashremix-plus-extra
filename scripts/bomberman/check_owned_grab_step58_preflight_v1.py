"""Bounded host-only shape controls; never runs Blender/export/native code."""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman import owned_grab_step58_contract_v1 as C
from scripts.bomberman import export_owned_grab_step58_base_v1 as B
from scripts.bomberman import export_owned_grab_step58_v1 as EXPORT


def main():
    p=argparse.ArgumentParser(allow_abbrev=False)
    p.add_argument('--source-package',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();source=C.chain(a.source_package);out=C.chain(a.output,True)
    C.need(not out.exists() and out.is_relative_to(ROOT/'artifacts/bomberman')
        and not out.is_relative_to(source) and not source.is_relative_to(out),'Fresh disjoint host-control output required')
    checked=C.PARENT.guard(source);parent=dict(checked['files'])
    helpers={n:C.sha(C.chain(ROOT/n).read_bytes())for n in EXPORT.HELPERS}
    own=[n for n in EXPORT.HELPERS if 'step58' in n]
    for n in own:compile((ROOT/n).read_bytes(),n,'exec')
    path=ROOT/'scripts/bomberman/extract_owned_grab_step58_v1.py';tree=ast.parse(path.read_bytes())
    fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='adapt_step58')
    ns=dict(ast=ast);exec(compile(ast.Module(body=[fn],type_ignores=[]),str(path),'exec'),ns)
    adapted=ns['adapt_step58'](ast.parse((ROOT/'scripts/bomberman/extract_captured_source56_v1.py').read_bytes()))
    compile(ast.fix_missing_locations(adapted),'<actual58-extractor-control>','exec')
    _base,sites=B.namespace();C._parent_bytes(parent)
    bound=C.ROLES.bind_main(parent['main.asm'])
    C.need(bound!=parent['main.asm'] and all(bound.count(('File.BOMBERMAN_ANIM_'+f[:-4]).encode())==1
        for f in C.ROLES.FILES.values()),'Exactly two new aliases required')
    try:C.ROLES.bind_main(bound)
    except ValueError:pass
    else:raise AssertionError('Already-bound input must reject')
    old=json.loads(parent[C.PARENT.PROFILE]);actions=dict(old['protected55_Action_records']);actions[C.ROLES.ACTION]=old['captured_Action_record_sha256']
    authority=dict(author_receipt_sha256=C.AUTHOR_SHA,author_helper_sha256=C.AUTHOR_HELPER_SHA,
        limited_source_visual_review_sha256=C.VISUAL_SHA,source58_scene_sha256=C.SCENE_SHA,
        old56_Action_records=actions,variants={slot:dict(action='BOMBERMAN_'+slot,parent=spec[0],duration=spec[2],
            record_sha256=C.VARIANT_SHA[slot])for slot,spec in C.ROLES.VARIANTS.items()},
        assets_sha256=old['assets_sha256'],material_ownership=old['material_ownership'],
        complete_original_control_context=old['complete_original_control_context'])
    # This is an explicitly synthetic profile-shape control, not a study read.
    value=C.profile(parent,authority)
    C.need(C.restore_parent({**parent,C.PROFILE:C.encode(value),C.SCENE:b''},value)==parent,'Whole parent reconstruction differs')
    bad=dict(parent);bad['character.bin']+=b'\0'
    try:C._parent_bytes(bad)
    except ValueError:pass
    else:raise AssertionError('Changed parent model must reject')
    C.need(all(Path(n).name>'ZZ_CAPTURE_TORSO_TUCK_V1.bin'for n in C.NEW_PACKETS),'New names must sort after old capture')
    protections=dict(source_exact=dict(C.PARENT.guard(source)['files'])==parent,
        helpers_exact=helpers=={n:C.sha(C.chain(ROOT/n).read_bytes())for n in EXPORT.HELPERS})
    C.need(all(protections.values()),'Host controls changed protected inputs')
    report=dict(schema='bomberman-private58-export-host-shape-controls-v1',passed=True,
        actual_parent_owned280_guard=True,new_helper_syntax=True,exact_extractor_AST_sites=True,
        exact_base_AST_sites=sites,exact_two_alias_transform=True,reentrant_alias_refused=True,
        synthetic_profile_full_parent_reconstruction=True,changed_parent_model_refused=True,
        new_names_ordinal_after_old_capture=True,helpers=helpers,protections=protections,
        actual58_study_or_Blender_or_export_or_decoder_or_native_executed=False)
    out.mkdir(parents=True,exist_ok=False);path=out/'preflight.json'
    with path.open('xb')as stream:stream.write(C.encode(report))
    print(json.dumps(dict(passed=True,receipt=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest())))


if __name__=='__main__':main()
