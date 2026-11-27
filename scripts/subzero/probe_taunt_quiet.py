"""Prospective quiet TAUNT on immutable own966f; no installed-binding claim.

The reviewed1936B source resource and16B quiet event stream are supplied at an
explicit private resource/parameter boundary. Actual common taunt initializer,
patched announcer/Kirby/Item hooks, selector/body/player, AFTER countdown, Main,
input predicates and registered proc_status cleanup execute. No source/ASM/ROM
is changed, no original bank is rerun, and no clock jump replaces parser calls.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import traceback
import unittest
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'tests'), str(ROOT / 'scripts/ssb64_model')]
from scripts.subzero import native_air_fixture as A
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose
from scripts.subzero.native_specials import local
from tests.blitz_mips import word_float

SOURCE = '5ea88e156986c0d3226640086a84a15c0ec30783f058b0fd99b0884608fbf1fd'
AUTHOR = 'b6bcb7d37fbb52b326042ed22353922bc2c07bf510949676a3e789728d60d0e5'
BINARY = '91afaab2da4059744be098f374071873b8465d8ac1dac3c6d24434dc85452dc4'
AUDIT = '4907c9e18220560e6eea8c0ea6858459ab2bfedde9000e742b34dc195955a298'
VISUAL = 'bfad4adc4e3c074dd7534c04b511022030aaffc00e48508fa22324900e40c145'
ROM = '966fe5a6ca7ee19f29dd2925fac180d7361c2ce3abe2175edf694f21d80ec284'
SYMBOLS = '99f60c3a5bd72e6d10c3c06079b0ecb0629f362c5f186223ed029c653db45066'
QUIET = 0x81610000
WORDS = (0xBC000003, 0x0800003C, 0x58000001, 0)
O, FP, TOP = A.O, A.FP, A.TOP
# Global.asm:192 equ, omitted from the captured symbol listing (source SHA
# d579b14ca7ab37da10b50234413c12321f7f7060cf21b73bef0693063a7cc263).
# The captured toggle_announcer_ load below independently proves this address;
# the qualified actor already maps this exact cell, so no new map is added.
MATCH_INFO = 0x800A50E8


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def fp_bytes(c):
    return bytes(c.read(FP + i, 1) for i in range(0xC00))


class Case(A.AirNativeFixture, unittest.TestCase):
    def binding(self, slot, action=None):
        if slot != 'TAUNT':
            return super().binding(slot, action)
        self.assertIn(action, (None, 0xBD))
        return dict(slot='TAUNT', action=0xBD, index=0xA4, file=None,
            command=QUIET - A.MOTION, flags=1, binary=self.taunt,
            prospective_resource_and_parameter_boundary=True)

    def body_tracks(self, slot):
        return self.taunt_tracks if slot == 'TAUNT' else super().body_tracks(slot)

    def registered_cleanup(self, c):
        old = c.read(FP + 0xA0C)
        saved = A.snapshot(c)
        try:
            c.r[29] -= 0x100
            c.r[17] = FP
            c.write(c.r[29] + 0x90, O)
            c.run(0x800E74B4, stop_at=0x800E74D0, limit=100000)
        finally:
            A.restore(c, saved)
        return dict(actual_registered_proc_status=old, proc_status_after=c.read(FP + 0xA0C),
            released=c.read(FP + 0x17C), motion_flag1=c.read(FP + 0x180), owned_token=c.read(FP + 0x184))

    def actor_taunt(self):
        c = self.actor('IDLE')
        c.map(QUIET, struct.pack('>4I', *WORDS))
        c.quiet_requests = []
        # These are exact measured mutable cells, not an extension-ROM/BSS
        # fallback. Retain actual optional global hooks in their default
        # non-Pokemon stage/no-item context; do not replace the hooks.
        mode = self.labels['Toggles.entry_announcer_mode']
        item = self.labels['Item.taunt_spawn_item']
        self.assertEqual(self.rom.word(mode + 4), 0)
        self.assertEqual(self.rom.block(item, 16), bytes(16))
        c.map(mode, self.rom.block(mode, 8))
        c.map(item, self.rom.block(item, 16))
        toggle = self.labels['PokemonAnnouncer.toggle_announcer_']
        for offset, word in ((0x34, 0x3C09800A), (0x38, 0x352950E8),
                             (0x3C, 0x8D290000), (0x40, 0x91290001)):
            self.assertEqual(self.rom.word(toggle + offset), word)
        self.assertEqual(c.read(MATCH_INFO), A.native.BATTLE)
        self.assertEqual(c.read(A.native.BATTLE + 1, 1), 0)
        self.assertEqual(self.rom.word(self.labels['Item.taunt_spawn_item_']), 0xAC400180)
        c.actual_taunt_reset_stores = []
        ordinary = c.ordinary

        def observe_reset(pc):
            if pc == self.labels['Item.taunt_spawn_item_']:
                self.assertEqual(c.r[2], FP)
                before = c.read(FP + 0x180)
                value = ordinary(pc)
                self.assertEqual(c.read(FP + 0x180), 0)
                c.actual_taunt_reset_stores.append(dict(actual_PC=pc, instruction=0xAC400180,
                    status=c.read(FP + 0x24), flag1_before=before, flag1_after=0))
                return value
            return ordinary(pc)

        c.ordinary = observe_reset

        def status(cpu):
            self.assertEqual((cpu.r[4], cpu.read(O + 0x84), cpu.read(FP + 4), cpu.read(FP + 8)), (O, FP, O, self.own_id))
            state = cpu.r[5]
            self.assertIn(state, (0xA, 0xBD, 0xE4))
            start, rate = word_float(cpu.r[6]), word_float(cpu.r[7])
            preserve = cpu.read(cpu.r[29] + 0x10)
            self.assertEqual((start, rate), (0., 1.))
            if state in (0xBD, 0xE4):
                self.assertEqual(preserve, 0)
            saved = A.snapshot(cpu)
            try:
                # Actual NEW action store precedes actual registered old
                # proc_status consumption, just as the captured engine does.
                cpu.r[17], cpu.r[11] = FP, state
                cpu.ordinary(0x800E6F9C)
                cleanup = self.registered_cleanup(cpu)
            finally:
                A.restore(cpu, saved)
            request = dict(state=state, start=start, rate=rate, preserve=preserve, cleanup=cleanup)
            cpu.quiet_requests.append(request)
            if state == 0xE4:
                # Only this prior-state setup is a body/resource boundary;
                # real ICE initializer/Main/token and cleanup still execute.
                cpu.float_at(O + 0x78, 0.)
                request['preceding_ICE_body_resource_is_boundary'] = True
            else:
                self.load(cpu, 'TAUNT' if state == 0xBD else 'IDLE', state, start, rate)

        c.traps[0x800E6F24] = status
        return c

    def enter(self, c):
        c.run(0x8014E6E0, a0=O, limit=300000)
        self.assertEqual((c.read(FP + 0x24), c.read(FP + 0x180)), (0xBD, 0))
        self.assertEqual(c.read(FP + 0x198), 1)

    def verify_taunt_body(self, c, tick):
        self.verify_pose(c, 'TAUNT', tick)
        actual = A.actual_body(self, c)
        expected = []
        for joint in self.profile['joints'][:25]:
            m = np.asarray(local(unpack_pose(self.taunt_tracks[joint['index']].sample(tick))))
            expected.append(m if joint['parent'] is None else expected[joint['parent']] @ m)
        error = max(float(np.linalg.norm(
            (points @ actual[i][:3, :3].T + actual[i][:3, 3]) -
            (points @ expected[i][:3, :3].T + expected[i][:3, 3]), axis=1).max()) * self.size
            for i, points in self.clouds.items())
        self.assertLessEqual(error, .03, 'CPU arithmetic witness only; source TOTAL2 is unchanged')
        return dict(resource_tick=tick, native_clock=c.float_at(O + 0x78),
            flag1=c.read(FP + 0x180), source_status=c.read(FP + 0x24), actual741_FK_error_native=error,
            event_cursor=c.read(FP + 0x86C), native_event_wait_word=c.read(FP + 0x868))


def main():
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole lease only')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--study-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError('Preserve all prospective native counterexamples')
    capture, study = args.capture.resolve(), args.study_dir.resolve()
    build = read(capture / 'build.json')
    author = read(study / 'authoring.json')
    if sha(build['captured_rom']) != ROM or sha(build['symbols']) != SYMBOLS or build.get('unique_checks') != 104 or sha(author['candidate']) != SOURCE or sha(study / 'authoring.json') != AUTHOR or sha(study / 'animations/TAUNT.bin') != BINARY or sha(study / 'audit-v1/source-native-taunt-audit.json') != AUDIT or sha(study / 'root-full-visual-review-v1.json') != VISUAL:
        raise ValueError('Actual own966f/104 and reviewed V2 source/native/strict/full visuals required')
    package = ROOT / 'extra_characters/SubZero'
    before = {n: sha(package / n) for n in author['baseline84_files']}
    if before != author['baseline84_files'] or len(before) != 84:
        raise ValueError('Qualified84 must remain untouched for this prototype')
    result = dict(pass_all=False, schema='subzero-prospective-quiet-taunt-v1', helper_sha256=sha(__file__),
        source_sha256=SOURCE, native_TAUNT_sha256=BINARY, source_audit_sha256=AUDIT,
        source_full_visual_review_sha256=VISUAL, rom_sha256=ROM, symbols_sha256=SYMBOLS,
        quiet_event_words=list(WORDS), body_rows=[], input_rows=[], reset_ownership_rows=[],
        actual_installed_new_binding_claimed=False, source_saved=False, production_changed=False)
    case, c, active = None, None, None
    try:
        A.configure_air(Case, capture)
        case = Case()
        A.verify_new_resident_text(case)
        Case.taunt = (study / 'animations/TAUNT.bin').read_bytes()
        Case.taunt_tracks = decode_tracks(Case.taunt, 26)
        for address, word in ((0x800E6F9C, 0xAE2B0024), (0x800E74B4, 0x8E220A0C),
                              (0x800E74C0, 0x0040F809), (0x800E74C8, 0xAE200A0C),
                              (0x8014E6E0, 0x27BDFFD8), (0x8014E744, 0x0C039BC9)):
            case.assertEqual(case.rom.word(address), word)
        native = case.record(0xBD)
        words = [case.rom.word(native + i * 4) for i in range(5)]
        index = words[0] >> 22
        params = case.rom.word(case.struct + 0x64) + index * 12
        old = [case.rom.word(params + i * 4) for i in range(3)]
        case.assertEqual((index, old, words[1:]), (0xA4, [0x630, 0xF64, 0], [0x800D94C4, 0x8014E6A0, 0x800D8BB4, 0x800DDEE8]))
        result['actual_original_BD_subject'] = dict(index=index, file=old[0], command=old[1], flags=old[2], callbacks=words[1:])
        result['prototype_parameter_boundary'] = dict(file_id=None, native_binary=BINARY, native_flags=1,
            command_address=QUIET, original_four_callbacks_unchanged=True, File_lookup_and_earlier_status_bookkeeping_explicit=True)
        active = dict(group='cold_initializer_and_full61_body')
        c = case.actor_taunt()
        c.write(FP + 0x180, 0x7E)  # deliberate nonzero reset input, not a parser clock jump
        case.enter(c)
        cold_prefix = []
        for tick in range(61):
            active['tick'] = tick
            if tick:
                case.advance(c)
            row = case.verify_taunt_body(c, tick)
            case.assertEqual(row['flag1'], int(tick >= 60))
            if tick <= 3:
                cold_prefix.append((row['event_cursor'], row['native_event_wait_word'], row['flag1']))
            if tick:
                # Resolve from the CURRENT actual native descriptor; never
                # invoke a stale unregistered common Main after another status.
                action = c.read(FP + 0x24)
                case.assertEqual(action, 0xBD)
                c.run(case.rom.word(case.record(action) + 4), a0=O, limit=300000)
            row['status_after_actual_current_Main'] = c.read(FP + 0x24)
            result['body_rows'].append(row)
        case.assertEqual((c.read(FP + 0x24), c.float_at(O + 0x78)), (0xA, 0.))
        result['natural_end_update'] = 60
        result['natural_end_requests'] = c.quiet_requests
        case.assertEqual(len(c.actual_taunt_reset_stores), 1)
        result['cold_entry_actual_reset_store'] = c.actual_taunt_reset_stores[0]
        active = dict(group='registered_prior_ICE_to_quiet_reset_and_186_predicates')
        c = case.actor_taunt()
        c.run(case.labels['SubZeroIce.initial_ground_'], a0=O, limit=300000)
        c.float_at(O + 0x78, 1.)  # prior ICE clock1; it has no AFTER60 program
        c.run(case.labels['SubZeroIce.main_'], a0=O, limit=300000)
        case.assertEqual((c.read(FP + 0x180), c.read(FP + 0x184), c.read(FP + 0xA0C)),
            (1, 0x535A4943, case.labels['SubZeroIce.cleanup_']))
        case.enter(c)
        transition = c.quiet_requests[-1]['cleanup']
        case.assertEqual((transition['actual_registered_proc_status'], transition['proc_status_after'], transition['owned_token'], transition['motion_flag1']),
            (case.labels['SubZeroIce.cleanup_'], 0, 0, 0))
        result['reset_ownership_rows'].append(dict(group='real_ICE_initializer_Main_NEWstore_registered_cleanup_then_native_TAUNT_setter', **transition))
        requests = []

        def catch(cpu):
            case.assertEqual(cpu.r[4], O)
            requests.append('catch')

        def guard(cpu):
            case.assertEqual((cpu.r[4], cpu.r[5]), (O, 0))
            requests.append('guard')

        c.traps[0x80149BA8], c.traps[0x80148BFC] = catch, guard
        c.write(FP + 0x1B4, 0x8000, 2)
        c.write(FP + 0x1B8, 0x2000, 2)
        for tick in range(62):
            active['tick'] = tick
            if tick:
                case.advance(c)  # real body+parser countdown, no jumped animation clock
            flag = c.read(FP + 0x180)
            case.assertEqual(flag, int(tick >= 60))
            for name, held, tap, expected in (('none', 0, 0, []), ('guard', 0x2000, 0, ['guard']), ('catch', 0x2000, 0x8000, ['catch'])):
                requests.clear()
                c.write(FP + 0x1BC, held, 2)
                c.write(FP + 0x1BE, tap, 2)
                c.run(words[2], a0=O, limit=100000)
                case.assertEqual(requests, expected if flag else [])
                case.assertEqual(c.read(FP + 0x24), 0xBD)
                result['input_rows'].append(dict(native_player_update=tick, native_body_clock=c.float_at(O + 0x78), flag1=flag,
                    input=name, actual_requests=requests.copy(), successful_catch_guard_status_construction_is_boundary=True,
                    current_Main_intentionally_not_run_for_predicate_unit_control=True))
        before_null = fp_bytes(c)
        null = case.registered_cleanup(c)
        case.assertEqual(fp_bytes(c), before_null)
        case.assertEqual((null['actual_registered_proc_status'], c.read(FP + 0x180)), (0, 1))
        result['reset_ownership_rows'].append(dict(group='actual_NULL_proc_status_dispatch_preserves_current_taunt_flag1', full_FP_C00_unchanged=True, **null))
        active = dict(group='real_taunt_reentry_reset_and_three_actual_parser_updates')
        case.enter(c)
        reentry = []
        for tick in range(4):
            if tick:
                case.advance(c)
            reentry.append((c.read(FP + 0x86C), c.read(FP + 0x868), c.read(FP + 0x180)))
        case.assertEqual(reentry, cold_prefix)
        case.assertEqual(len(c.actual_taunt_reset_stores), 2)
        result['reset_ownership_rows'].append(dict(group='real_native_reentry_flag_reset_and_cold_countdown_prefix',
            actual_0_through3_event_cursor_wait_and_flags=reentry, cold_entry_prefix_exact=True))
        result['ownership_and_reentry_actual_reset_stores'] = c.actual_taunt_reset_stores
        case.assertEqual((len(result['body_rows']), len(result['input_rows']), len(result['reset_ownership_rows'])), (61, 186, 3))
        case.assertEqual(case.sound_rows, [], 'Quiet local commands and default global hooks must make no sound request')
        result.update(pass_all=True, actual_native_body_frames=61, actual_native_predicate_rows=186,
            actual_native_reset_ownership_controls=3, unchanged_source_TOTAL2=True,
            max_actual741_FK_error_native=max(row['actual741_FK_error_native'] for row in result['body_rows']),
            actual_global_announcer_mode=0, fixture_stage_id=0, actual_global_taunt_item_table_default_zeros=True,
            existing_qualified_default_size_actor_fixture_used=True, no_world_terrain_or_audible_acceptance=True)
    except Exception as error:
        result['error'] = dict(type=type(error).__name__, message=str(error), traceback=traceback.format_exc(),
            active_case=active, PC=None if c is None else hex(c.pc), outer_RA_after_possible_resource_restore=None if c is None else hex(c.r[31]))
    finally:
        after = {n: sha(package / n) for n in before}
        result.update(current84_RAW_before=before, current84_RAW_after=after, all84_RAW_unchanged=before == after,
            actual_source_sha256_after=sha(author['candidate']), actual_new_BIN_sha256_after=sha(study / 'animations/TAUNT.bin'),
            native_fixture_sha256=sha(A.__file__), explicit_boundaries=[
                'private prospective File/resource/parameter substitution; own966f still has original630 BD binding, no installed new resource claimed',
                'earlier/later SetStatus bookkeeping and callback registration are boundaries; actual NEWstore/registered cleanup/selector/body/player execute',
                'preceding ICE body/resource only is a boundary; real ICE initializer/Main/owned-token and registered cleanup execute',
                'catch/guard successful status constructors are boundaries; actual native predicates execute with all parser countdown calls',
                'default Pokemon-announcer mode/stage0 and no-item table use exact mapped mutable cells; actual global hooks execute',
                'no source/body codec tolerance change, audible device, live scheduler/terrain or rendered-world claim'])
        if before != after or result['actual_source_sha256_after'] != SOURCE or result['actual_new_BIN_sha256_after'] != BINARY:
            result['pass_all'] = False
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(pass_all=result['pass_all'], body=len(result['body_rows']), predicates=len(result['input_rows']), error=result.get('error'))), flush=True)
    raise SystemExit(0 if result['pass_all'] else 1)


if __name__ == '__main__':
    main()
