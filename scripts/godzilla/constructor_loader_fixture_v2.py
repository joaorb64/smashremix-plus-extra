"""Graph-policy successor around the unchanged actual native loader fixture.

The original constructor/hidden/AObj/loader/player implementation executes.
Only observations gain descriptor/hidden/TransN topology guards. No node,
native mode, flag, program, matrix or CPU result is supplied by this reader.
"""
import struct

from scripts.godzilla import constructor_loader_fixture as OLD
from scripts.godzilla.alias_setup import masks
from scripts.godzilla.alias_setup_v2 import validate_graph

LoaderRom, literal_proof = OLD.LoaderRom, OLD.literal_proof
projection, alias_null, pointers = OLD.projection, OLD.alias_null, OLD.pointers
TRS, O, FP, need = OLD.TRS, OLD.O, OLD.FP, OLD.need


def state(c, pools, anims, delta=0, *, policy):
    observed = OLD.state(c, pools, anims, delta)
    try:
        validate_graph(observed['graph'], policy, 'post_native_detach_and_locks')
    except BaseException as error:
        error.actual_constructor_cpu = c
        error.actual_loader_graph_observation = observed
        raise
    return observed


def install(rom, fighter, descriptors, character, detail, binary, head, flags, *, policy):
    count = (len(descriptors) - 4) // 44
    need(count in (28, 32) and len(descriptors) == count * 44 + 4 and
         struct.unpack_from('>I', descriptors, count * 44)[0] == 18,
         'Actual complete28/32 constructor descriptors required')
    depths = [struct.unpack_from('>I', descriptors, i * 44)[0] for i in range(count)]
    need(depths == policy['descriptor_depths'][:count] and
         list(masks(fighter)['setup']) == policy['setup_words'] and
         all(game < count + 4 for game, _ in policy['selected_setup_game_depths']),
         'Observed graph policy must belong to these actual descriptors and setup bits')
    # All original native execution and finite allocator services stay exact.
    c, pools, anims, info = OLD.install(rom, fighter, descriptors, character,
        detail, binary, head, flags)
    try:
        validation = dict(
            initial_constructor=validate_graph(info['initial_constructor'], policy, 'initial_constructor'),
            pre_loader=validate_graph(info['pre_loader'], policy, 'pre_loader'),
            loaded_before_first_player=validate_graph(info['loaded_before_first_player']['graph'],
                policy, 'post_native_detach_and_locks'))
        state(c, pools, anims, policy=policy)
    except BaseException as error:
        error.actual_constructor_cpu = c
        error.actual_loader_install_observation = info
        raise
    info['actual_descriptor_hidden_graph_validation'] = validation
    return c, pools, anims, info
