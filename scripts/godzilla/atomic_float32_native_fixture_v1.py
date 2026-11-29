"""Private real-Main flags8 loader; no native pose/cache/Size substitutes.

The inherited native constructor and loader calls stay intact. This successor
adds the primary-backed resident speed routine and captures faults before the
fixture caller registers are restored. It does not supply an animation result.
"""
from collections import Counter
import hashlib
import types

from scripts.godzilla import actual_main_loader_fixture_v1 as OLD
from scripts.godzilla import constructor_loader_fixture as BASE
from scripts.godzilla.constructor_fixture_v3 import need
from scripts.rodman.kit_native_fixture import remember_fault
from scripts.godzilla.alias_setup_v2 import FLAG_CLASSES

SPEED_BEGIN, SPEED_END = 0x8000BAA0, 0x8000BB4C
SPEED_SHA = '47f1d798902c317cbc8106b930711b6100397ce74679084c92e9d2a80b29deea'
ENTRIES = {
    'SetStatus_hidden_lock_fragment': 0x800E75B8,
    'native_resource_loader': 0x800E766C,
    'generic_float32_array_loader': 0x800C8758,
    'generic_float32_joint_parser': 0x8000BFE8,
    'native_first_player': 0x800E07D4,
    'native_body_player': 0x800E0830,
    'native_point': 0x800EDF24,
    'native_ClearAnimLocks': 0x800EB7F4,
    'native_SetAnimLocks': 0x800EB6EC,
}


class NativeRom(BASE.LoaderRom):
    @staticmethod
    def offset(address):
        if SPEED_BEGIN <= address < SPEED_END:
            return address - 0x7FFFF400
        return BASE.LoaderRom.offset(address)


def verify_native_literals(rom):
    raw = rom.block(SPEED_BEGIN, SPEED_END-SPEED_BEGIN)
    need(hashlib.sha256(raw).hexdigest() == SPEED_SHA and rom.word(0x8000BB04) == 0x27BDFFD8,
         'Exact resident frame-speed closure, not an unsupported-op result fallback')
    return dict(resident_frame_speed_SHA256=SPEED_SHA, begin=hex(SPEED_BEGIN), end_exclusive=hex(SPEED_END),
                loader_entry_word=hex(rom.word(0x800E766C)), original_ROM_bytes_unchanged=True)


def trial_graph_policy(policy):
    """An explicit flags8 graph prediction, not an old11-class acceptance.

    Actual hidden creation consumes the high bits; TransN/animlocks consume
    their original independent bits. Flags8 adds only the parser selection.
    The unchanged reader still compares every real link against descriptor
    policy. This newly declared class must execute and pass in the fresh job.
    """
    need(tuple(policy['actual_bounded_motion_flag_classes']) == FLAG_CLASSES and 8 not in FLAG_CLASSES,
         'Preserve the actual old11-class domain, declare the new trial separately')
    result = dict(policy)
    result['original_actual_11_motion_flag_classes'] = list(FLAG_CLASSES)
    result['additional_unaccepted_graph_trial_class'] = 8
    result['actual_bounded_motion_flag_classes'] = list(FLAG_CLASSES)+[8]
    return result


def install(rom, fighter, descriptors, character, detail, binary, head, flags, *, policy, requests, resources):
    """Observe the existing actual constructor/loader, including first player.

    Wrapping the existing constructor's ordinary method counts executed steps,
    not instruction fetches. The wrapper only records; all execution delegates
    to the frozen implementation. Its run observer preserves pre-finally state.
    """
    need(flags == 8 and len(binary) == 25816, 'Only the actual finite72 flags8 packet trial')
    original_constructor = OLD.A.actual_constructor

    def observed_constructor(*args, **kwargs):
        c, pools, mapping = original_constructor(*args, **kwargs)
        c.atomic_native_entries = Counter()
        c.atomic_native_phases = []
        ordinary, run = c.ordinary, c.run

        def observe_ordinary(self, pc):
            if pc in ENTRIES.values():
                self.atomic_native_entries[pc] += 1
            return ordinary(pc)

        def observe_run(self, address, *call_args, **call_kwargs):
            self.atomic_native_phases.append(dict(entry=hex(address), stop_at=hex(call_kwargs.get('stop_at', 0)),
                                                  limit=call_kwargs.get('limit')))
            try:
                return run(address, *call_args, **call_kwargs)
            except BaseException:
                remember_fault(self, 'Godzilla actual Main flags8 resource/native call '+hex(address)+' before caller restore')
                raise

        c.ordinary = types.MethodType(observe_ordinary, c)
        c.run = types.MethodType(observe_run, c)
        return c, pools, mapping

    # A temporary Python execution observer, never a ROM/CPU-result patch.
    # The frozen constructor implementation and all actual native calls remain.
    OLD.A.actual_constructor = observed_constructor
    try:
        return OLD.install(rom, fighter, descriptors, character, detail, binary, head, flags,
                           policy=policy, requests=requests, resources=resources)
    finally:
        OLD.A.actual_constructor = original_constructor
