"""Private two-subject277 proposal; never present the55 scene as old275 RAW."""
import hashlib
import json
from pathlib import Path

from scripts.bomberman import hurt_audio_contract_v2 as PREDECESSOR
from scripts.bomberman.moves_lower_grab_v1 import bind_main

ROOT = Path(__file__).absolute().parents[2]
AUTHOR_SHA = '9d60c7a6188e3b9703ac9d63b8b5b6870228d69ac32e79b58e1d302aa9891bf7'
AUTHOR_HELPER = 'scripts/bomberman/study_grab_lower_reach_v6.py'
AUTHOR_HELPER_SHA = 'bf0b4a092672e69ddf31584df36679973dcc7be5d4a2331ad0fe039a8dfe4515'
SCENE_SHA = '1813f5192fe635f9472ed67410233a428f6b73ee116ac88940c211fe64908c6e'
PACKET_SHA = '2620067484e406b561d4cbcf47ede4c6051ce703aedf71221222e932e93cd434'
PACKET_HELPER = 'scripts/bomberman/export_grab_lower_packets_v5.py'
PACKET_HELPER_SHA = 'e5e97140c8142df671369a0629b2fc57e558b8b44a9e65340281f2ff9ea68b66'
VISUAL_SHA = '1a9c70916fb6497792c8ab38402d60ed0c8c99827f0e042601090cdae7362350'
SCHEMA = 'bomberman-private-original53-plus-lower55-matched277-v1'
NEW = {
    'GRAB_LOWER_REACH_STUDY_V1': (28, 'f6324681a72e367bf5acdc277c6bc7a2467d368d6afcf8a38bc332045e9276d9'),
    'GRAB_PULL_LOWER_REACH_STUDY_V1': (12, '7f8858aba80f9675d6e5762901a42291e55f3bcdbb339cf97aa3b18ebf64da3a'),
}
NEW_FILES = {'animations/' + slot + '.bin' for slot in NEW}
CHANGED = {'bomberman.blend', 'animation_sources.json', 'main.asm', 'source-manifest.json'}


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def need(ok, message):
    if not ok:
        raise ValueError(message)


def chain(value, missing=False):
    value = Path(value)
    return PREDECESSOR.chain(value if value.is_absolute() else Path.cwd() / value, missing=missing)


def encode(value):
    return (json.dumps(value, indent=2, allow_nan=False) + '\n').encode()


def proposal(predecessor, study, packets):
    """Return full277 bytes from genuine275 plus exact source/packet subjects."""
    predecessor, study, packets = map(chain, (predecessor, study, packets))
    checked = PREDECESSOR.guard_v2(predecessor)
    parent = dict(checked.source_files)
    need(len(parent) == 275, 'Actual complete275 predecessor required')
    author_path, packet_path = chain(study / 'source-lunge-study.json'), chain(packets / 'paired-packets.json')
    author_raw, packet_raw = author_path.read_bytes(), packet_path.read_bytes()
    need(sha(author_raw) == AUTHOR_SHA and sha(packet_raw) == PACKET_SHA, 'Exact actual V6/P5 receipts required')
    author, packet = json.loads(author_raw), json.loads(packet_raw)
    need(author['passed'] is True and author['source_saved'] is True
         and author['schema'] == 'bomberman-source55-lower-visible-reach-study-v6'
         and author['helpers'][AUTHOR_HELPER] == AUTHOR_HELPER_SHA, 'Actual source55 author subject differs')
    need(packet['passed'] is True and packet['schema'] == 'bomberman-private-lower-saved55-capture25-paired-packets-v5'
         and packet['author_receipt_sha256'] == AUTHOR_SHA
         and packet['source_visual_review_sha256'] == VISUAL_SHA
         and packet['helpers'][PACKET_HELPER] == PACKET_HELPER_SHA, 'Actual P5 packet subject differs')
    for value in (author, packet):
        need(not value['final_protection']['errors'] and all(value['final_protection']['checks'].values()),
             'Actual source/packet protection is incomplete')
    scene = chain(author['candidate'])
    need(scene.is_relative_to(study) and scene.name == 'bomberman-grab-lower-reach-source55.blend',
         'Explicit owned saved55 scene role differs')
    scene_raw = scene.read_bytes()
    need(sha(scene_raw) == SCENE_SHA == author['candidate_sha256'] == packet['candidate_sha256'],
         'Actual saved55 scene differs')
    need(sha(parent['bomberman.blend']) == author['source_scene_sha256']
         and sha(parent['grabs_data.asm']) == packet['required_later_R30_grabs_RAW_sha256'],
         'Actual predecessor must supply the original source53 and authenticated R30 events')
    need(sha(parent['character.bin']) == author['source276_RAW']['character.bin']
         and sha(parent['main.bin']) == author['source276_RAW']['main.bin'], 'Preserved model/Main subject differs')
    for relative, expected in ((AUTHOR_HELPER, AUTHOR_HELPER_SHA), (PACKET_HELPER, PACKET_HELPER_SHA)):
        need(sha(chain(ROOT / relative).read_bytes()) == expected, 'Frozen consumed producer differs: ' + relative)
    files = dict(parent)
    files['bomberman.blend'] = scene_raw
    animation = json.loads(parent['animation_sources.json'])
    need(len(animation['owned']) == 53 and len(animation['compatibility']) == 143, 'Actual old53/143 domain differs')
    for slot, (ticks, digest) in NEW.items():
        raw = chain(packets / 'animations' / (slot + '.bin')).read_bytes()
        meta = packet['animations'][slot]
        need(sha(raw) == digest == meta['sha256'] and meta['duration'] == ticks
             and meta['flags'] == 0x10000001 and meta['loop'] is False
             and meta['actual_pointer_entries'] == 25 and meta['decoded_frames'] == ticks + 1,
             'Actual lower packet bytes/domain differs: ' + slot)
        need(slot not in animation['owned'], 'New owned lower slot already exists')
        files['animations/' + slot + '.bin'] = raw
        animation['owned'][slot] = dict(action='BOMBERMAN_' + slot, frames=ticks + 1, ticks=ticks,
            loop=False, flags=0x10000001, bytes=len(raw), sha256=digest)
    files['animation_sources.json'] = encode(animation)
    files['main.asm'] = bind_main(parent['main.asm'])
    manifest = json.loads(parent['source-manifest.json'])
    need(len(manifest['files']) == 232 and manifest['owned_clips'] == 53, 'Actual predecessor managed domain differs')
    manifest['blend_sha256'], manifest['owned_clips'] = SCENE_SHA, 55
    for name in ('animation_sources.json', 'main.asm', *sorted(NEW_FILES)):
        manifest['files'][name] = sha(files[name])
    marker = dict(schema=SCHEMA, original53_scene_sha256=sha(parent['bomberman.blend']),
        lower55_scene_sha256=SCENE_SHA, author_receipt_sha256=AUTHOR_SHA,
        packet_receipt_sha256=PACKET_SHA, source_visual_review_sha256=VISUAL_SHA,
        original53_Action_sha256=author['original53_Action_sha256'],
        unchanged_assets_sha256=author['assets_sha256'], lower_variants=author['variants'],
        predecessor275_RAW_sha256={name: sha(raw) for name, raw in parent.items()},
        new_packet_files=sorted(NEW_FILES), last_writer_animation_only_actions=[0xA6, 0xA7],
        unchanged_event_flags=0x10000001, original_R30_events_sha256=sha(parent['grabs_data.asm']),
        physics_audio_profiles_are_preserved_predecessor_roles=True,
        public_self_contained_readset_qualified=False, native_qualification=None)
    need('owned_lower_grab_source' not in manifest, 'Unexpected pre-existing source55 marker')
    manifest['owned_lower_grab_source'] = marker
    files['source-manifest.json'] = encode(manifest)
    need(len(files) == 277 and len(manifest['files']) == 234
         and set(files) == set(parent) | NEW_FILES, 'Exact full277/managed234 source domain required')
    need({name for name in parent if files[name] != parent[name]} == CHANGED,
         'Only four old source/binding/metadata paths may change')
    need(all(files[name] == raw for name, raw in parent.items() if name.startswith('animations/')),
         'All original196 packet bytes must remain exact')
    return dict(files=files, predecessor_files=parent, marker=marker,
        consumed={str(author_path): sha(author_raw), str(packet_path): sha(packet_raw), str(scene): SCENE_SHA,
                  **{str(chain(packets / name)): sha(files[name]) for name in NEW_FILES}})


def guard(source, predecessor, study, packets):
    checked = proposal(predecessor, study, packets)
    actual = PREDECESSOR.snapshot(chain(source), 277)
    need(len(actual) == 277 and actual == checked['files'], 'Actual full proposed277 differs from the exact two-subject derivation')
    return checked


def materialize(files, destination):
    destination = chain(destination, True)
    need(not destination.exists() and destination.is_relative_to(ROOT / 'artifacts/bomberman'),
         'Fresh private own artifact destination required')
    destination.mkdir(parents=True, exist_ok=False)
    for name, raw in files.items():
        target = destination.joinpath(*PREDECESSOR.relative(name))
        chain(target.parent, True)
        target.parent.mkdir(parents=True, exist_ok=True)
        chain(target.parent)
        with target.open('xb') as stream:
            stream.write(raw)
    need(PREDECESSOR.snapshot(destination, 277) == files, 'Materialized full source view differs')
    return destination
