"""Exact owned80 Bomberman finishing source and matched public export contract."""
import hashlib
import json
from pathlib import Path

from scripts.bomberman import owned_run69_v1 as O

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = 'bomberman-owned80-finishing-closed287-source-v1'
PROFILE = 'finishing_source/profile.json'
SCENE = 'finishing_source/bomberman-finishing80.blend'
BACKUP = O.BACKUP
SLOTS = ('IDLE', 'DASH', 'RUN', 'BRAKE', 'TURN', 'RUN_TURN',
         'JUMP_SQUAT', 'JUMP', 'JUMP_AERIAL', 'FALL', 'LAND')
REPLAY = ('JAB1', 'JAB2', 'JAB3', 'DASH_ATTACK', 'FTILT', 'FSMASH', 'JUMP_SQUAT',
          'JUMP', 'JUMP_AERIAL', 'FALL', 'LAND', 'NSP_GROUND', 'NSP_AIR',
          'IDLE', 'DASH', 'RUN', 'BRAKE', 'TURN', 'RUN_TURN')
SCENE_SHA = 'ac1d5c5ebab2821061d7b80bfbab2cb1212602ba2af7f4d04ee9080a5abdb4ef'
PAYLOAD_MAP_SHA = '2949051531178018569f7497eb4ad08748851305b5a58ddd26ebff28d44d5351'
PUBLIC_PROFILE_SHA = '329c863de6dd490d4defd41a3762aa2e49327715fc62b8ad467405ef1727f02e'
PUBLIC_MANIFEST_SHA = 'ddbaa73ef430e6691b5b3e587c3131285736a095d8210bf09bd64d468e9bfc1f'


def source_files(source):
    source = O.safe(source)
    out = {}
    for path in sorted(source.rglob('*')):
        O.safe(path)
        if path.is_file():
            out[path.relative_to(source).as_posix()] = path.read_bytes()
        O.need(len(out) <= 289, 'Owned80 exact source domain exceeded')
    return out


def source_payload(source):
    files = source_files(source)
    O.need(len(files) == 288+(BACKUP in files), 'Exactly required288 plus named optional backup')
    profile = json.loads(files[PROFILE])
    O.need(profile['schema'] == SCHEMA and profile['actual_source_Actions'] == 80 and
           profile['original_source_Actions'] == 69, 'Explicit owned80 role required')
    if BACKUP in files:
        O.need(O.sha(files[BACKUP]) == profile['optional_backup_SHA256'], 'Optional backup differs')
    actual = {n: O.sha(b) for n, b in files.items() if n not in (PROFILE, 'source-manifest.json', BACKUP)}
    O.need(len(actual) == 286 and O.sha(O.canonical(actual)) == PAYLOAD_MAP_SHA and
           actual == profile['required286_payload_SHA256'], 'Entire owned80 payload identity differs')
    O.need(O.sha(files[SCENE]) == profile['active_scene_sha256'] == SCENE_SHA and
           profile['active_scene'] == SCENE, 'Active owned80 scene differs')
    O.need(len(profile['complete80_Action_record_SHA256']) == 80 and
           len(profile['complete69_original_Action_record_SHA256']) == 69,
           'Complete action history required')
    O.need(tuple(profile['changed_slots']) == SLOTS and tuple(profile['replay_slots']) == REPLAY,
           'Owned80 clip inventory differs')
    for slot in REPLAY:
        O.need(O.sha(files[f'animations/{slot}.bin']) == profile['clips'][slot]['sha256'],
               'Owned80 replay packet differs: '+slot)
    O.need(sum(n.startswith('animations/') and n.endswith('.bin') for n in files) == 199,
           'Complete199 motion set required')
    announcer = profile['announcer']
    O.need(announcer['text'] == 'Bomberman!' and announcer['kind'] == 'synthetic offline Windows speech' and
           O.sha(files['sounds/announcer.aifc']) == announcer['aifc_sha256'],
           'Owned synthetic announcer source differs')
    for name, wanted in profile['routine_code_SHA256'].items():
        O.need((ROOT/name).is_file() and O.sha((ROOT/name).read_bytes()) == wanted,
               'Supported owned80 routine code differs: '+name)
    manifest = json.loads(files['source-manifest.json'])
    marker = manifest['owned_FINISH80']
    O.need(marker['schema'] == SCHEMA and marker['profile'] == PROFILE and
           marker['profile_sha256'] == O.sha(files[PROFILE]) and
           marker['actual_source_Actions'] == 80, 'Owned80 manifest join differs')
    O.need(manifest['active_source_scene'] == SCENE and manifest['blend_sha256'] == SCENE_SHA and
           all(n in files and O.sha(files[n]) == h for n, h in manifest['files'].items()),
           'Owned80 managed payload differs')
    return dict(files=files, profile=profile, manifest=manifest,
                required_core_files=288, physical_files=len(files))


def guard(source):
    checked = source_payload(source)
    O.need(O.sha(checked['files'][PROFILE]) == PUBLIC_PROFILE_SHA and
           O.sha(checked['files']['source-manifest.json']) == PUBLIC_MANIFEST_SHA,
           'Only the exact qualified owned80 source may export')
    return checked
