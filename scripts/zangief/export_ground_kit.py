"""Export the accepted seventeen-Action source without replacing canonical33.

Also reexports an installed43 layer using its self-contained saved-source
contract. No reauthoring, proof rebasing, installation or gameplay claim.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import traceback
import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.zangief import ground_kit_contract as contract
from scripts.zangief import inspect_tilt_source as inspect
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_model import export_model
from scripts.blitz_humanoid.export_animation import export_action
from scripts.zangief.signature_data import move_data, artifact_digest


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole outer resource lease required')
    p = argparse.ArgumentParser(); p.add_argument('--package', type=Path, default=ROOT/'extra_characters/Zangief')
    p.add_argument('--donor-dir', type=Path, required=True); p.add_argument('--output', type=Path, required=True)
    p.add_argument('--study', type=Path); p.add_argument('--audit', type=Path); p.add_argument('--review', type=Path)
    p.add_argument('--crouch-study', type=Path); p.add_argument('--crouch-review', type=Path)
    a = p.parse_args(sys.argv[sys.argv.index('--')+1:])
    package, donor, output = map(lambda q: q.resolve(), (a.package, a.donor_dir, a.output))
    if output.exists():
        raise FileExistsError('Preserve every export attempt in a fresh output')
    output.mkdir(parents=True)
    result = dict(pass_all=False, installed=False, live_gameplay_verified=False)
    def save():
        (output/'report.json').write_bytes(contract.encode(result))
    try:
        before = contract.inventory(package)
        if (package/'ground-kit-source.json').exists():
            if any((a.study, a.audit, a.review, a.crouch_study, a.crouch_review)):
                raise ValueError('Installed current layer reexports only its canonical saved source')
            proof, _ = contract.guard(package)
        else:
            if not all((a.study, a.audit, a.review, a.crouch_study, a.crouch_review)):
                raise ValueError('Complete actual source/crouch/audit/full-movie evidence required')
            proof = contract.prepare(package, a.study, a.audit, a.review, a.crouch_study, a.crouch_review)
        source = Path(bpy.data.filepath)
        if contract.sha(source) != proof['source_sha256']:
            raise ValueError('Blender must open the exact accepted saved seventeen-Action scene')
        rig = bpy.data.objects['HumanoidRig']; profile = load_profile(package/'profile.json')
        def source_guard():
            if inspect.digest(inspect.assets(rig)) != proof['source_asset_sha256']:
                raise ValueError('Selected acquired meshes, UVs, weights, packed skins or native rest rig changed')
            if {x.name: inspect.digest(inspect.action_record(x)) for x in bpy.data.actions} != proof['all17_Actions']:
                raise ValueError('Actual saved original12 plus five tilt Actions changed')
        source_guard()
        main_data, model_data, model = export_model(profile, rig, (donor/'main.bin').read_bytes(), (donor/'character.bin').read_bytes())
        predecessor = proof['predecessor33_RAW']
        if hashlib.sha256(main_data).hexdigest() != predecessor['main.bin'] or hashlib.sha256(model_data).hexdigest() != predecessor['character.bin']:
            raise ValueError('Ground motion layer changed the exact original native model/main pair')
        clips = {}; files = {'main.bin': main_data, 'character.bin': model_data}
        for slot, row in proof['animations'].items():
            action = bpy.data.actions[row['action']]
            binary, detail = export_action(profile, rig, action, loop=row['loop'])
            if hashlib.sha256(binary).hexdigest() != row['sha256']:
                raise ValueError('Actual saved source reexport differs from reviewed clip: '+slot)
            if slot in contract.NEW_SLOTS and (detail['duration_ticks'] != contract.NEW_SLOTS[slot]['duration'] or detail['source_fps'] != 60 or detail['loop'] != row['loop']):
                raise ValueError('Owned native finite/loop clock changed: '+slot)
            files['animations/'+slot+'.bin'] = binary
            clips[slot] = dict(action=action.name, report=detail, markers=[(m.name, m.frame) for m in action.pose_markers])
        old_commands = move_data(profile, clips)
        old_physical = (package/'moves_data.asm').read_bytes()
        if artifact_digest('moves_data.asm', old_commands) != artifact_digest('moves_data.asm', old_physical):
            raise ValueError('Preserved SPD/lariat source timing or native event commands changed')
        files.update({'moves_data.asm': old_physical, 'zangief.blend': source.read_bytes(), 'tilt_data.asm': contract.commands(proof)})
        source_guard()
        if contract.sha(source) != proof['source_sha256'] or contract.inventory(package) != before:
            raise ValueError('Read-only export changed authored source or current physical inputs')
        for name, data in files.items():
            target = output/name; target.parent.mkdir(exist_ok=True, parents=True); target.write_bytes(data)
        (output/'ground-kit-proof.json').write_bytes(contract.encode(proof))
        result.update(pass_all=True, source_sha256=proof['source_sha256'], source_actions=17,
            native_clips=17, new_clips=8, all_old9_clips_RAW_exact=True,
            original_model_main_moves_and_selected_assets_exact=True,
            canonical_physical_inputs=len(before), canonical_inputs_unchanged=True,
            ground_kit_proof_sha256=contract.sha(output/'ground-kit-proof.json'),
            animations=clips, model_bytes=len(model_data), model_triangles=model['triangles'],
            files={n: contract.record(n, data) for n, data in files.items()},
            helper_sha256=contract.sha(__file__), compiled_native_qualification_pending=True)
        save(); print(json.dumps(dict(pass_all=True, source_actions=17, native_clips=17, installed=False)), flush=True)
    except BaseException:
        result['exception'] = traceback.format_exc(); save(); (output/'exception.txt').write_text(result['exception']); raise


if __name__ == '__main__':
    main()
