"""Stage the reviewed owned80 scene, packets, bomb and source manifests together."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.bomberman import owned_finishing80_v1 as F


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--source-package', type=Path, required=True)
    parser.add_argument('--study', type=Path, required=True)
    parser.add_argument('--bomb-resource', type=Path, required=True)
    parser.add_argument('--announcer-report', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError('Fresh owned80 stage required')
    source = args.source_package.resolve()
    study_report = json.loads((args.study/'source.json').read_bytes())
    if not study_report['passed'] or study_report['actual_Actions'] != 80:
        raise ValueError('Qualified owned80 source study required')
    scene = args.study/'bomberman-finishing80.blend'
    if F.O.sha(scene.read_bytes()) != study_report['scene_sha256'] or study_report['scene_sha256'] != F.SCENE_SHA:
        raise ValueError('Owned80 study scene identity differs')
    shutil.copytree(source, args.output)
    target_scene = args.output/F.SCENE
    target_scene.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(scene, target_scene)
    for slot in F.SLOTS:
        raw = (args.study/'animations'/f'{slot}.bin').read_bytes()
        meta = study_report['clips'][slot]
        if F.O.sha(raw) != meta['sha256']:
            raise ValueError('Study packet differs: '+slot)
        (args.output/'animations'/f'{slot}.bin').write_bytes(raw)
    sources = json.loads((args.output/'animation_sources.json').read_bytes())
    for slot in F.SLOTS:
        row = {k: v for k, v in study_report['clips'][slot].items() if k != 'source_SHA256'}
        sources['owned'][slot] = row
    (args.output/'animation_sources.json').write_bytes(F.O.encoded(sources))
    parent = json.loads((args.output/F.O.PROFILE).read_bytes())
    clips = {slot: sources['owned'][slot] for slot in F.REPLAY}
    code_names = [
        'scripts/bomberman/author_finishing80_v1.py',
        'scripts/bomberman/extract_owned_finishing80_v1.py',
        'scripts/bomberman/export_owned_finishing80_v1.py',
        'scripts/bomberman/runtime/hero_fireball_v9.py',
        'scripts/bomberman/compatibility.py',
        'scripts/bomberman/prepare_owned_export_support_v1.py',
        'scripts/bomberman/qualify_owned_export_support_v2.py',
        'scripts/ssb64_model/blend_gamespace.py',
        'scripts/ssb64_model/model_files.py',
        'scripts/ssb64_model/jointanim.py',
        'scripts/ssb64_model/figatree.py']
    profile = dict(schema=F.SCHEMA, actual_source_Actions=80, original_source_Actions=69,
        active_scene=F.SCENE, active_scene_sha256=F.O.sha(target_scene.read_bytes()),
        asset_sha256=study_report['asset_sha256'], reference_gltf_SHA256=parent['reference_gltf_SHA256'],
        parent_control_profile=parent['parent_control_profile'],
        changed_slots=F.SLOTS, replay_slots=F.REPLAY, clips=clips,
        complete69_original_Action_record_SHA256=study_report['original_Actions'],
        complete80_Action_record_SHA256=study_report['complete80_Action_record_SHA256'],
        optional_backup=F.BACKUP,
        optional_backup_SHA256=F.O.sha((args.output/F.BACKUP).read_bytes()) if (args.output/F.BACKUP).exists() else None,
        routine_code_SHA256={name: F.O.sha((ROOT/name).read_bytes()) for name in code_names},
        bomb_visible_diameter_multiplier=2, bomb_radius=60, bomb_contact_radius=96,
        source_media_native_or_gameplay_acceptance=False)
    announcer = json.loads(args.announcer_report.read_bytes())
    if F.O.sha((args.output/'sounds/announcer.aifc').read_bytes()) != announcer['aifc_sha256']:
        raise ValueError('Announcer AIFC differs from its source report')
    profile['announcer'] = announcer
    profile_path = args.output/F.PROFILE
    files = F.source_files(args.output)
    actual = {n: F.O.sha(b) for n, b in files.items() if n not in (F.PROFILE, 'source-manifest.json', F.BACKUP)}
    if len(actual) != 286:
        raise ValueError('Owned80 stage inventory differs')
    profile['required286_payload_SHA256'] = actual
    profile_path.write_bytes(F.O.encoded(profile))
    manifest = json.loads((args.output/'source-manifest.json').read_bytes())
    bomb_resource = json.loads(args.bomb_resource.read_bytes())
    bomb_raw = (args.output/'bomb.bin').read_bytes()
    if F.O.sha(bomb_raw) != bomb_resource['sha256'] or bomb_resource['radius'] != 60:
        raise ValueError('Doubled-bomb resource is not installed in the stage')
    manifest['active_source_scene'] = F.SCENE
    manifest['blend_sha256'] = profile['active_scene_sha256']
    manifest['bomb']['sha256'] = bomb_resource['sha256']
    manifest['bomb']['radius'] = 60
    manifest['bomb']['playtest_map_bounds'] = [210, -106, -106, 106]
    fireball = {k: v for k, v in bomb_resource.items() if k != 'historical_parent_R7_resource'}
    fireball['active_damage_radius'] = 275
    fireball['instance_blast_scale'] = 1.25
    manifest['bomb']['owned_Hero_fireball'] = fireball
    for name in set(manifest['files']) | {F.PROFILE, F.SCENE}:
        if (args.output/name).is_file():
            manifest['files'][name] = F.O.sha((args.output/name).read_bytes())
    manifest['owned_FINISH80'] = dict(schema=F.SCHEMA, profile=F.PROFILE,
        profile_sha256=F.O.sha(profile_path.read_bytes()), active_source_scene=F.SCENE,
        actual_source_Actions=80, changed_bound_clips=11,
        GPU_or_gameplay_accepted=False)
    (args.output/'source-manifest.json').write_bytes(F.O.encoded(manifest))
    actual_after = {n: F.O.sha(b) for n, b in F.source_files(args.output).items()
        if n not in (F.PROFILE, 'source-manifest.json', F.BACKUP)}
    payload_sha = F.O.sha(F.O.canonical(actual_after))
    result = dict(stage=str(args.output), required_files=len(F.source_files(args.output)),
        payload_map_sha256=payload_sha, profile_sha256=F.O.sha(profile_path.read_bytes()),
        manifest_sha256=F.O.sha((args.output/'source-manifest.json').read_bytes()),
        scene_sha256=profile['active_scene_sha256'])
    print(json.dumps(result, indent=2), flush=True)


if __name__ == '__main__':
    main()
