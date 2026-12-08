"""Retain generated55 runtime then add existing-API captured171 isolation."""
from scripts.bomberman import moves_lower_grab_v1 as LOWER
from scripts.bomberman import capture_alignment_source_v1 as ALIGN
from scripts.bomberman import captured_tuck_source_contract_v1 as ROLES
from scripts.bomberman import captured_tuck_matched_contract_v1 as OWN


def generate(stage, compat, profile, owned_metadata=None, grab_geometry=None):
    if owned_metadata is None or ROLES.validate_clips(owned_metadata) != 'captured_tuck56':
        raise ValueError('Actual complete56 roles required')
    # Only the retained generator's validation argument is its logical55 set;
    # all56 source Actions and all199 packets remain in extraction/output.
    LOWER.generate(stage, compat, profile, {n: owned_metadata[n] for n in ROLES.RETAINED}, grab_geometry)
    path = stage/'main.asm'
    path.write_bytes(OWN.bind_main(ALIGN.rewrite_main(path.read_bytes())))
