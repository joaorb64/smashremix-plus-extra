"""Captured Remix 0x38 landing-FGM device boundary, not audio emulation.

The native SFX/Japan/Sonic hooks execute. Only their measured non-Sonic
original73 submission is serviced; no other caller/resource receives a result.
"""
from scripts.rodman.kit_native_fixture import O, FP, remember_fault
from scripts.rodman.kit_compiled_fixture import MOTION
from scripts.rodman import crouch_contract as C

WORD_WITNESS = '15968b532a35476af6ffc284129e604eedfe5440da2d048a594319714aac6a14'
MOTION_SHA256 = '38a29fd8db206e674c68c1ce1cf122703d185b6d6b67a10d264926d4d2534fda'
DEVICE, EVENT, COMMAND, RESOURCE = 0x800269C0, 0x23C, 0x38000049, 73


def route_contract(player):
    labels = player.labels
    names = ('SFXReplace.sfx_replace', 'Japan.japanese_sfx_',
             'Sonic.classic_fgm_patch_1_', 'Sonic.classic_fgm_patch_1_._end',
             'Sonic.classic_fgm_patch_1_._return')
    if any(name not in labels for name in names):
        raise ValueError('Actual captured Remix FGM route symbols required')
    start, end, back = (labels[name] for name in names[2:])
    jump = lambda address, link=False: (0x0C000000 if link else 0x08000000) | ((address >> 2) & 0x3FFFFFF)
    expected = {0x800DF854: 0x8E0D0004, 0x800DF858: 0x8E030004,
                0x800DF85C: 0x3C0103FF, 0x800DF860: 0x3421FFFF,
                0x800DF864: jump(labels[names[0]], True), 0x800DF868: 0,
                0x800DF86C: jump(labels[names[1]], True), 0x800DF870: 0xAE0F0004,
                0x800DF874: jump(start), 0x800DF878: 0x3084FFFF,
                0x800DF87C: 0x10000286, start + 4: 0x8E2D0008,
                start + 12: 0, end: 0x0C009A70, end + 4: 0,
                end + 8: jump(back), end + 12: 0}
    first, branch = player.rom.word(start), player.rom.word(start + 8)
    displacement = branch & 0xFFFF
    if displacement & 0x8000:
        displacement -= 0x10000
    if (back != 0x800DF87C or start & 3 or end & 3 or end <= start or
            first >> 16 != 0x340E or branch >> 16 != 0x15CD or
            start + 12 + displacement * 4 != end or player.own_id == first & 0xFFFF or
            any(player.rom.word(pc) != word for pc, word in expected.items())):
        raise ValueError('Actual guarded non-Sonic original FGM route changed')
    return dict(actual_caller=end, actual_hook_start=start, actual_return=back,
                actual_Sonic_id=first & 0xFFFF,
                actual_native_route_words={hex(pc): hex(word) for pc, word in expected.items()})


def native_callsite(player):
    return route_contract(player)['actual_caller']


def validate_submission(player, row):
    route = route_contract(player)
    landing = [r for r in player.rows.values() if r['slot'] == 'LANDING_SPECIAL']
    if (len(landing) != 1 or landing[0]['action'] != 0x3B or landing[0]['event'] != EVENT or
            landing[0]['flags'] != 1 or C.digest(player.motion) != MOTION_SHA256 or
            int.from_bytes(player.motion[EVENT:EVENT + 4], 'big') != COMMAND):
        raise ValueError('Actual original landing motion/binding differs')
    if (row['caller'] != route['actual_caller'] or row['resource'] != RESOURCE or
            row['command_pointer'] != MOTION + EVENT or row['source_command'] != COMMAND or
            row['advanced_script_pointer'] != row['command_pointer'] + 4 or
            row['actual_owner'] != O or row['actual_FP'] != FP or row['actual_hook_player'] != FP or
            row['actual_character_id'] != player.own_id or row['actual_slot'] != 'LANDING_SPECIAL'):
        raise ValueError('Undeclared actual Remix FGM caller/resource/script/owner')
    return route


def install(player, c):
    if DEVICE in c.traps:
        raise ValueError('Refuse an existing broad audio service')
    c.original_AV_device_calls = []

    def audio(state):
        record = None
        try:
            pointer = state.r[3]
            record = dict(caller=state.r[31] - 8, resource=state.r[4], command_pointer=pointer,
                          source_command=state.read(pointer), advanced_script_pointer=state.read(state.r[16] + 4),
                          actual_owner=state.read(FP + 4), actual_FP=state.read(O + 0x84),
                          actual_hook_player=state.r[17], actual_character_id=state.read(FP + 8),
                          actual_slot=state.current['slot'], actual_native_clock=state.float_at(O + 0x78),
                          device_result_handle=0, only_declared_audio_device_result_supplied=True)
            state.original_AV_device_calls.append(record)
            record['actual_remix_route'] = validate_submission(player, record)
            record['accepted_exact_original_submission'] = True
            state.r[2] = 0  # Declared no audio-device handle; native command-loop return executes.
        except BaseException:
            remember_fault(state, 'actual Remix original FGM73 submission before register restoration')
            if record is not None:
                state.actual_fault_context['actual_AV_submission'] = dict(record)
            raise

    if audio.__code__.co_freevars != ('player',):
        raise ValueError('AV callback may capture immutable player only')
    c.traps[DEVICE] = audio
