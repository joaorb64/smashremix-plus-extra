"""Read the actual flags1 donor's inner DL state header, never its pair data."""
import hashlib
import struct

import import_fighter as IF
import model_files as MF
from scripts.dragonite import native_model_data_v1 as D

PROLOGUE_HEX = ('e700000000000000db0a0000ffffff00db0a0004ffffff00'
    'db0a00184c4c4c00db0a001c4c4c4c00d9ffffff00020000'
    'e700000000000000fc327e05ff17fdff')


def actual_prologue(native):
    common = native.ptr_main(native.attr+MF.A_COMMONPARTS)
    D.need(common is not None and common[0] == 'main' and
        all(native.main[common[1]+16*d+12]&15 == 1 for d in (0,1)),
        'Actual donor high/low COMMON flags1 pair contract required')
    selected = next(j for j in native.details['hi']['joints'] if j.dl is not None)
    pair = selected.dl; target = native.char_int.get(pair+4)
    D.need(selected.index == 1 and pair == 21032 and MF.u32(native.char,pair) == 0 and
        pair not in native.char_int and target == 10440,
        'Actual donor first post-list must be reached through its real flags1 pair')
    code = IF.prologue_of(native,target)
    D.need(code == bytes.fromhex(PROLOGUE_HEX) and len(code) == 64 and
        not any(target <= field < target+len(code) for field in native.char_int),
        'Actual64-byte inner state header or its zero-lighting-pointer-relocation contract changed')
    commands = [struct.unpack_from('>2I',code,i) for i in range(0,len(code),8)]
    D.need(all(w0 in (0xE7000000,0xDB0A0000,0xDB0A0004,0xDB0A0018,0xDB0A001C,
        0xD9FFFFFF,0xFC327E05)for w0,w1 in commands), 'Unknown donor prologue command; no filtering is allowed')
    return code, dict(descriptor=selected.index,COMMON_lowflags=1,pointer_pair=pair,
        selected_phase='post',actual_pair_pointer_field=pair+4,actual_inner_DL=target,
        exact_state_header_bytes=64,exact_state_header_sha256=hashlib.sha256(code).hexdigest(),
        exact_state_header_hex=code.hex(),actual_internal_pointer_fields=[],
        lighting_contract='Four DB0A light-color writes, lighting geometry and combiner from actual inner source list; no DC/light-data or segment pointer exists in this header',
        source_state_preserved_without_unknown_byte_filtering=True)
