"""Additive Achilles quiet Idle/Taunt bindings; original41 remain exact."""
import base64
import hashlib
import json
from pathlib import Path

from scripts.blitz_humanoid.animation import decode_tracks
from scripts.achilles.identity_data import IDENTITY

SOURCE = 'ac8b66db2a749dcc018a038fb29b869d4456e95d49602a503f05e82c266aae9c'
BASELINE83 = '363f5bed9fa67ddb21cff4986f932118dc60314ff4e5eb73086d893654f37521'
BASELINE_MAIN_ASM = '43fa9412fb474f77c93e29522610e8dd92dfb55500828e6af2dfb19e645b08d2'
BASELINE_MAIN_BIN = '7b5fbc1e72d8159ad78e0bfdb59aacb35d7af7ab872331b17f99ee475a6490ac'
REVIEW = '23e21d956e2b5c17ae130fb63717285c5bdc9b7ebe52413359bf375ef489f57f'
AUDIT722 = 'ab6dc6bc180639be9b7c2b7ffaf06a70d065fd3ad980aa1e73feea059c954902'
CLIPS = dict(IDLE='55a66250bd7a31a101ed186c605920f3235509bf1873e17789ac0b213439e822',
             TAUNT='a5402ab0d5d60cc74968202d70690836f2017c898ebb1f128ac4f90209ff7dff')
ALLOWED_OLD_CHANGES = {'achilles.blend', 'main.asm', 'source-manifest.json', 'animation_sources.json'}
INCLUDE = b'include "./AchillesIdentity.asm"\n'
BINDINGS = b'''// Original quiet guard/salute. Preserve inherited native callbacks and flags0.
scope AchillesIdentity {
    OS.align(4)
    quiet:; dw 0 // Native END only: no FGM, effect, hitbox or reflector command.
}
Character.edit_action_parameters(ACHILLES, Action.Idle, File.ACHILLES_ANIM_IDLE, AchillesIdentity.quiet, 0)
Character.edit_action_parameters(ACHILLES, Action.Taunt, File.ACHILLES_ANIM_TAUNT, AchillesIdentity.quiet, 0)
'''


def sha(data):
    return hashlib.sha256(data).hexdigest()


def dictionary_sha(values):
    return sha(json.dumps(values, sort_keys=True, separators=(',', ':')).encode())


def main_asm(original):
    if sha(original) != BASELINE_MAIN_ASM:
        raise ValueError('Exact historic main.asm required before additive identity include')
    newline = b'\r\n' if b'\r\n' in original else b'\n'
    anchor = b'include "./AchillesGrabs.asm"' + newline
    if original.count(anchor) != 1 or b'AchillesIdentity.asm' in original:
        raise ValueError('Original binding anchor changed')
    return original.replace(anchor, anchor + INCLUDE.replace(b'\n',newline))


def check_record(record):
    if (record['original83_RAW_sha256'] != BASELINE83 or
            dictionary_sha(record['original83_RAW']) != BASELINE83 or len(record['original83_RAW']) != 83 or
            record['review_sha256'] != REVIEW or record['audit722_sha256'] != AUDIT722 or
            record['candidate_sha256'] != SOURCE or record['identity_animation_sha256'] != CLIPS):
        raise ValueError('Fixed original83/source/review/audit/clip provenance changed')
    original = base64.b64decode(record['original_main_asm_base64'], validate=True)
    main_asm(original)
    return original


def validate_stage(stage, manifest, package):
    stage, package = Path(stage), Path(package)
    record = manifest['quiet_identity']
    original_main = check_record(record)
    if not manifest.get('own_quiet_identity') or manifest['blend_sha256'] != SOURCE:
        raise ValueError('Matched reviewed identity source flag required')
    if sha((stage/'achilles.blend').read_bytes()) != SOURCE:
        raise ValueError('Actual reviewed saved source differs')
    if (stage/'main.asm').read_bytes() != main_asm(original_main) or (stage/'AchillesIdentity.asm').read_bytes() != BINDINGS:
        raise ValueError('Only the two reviewed quiet actual action bindings are permitted')
    old_clips = {n[11:-4]:h for n,h in record['original83_RAW'].items() if n.startswith('animations/')}
    if len(old_clips) != 41 or set(manifest['animations']) != set(old_clips) | set(IDENTITY):
        raise ValueError('Complete original41 plus two new identity resources required')
    for name, digest in record['original83_RAW'].items():
        if name in ALLOWED_OLD_CHANGES:
            continue
        path = stage/name if (stage/name).is_file() else package/name
        if sha(path.read_bytes()) != digest:
            raise ValueError('Protected historic83 file changed: '+name)
    if sha((stage/'main.bin').read_bytes()) != BASELINE_MAIN_BIN:
        raise ValueError('Quiet identity layer must keep every native attribute/Main byte')
    decoded = {}
    for slot, spec in IDENTITY.items():
        data = (stage/'animations'/(slot+'.bin')).read_bytes()
        clip = manifest['animations'][slot]
        if sha(data) != CLIPS[slot] or clip['action'] != 'ACHILLES_'+slot or clip['markers'] != []:
            raise ValueError('Actual reviewed quiet source clip/marker changed')
        report = clip['report']
        if (report['duration_ticks'], report['loop'], report['source_fps'], report['retimed']) != (spec['duration'],spec['loop'],60.,False):
            raise ValueError('Keep full authored120-loop/finite60 at native60Hz')
        tracks = decode_tracks(data,26)
        if any(t.duration != spec['duration'] or t.loop != spec['loop'] for t in tracks.values()):
            raise ValueError('Actual native duration/terminal instruction changed')
        decoded[slot] = tracks
    if any(decoded['IDLE'][j].initial != decoded['IDLE'][j].final or
           decoded['IDLE'][j].initial != decoded['TAUNT'][j].initial or
           decoded['IDLE'][j].initial != decoded['TAUNT'][j].final for j in range(26)):
        raise ValueError('Actual packed Idle loop and Taunt guard join changed')
    return record
