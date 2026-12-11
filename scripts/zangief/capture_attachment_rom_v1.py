"""Typed one-word permission for the matched full-roster source candidate.

This does not qualify native execution. It proves the exact HOLD descriptor
delta so a whole-ROM comparison can account for it without a broad allowance.
"""
import struct


def need(condition, message):
    if not condition:
        raise ValueError(message)


def verified_hold_word(reference, reference_labels, candidate, candidate_labels):
    label = 'Character.ZANGIEF_character_struct'
    old_ft, new_ft = reference_labels[label], candidate_labels[label]
    old_kind, new_kind = reference.fighter_id(old_ft), candidate.fighter_id(new_ft)
    need(old_kind == new_kind, 'Full-roster Zangief identity changed')
    old_row = reference_labels['Character.ZANGIEF_action_array'] + (0xEF - 0xDC) * 20
    new_row = candidate_labels['Character.ZANGIEF_action_array'] + (0xEF - 0xDC) * 20
    a = list(struct.unpack('>5I', reference.block(old_row, 20)))
    b = list(struct.unpack('>5I', candidate.block(new_row, 20)))
    need(a == b and a[0] >> 22 == 214, 'HOLD motion or any native callback changed')
    old_count, new_count = reference.word(old_ft + 0x6C), candidate.word(new_ft + 0x6C)
    need(214 < old_count == new_count <= 512, 'HOLD motion descriptor extent changed')
    old_array, new_array = reference.word(old_ft + 0x64), candidate.word(new_ft + 0x64)
    need(old_array and new_array, 'Native Zangief parameter array missing')
    for motion in range(old_count):
        previous = list(struct.unpack('>3I', reference.block(old_array + motion * 12, 12)))
        current = list(struct.unpack('>3I', candidate.block(new_array + motion * 12, 12)))
        if motion == 214:
            need(previous[:2] == current[:2] and previous[0] != 0
                 and previous[2] == 1 and current[2] == 0x10000001,
                 'Only the existing HOLD attachment flag may change')
        else:
            need(previous == current, 'Another Zangief motion descriptor changed: ' + str(motion))
    old_address, new_address = old_array + 214 * 12 + 8, new_array + 214 * 12 + 8
    old_offset, new_offset = reference.offset(old_address), candidate.offset(new_address)
    need(old_address == new_address and old_offset == new_offset
         and 0x101000 <= new_offset < 0x4000000,
         'Flag delta must occupy its same initialized high-data word, outside CRC input and appended Files')
    return dict(schema='zangief-exact-HOLD214-attachment-flag-ROM-word-v1', passed=True,
        kind=new_kind, status=0xEF, motion=214, address=new_address, ROM_offset=new_offset,
        before=1, after=0x10000001, all_other_Zangief_motion_descriptors_and_HOLD_callbacks_exact=True,
        native_execution_cleanup_or_manual_accepted=False)


def comparison_bytes(candidate, word_proof):
    """Return a copy for comparison; never modifies the candidate or ROM file."""
    need(word_proof['schema'] == 'zangief-exact-HOLD214-attachment-flag-ROM-word-v1'
         and word_proof['passed'] and word_proof['before'] == 1
         and word_proof['after'] == 0x10000001, 'Exact typed HOLD proof required')
    offset = word_proof['ROM_offset']
    need(struct.unpack_from('>I', candidate.data, offset)[0] == word_proof['after'],
         'Candidate changed after typed HOLD proof')
    data = bytearray(candidate.data)
    struct.pack_into('>I', data, offset, word_proof['before'])
    return bytes(data)
