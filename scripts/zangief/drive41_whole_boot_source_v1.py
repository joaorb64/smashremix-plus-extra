"""Narrow append-only quarter-key writer for the three whole-boot takes."""
import math
import bpy
from mathutils import Matrix
from scripts.zangief import ground_drive38_data_v2 as D
from scripts.zangief import ground_reach_scene_v2 as S

NAMES = {slot: 'ZANGIEF_' + slot + '_WHOLE_BOOT_CONTACT_V1' for slot in D.MOTIONS}
CHANGED = {'thigh.L', 'shin.L', 'foot.L', 'thigh.R', 'shin.R', 'foot.R'}
PATHS = {'pose.bones["' + name + '"].rotation_euler' for name in CHANGED}


def unchanged_curves(action):
    return [row for row in S.I.action_record(action)['curves'] if row[0] not in PATHS]


def append_actions(rig, goals):
    result = {}
    for slot, row in D.MOTIONS.items():
        name = NAMES[slot]
        D.need(len(name.encode()) <= 63 and name not in bpy.data.actions, 'Short fresh owned Action name required')
        parent = bpy.data.actions[row['action']]
        record = S.I.action_record(parent)
        action = parent.copy()
        action.name = name
        action.use_fake_user = True
        action['source41_whole_boot_contact_experiment'] = True
        action['immutable_parent38_action'] = parent.name
        D.need(action.name == name, 'Blender must not truncate/rename an owned take')
        curves = {(c.data_path, c.array_index): c for c in S.I.curves(action) if c.data_path in PATHS}
        D.need(len(curves) == 18 and set(curves) == {(p, i) for p in PATHS for i in range(3)}, 'Exactly six existing XYZ leg rotation tracks required')
        for curve in curves.values():
            D.need(not curve.modifiers, 'No hidden leg-curve modifier may be removed')
            curve.keyframe_points.clear()
        previous, first = {}, {}
        values = goals[slot]
        D.need(len(values) == 4 * row['duration'] + 1 and values[0][0] == 0 and values[-1][0] == row['duration'], 'Complete original quarter-clock domain required')
        for tick, pose in values:
            for bone in sorted(CHANGED):
                matrix = Matrix(pose[bone]['basis'])
                if tick == row['duration']:
                    D.need(max(abs(matrix[r][c] - Matrix(values[0][1][bone]['basis'])[r][c]) for r in range(4) for c in range(4)) <= 2e-5,
                           'Physical finite/loop Idle endpoint must precede chart closure')
                    euler = first[bone].copy()
                else:
                    euler = matrix.to_euler('XYZ', previous[bone]) if bone in previous else matrix.to_euler('XYZ')
                if bone in previous:
                    D.need(max(abs(euler[i] - previous[bone][i]) for i in range(3)) <= math.pi + 1e-5, 'Quarter source Euler chart cannot jump180 degrees')
                if tick == 0:
                    first[bone] = euler.copy()
                previous[bone] = euler.copy()
                path = 'pose.bones["' + bone + '"].rotation_euler'
                for i in range(3):
                    point = curves[path, i].keyframe_points.insert(tick, euler[i], options={'FAST'})
                    point.interpolation = 'LINEAR'
        for curve in curves.values():
            curve.update()
        action.update_tag()
        D.need(D.encode(unchanged_curves(action)) == D.encode(unchanged_curves(parent)) and
               S.I.action_record(action)['markers'] == record['markers'] and
               list(action.frame_range) == record['frame_range'], 'Every other curve/T-S channel/marker/range must copy exactly')
        result[slot] = dict(action=name, parent_action=parent.name, loop=row['loop'], duration_ticks=row['duration'],
                            markers=record['markers'], changed_rotation_channels=18,
                            quarter_keys=18 * len(values), unchanged_curve_sha256=S.I.digest(unchanged_curves(action)))
    return result


def export_matched30(rig, profile, proof, destination, *, write):
    protected = S.protected23(rig, profile, proof, output=destination if write else None)
    reports = {}
    for slot, row in D.PARENT.MOTIONS.items():
        action_name = NAMES[slot] if slot in NAMES else row['action']
        binary, report = S.export_action(profile, rig, bpy.data.actions[action_name], loop=row['loop'])
        if slot not in NAMES:
            D.need(binary == (D.STUDY / 'animations' / (slot + '.bin')).read_bytes(), 'Protected original four walk/turn packets changed')
        else:
            D.need(binary != (D.STUDY / 'animations' / (slot + '.bin')).read_bytes(), 'A new contact take must not silently export the old acting packet')
        path = destination / 'animations' / (slot + '.bin')
        if write:
            path.write_bytes(binary)
        else:
            D.need(binary == path.read_bytes(), 'Reopened experimental LIN packet changed')
        D.need((report['duration_ticks'], report['loop'], report['source_fps']) == (row['duration'], row['loop'], 60), 'Original native clock/rate/loop metadata required')
        reports[slot] = dict(action=action_name, sha256=report['sha256'], report=report)
    D.need(len(protected) == 23 and len(reports) == 7, 'Exact23+7 matched export roles required')
    if write:
        history = destination / 'parent38-active30'
        history.mkdir()
        for path in sorted((D.STUDY / 'animations').glob('*.bin')):
            (history / path.name).write_bytes(path.read_bytes())
        for name in ('moves_data.asm', 'tilt_data.asm', 'jab_data.asm'):
            (destination / name).write_bytes((D.STUDY / name).read_bytes())
    return dict(protected23=protected, active_ground7=reports)


def materialize(rig, profile, proof, goals, old38, assets, destination, check_source, progress):
    appended = append_actions(rig, goals)
    all41 = S.actions()
    D.need(len(all41) == 41 and all(all41.get(n) == h for n, h in old38.items()) and
           S.I.digest(S.I.assets(rig)) == assets, 'Append exactly3; preserve all38 Actions and selected assets')
    keyed = check_source('inmemory-keyed-source41', rig)
    matched = export_matched30(rig, profile, proof, destination, write=True)
    D.need(len(list((destination / 'animations').glob('*.bin'))) == 30 and
           len(list((destination / 'parent38-active30').glob('*.bin'))) == 30, 'Exact active30 and complete parent30 history required')
    progress(dict(source41_inmemory_actions_created=True, source_Action_count=41,
                  appended3_actions=appended, all41_actions=all41, old38_actions=old38,
                  source_asset_sha256=assets, keyed_source319=keyed, matched30=matched,
                  experimental_LIN_matched30_written=True, native_LIN_temporal_qualification_pending=True,
                  source_Action_scene_packet_model_or_weights_saved=True, source41_scene_saved=False))
    S.I.sample(rig, bpy.data.actions[proof['animations']['IDLE']['action']], 0)
    candidate = destination / 'zangief-whole-boot-contact41.blend'
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate), relative_remap=False)
    candidate_sha = D.sha(candidate)
    progress(dict(source41_scene_saved=True, candidate=str(candidate), candidate_sha256=candidate_sha,
                  source_Action_scene_packet_model_or_weights_saved=True))
    bpy.ops.wm.open_mainfile(filepath=str(candidate), load_ui=False)
    rig = bpy.data.objects['HumanoidRig']
    D.need(S.actions() == all41 and S.I.digest(S.I.assets(rig)) == assets and
           (bpy.context.scene.render.fps, bpy.context.scene.render.fps_base) == (60, 1.),
           'Reopened41 must preserve exact Actions/assets/60Hz')
    reopened = check_source('saved-reopened-source41', rig)
    repeated = export_matched30(rig, profile, proof, destination, write=False)
    D.need(D.encode(matched) == D.encode(repeated), 'Fresh reopened full30 packet/report repeat must match type-sensitively')
    D.need(D.sha(candidate) == candidate_sha and S.actions() == all41 and S.I.digest(S.I.assets(rig)) == assets,
           'Saved41 bytes, complete Actions or selected assets changed after reopening/exporting')
    return dict(source41_author_source319_only_pass=True, installed=False,
                source_Action_count=41, active_packet_count=30, reopened_source319=reopened,
                save_reopen_all319_and_fresh_matched30_repeat_pass=True,
                actual_full_decoded319_or1347_sha256=None,
                decoded319_or1347_or_movies_native_build_or_adoption_accepted=False,
                only_experimental_active_packet_changes=list(D.MOTIONS), original_LIN_exporter_unchanged=True,
                root_media_review_sha256='b9d3fb2ccf1bce27e0dd9a658d8a266ba24ca6f17d102ec124b8342633e938e2')
