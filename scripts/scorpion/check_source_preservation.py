"""Read-only body-replacement integrity: preserve rest bones, all saved Actions,
and editable spear geometry. Run under Blender through the existing lease.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import bpy

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.export_animation import _curves


def snapshot(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    rig=bpy.data.objects['HumanoidRig']
    bones={b.name:dict(parent=b.parent.name if b.parent else None,matrix=[list(row) for row in b.matrix_local]) for b in rig.data.bones}
    actions={a.name:dict(range=list(a.frame_range),markers=[(m.name,m.frame) for m in a.pose_markers],
        curves=sorted([(c.data_path,c.array_index,c.extrapolation,
            [(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation,k.handle_left_type,k.handle_right_type) for k in c.keyframe_points])
                       for c in _curves(a)])) for a in bpy.data.actions}
    projectile={o.name:dict(role=o['scorpion_projectile_role'],vertices=[list(v.co) for v in o.data.vertices],
        faces=[list(f.vertices) for f in o.data.polygons],color=list(o.data.materials[0].diffuse_color))
        for o in bpy.data.scenes['ScorpionProjectileSource'].objects}
    return dict(bones=bones,actions=actions,projectile=projectile)


def main():
    p=argparse.ArgumentParser();p.add_argument('--old',type=Path,required=True);p.add_argument('--new',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    old,new,output=a.old.resolve(),a.new.resolve(),a.output.resolve()
    hashes=[hashlib.sha256(p.read_bytes()).hexdigest() for p in (old,new)]
    previous,current=snapshot(old),snapshot(new)
    if previous!=current:raise ValueError('Body replacement changed native rest rig, a saved Action or editable projectile')
    if hashes!=[hashlib.sha256(p.read_bytes()).hexdigest() for p in (old,new)]:raise ValueError('Inspection changed a source')
    output.write_text(json.dumps(dict(old_sha256=hashes[0],new_sha256=hashes[1],
        rest_bones_identical=len(current['bones']),saved_actions_identical=sorted(current['actions']),
        projectile_geometry_identical=True,sources_saved=False),indent=2)+'\n')


if __name__=='__main__':main()
