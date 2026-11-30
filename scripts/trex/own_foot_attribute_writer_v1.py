"""Private structured foot-source -> existing attribute plan -> Main serializer."""
import copy
import math
from pathlib import Path
import struct

from scripts.trex import probe_default_Size_primitive_v1 as Z

ROOT = Z.ROOT
S, P, F, L, C, D = Z.S, Z.P, Z.F, Z.L, Z.C, Z.D
MF, JAT = Z.N.N.MF, Z.N.N.JAT
import jointmap as JM


def source_fields(profile):
    feet = profile['measured_source_foot_contract']
    Z.K.need(profile['own_Size'] == .25 and profile['variant'] == 'WORLD100_SIZE025' and
             profile['world_units_per_source_unit'] == profile['model_units_per_source_unit']*.25 and
             feet['left']['proposed_native_thigh_attribute'] == 22 and
             feet['right']['proposed_native_thigh_attribute'] == 27,
             'Exact selected world/model/Size source contract, never re-scale shin fields into world units')
    f32 = lambda x: struct.unpack('>f', struct.pack('>f', x))[0]
    out = dict(r=27, l=22, r_len=f32(feet['right']['measured_own_shin_length_model']),
               l_len=f32(feet['left']['measured_own_shin_length_model']))
    by_name = {r['name']:r for r in profile['joints']}
    Z.K.need(all(math.isfinite(out[k]) and out[k] > 0 for k in ('r_len','l_len')) and
             out['r_len'] == f32(by_name['Bone_15']['bind_local_values']['tx']) and
             out['l_len'] == f32(by_name['Bone_14']['bind_local_values']['tx']),
             'Shin length words derive from actual MODEL-local ankle+X, not a world-length override')
    return out


def emit(output):
    """Called by the coordinator's bounded native job only, never on import."""
    output = Path(output)
    Z.K.need(not output.exists() and output.resolve().is_relative_to(ROOT/'artifacts/trex'), 'Fresh private four-field source/writer candidate')
    seed = S.read(F.NEUTRAL/'native33-neutral-smoke.json')['descriptor_only_seed']
    Z.K.need(S.sha(F.NEUTRAL/'main.bin') == seed['main_sha256'] and
             S.sha(F.NEUTRAL/'character.bin') == seed['character_sha256'], 'Accepted seed stays immutable writer input')
    lines = (F.NEUTRAL/'main_reqlist.txt').read_text().splitlines()
    Z.K.need(lines.pop() == 'END OF REQ LIST' and len(lines) == 58, 'Exact ordered58 dependency identities')
    f = MF.load(F.NEUTRAL/'main.bin', F.NEUTRAL/'character.bin', *seed['main_heads'], seed['character_head'])
    profile = S.read(P.BASE/'profile.json')
    old, wanted = JAT.joint_attrs(f), None
    wanted = copy.deepcopy(old)
    wanted['foot'] = source_fields(profile)

    def serialize(new):
        plan = JAT.plan(f, new, old)
        Z.K.need(not plan.new and not plan.unlink and plan.config_texture_forms is None,
                 'This source recipe permits typed scalar fields only, no container/relocation/schema changes')
        reloc = JM.Relocator(f.main, *seed['main_heads'], lines)
        for off, data in plan.writes:
            Z.K.need(off not in reloc.int and off not in dict(reloc.ext) and len(data) == 4,
                     'Structured scalar writes cannot overlap a pointer or alter size')
            reloc.d[off:off+len(data)] = data
        return (*reloc.finish(), plan)

    for unused in range(2):
        main, ih, eh, requests, baseline_plan = serialize(old)
        Z.K.need(main == f.main and [ih, eh] == seed['main_heads'] and requests == lines and
                 not baseline_plan.writes, 'Empty structured plan must reproduce accepted Main RAW exactly')
    first, second = serialize(wanted), serialize(wanted)
    main, ih, eh, requests, plan = first
    Z.K.need(first[:4] == second[:4], 'Two deterministic source-plan serializations, no backend/tangent changes')
    expected = {f.attr+o for o in (JAT.A_RFOOT_ID,JAT.A_RFOOT_LEN,JAT.A_LFOOT_ID,JAT.A_LFOOT_LEN)}
    Z.K.need(len(plan.writes) == 4 and {o for o,d in plan.writes} == expected,
             'Exactly four own foot source fields, no inherited item/ECB edits')
    mask = {o+i for o in expected for i in range(4)}
    Z.K.need(len(main) == len(f.main) <= 0x3FFFC and [ih,eh] == seed['main_heads'] and requests == lines and
             all(main[i] == f.main[i] for i in range(len(main)) if i not in mask),
             'Every unrelated Main byte, all heads/order/cap unchanged')
    output.mkdir(parents=True)
    (output/'main.bin').write_bytes(main)
    (output/'character.bin').write_bytes(f.char)
    (output/'main_reqlist.txt').write_bytes((F.NEUTRAL/'main_reqlist.txt').read_bytes())
    emitted = MF.load(output/'main.bin',output/'character.bin',ih,eh,seed['character_head'])
    Z.K.need(JAT.joint_attrs(emitted) == wanted and emitted.main_int == f.main_int and emitted.main_ext == f.main_ext and
             emitted.char == f.char, 'Independent reader: four source fields only, character/model byte-exact')
    report = dict(schema='trex-private-structured-four-foot-attribute-source-writer-v1',completed=True,
                  source_profile_sha256=S.sha(P.BASE/'profile.json'), source_seed_Main_sha256=seed['main_sha256'],
                  source_seed_character_sha256=seed['character_sha256'],source_foot_fields=wanted['foot'],
                  changed_field_offsets=sorted(expected),writer='Unmodified JAT.plan + JM.Relocator.finish',
                  empty_plan_RAW_reproduced_twice=True,candidate_serialized_twice_RAW_exact=True,
                  unrelated_Main_character_profile_model_source_packet_bytes_unchanged=True,
                  main_sha256=S.sha(output/'main.bin'),character_sha256=S.sha(output/'character.bin'),
                  main_heads=[ih,eh],character_head=seed['character_head'],ordered_requests=lines,
                  request_file_RAW_preserved=S.sha(output/'main_reqlist.txt')==S.sha(F.NEUTRAL/'main_reqlist.txt'),
                  all866_source_leg_local_contract_still_false=True,
                  actual_foot_consumer_or_IK_item_ECB_File_GPU_or_installation_positive=None)
    S.write(output/'source-writer.json',report)
    return f, emitted, lines, report
