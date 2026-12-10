"""Fresh closed107 export from three owned scenes and an explicit donor.

Run in Blender through the coordinator's existing lease. There is no source
authoring, install, study/archive fallback, canonical-package read, mutable
import substitution, or nested launcher. Qualification and historical ledgers
are embedded in the owned source marker; the new receipt stays outside107.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import traceback
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
import bpy
from scripts.skellington import movement_owned107_contract_v1 as Q
from scripts.skellington import movement_source70_preview_context_v2 as C
from scripts.skellington import movement_owned_native_export_v1 as N
from scripts.skellington import export_owned_hill_entry_v1 as H
from scripts.skellington.import_animation_return import action_fingerprint,asset_fingerprints
from scripts.skellington.create_scare_head import fingerprint_materials
from scripts.skellington_humanoid.profile import load_profile
from scripts.skellington_humanoid.bindings import OUTPUTS
from scripts.skellington.movement_owned107_donor_v1 import verify_donor


def helpers():
    result = {}
    for module in list(sys.modules.values()):
        name = getattr(module,'__file__',None)
        if name:
            path = Path(name).resolve()
            if path.suffix == '.py' and path.is_relative_to(ROOT) and not path.is_relative_to(ROOT/'.venv'):
                result[str(path)] = C.sha(path)
    result[str(Path(__file__).resolve())] = C.sha(Path(__file__))
    return result


def source_guard(package,base,*,selected):
    scene = package/('movement_feedback.blend' if selected else 'skellington.blend')
    bpy.ops.wm.open_mainfile(filepath=str(scene),load_ui=False)
    expected = dict(base['original65_Actions'])
    if selected:
        expected.update({row['action']:row['fingerprint'] for row in base['active_new5'].values()})
    C.need({a.name:action_fingerprint(a) for a in bpy.data.actions} == expected
           and len(expected) == (70 if selected else 65),'Complete owned65/70 Action fingerprint domain differs')
    C.need(Q.canonical(asset_fingerprints()) == Q.canonical(base['source_assets'])
           and (bpy.context.scene.render.fps,bpy.context.scene.render.fps_base) == (60,1.),
           'Complete selected geometry/rig/images/collections or60Hz source differs')
    if selected:
        for slot,row in base['active_new5'].items():
            action = bpy.data.actions[row['action']]
            C.need(tuple(action.frame_range) == (0.,float(C.DURATIONS[slot]))
                   and Q.canonical([(m.name,m.frame) for m in action.pose_markers]) == Q.canonical(row['markers']),
                   'Selected take clock/marker identity differs: '+slot)
    return bpy.data.objects['HumanoidRig'],fingerprint_materials()



def run(a):
    Q.complete_pins()
    C.need(os.environ.get('BLITZ_HEAVY_LOCK_HELD') == '1','Existing coordinator lease required')
    subject = Q.guard(a.package)
    package,base = subject['package'],subject['base']
    donor,out = C.safe(a.donor_dir),C.safe(a.output)
    C.need('..' not in out.parts and out.is_relative_to(ROOT/'artifacts/skellington'),
           'Owned export output must stay in ignored artifacts/skellington')
    C.need(not os.path.lexists(out),'Fresh owned export output required')
    for source in (package,donor):
        C.need(out != source and source not in out.parents and out not in source.parents,
               'Output must be disjoint from owned package/donor inputs')
    profile = load_profile(package/'profile.json')
    donor_before,code_before = verify_donor(donor,profile),helpers()
    out.mkdir(parents=True)
    report = dict(schema='skellington-owned-movement107-fresh-export-v1',passed=False,
        source_author_sha256=Q.AUTHOR_SHA,root_review_sha256=Q.ROOT_REVIEW_SHA,
        source107_RAW=subject['RAW'],donor_RAW=donor_before,installed=False,
        python_runtime=sys.version,blender_version=bpy.app.version_string,
        numpy_runtime=dict(version=N.np.__version__,module_file=N.np.__file__),
        Man_full_scene8Mi_GPU_manual_accepted=False)
    error = None
    try:
        rig,materials = source_guard(package,base,selected=False)
        historical,_,_,_,_ = N.export_all(profile,rig,subject['old_bindings'],donor,enable_movement_codec=False)
        C.need(set(historical) == set(OUTPUTS)
               and all(Q.digest(raw) == subject['marker']['private105_RAW'][name]
                       for name,raw in historical.items()),
               'Fresh original65/full68 parent outputs differ; old authority was not reproduced')
        rig,current_materials = source_guard(package,base,selected=True)
        C.need(Q.canonical(materials) == Q.canonical(current_materials),
               'New70 source changed any original material graph')
        files,animations,model,shield,linear = N.export_all(profile,rig,subject['bindings'],donor,enable_movement_codec=True)
        C.need(set(files) == set(OUTPUTS)
               and all(Q.digest(raw) == subject['RAW'][name] for name,raw in files.items()),
               'Fresh selected70/full68 resources differ from authenticated actual subject')
        fresh_codec = {slot:row['movement_rotation_codec'] for slot,row in animations.items()
                       if 'movement_rotation_codec' in row}
        C.need(Q.canonical(fresh_codec) == Q.canonical(base['movement_rotation_codec_profile']),
               'Fresh source-derived six-rotation grammar/target/rate profile differs')
        hill = out/'hill-export'
        H.run(SimpleNamespace(contract=package/'entry_sources.json',profile=package/'profile.json',
                             original_source=package/'skellington.blend',output_dir=hill))
        for name in ('animations/ENTRY_HILL.bin','entry_hill.bin'):
            C.need(C.sha(hill/name) == subject['RAW'][name],'Fresh saved hill body/prop differs: '+name)
        destination = out/'package'
        destination.mkdir()
        for name,digest in subject['RAW'].items():
            target = C.safe(destination/name)
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(C.safe(package/name),target)
            C.need(C.sha(target) == digest,'Owned source copy differs: '+name)
        for name,raw in files.items():(destination/name).write_bytes(raw)
        for name in ('animations/ENTRY_HILL.bin','entry_hill.bin'):
            shutil.copyfile(hill/name,destination/name)
        repeated = Q.guard(destination)
        C.need(repeated['RAW'] == subject['RAW'],'Complete107 owned repeat is not RAW exact')
        hill_report = json.loads((hill/'source-export.json').read_bytes())
        report.update(passed=True,exported107_RAW=repeated['RAW'],
            original65_fresh_outputs_RAW={name:Q.digest(raw) for name,raw in historical.items()},
            fresh68_files={name:dict(bytes=len(raw),sha256=Q.digest(raw)) for name,raw in files.items()},
            original65_Actions_preserved=65,selected_scene_Actions=70,
            animations={**animations,'ENTRY_HILL':hill_report['body']},
            model={k:v for k,v in model.items() if k != 'packed_triangles'},shield=shield,
            fresh_linear68_reference_RAW=linear,owned_hill_source_export_sha256=C.sha(hill/'source-export.json'),
            no_study_or_archive_input=True,complete107_owned_repeat_RAW_exact=True)
    except BaseException as exc:
        error = exc
        report.update(exception_type=type(exc).__name__,exception=str(exc),traceback=traceback.format_exc())
    finally:
        report['consumed_python_RAW'] = helpers()
        unchanged = (C.inventory(package) == subject['RAW'] and C.inventory(donor) == donor_before
                     and all(C.sha(Path(name)) == digest for name,digest in code_before.items()))
        report['all_inputs_and_preimported_helpers_unchanged'] = unchanged
        if not unchanged:
            report['passed'] = False
            if error is None:error = ValueError('Owned source/donor/helper input changed during export')
        with (out/'export.json').open('xb') as stream:stream.write(Q.encode(report))
    if error is not None:raise error.with_traceback(error.__traceback__)
    print(json.dumps(dict(passed=True,package=str(out/'package'),export_sha256=C.sha(out/'export.json'))))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    p.add_argument('--package',type=Path,required=True)
    p.add_argument('--donor-dir',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    run(a)
