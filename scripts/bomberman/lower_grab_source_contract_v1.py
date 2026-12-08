"""Strict actual55-source schema; frozen retained53 roles remain independently checked."""
from scripts.bomberman import source_contract_v2 as RETAINED

SCHEMA = 'bomberman-original53-plus-two-lower-grab-variants-v1'
VARIANTS = {
    'GRAB_LOWER_REACH_STUDY_V1': ('GRAB_NATIVE_V1', 28, 0xA6),
    'GRAB_PULL_LOWER_REACH_STUDY_V1': ('GRAB_PULL_NATIVE_V1', 12, 0xA7),
}
OLD_SLOTS = set(RETAINED.LEGACY) | set(RETAINED.TAKES)
FLAGS = 0x10000001


def action_metadata(slot, action, frames):
    if slot not in VARIANTS:
        return RETAINED.action_metadata(slot, action, frames)
    parent, ticks, native_action = VARIANTS[slot]
    if (action.name != 'BOMBERMAN_' + slot
            or RETAINED.exact_int(action['bomberman_ticks'], 'lower ticks') != ticks
            or RETAINED.exact_int(frames, 'lower sampled frames') != ticks + 1
            or RETAINED.source_loop(action['bomberman_loop']) is not False
            or RETAINED.source_flags(action.get('n64_flags')) != FLAGS
            or action['bomberman_native_slot'] != slot):
        raise ValueError('Actual lower-source Action/clock/flags/role differs: ' + slot)
    # V6 copies the original parent markers; their event clocks are unchanged.
    RETAINED.validate_markers(parent, [(m.name, m.frame) for m in action.pose_markers])
    return dict(frames=ticks + 1, ticks=ticks, loop=False, action=action.name, flags=FLAGS,
                native_action=native_action, descriptorless_reference=False,
                derived_parent=parent, source_role='new-lower-grab-variant')


def validate_clips(clips):
    if set(clips) != OLD_SLOTS | set(VARIANTS):
        raise ValueError('Exactly all retained53 plus the two declared lower-source variants required')
    # This validates old role semantics, not a claim that the physical scene is53.
    if RETAINED.validate_clips({name: clips[name] for name in OLD_SLOTS}) != 'grabs53':
        raise ValueError('The retained53 role contract differs')
    for slot, (parent, ticks, native_action) in VARIANTS.items():
        row = clips[slot]
        for field in ('frames', 'ticks', 'flags', 'native_action'):
            RETAINED.exact_int(row[field], 'lower host ' + field)
        if (row['frames'] != ticks + 1 or row['ticks'] != ticks or row['flags'] != FLAGS
                or type(row['loop']) is not bool or row['loop'] is not False
                or row['action'] != 'BOMBERMAN_' + slot or row['native_action'] != native_action
                or row.get('descriptorless_reference') is not False
                or row.get('derived_parent') != parent
                or row.get('source_role') != 'new-lower-grab-variant'):
            raise ValueError('Extracted lower-source role differs: ' + slot)
    return 'lower_grabs55'
