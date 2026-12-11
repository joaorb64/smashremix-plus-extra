"""Disabled actual private512 Knee5 -> Jump0 -> player1..4 observer.

Reuses the measured R3 direct-call observer without changing native APIs,
register/stack inputs, engine code, reset flags or32-body traversal. Only the
new subject identity is routed, and three further ordinary player calls sample
the declared0..4 study. DirectAPI evidence is not a post-GC/draw/floor claim.
"""
from __future__ import annotations
import ast
import hashlib
import json
from pathlib import Path
import struct

ROOT = Path(__file__).absolute().parents[2]
BASE = ROOT/'artifacts/gengar-native-clock-preparation-20261210-v1/observe_native_kneebend_jump_clock_direct_v1.py'
BASE_SHA = 'c2a2378aeedd1495f10224e6d22c0152bbe6c8116d522a4073dd1b2af676b997'
CAPTURE = ROOT/'artifacts/gengar-unit-scale512-private-scoped-build-20261210-v1/capture'
READBACK = ROOT/'artifacts/gengar-unit-scale512-private-compiled-readback-20261210-v1/captured-Gengar-private512-readback.json'
EXPECTED_READBACK_SHA = '90bfb4be0800517d411e719c67b18177caabdda1f0a8f70748cd1feca1a546ea'
EXPECTED_BUILD_SHA = '9e688d99c350e62e7a4753511b4f412629a25a58aaab80689eb24b570dadd7c3'
EXPECTED_ROM_SHA = '411b50f45be8c42edb1eeb472dc092c12b21280df0103c0d05f6bb67a734283c'
EXPECTED_SYMBOLS_SHA = 'd9859a5f690f6d328835f85bb655d118da1a1cd942de1d1eeb7981b1fad74c98'
PROFILE_SHA = '9c9dc0bcf1a333aab2f22177e9c8cd9e794a8858cd244d59559adf6d578d8d23'
CONTEXT_SCHEMA = 'gengar-unit-scale512-private-compiled-readback-v1'
HISTORICAL_KNEE_SHA = '2ee2eaf8b9d2828d8be593f271d96f3b7e494cc5d3b5ac08a6a7e4b22f2d2fae'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate_readback(context):
    # All disk identities and the fresh native source ledger are authenticated
    # before returning to the inherited observer's first companion CPU read.
    need(all(p is not None for p in (EXPECTED_READBACK_SHA, EXPECTED_BUILD_SHA,
                                    EXPECTED_ROM_SHA, EXPECTED_SYMBOLS_SHA)),
         'Actual private compiled/readback review pending; observer disabled')
    need(sha(READBACK) == EXPECTED_READBACK_SHA and sha(CAPTURE/'build.json') == EXPECTED_BUILD_SHA,
         'Exact actual private build/readback required')
    readback = json.loads(READBACK.read_bytes())
    build = json.loads((CAPTURE/'build.json').read_bytes())
    need(build['schema'] == 'gengar-unit-scale512-private-scoped-capture-v1'
         and build['passed'] and all(build['protections'].values())
         and readback['schema'] == CONTEXT_SCHEMA and readback['passed']
         and readback['captured_inputs_unchanged']
         and not readback['constructor_or_observer_executed']
         and readback['parent_build_receipt_SHA256'] == EXPECTED_BUILD_SHA
         and readback['source_profile_SHA256'] == PROFILE_SHA
         and len(build['source_inputs_RAW']) == readback['raw_source_files'] == 512,
         'Actual honest private512 readback/source role differs')
    need(sha(CAPTURE/'Gengar-private.z64') == build['rom_sha256']
         == readback['ROM_sha256'] == context['ROM_sha256'] == EXPECTED_ROM_SHA
         and sha(CAPTURE/'symbols.log') == build['symbols_sha256']
         == readback['symbols_sha256'] == EXPECTED_SYMBOLS_SHA,
         'Actual current scoped ROM/symbol identities differ')
    need(context['fresh_battle_context']['source_inventory'] == build['source_inputs_RAW'],
         'Actual fresh actor must use the complete current512 source ledger')
    return readback


def matched_mapping(context, readback):
    rom = context['rom']
    offset = rom.offset(0x80400000)
    word = struct.unpack_from('>I', rom.data, 0x1040)[0]
    expected = {0x2C00000: 0x3C0402C0, 0x3C00000: 0x3C0403C0}
    need(offset in expected and word == expected[offset]
         and offset == readback['boot_mapping']['custom_source']
         and word == readback['boot_mapping']['boot_word'],
         'Actual scoped BootDMA/native mapper differs from earned readback')


def candidate_players(report, state, call, play, context, readback):
    from scripts.gengar_figatree_runtime import simulate
    packet = CAPTURE/'inputs/animations/HOVER_JUMP.bin'
    model = CAPTURE/'inputs/character.bin'
    need(sha(packet) == readback['current_motion_Files']['HOVER_JUMP']['SHA256']
         and sha(model) == readback['pair']['model']['source_RAW_SHA256'],
         'Exact read-back candidate packet/native source model required')
    rows = [report['Jump_initializer_return'], report['Jump_first_additional_player']]
    for _ in range(3):
        call(play)
        rows.append(state())
    data, character = packet.read_bytes(), model.read_bytes()
    checks = []
    for clock, row in enumerate(rows):
        need(row['clock'] == clock and row['status'] in (0x16, 0x17),
             'Actual declared direct native Jump clocks0..4 did not occur')
        expected = simulate(data, character, clock, 1)['values']
        need(len(row['body32']) == len(expected) == 32, 'Exact32 body/native expectations required')
        errors = []
        # Typed physical values are T,R,S; native snapshot order is R,T,S.
        order = (3, 4, 5, 0, 1, 2, 6, 7, 8)
        for bone, values in zip(row['body32'], expected):
            words = [struct.unpack('>I', struct.pack('>f', values[i]))[0] for i in order]
            need(bone['TRS_words'] == words,
                 'Native current startup local TRS differs from actual encoded packet: '
                 +str((clock, bone['index'])))
            errors.append(dict(index=bone['index'], native_typed_raw_exact=True))
        checks.append(dict(clock=clock, all32_local_TRS_RAW_exact=True, joints=errors))
    before = report['direct_KneeBend_boundary_before_Jump_call']
    need(before['clock'] == 5 and before['status'] == 0x14,
         'Actual direct native Knee5 boundary changed')
    # Native Jump physics is allowed to establish its own GA/velocities. After
    # its initializer, these animation-only calls must not change those fields.
    first = rows[0]
    for row in rows[1:]:
        need(row['ga'] == first['ga'] and row['velocity_words'] == first['velocity_words']
             and row['structural']['TopN']['TRS_words'] == first['structural']['TopN']['TRS_words'],
             'Ordinary startup players changed native initializer physics or TopN')
    report.update(candidate_startup0_to4=rows, candidate_local_native_typed_checks=checks,
        exact32_native_integer_rows=160, native_initializer_physics_and_TopN_preserved_after_entry=True,
        old4_to36_quarter_proof_remains_host_source_only=True,
        native_fractional_playback_accepted=False, natural_last_visible_or_floor_accepted=False)


class Subject(ast.NodeTransformer):
    def __init__(self):
        self.hits = dict(prefix=0, schema=0, boot=0, report=0, output=0, players=0, phase=0)

    def visit_FunctionDef(self, n):
        if n.name == 'observe':
            at = next(i for i, x in enumerate(n.body) if ast.dump(x) == ast.dump(ast.parse(
                "q,rom,labels=context['cpu'],context['rom'],context['labels']").body[0]))
            n.body[:at] = ast.parse('readback=_private_validate_readback(context)').body
            self.hits['prefix'] += 1
        return self.generic_visit(n)

    def visit_Expr(self, n):
        expected = ast.parse("need(context['ROM_sha256']==readback['ROM_sha256'] and rom.offset(0x80400000)==0x3C00000,'Actual matched R3/BootDMA3C required')").body[0]
        if ast.dump(n) == ast.dump(expected):
            self.hits['boot'] += 1
            return ast.parse('_private_matched_mapping(context,readback)').body[0]
        expected = ast.parse("need(not pending and all(e['returned'] for e in events),'Native passive return ledger incomplete')").body[0]
        if ast.dump(n) == ast.dump(expected):
            self.hits['players'] += 1
            return [ast.parse('_private_candidate_players(report,state,call,PLAY,context,readback)').body[0], n]
        return self.generic_visit(n)

    def visit_Constant(self, n):
        if n.value == 'gengar-current-full29-native-clock-context-v1':
            self.hits['schema'] += 1
            n.value = CONTEXT_SCHEMA
        elif n.value == 'gengar-direct-native-KneeBend-Jump-clock5-v1':
            self.hits['schema'] += 1
            n.value = 'gengar-private512-direct-native-Knee5-Jump0-player1to4-v1'
        elif n.value == 'kneebend-direct-first-clock':
            self.hits['output'] += 1
            n.value = 'candidate-kneebend-direct-first-clock'
        elif n.value == 'first_additional_Jump_native_player':
            self.hits['phase'] += 1
            n.value = 'successive_direct_Jump_native_players1to4'
        return n

    def visit_keyword(self, n):
        if n.arg == 'prior_Dash_receipt_SHA256':
            self.hits['report'] += 1
            n.arg = 'historical_direct_Knee_clock_evidence_SHA256'
            n.value = ast.Constant(HISTORICAL_KNEE_SHA)
        return self.generic_visit(n)


def observe(context):
    need(sha(BASE) == BASE_SHA, 'Preserved original native Knee observer differs')
    adapter = Subject()
    tree = adapter.visit(ast.parse(BASE.read_bytes()))
    need(adapter.hits == dict(prefix=1, schema=2, boot=1, report=1, output=1, players=1, phase=1),
         'Exact metadata/extra-three-player boundary differs: '+repr(adapter.hits))
    ns = dict(__name__='_gengar_private512_actual_native_startup_observer',
        __file__=str(Path(__file__).absolute()), _private_validate_readback=validate_readback,
        _private_matched_mapping=matched_mapping, _private_candidate_players=candidate_players)
    exec(compile(ast.fix_missing_locations(tree), str(BASE)+'::<private512-subject-and-three-more-players>', 'exec'), ns)
    # Base assignments contain historical pins; the compiled observer is given
    # only these actual new subject pins, never an R3 alias or fake Dash pass.
    ns['EXPECTED_READBACK_SHA'] = EXPECTED_READBACK_SHA
    return ns['observe'](context)
