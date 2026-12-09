"""Generate every retained runtime role, then bind only actual A6/A7 step Files."""
from scripts.bomberman import moves_captured_tuck_v1 as RETAINED
from scripts.bomberman import grab_step58_roles_v1 as ROLES


def generate(stage, compat, profile, owned_metadata=None, grab_geometry=None):
    if owned_metadata is None or ROLES.validate_clips(owned_metadata) != 'owned_step58':
        raise ValueError('Actual complete58 metadata required')
    # The subset is a logical old-role generator argument; all58 were extracted
    # and all201 streams are emitted. No scene Action or packet is filtered out.
    RETAINED.generate(stage, compat, profile,
        {n: owned_metadata[n] for n in ROLES.OLD_SLOTS}, grab_geometry)
    path = stage/'main.asm'; path.write_bytes(ROLES.bind_main(path.read_bytes()))
