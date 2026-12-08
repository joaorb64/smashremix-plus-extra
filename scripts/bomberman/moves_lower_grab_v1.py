"""Generate the retained runtime then replace only the last A6/A7 animation aliases."""
from scripts.bomberman import moves_v3 as RETAINED
from scripts.bomberman.lower_grab_source_contract_v1 import OLD_SLOTS, validate_clips

BINDINGS = (
    ('0xA6', 'GRAB_NATIVE_V1', 'GRAB_LOWER_REACH_STUDY_V1', 'grab_native_v1'),
    ('0xA7', 'GRAB_PULL_NATIVE_V1', 'GRAB_PULL_LOWER_REACH_STUDY_V1', 'grab_pull_native_v1'),
)


def bind_main(raw):
    result = bytes(raw)
    for action, old, new, event in BINDINGS:
        before = (f'Character.edit_action_parameters(BOMBERMAN,{action},File.BOMBERMAN_ANIM_{old},'
                  f'BombermanGrabsData.{event},0x10000001)').encode()
        after = before.replace(('File.BOMBERMAN_ANIM_' + old).encode(),
                               ('File.BOMBERMAN_ANIM_' + new).encode(), 1)
        if result.count(before) != 1 or after in result:
            raise ValueError('Exact unique retained A6/A7 last-writer alias required')
        result = result.replace(before, after, 1)
    return result


def generate(stage, compat, profile, owned_metadata=None, grab_geometry=None):
    if owned_metadata is None or validate_clips(owned_metadata) != 'lower_grabs55':
        raise ValueError('Actual complete55-source metadata required')
    # All55 are extracted and emitted. Only the old generator's role-validation
    # argument is its retained53 set; this does not filter any scene/packet.
    retained = {name: owned_metadata[name] for name in OLD_SLOTS}
    RETAINED.generate(stage, compat, profile, retained, grab_geometry)
    path = stage / 'main.asm'
    path.write_bytes(bind_main(path.read_bytes()))
