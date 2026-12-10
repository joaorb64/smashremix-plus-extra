"""Write a reviewable binding-aware preview proposal; never edit the renderer."""
import argparse
import ast
import difflib
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).absolute().parents[2]
SOURCE=ROOT/'scripts/blitz/render_preview.py'
SOURCE_SHA='d8b82eab2640ceee3613713865855aed0002a10c2cdf89e561f8a6527cc8c31c'


def sha(raw):return hashlib.sha256(raw).hexdigest()


def proposal(raw):
    if sha(raw)!=SOURCE_SHA:raise ValueError('Frozen standard preview differs')
    crlf=raw.count(b'\r\n')
    if crlf and crlf!=raw.count(b'\n'):raise ValueError('Mixed source newlines require explicit review')
    text=raw.decode().replace('\r\n','\n')
    pairs=[
        ('def main():', 'from scripts.blitz.preview_binding_selection_v1 import resolve_actions\n\n\ndef main():'),
        ('    profile = load_profile(args.profile)',
         "    profile = load_profile(args.profile)\n    from scripts.blitz.bindings import load_bindings\n    bindings_path = args.profile.parent / 'animation_sources.json'\n    bindings_raw = bindings_path.read_bytes()\n    bindings = load_bindings(bindings_path)"),
        ('''    slots = args.slots.split(",")
    if args.slots.upper() == "MELEE":
        slots = sorted(action.name.removeprefix("BLITZ_") for action in bpy.data.actions
                       if action.name.startswith("BLITZ_")
                       and any(marker.name == "HIT_1_ON" for marker in action.pose_markers)
                       and not action.name.startswith(("BLITZ_USP_", "BLITZ_DSP_")))
    records = []
    for slot in slots:
        slot = slot.strip()
        action = bpy.data.actions.get("BLITZ_"+slot)
        if action is None:
            raise ValueError("Missing saved Action: BLITZ_"+slot)
''', '''    selected = resolve_actions(bindings, bpy.data.actions, args.slots)
    records = []
    for slot, action in selected:
'''),
        ('        raise AssertionError("Preview changed the canonical source")',
         '        raise AssertionError("Preview changed the canonical source")\n    if bindings_path.read_bytes() != bindings_raw:\n        raise AssertionError("Preview changed active animation bindings")'),
        ('        source=str(source), source_sha256=source_hash, source_saved=False,',
         '        source=str(source), source_sha256=source_hash, source_saved=False,\n        active_bindings_path=str(bindings_path), active_bindings_sha256=hashlib.sha256(bindings_raw).hexdigest(),')]
    for old,new in pairs:
        if text.count(old)!=1:raise ValueError('Unexpected preview structure: '+old[:80])
        text=text.replace(old,new)
    ast.parse(text)
    return text.replace('\n','\r\n').encode() if crlf else text.encode()


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    out=a.output.absolute()
    if out.exists() or not out.is_relative_to(ROOT/'artifacts/blitz'):
        raise ValueError('Fresh owned artifact output required')
    old=SOURCE.read_bytes();new=proposal(old);out.mkdir(parents=True)
    (out/'render_preview.py').write_bytes(new)
    patch=''.join(difflib.unified_diff(old.decode().splitlines(True),new.decode().splitlines(True),
        fromfile='a/scripts/blitz/render_preview.py',tofile='b/scripts/blitz/render_preview.py'))
    (out/'change.patch').write_text(patch,encoding='utf-8')
    if SOURCE.read_bytes()!=old:raise ValueError('Frozen renderer changed during proposal')
    helper=ROOT/'scripts/blitz/preview_binding_selection_v1.py'
    report=dict(schema='blitz-active-binding-preview-source-proposal-v1',passed=True,applied=False,
        original_sha256=sha(old),proposed_sha256=sha(new),selection_helper_sha256=sha(helper.read_bytes()),
        source_or_scene_changed=False,Blender_or_native_executed=False)
    (out/'proposal.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))


if __name__=='__main__':main()
