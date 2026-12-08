"""Actual56 roles: retained55 plus one explicitly mapped victim capture take."""
from scripts.bomberman import lower_grab_source_contract_v1 as LOWER

SCHEMA = 'bomberman-original55-plus-captured-torso-tuck56-roles-v1'
ACTION = 'BOMBERMAN_CAPTURE_TORSO90_NECK15_V1'
SLOT = 'CAPTURE_TORSO90_NECK15_V1'
FILE_STEM = 'ZZ_CAPTURE_TORSO_TUCK_V1'
FLAGS = 0x80000001
RETAINED = LOWER.OLD_SLOTS | set(LOWER.VARIANTS)


def source_slot(action):
    return SLOT if action.name == ACTION else action['bomberman_native_slot']


def action_metadata(slot, action, frames):
    if slot != SLOT:
        return LOWER.action_metadata(slot, action, frames)
    if (action.name != ACTION or type(frames) is not int or frames != 4
            or action.get('n64_flags') != '80000001' or action.get('n64_loop') is not False
            or type(action.get('bomberman_ticks')) is not int or action['bomberman_ticks'] != 3
            or action.get('bomberman_source_role') != 'victim_capture'
            or action.get('bomberman_private_torso_tuck_study') is not True
            or [(m.name, int(m.frame)) for m in action.pose_markers]
                != [('native_capture_begin', 0), ('retained_CaptureWait_pose', 3)]):
        raise ValueError('Actual captured Action/clock/flags/markers differ')
    return dict(action=ACTION, frames=4, ticks=3, loop=False, flags=FLAGS,
        packet_file=FILE_STEM+'.bin', source_role='captured-victim171-only',
        native_status=171, private_parameter_lookup_required=True,
        descriptorless_CaptureWait_status=172, old150_and_Egg177_preserved=True)


def validate_clips(clips):
    if set(clips) != RETAINED | {SLOT}:
        raise ValueError('Exactly all retained55 and the actual captured take required')
    # A logical retained-role check, never a physical55/oldproducer claim.
    if LOWER.validate_clips({n: clips[n] for n in RETAINED}) != 'lower_grabs55':
        raise ValueError('Retained55 roles differ')
    row = clips[SLOT]
    if (row['action'] != ACTION or row['frames'] != 4 or row['ticks'] != 3
            or row['loop'] is not False or row['flags'] != FLAGS
            or row['packet_file'] != FILE_STEM+'.bin'
            or row['native_status'] != 171 or row['source_role'] != 'captured-victim171-only'
            or row['private_parameter_lookup_required'] is not True
            or row['descriptorless_CaptureWait_status'] != 172
            or row['old150_and_Egg177_preserved'] is not True):
        raise ValueError('Extracted captured56 role differs')
    return 'captured_tuck56'
