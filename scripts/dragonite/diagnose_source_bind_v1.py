"""Read-only saved-source bind witness; no source/native acceptance or edits."""
import argparse
import os
from pathlib import Path
import sys
import traceback

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
from scripts.dragonite import motion_x2_support_v3 as X
from scripts.dragonite import motion_support as S
from scripts.dragonite import native_model_data_v1 as D


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing sole lease required')
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('study', 'failed-samples', 'readiness', 'output'):
        p.add_argument('--'+key, type=Path, required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    a.output.mkdir(parents=True, exist_ok=False)
    result = dict(schema='dragonite-readonly-actual-source-bind-witness-v1', completed=False,
                  source_modified=False, source578_or_native_qualified=False)
    try:
        X.require_frozen(a.readiness)
        author, fit = X.require_author(a.study)
        failed = D.read(a.failed_samples)
        D.need(not failed['pass_all'] and failed['actual_quarters'] == 578 and
               failed['actual_author_sha256'] == D.sha(a.study/'authoring.json'),
               'Actual same-source complete failed578 required')
        cloud_path = a.failed_samples.parent/'actual-source578-clouds.npz'
        D.need(D.sha(cloud_path) == failed['source_clouds_sha256'], 'Actual failed cloud changed')
        archive = np.load(cloud_path)
        worlds, sources = archive['source_frames'], archive['source_native']
        owners, rest = archive['owners'], archive['source_native_rest']
        bpy.ops.wm.open_mainfile(filepath=author['candidate'], load_ui=False)
        rig = bpy.data.objects['DragoniteNativeRig32']
        actor = bpy.data.objects['DragoniteNativeFit256_CANDIDATE']
        D.need(S.actions_record(bpy) == author['all_Actions'], 'Saved Actions changed')
        conversion = np.asarray(fit['authoring_to_runtime'])
        axis = conversion[:3, :3]/fit['uniform_native_units_per_source_unit']
        bind = []
        for row in fit['joints']:
            source = np.asarray(rig.matrix_world@rig.data.bones[row['name']].matrix_local)
            native = np.eye(4)
            native[:3, :3] = axis@source[:3, :3]
            native[:3, 3] = (conversion@np.r_[source[:3, 3], 1])[:3]
            bind.append(native)
        bind = np.asarray(bind)
        names = {row['name']: row['index'] for row in fit['joints']}
        weight_rows = []
        for vertex, expected in zip(actor.data.vertices, owners):
            actual = [(actor.vertex_groups[g.group].name, float(g.weight))
                      for g in vertex.groups if g.weight]
            weight_rows.append(dict(vertex=vertex.index, expected_owner=int(expected), actual=actual))
        weights_exact = all(len(r['actual']) == 1 and r['actual'][0][1] == 1. and
                            names.get(r['actual'][0][0]) == r['expected_owner'] for r in weight_rows)
        fresh = []
        for index in (0, 1, 192, 384, 385, 481, 577):
            slot = list(X.CLIPS)[int(archive['slot_id'][index])]
            tick = float(archive['tick'][index])
            world = np.asarray(S.frames(bpy, rig, fit, bpy.data.actions[X.CLIPS[slot]['action']], tick))
            evaluated = actor.evaluated_get(bpy.context.evaluated_depsgraph_get())
            mesh = evaluated.to_mesh()
            try:
                source = np.asarray([(conversion@np.r_[np.asarray(evaluated.matrix_world@v.co), 1])[:3]
                                     for v in mesh.vertices], dtype=np.float64)
            finally:
                evaluated.to_mesh_clear()
            fresh.append(dict(index=index, slot=slot, tick=tick,
                              frames_bit_exact=bool(np.array_equal(world, worlds[index])),
                              source_cloud_bit_exact=bool(np.array_equal(source, sources[index]))))
        local = np.empty_like(rest)
        for owner in set(owners):
            ids = np.flatnonzero(owners == owner)
            inverse = np.linalg.inv(bind[owner])
            local[ids] = rest[ids]@inverse[:3, :3].T+inverse[:3, 3]
        rows = []
        for index, (world, source) in enumerate(zip(worlds, sources)):
            expected = np.empty_like(source)
            for owner in set(owners):
                ids = np.flatnonzero(owners == owner)
                expected[ids] = local[ids]@world[owner, :3, :3].T+world[owner, :3, 3]
            error = np.linalg.norm(source-expected, axis=1)*X.DEFAULT_SIZE
            rows.append(dict(index=index, maximum_actual_source_bind_rigid_world=float(error.max()),
                             worst_vertex=int(error.argmax())))
        result.update(completed=True, actual_author_sha256=D.sha(a.study/'authoring.json'),
                      failed578_sha256=D.sha(a.failed_samples), failed_clouds_sha256=D.sha(cloud_path),
                      actual_saved_Blender_bind_native=bind.tolist(), actual_vertex_weight_rows=weight_rows,
                      all785_weights_match_profile_owner=weights_exact, fresh_source_witness=fresh,
                      all578_actual_source_bind_rigid_rows=rows,
                      maximum_actual_source_bind_rigid_world=max(r['maximum_actual_source_bind_rigid_world'] for r in rows),
                      original_source_rigid_bound=.003, original_native_world_bound=2.,
                      source_and_native_bind_per_joint_maximum=[float(abs(b-np.asarray(r['bind_world_native'])).max())
                                                              for b, r in zip(bind, fit['joints'])],
                      helper_sha256=D.sha(__file__))
        X.require_frozen(a.readiness)
        D.need(D.sha(author['candidate']) == author['candidate_sha256'] and
               S.actions_record(bpy) == author['all_Actions'], 'Read-only witness changed source')
        D.write(a.output/'source-bind-witness.json', result)
        D.need(all(r['frames_bit_exact'] and r['source_cloud_bit_exact'] for r in fresh),
               'Fresh saved-scene samples differ from the actual failed578')
    except BaseException:
        result['exception'] = traceback.format_exc()
        D.write(a.output/'source-bind-witness.json', result)
        raise


if __name__ == '__main__':
    main()
