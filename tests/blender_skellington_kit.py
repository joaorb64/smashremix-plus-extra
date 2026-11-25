"""Fresh-process qualification of an extracted, portable polish animation kit."""
from pathlib import Path
import argparse
import ast
import hashlib
import json
import sys
import zipfile

import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.skellington_humanoid.bindings import load_bindings
from scripts.skellington_humanoid.export_animation import export_action
from scripts.skellington_humanoid.profile import load_profile
from scripts.skellington.import_animation_return import action_fingerprint, asset_fingerprints
from scripts.skellington.create_scare_head import fingerprint_materials


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--kit-dir', type=Path, required=True)
    parser.add_argument('--archive', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    kit = args.kit_dir.resolve()
    source = Path(bpy.data.filepath).resolve()
    assert source == kit/'skellington-polish.blend'
    source_hash = file_hash(source)
    manifest = json.loads((kit/'MANIFEST.json').read_text())
    baseline = json.loads((kit/'reference/baseline.json').read_text())
    assert manifest['handoff_source_sha256'] == source_hash == baseline['handoff_source_sha256']
    for relative, expected in manifest['files'].items():
        path = (kit/relative).resolve()
        assert path.is_relative_to(kit)
        assert path.stat().st_size == expected['bytes']
        assert file_hash(path) == expected['sha256'], relative
    with zipfile.ZipFile(args.archive) as archive:
        entries = {info.filename: info for info in archive.infolist() if not info.is_dir()}
        assert all(not Path(name).is_absolute() and '..' not in Path(name).parts for name in entries)
        assert len(entries) == len(manifest['files'])+1
        for relative in [*manifest['files'], 'MANIFEST.json']:
            name = kit.name+'/'+relative
            assert hashlib.sha256(archive.read(name)).hexdigest() == file_hash(kit/relative)
    rig = bpy.data.objects['HumanoidRig']
    assert len(rig.data.bones) == 26
    assert bpy.context.scene.render.fps/bpy.context.scene.render.fps_base == 60
    assert bpy.context.view_layer.objects.active == rig and rig.mode == 'POSE'
    assert bpy.context.window.workspace.name == 'Animation'
    assert any(area.type == 'DOPESHEET_EDITOR' and area.spaces.active.mode == 'ACTION'
               for area in bpy.context.screen.areas)
    assert rig.animation_data.action.name == 'SKELLINGTON_JUMP'
    assert (bpy.context.scene.frame_start, bpy.context.scene.frame_end) == (0,35)
    assert not bpy.data.libraries
    assert json.loads(json.dumps(asset_fingerprints())) == baseline['assets']
    assert fingerprint_materials() == baseline['materials']
    images = [image for image in bpy.data.images if image.source == 'FILE']
    assert len(images) == 8 and all(image.packed_file and image.size[:] == (64,32) for image in images)
    actions = {action.name: action_fingerprint(action) for action in bpy.data.actions}
    assert actions == baseline['action_hashes']
    bindings = load_bindings(kit/'reference/animation_sources.json')
    assert bindings == baseline['bindings'] and len(bindings) == 63
    profile = load_profile(kit/'reference/profile.json')
    reports = {}
    for slot,binding in bindings.items():
        action = bpy.data.actions[binding['action']]
        assert action.use_fake_user
        guide = baseline['action_guide'][slot]
        assert tuple(action.frame_range) == (guide['start'],guide['end'])
        assert {m.name:m.frame for m in action.pose_markers} == guide['markers']
        timing = {field:binding[field] for field in ('start','end','duration_ticks') if field in binding}
        _,report = export_action(profile, rig, action, loop=binding['loop'], **timing)
        assert report['pointer_count'] == 26
        assert report['duration_ticks'] == guide['duration_ticks']
        assert report['sha256'] == guide['native_sha256']
        reports[slot] = dict(bytes=report['bytes'], sha256=report['sha256'],
                             duration_ticks=report['duration_ticks'], loop=binding['loop'])
    allowed = {'__future__','argparse','hashlib','json','math','pathlib','sys','bmesh','bpy','mathutils'}
    tree = ast.parse((kit/'tools/render_preview.py').read_text())
    imports = {alias.name.split('.')[0] for node in ast.walk(tree) if isinstance(node,ast.Import) for alias in node.names}
    imports |= {node.module.split('.')[0] for node in ast.walk(tree) if isinstance(node,ast.ImportFrom)}
    assert imports <= allowed, imports-allowed
    assert file_hash(source) == source_hash
    result = dict(status='passed', extracted_blend=str(source), source_sha256=source_hash,
                  archive_sha256=file_hash(args.archive), manifest_files=len(manifest['files']),
                  bound_actions_exported=len(reports), total_actions_preserved=len(actions),
                  packed_images=8, joints=26, assets_and_materials_unchanged=True,
                  portable_preview_imports=sorted(imports), source_unchanged=True, exports=reports)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k != 'exports'}, indent=2))


if __name__ == '__main__':
    main()
