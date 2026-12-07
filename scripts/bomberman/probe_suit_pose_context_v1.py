"""Read-only saved-scene pose inputs for a material-only source53 transition."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

import bpy


def plain(v):
    if v is None or isinstance(v, (str, bool, float, int)):
        return v
    if getattr(getattr(v, 'bl_rna', None), 'identifier', None) == 'ActionSlot':
        return dict(identifier=v.identifier, handle=v.handle)
    if isinstance(v, bpy.types.ID):
        return [v.bl_rna.identifier, v.name_full]
    if hasattr(v, 'to_dict'):
        return {k: plain(x) for k, x in v.to_dict().items()}
    try:
        return [plain(x) for x in v]
    except TypeError:
        return str(v)


def scalar_rna(value):
    return {p.identifier: plain(getattr(value, p.identifier)) for p in value.bl_rna.properties
            if p.identifier != 'rna_type' and p.type in ('BOOLEAN', 'INT', 'FLOAT', 'STRING', 'ENUM', 'POINTER')}


def fcurve(c):
    return dict(path=c.data_path, index=c.array_index, mute=c.mute, extrapolation=c.extrapolation,
        keys=[dict(co=list(k.co), left=list(k.handle_left), right=list(k.handle_right),
                   interpolation=k.interpolation, left_type=k.handle_left_type,
                   right_type=k.handle_right_type) for k in c.keyframe_points],
        modifiers=[scalar_rna(m) for m in c.modifiers])


def animation(value):
    a = getattr(value, 'animation_data', None)
    if a is None:
        return None
    drivers = []
    for c in a.drivers:
        row = fcurve(c)
        row['driver'] = dict(type=c.driver.type, expression=c.driver.expression, use_self=c.driver.use_self,
            variables=[dict(name=v.name, type=v.type, targets=[scalar_rna(t) for t in v.targets]) for v in c.driver.variables])
        drivers.append(row)
    return dict(action=plain(a.action), action_slot=plain(getattr(a, 'action_slot', None)),
        action_blend_type=a.action_blend_type, action_extrapolation=a.action_extrapolation,
        action_influence=a.action_influence, use_nla=a.use_nla, drivers=drivers,
        nla=[dict(name=t.name, mute=t.mute, is_solo=t.is_solo,
            strips=[dict(properties=scalar_rna(s), curves=[fcurve(c) for c in s.fcurves]) for s in t.strips]) for t in a.nla_tracks])


def snapshot():
    objects = []
    for o in sorted(bpy.data.objects, key=lambda o: o.name):
        row = dict(name=o.name, parent=plain(o.parent), parent_type=o.parent_type, parent_bone=o.parent_bone,
            rotation_mode=o.rotation_mode, matrix_basis=plain(o.matrix_basis),
            matrix_parent_inverse=plain(o.matrix_parent_inverse),
            constraints=[scalar_rna(c) for c in o.constraints], animation=animation(o),
            data_animation=animation(o.data) if o.data else None)
        if o.pose:
            row['pose'] = [dict(name=b.name, parent=plain(b.parent.name if b.parent else None),
                rotation_mode=b.rotation_mode, matrix_basis=plain(b.matrix_basis),
                props={k: plain(b[k]) for k in b.keys()}, constraints=[scalar_rna(c) for c in b.constraints]) for b in o.pose.bones]
        objects.append(row)
    return dict(objects=objects, materials={m.name: animation(m) for m in sorted(bpy.data.materials, key=lambda m: m.name)},
        scenes=[dict(name=s.name, frame=s.frame_current, subframe=s.frame_subframe,
            animation=animation(s), unit_settings=scalar_rna(s.unit_settings)) for s in bpy.data.scenes])


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline', type=Path, required=True)
    p.add_argument('--study', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Existing lease and fresh output required')
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    original_hashes = [sha(a.baseline), sha(a.study)]
    rows = []
    for path in (a.baseline, a.study):
        bpy.ops.wm.open_mainfile(filepath=str(path.resolve()), load_ui=False)
        rows.append(snapshot())
    report = dict(schema='bomberman-material-only-pose-context-v1',
        baseline_sha256=original_hashes[0], study_sha256=original_hashes[1],
        pose_context_exact=rows[0] == rows[1], scenes=rows,
        source_bytes_unchanged=original_hashes == [sha(a.baseline), sha(a.study)],
        full_motion_matrix_audit_rerun=False)
    a.output.write_text(json.dumps(report, indent=2, allow_nan=False) + '\n', encoding='utf-8')
    if not report['pose_context_exact'] or not report['source_bytes_unchanged']:
        raise ValueError('Saved pose context differs; inspect exact recorded snapshots')
    print(json.dumps({k: v for k, v in report.items() if k != 'scenes'}), flush=True)


if __name__ == '__main__':
    main()
