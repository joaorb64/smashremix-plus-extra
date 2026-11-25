"""Append verified returned Actions into a fresh copy of the canonical source.

The independent scene audit must match both files. Never run archive scripts;
only the audited Action datablocks are loaded, with Blender auto-exec disabled.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.skellington_humanoid.bindings import load_bindings
from scripts.skellington_humanoid.export_animation import _curves, export_action
from scripts.skellington_humanoid.profile import load_profile


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def action_fingerprint(action):
    return digest(dict(
        curves=sorted([(curve.data_path, curve.array_index,
            [(tuple(key.co), tuple(key.handle_left), tuple(key.handle_right),
              key.interpolation, key.easing, key.handle_left_type, key.handle_right_type)
             for key in curve.keyframe_points]) for curve in _curves(action)], key=lambda x: (x[0], x[1])),
        markers=sorted((marker.name, marker.frame) for marker in action.pose_markers),
        fake_user=action.use_fake_user,
        frame_range=tuple(action.frame_range),
    ))


def asset_fingerprints():
    """Hash authored geometry, ownership, material references and packed bytes."""
    meshes = {}
    for obj in bpy.data.objects:
        if obj.type != 'MESH':
            continue
        mesh = obj.data
        meshes[obj.name] = digest(dict(
            matrix=[list(row) for row in obj.matrix_world],
            vertices=[(tuple(v.co), [(g.group, g.weight) for g in v.groups]) for v in mesh.vertices],
            faces=[(tuple(p.vertices), p.material_index, p.use_smooth) for p in mesh.polygons],
            uv=[(layer.name, [tuple(item.uv) for item in layer.data]) for layer in mesh.uv_layers],
            groups=[(g.index, g.name) for g in obj.vertex_groups],
            materials=[m.name if m else None for m in mesh.materials],
            modifiers=[(m.name, m.type, m.object.name if m.type == 'ARMATURE' and m.object else None)
                       for m in obj.modifiers],
            properties={key: obj[key] for key in obj.keys() if key.startswith('skellington_')},
        ))
    rig = bpy.data.objects['HumanoidRig']
    return dict(meshes=meshes,
        bones=digest([(b.name, b.parent.name if b.parent else None,
                       [list(row) for row in b.matrix_local]) for b in rig.data.bones]),
        rig_transform=[list(row) for row in rig.matrix_world],
        packed_images={image.name: hashlib.sha256(image.packed_file.data).hexdigest()
                       for image in bpy.data.images if image.packed_file},
        material_names=sorted(m.name for m in bpy.data.materials),
        collections=sorted((c.name, sorted(o.name for o in c.objects)) for c in bpy.data.collections))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--audit-file', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    for field in ('source', 'audit_file', 'output', 'report'):
        setattr(args, field, getattr(args, field).resolve())
    canonical = Path(bpy.data.filepath).resolve()
    if args.output.exists() or args.output == canonical or args.output == args.source:
        raise FileExistsError('Write a fresh candidate and preserve both source files')
    source_hash = hashlib.sha256(args.source.read_bytes()).hexdigest()
    canonical_hash = hashlib.sha256(canonical.read_bytes()).hexdigest()
    audit = json.loads(args.audit_file.read_text())
    if (audit.get('incoming_source_sha256') != source_hash or
            audit.get('canonical_source_sha256') != canonical_hash or
            not audit.get('rig_unchanged') or not audit.get('assets_unchanged')):
        raise ValueError('Independent return audit does not match the source files or rig/assets')
    names = audit.get('changed_actions')
    if not isinstance(names, list) or not names or len(set(names)) != len(names):
        raise ValueError('Audit must identify the changed Actions explicitly')
    bindings = load_bindings(ROOT/'extra_characters/Skellington/animation_sources.json')
    actions_to_slots = {binding['action']: slot for slot, binding in bindings.items()}
    if set(names)-set(actions_to_slots):
        raise ValueError('Returned Actions must be explicit supported bindings')
    before_assets = asset_fingerprints()
    before_actions = {action.name: action_fingerprint(action) for action in bpy.data.actions}
    old_actions = {name: bpy.data.actions[name] for name in names}
    rig = bpy.data.objects['HumanoidRig']
    rig.animation_data.action = None
    with bpy.data.libraries.load(str(args.source), link=False) as (available, loaded):
        if set(names)-set(available.actions):
            raise ValueError('Audited Actions are missing in the return scene')
        # Blender replaces this list's strings with loaded datablocks on exit.
        loaded.actions = list(names)
    for name, returned in zip(names, loaded.actions):
        bpy.data.actions.remove(old_actions[name], do_unlink=True)
        returned.name = name
        returned.use_fake_user = True
    profile = load_profile()
    exports = {}
    for name in names:
        slot = actions_to_slots[name]
        data, result = export_action(profile, rig, bpy.data.actions[name], loop=bindings[slot]['loop'])
        result['markers'] = {m.name: m.frame for m in bpy.data.actions[name].pose_markers}
        exports[slot] = result
    after_actions = {action.name: action_fingerprint(action) for action in bpy.data.actions}
    if set(before_actions) != set(after_actions):
        raise AssertionError('Action import added or removed unrelated Actions')
    untouched = sorted(set(before_actions)-set(names))
    if any(before_actions[name] != after_actions[name] for name in untouched):
        raise AssertionError('A previously accepted Action changed during import')
    if asset_fingerprints() != before_assets:
        raise AssertionError('Action-only import changed rig, mesh, materials, images or collections')
    rig.animation_data.action = bpy.data.actions[bindings['IDLE']['action']]
    rig.animation_data.action_slot = rig.animation_data.action.slots[0]
    for bone in rig.pose.bones:
        bone.matrix_basis = Matrix.Identity(4)
    bpy.context.scene.frame_set(0)
    bpy.context.scene.frame_start = 0
    bpy.context.scene.frame_end = int(rig.animation_data.action.frame_range[1])
    bpy.context.preferences.filepaths.save_version = 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output))
    if (hashlib.sha256(canonical.read_bytes()).hexdigest() != canonical_hash or
            hashlib.sha256(args.source.read_bytes()).hexdigest() != source_hash):
        raise AssertionError('A source file changed during import')
    result = dict(canonical_source_sha256=canonical_hash, incoming_source_sha256=source_hash,
        output=str(args.output), output_sha256=hashlib.sha256(args.output.read_bytes()).hexdigest(),
        imported_actions=names, preserved_actions=untouched, assets_unchanged=True,
        before_assets=before_assets, before_action_hashes=before_actions,
        after_action_hashes=after_actions, exports=exports)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(dict(imported=len(names), preserved=len(untouched),
                         assets_unchanged=True, output=str(args.output))))


if __name__ == '__main__':
    main()
