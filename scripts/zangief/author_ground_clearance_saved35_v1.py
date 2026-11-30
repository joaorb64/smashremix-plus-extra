"""Append five exact V6 clearance Actions; save/readback and reproduce all bytes."""
import argparse
import hashlib
import os
from pathlib import Path
import sys
import traceback
import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
from scripts.zangief import ground_clearance_saved35_v1 as M
D, S, RULE = M.D, M.S, M.RULE


def old_seven(rig, profile, *, output=None):
    result = {}
    for slot, row in D.MOTIONS.items():
        binary, report = S.export_action(profile, rig, bpy.data.actions[row['action']], loop=row['loop'])
        D.need(binary == (M.STUDY/'animations'/(slot+'.bin')).read_bytes(),
               'Every original source30 ground packet remains exact: '+slot)
        result[slot] = report['sha256']
        if output is not None:
            path = output/'original-ground-packets'/(slot+'.bin')
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(binary)
    return result


def export_active(rig, profile, motions, full, output, *, write=False):
    reports = {}
    for slot, row in motions.items():
        binary, report = S.export_action(profile, rig, bpy.data.actions[row['action']], loop=row['loop'])
        D.need(report['sha256'] == full['matched_active7_packet_sha256'][slot] and
               report['duration_ticks'] == row['duration'] and report['loop'] == row['loop'] and
               report['source_fps'] == 60,
               'Saved35 packet must reproduce the actual matched1347 subject: '+slot)
        path = output/'animations'/(slot+'.bin')
        if write:
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(binary)
        else:
            D.need(binary == path.read_bytes(), 'Save/readback changed an active packet: '+slot)
        reports[slot] = dict(action=row['action'], loop=row['loop'], sha256=report['sha256'], report=report)
    return reports


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Coordinator sole existing lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--readiness', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    ready, full = M.require_ready(args.readiness)
    out = args.output.resolve()
    D.need(not out.exists() and ROOT/'artifacts' in out.parents and out != M.STUDY and
           M.STUDY not in out.parents and D.PACKAGE not in out.parents and D.EXPORT not in out.parents,
           'Fresh isolated source35 output required')
    out.mkdir(parents=True)
    result = dict(schema='zangief-source35-saved-matched-clearance-v1', pass_all=False,
                  installed=False, saved_source_full1347_visual_native_GPU_accepted=False)
    def save():
        (out/'authoring.json').write_bytes(D.encode(result))
    try:
        built = M.reconstruct(out)
        author, proof, profile, rig = (built[k] for k in ('author','proof','profile','rig'))
        motions, packets, construction = (built[k] for k in ('motions','packets','construction'))
        original = author['all30_actions']
        all35 = S.actions()
        D.need(len(original) == 30 and len(all35) == 35 and
               all(all35.get(name) == digest for name, digest in original.items()) and
               all35 == full['geometry_rule_construction']['temporary35_actions'] and
               S.I.digest(construction) == S.I.digest(full['geometry_rule_construction']) and
               {slot: row['action'] for slot,row in motions.items()} == full['matched_active7_actions'] and
               S.I.digest(S.I.assets(rig)) == author['source_asset_sha256'],
               'Reconstructed source35 differs from the actual complete V6 rule/Actions/assets')
        D.need({slot: hashlib.sha256(binary).hexdigest() for slot,binary in packets.items()} ==
               full['matched_active7_packet_sha256'], 'Exact active7 bytes required before any source save')
        protected = S.protected23(rig, profile, proof, output=out)
        original7 = old_seven(rig, profile, output=out)
        reports = export_active(rig, profile, motions, full, out, write=True)
        commands = {}
        for name in ('moves_data.asm','tilt_data.asm','jab_data.asm'):
            (out/name).write_bytes((D.EXPORT/name).read_bytes())
            commands[name] = D.sha(out/name)
        S.I.sample(rig, bpy.data.actions[proof['animations']['IDLE']['action']], 0)
        scene = bpy.context.scene
        D.need((scene.render.fps, scene.render.fps_base) == (60,1.), 'Keep actual source60/1 unchanged')
        candidate = out/'zangief-ground-clearance35.blend'
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(candidate), relative_remap=False)
        saved = D.sha(candidate)
        bpy.ops.wm.open_mainfile(filepath=str(candidate), load_ui=False)
        rig = bpy.data.objects['HumanoidRig']
        D.need((bpy.context.scene.render.fps,bpy.context.scene.render.fps_base) == (60,1.) and
               S.actions() == all35 and S.I.digest(S.I.assets(rig)) == author['source_asset_sha256'],
               'Source35 save/readback changed exact35 Actions/assets/60Hz')
        S.protected23(rig, profile, proof)
        D.need(old_seven(rig, profile) == original7, 'Readback changed an original ground packet')
        D.need(export_active(rig, profile, motions, full, out) == reports,
               'Readback changed an active7 complete export report')
        D.need(D.sha(candidate) == saved and D.inventory(D.PACKAGE) == built['before'] and
               D.sha(author['candidate']) == author['candidate_sha256'],
               'Source35 must preserve source30/canonical43/old23 and saved candidate')
        M.require_ready(args.readiness)
        result.update(pass_all=True, candidate=str(candidate), candidate_sha256=saved, actual_source_Actions=35,
            base_source30_sha256=author['candidate_sha256'], base_source30_author_sha256=M.AUTHOR,
            actual_inmemory_full1347_sha256=M.FULL_SHA, actual_inmemory_root_sha256=M.REVIEW_SHA,
            preserved30_actions=original, appended5_actions={n:h for n,h in all35.items() if n not in original},
            all35_actions=all35, source_asset_sha256=author['source_asset_sha256'], canonical43_RAW=built['before'],
            protected23_exports=protected, protected_command_streams=commands, original7_packet_sha256=original7,
            active7_motions=motions, matched_active7_packet_sha256=full['matched_active7_packet_sha256'],
            new_animation_reports=reports, protected30_actions_old23_packets_and_original7_exact=True,
            source_integer_construction=author['source_integer_construction'],
            geometry_rule_construction=construction, maximum_keyed_basis_error=construction['maximum_keyed_basis_error'],
            helper_sha256=D.sha(__file__), saved35_helper_sha256=D.sha(M.__file__),
            rule_helper_sha256=D.sha(RULE.__file__), source_fps=60, source_fps_base=1.,
            active_packet_count=30, original_ground_packet_archive_count=7,
            old_trial_Action_custom_properties_retained_as_historical_metadata=True,
            actual_saved_source_full1347_sha256=None, actual_full_visual_or_native_or_install=None,
            root_TransN_physics_model_UV_pixels_Main_old23_or_current43_changed=False)
        save()
    except BaseException:
        result['exception'] = traceback.format_exc()
        save()
        (out/'exception.txt').write_text(result['exception'], encoding='utf-8', newline='\n')
        raise


if __name__ == '__main__':
    main()
