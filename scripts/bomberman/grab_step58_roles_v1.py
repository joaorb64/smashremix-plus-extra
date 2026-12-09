"""Actual58 roles: all retained56 and two unbound leading-foot variants.

Logical retained-role validation never filters an Action out of extraction.
The private producer emits all201 streams, retaining the old199 byte-for-byte.
"""
from scripts.bomberman import captured_tuck_source_contract_v1 as RETAINED

SCHEMA = 'bomberman-owned56-plus-two-leading-foot-grab58-roles-v1'
ACTION, SLOT, FILE_STEM = RETAINED.ACTION, RETAINED.SLOT, RETAINED.FILE_STEM
FLAGS = 0x10000001
VARIANTS = {
    'GRAB_STEP_RESEARCH_V1': ('GRAB_LOWER_REACH_STUDY_V1', 'GRAB_NATIVE_V1', 28, 0xA6),
    'GRAB_PULL_STEP_RESEARCH_V1': ('GRAB_PULL_LOWER_REACH_STUDY_V1', 'GRAB_PULL_NATIVE_V1', 12, 0xA7),
}
NEW_ACTIONS = tuple('BOMBERMAN_' + n for n in VARIANTS)
FILES = {'GRAB_STEP_RESEARCH_V1': 'ZZ_STEP_GRAB_V1.bin',
    'GRAB_PULL_STEP_RESEARCH_V1': 'ZZ_STEP_GRAB_PULL_V1.bin'}
OLD_SLOTS = RETAINED.RETAINED | {SLOT}


def source_slot(action):
    return RETAINED.source_slot(action)


def action_metadata(slot, action, frames):
    if slot not in VARIANTS:
        return RETAINED.action_metadata(slot, action, frames)
    parent, marker_parent, ticks, native_action = VARIANTS[slot]
    old = RETAINED.LOWER.RETAINED
    if (action.name != 'BOMBERMAN_' + slot
            or old.exact_int(action['bomberman_ticks'], 'step ticks') != ticks
            or old.exact_int(frames, 'step frames') != ticks + 1
            or old.source_loop(action['bomberman_loop']) is not False
            or old.source_flags(action.get('n64_flags')) != FLAGS
            or action['bomberman_native_slot'] != slot
            or action.get('bomberman_unbound_owned56_step_study') is not True):
        raise ValueError('Actual leading-foot Action/clock/flags/role differs: ' + slot)
    old.validate_markers(marker_parent, [(m.name, m.frame) for m in action.pose_markers])
    return dict(action=action.name, frames=ticks + 1, ticks=ticks, loop=False,
        flags=FLAGS, native_action=native_action, derived_parent=parent,
        packet_file=FILES[slot], source_role='private-leading-foot-grab-research',
        native_capture_or_contact_accepted=False)


def validate_clips(clips):
    if set(clips) != OLD_SLOTS | set(VARIANTS):
        raise ValueError('Exactly all retained56 plus the two step Actions required')
    # All58 remain in the scene, samples and output. This is a role subset only.
    if RETAINED.validate_clips({n: clips[n] for n in OLD_SLOTS}) != 'captured_tuck56':
        raise ValueError('Retained56 role semantics changed')
    for slot, (parent, _marker, ticks, native_action) in VARIANTS.items():
        row = clips[slot]
        if (row['action'] != 'BOMBERMAN_' + slot or type(row['frames']) is not int
                or row['frames'] != ticks + 1 or type(row['ticks']) is not int
                or row['ticks'] != ticks or row['loop'] is not False
                or type(row['flags']) is not int or row['flags'] != FLAGS
                or row['native_action'] != native_action or row['derived_parent'] != parent
                or row['packet_file'] != FILES[slot]
                or row['source_role'] != 'private-leading-foot-grab-research'
                or row['native_capture_or_contact_accepted'] is not False):
            raise ValueError('Extracted leading-foot role differs: ' + slot)
    return 'owned_step58'


def filename(slot):
    return FILE_STEM + '.bin' if slot == SLOT else FILES.get(slot, slot + '.bin')


def bind_main(raw):
    result = bytes(raw)
    for slot, (parent, _marker, _ticks, action) in VARIANTS.items():
        event = 'grab_native_v1' if action == 0xA6 else 'grab_pull_native_v1'
        before = (f'Character.edit_action_parameters(BOMBERMAN,0x{action:X},'
            f'File.BOMBERMAN_ANIM_{parent},BombermanGrabsData.{event},0x10000001)').encode()
        after = before.replace(('File.BOMBERMAN_ANIM_' + parent).encode(),
            ('File.BOMBERMAN_ANIM_' + FILES[slot][:-4]).encode(), 1)
        if result.count(before) != 1 or after in result:
            raise ValueError('Exact current A6/A7 last-writer alias required')
        result = result.replace(before, after, 1)
    return result
