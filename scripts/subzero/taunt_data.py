"""Original quiet closed-fist challenge; measured native60, no new mechanic."""
ACTION = 'SUBZERO_TAUNT_COLD_CHALLENGE'
DURATION, RETURN = 60, 54
MARKERS = {'START': 0, 'COLD_FOCUS': 12, 'CHALLENGE': 24,
           'DRAW_BACK': 38, 'NEUTRAL': RETURN, 'NATIVE_FLAG': DURATION}
BASELINE_SOURCE = '28695a28097e0a8d02bbe5be484aa363102e3799e36f2fe947542566f68d8efc'
BASELINE_MANIFEST = 'c86a6704f1ee6843f7ae7f5a6f7686ea04571a20fc826cd9d70d7e62558d1fce'
SOURCE = '5ea88e156986c0d3226640086a84a15c0ec30783f058b0fd99b0884608fbf1fd'
NATIVE = '91afaab2da4059744be098f374071873b8465d8ac1dac3c6d24434dc85452dc4'
WORDS = (0xBC000003, 0x0800003C, 0x58000001, 0)


def binding():
    return dict(action=ACTION, loop=False, native_actions=[0xBD], native_flags=1,
                native_roles=list(range(4, 29)), native_duration=DURATION,
                original_quiet_acting=True, no_recording_or_new_ice_effect=True)
