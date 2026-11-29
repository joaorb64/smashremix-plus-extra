"""Read-only actual T33 seed / compiled actor-Size path inventory, no native run."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.trex import probe_normalized_native_endpoint_v2 as N
from tests.blitz_mips import symbols


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    K = N.S
    K.need(not a.output.exists() and a.output.resolve().is_relative_to(ROOT/'artifacts/trex'),
           'Fresh read-only actor-contract inventory')
    seed = K.read(N.F.NEUTRAL/'native33-neutral-smoke.json')['descriptor_only_seed']
    K.need(K.sha(N.F.NEUTRAL/'main.bin') == seed['main_sha256'] and
           K.sha(N.F.NEUTRAL/'character.bin') == seed['character_sha256'], 'Immutable actual own33 matrix seed')
    fighter = N.N.MF.load(N.F.NEUTRAL/'main.bin', N.F.NEUTRAL/'character.bin',
                           *seed['main_heads'], seed['character_head'])
    profile = K.read(N.P.BASE/'profile.json')
    attrs = N.N.JAT.joint_attrs(fighter)
    K.need(attrs['joints'] == 33 and N.N.MF.f32(fighter.main, fighter.attr) == profile['own_Size'] == .25,
           'Actual selected33 / WORLD100 Size.25 unchanged')
    labels_path = Path(K.read(N.P.ROM.parent/'build.json')['symbols'])
    labels = symbols(labels_path)
    rom = N.L.LoaderRom(N.P.ROM)
    functions = {
        'initialization_position_Size_fragment': (0x800D7C94, 0x800D7CD8),
        'Size.initialize_base_multiplier_table_': (labels['Size.initialize_base_multiplier_table_'],
                                                  labels['Size.initialize_base_multiplier_table_._return']+12),
        'CharEnvColor.initialize_override_table_': (labels['CharEnvColor.initialize_override_table_'],
                                                   labels['CharEnvColor.initialize_override_table_._return']+12),
        'Size.adjust_top_joint_and_ecb_': (labels['Size.adjust_top_joint_and_ecb_'], labels['Size.kirby_ausp_']),
        'actual_Size_adjust_caller': (0x800E2068, 0x800E2070),
        'native_cache_invalidation': (0x800EB648, 0x800EB6EC),
    }
    code = {name: dict(start=start, end_exclusive=end,
                      sha256=hashlib.sha256(rom.block(start, end-start)).hexdigest(),
                      words=[dict(pc=pc, word=rom.word(pc)) for pc in range(start, end, 4)])
            for name, (start, end) in functions.items()}
    K.need(rom.word(0x800D7CB4) == 0x0C143277 and rom.word(0x800D7CBC) == 0x0C144204 and
           rom.word(labels['Size.initialize_base_multiplier_table_']+0x28) == 0x3406001C,
           'Actual captured Size/color calls and NONE copy-kind immediate, not guessed labels/constants')
    tables = {}
    for name, length in (('Size.multiplier_table', 0x60), ('CharEnvColor.override_table', 0x30),
                         ('KirbyHats.spawn_with_hat', 16), ('KirbyHats.magic_hat_on', 16),
                         ('KirbyHats.taunt_loses_power', 16)):
        address = labels[name]
        data = rom.block(address, length)
        tables[name] = dict(address=address, length=length, sha256=hashlib.sha256(data).hexdigest(), hex=data.hex())
    game_names = {j['index']+4: j['name'] for j in profile['joints']}
    code_get = lambda pc: rom.word(pc)
    init_targets = {hex(pc): ((pc+4)&0xF0000000)|((code_get(pc)&0x3FFFFFF)<<2)
                    for pc in (0x800D79F0, 0x800D7A0C, 0x800D7A14, 0x800D7A1C, 0x800D7A4C)}
    result = dict(schema='trex-actual-seed-native-actor-Size-path-inventory-v1', completed=True,
                  actual_native_execution=False, source_or_packet_Main_profile_mutated=False,
                  actual_seed_Main_sha256=seed['main_sha256'], actual_seed_character_sha256=seed['character_sha256'],
                  actual_ROM_sha256=K.sha(N.P.ROM), actual_labels_sha256=K.sha(labels_path),
                  own_Size=.25, source_body_descriptors=33, weighted_owners=31, source_reference_rig=43,
                  actor_fixture_kind=0x35, actual_own_compiled_T_fighter_ID=None, own_package_or_GBI_model_ready=False,
                  actual_attributes=attrs, game_role_names=game_names,
                  unqualified_donor_selectors={
                      'right_foot': dict(game=attrs['foot']['r'], role=game_names.get(attrs['foot']['r']), length=attrs['foot']['r_len']),
                      'left_foot': dict(game=attrs['foot']['l'], role=game_names.get(attrs['foot']['l']), length=attrs['foot']['l_len']),
                      'heavy_item': dict(game=attrs['item_heavy'], role=game_names.get(attrs['item_heavy'])),
                      'light_item': dict(game=attrs['item_light'], role=game_names.get(attrs['item_light']))},
                  own_proposed_foot_contract_pending=profile['measured_source_foot_contract'],
                  actual_native_code=code, actual_private_copy_tables=tables,
                  patched_InitFighter_early_targets=init_targets,
                  first_bounded_probe_proposal=dict(
                      scope='Unbound own33 root Size/init fragment only; not complete actor/status or File admission',
                      real_fragment=[0x800D7C94, 0x800D7CD8],
                      proposed_resume_ABI_from_native_operands_and_primary_layout=dict(
                          s0='actual constructed GObj', v1='its actual FP',
                          t2='declared FTDesc position0 and copy-kind NONE28', a2='actual own Main attributes'),
                      new_mutable_services='Exact private copies of recorded per-port Size/color/Kirby toggle tables only',
                      real_Size_adjust_caller=[0x800E2068, 0x800E2070],
                      next_real_player=0x800E07D4,
                      measured_initial_states='Idle0/.25/1 and Five0/.25/1',
                      actual_native_origin_calls=186, derived_mesh_vectors=16656,
                      expected_Size_word=0x3E800000,
                      root_observer='Explicit known native Size.25 TopN expectation; all33 body NULL/AObj/scalar contracts unchanged',
                      source_world='Compare actual Size-scaled world directly to original model source*.25, never multiply Size twice',
                      all_floor_foot_item_hurtbox_stats_and_full_actor_callbacks_remain_unqualified=True,
                      executable_native_probe_prepared=False),
                  actual_full1362_body_result=None, actual_native_Size_path_result=None,
                  full_InitFighter_MakeFighter_recycle_damage_ownership_or_gameplay_accepted=False)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    K.write(a.output, result)
    print(json.dumps(dict(output=str(a.output), sha256=K.sha(a.output), actual_native_execution=False,
                          donor_selector_contracts_unqualified=True)))


if __name__ == '__main__':
    main()
