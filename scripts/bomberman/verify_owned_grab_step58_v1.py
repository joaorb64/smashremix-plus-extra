"""Complete58 typed audit using the existing unfiltered per-packet math."""
from scripts.bomberman import verify_captured_source56_v1 as GENERIC
from scripts.bomberman import grab_step58_roles_v1 as ROLES


def verify(folder, source_actions=None, source_blend=None):
    result = GENERIC.verify(folder, source_actions, source_blend)
    if result['own_animations'] != 58 or not set(ROLES.VARIANTS).issubset(result['own_clips']):
        raise ValueError('Actual all58 source/packed audit required')
    result['schema'] = 'bomberman-actual58-typed-source-packed-integer-audit-v1'
    result['physical_source_Actions'] = 58
    result['retained56_and_new2_all_sampled'] = True
    result['new2_native_capture_or_contact_accepted'] = False
    return result
