"""Fresh private Skellington movement/Up B input stage and matched regeneration.

No installation, build, source-scene save, dependency change, or emulator use.
The existing separate saved hill source/export is exercised unchanged.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import traceback

import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.skellington import entry_pipeline as ENTRY

PACKAGE = ROOT / 'extra_characters/Skellington'
RUNTIME = ROOT / 'scripts/skellington/SkellingtonUSP_movement_feedback_v1.asm'
OLD_SPEEDS = dict(run_speed=65., dash_speed=70., aerial_speed_max_x=27.)
NEW_SPEEDS = dict(run_speed=60., dash_speed=65., aerial_speed_max_x=25.)
OWNED = {'config.yaml', 'SkellingtonUSP.asm'}


def need(value, message):
    if not value:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def regular(path):
    for item in (*reversed(path.parents), path):
        if os.path.lexists(item):
            state = item.lstat()
            need(not item.is_symlink() and not getattr(state, 'st_file_attributes', 0) & 0x400,
                 'Reparse path rejected: ' + str(item))


def inventory(folder):
    result = {}
    regular(folder)
    for path in sorted(folder.rglob('*')):
        regular(path)
        if path.is_file():
            result[path.relative_to(folder).as_posix()] = sha(path)
    return result


def frozen(ready):
    for name, digest in ready['consumed_RAW'].items():
        need(sha(ROOT / name) == digest, 'Frozen input changed: ' + name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--readiness', required=True, type=Path)
    parser.add_argument('--output-root', required=True, type=Path)
    parser.add_argument('--rom', type=Path, default=ROOT / 'smashremix/roms/original.z64')
    parser.add_argument('--blender', default='C:/Program Files/Blender Foundation/Blender 5.2/blender.exe')
    parser.add_argument('--timeout-seconds', type=int, default=600)
    args = parser.parse_args()
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Root existing sole resource lease required')
    ready = json.loads(args.readiness.read_bytes())
    frozen(ready)
    before = inventory(PACKAGE)
    need(before == ready['baseline105_RAW'] and len(before) == 105, 'Exact installed105-file physical baseline required')
    out = args.output_root.absolute()
    need(out == ROOT / 'artifacts/skellington/movement-recovery-private-20261209-v1' and
         not os.path.lexists(out), 'Fresh fixed private output required')
    regular(out)
    need(args.rom.resolve() == (ROOT / ready['donor_ROM']).resolve() and
         sha(args.rom) == ready['donor_ROM_sha256'], 'Matching actual donor required')
    out.mkdir(parents=True)
    result = dict(schema='skellington-movement-recovery-private105-v1', pass_all=False,
                  installed=False, scene_or_animation_authoring=False,
                  native_CPU_GPU_or_gameplay_accepted=False)
    report = out / 'movement-recovery-stage.json'
    def save():
        report.write_text(json.dumps(result, indent=2, allow_nan=False) + '\n')
    try:
        private = out / 'package'
        private.mkdir()
        for name, digest in before.items():
            source, target = PACKAGE / name, private / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, target)
            need(sha(target) == digest, 'Private input copy changed: ' + name)
        config_path = private / 'config.yaml'
        raw = config_path.read_bytes()
        original = yaml.safe_load(raw)
        need(all(original['attributes'][key] == value for key, value in OLD_SPEEDS.items()),
             'Measured current horizontal speeds changed')
        for key, value in OLD_SPEEDS.items():
            old = f'  {key}: {value}'.encode()
            new = f'  {key}: {NEW_SPEEDS[key]}'.encode()
            need(raw.count(old) == 1, 'Exact named speed writer source required: ' + key)
            raw = raw.replace(old, new)
        config_path.write_bytes(raw)
        expected = json.loads(json.dumps(original))
        expected['attributes'].update(NEW_SPEEDS)
        need(yaml.safe_load(raw) == expected, 'Only three named horizontal attributes may change')
        shutil.copyfile(RUNTIME, private / 'SkellingtonUSP.asm')
        private_inputs = inventory(private)
        need(set(private_inputs) == set(before) and
             {name for name in before if before[name] != private_inputs[name]} == OWNED,
             'Private trial must change exactly config and Up B runtime')
        stage_args = argparse.Namespace(package=private, source_dir=private,
            runtime=private / 'SkellingtonEntry.asm', rom=args.rom.resolve(), blender=args.blender,
            output_dir=out / 'fresh-regeneration', timeout_seconds=args.timeout_seconds)
        fresh = ENTRY.stage(stage_args, quiet=True)
        regenerated = ENTRY.verify_stage(fresh, private)
        normalized_text = []
        for name in ENTRY.BASE_OUTPUTS:
            actual, expected_path = fresh / name, private / name
            if actual.read_bytes() != expected_path.read_bytes():
                need(name.endswith('.asm') and ENTRY.same_content(actual, ENTRY.identity(expected_path)),
                     'Unchanged fresh fighter payload differs: ' + name)
                normalized_text.append(dict(path=name, fresh_RAW=sha(actual), retained_RAW=sha(expected_path)))
        for name in ('animations/ENTRY_HILL.bin', 'entry_hill.bin', 'entry_hill.blend',
                     'entry_sources.json', 'SkellingtonEntry.asm', 'skellington.blend', 'profile.json'):
            need((fresh / name).read_bytes() == (private / name).read_bytes(),
                 'Working body/entrance source or resource changed: ' + name)
        need(inventory(private) == private_inputs and inventory(PACKAGE) == before,
             'Export must preserve actual source/private inputs')
        frozen(ready)
        result.update(pass_all=True, baseline105_RAW=before, private105_RAW=private_inputs,
            actual_changed_paths=sorted(OWNED), measured_old_horizontal_speeds=OLD_SPEEDS,
            trial_horizontal_speeds=NEW_SPEEDS,
            unchanged_jump_gravity={key: original['attributes'][key] for key in
                ('jump_height_multi', 'base_jump_height', 'gravity')},
            matched_existing_entry_stage_sha256=sha(fresh / 'report.json'),
            original_fighter_outputs_fresh=len(ENTRY.BASE_OUTPUTS),
            original65_Actions_and_both_saved_scenes_preserved=True,
            entry_actor_prop_source_and_runtime_RAW_preserved=True,
            text_normalization_diagnostics_only=normalized_text,
            source_visual_followup='Ground USP boot/body travel and ordinary/aerial jump acting remain to review',
            required_native_controls=['ground stationary no vertical impulse', 'ground normal finish',
                'pre-marker floor loss with origin retained even if action becomes EE',
                'air recovery85 and jump consumption', 'ground/air landing', 'interruption cleanup'],
            helper_sha256=sha(Path(__file__)), runtime_source_sha256=sha(RUNTIME),
            readiness_sha256=sha(args.readiness), donor_ROM_sha256=sha(args.rom))
        save()
        print(json.dumps(dict(private_stage_pass=True, report=str(report), sha256=sha(report),
                              private_package=str(private))))
    except BaseException:
        result['exception'] = traceback.format_exc()
        result['baseline105_RAW_unchanged'] = inventory(PACKAGE) == before
        save()
        raise


if __name__ == '__main__':
    main()
