"""Replay all eighteen owned native packets from the exact saved80 scene."""
import argparse
import ast
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman import owned_finishing80_v1 as F


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    for name in ('source-package', 'reference', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    checked = F.guard(args.source_package)
    files, profile = checked['files'], checked['profile']
    if args.output.exists():
        raise ValueError('Fresh owned80 replay output required')
    import bpy
    import numpy as np
    from mathutils import Matrix, Vector
    from blend_gamespace import _GameSpace, sample_action
    from scripts.bomberman.compatibility import linear_animation
    import model_files as MF
    if 'Blender Foundation' not in np.__file__ or np.__version__ != '2.3.4':
        raise ValueError('Locked Blender numerical ABI required')
    source = args.source_package.resolve()
    if F.O.sha((args.reference/'model.gltf').read_bytes()) != profile['reference_gltf_SHA256']:
        raise ValueError('Fresh owned80 reference differs')
    helper = ROOT/'scripts/bomberman/author_playtest_feedback_v2.py'
    names = ('plain', 'digest', 'record', 'assets', 'restore_control')
    nodes = [n for n in ast.parse(helper.read_bytes()).body
             if isinstance(n, ast.FunctionDef) and n.name in names]
    ns = dict(bpy=bpy, Matrix=Matrix, Vector=Vector,
              A=Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0))), sha=F.O.sha, json=json)
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(helper), 'exec'), ns)
    bpy.ops.wm.open_mainfile(filepath=str(source/F.SCENE), load_ui=False)
    gs = _GameSpace.make(args.reference)
    if gs is None or len(bpy.data.actions) != 80:
        raise ValueError('Exact saved80 source/rig required')
    control = json.loads((source/profile['parent_control_profile']).read_bytes())['complete_original_control_context']
    ns['restore_control'](gs, control)
    records = {a.name: ns['digest'](ns['record'](a)) for a in bpy.data.actions}
    if records != profile['complete80_Action_record_SHA256']:
        raise ValueError('Saved80 action records differ')
    if ns['digest'](ns['assets'](gs.arm)) != profile['asset_sha256']:
        raise ValueError('Saved80 assets differ')
    fighter = MF.load(source/'main.bin', source/'character.bin', 0x420, 0, 8, {})
    args.output.mkdir(parents=True)
    (args.output/'animations').mkdir()
    rows = []
    for slot in F.REPLAY:
        meta = profile['clips'][slot]
        action = bpy.data.actions[meta['action']]
        frames, values, _ = sample_action(gs, action)
        raw = linear_animation(fighter, meta['flags'], values, meta['loop'])
        (args.output/'animations'/f'{slot}.bin').write_bytes(raw)
        if frames != meta['frames']:
            raise ValueError('Owned80 packet replay failed: '+slot)
        if F.O.sha(raw) != meta['sha256'] or raw != files[f'animations/{slot}.bin']:
            raise ValueError('Owned80 replay bytes differ: '+slot)
        rows.append(dict(slot=slot, frames=frames, sha256=F.O.sha(raw)))
    ns['restore_control'](gs, control)
    if {a.name: ns['digest'](ns['record'](a)) for a in bpy.data.actions} != records:
        raise ValueError('Replay mutated an action')
    if F.source_files(source) != files:
        raise ValueError('Owned80 source changed during replay')
    report = dict(schema='bomberman-owned80-saved-source19-replay-v2', passed=True,
        complete80_records_exact=True, all_assets_exact=True, actual_fresh_clips=19,
        clips=rows, no_scene_save=True)
    (args.output/'replay.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
