"""Exact source107 authority + named mixed grammar; retain all33 callback cases.

Only the neutral all-resource test dispatches the explicitly declared four
mixed native16 files. Original33/ordinary decoder sources stay frozen. This
suite never grants native actor/parser/physics/GPU/manual acceptance by itself.
"""
import argparse
import json
from pathlib import Path
import re
import struct
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
import test_skellington_runtime as OLD
import test_skellington_movement_feedback_v1 as BASE
from scripts.skellington import movement_source70_preview_context_v2 as SOURCE
from scripts.skellington import movement_rotation_cubic_v1 as CODEC


class MovementSource70Tests(BASE.MovementFeedbackTests):
    @staticmethod
    def decode_selected_resource(slot,raw):
        return CODEC.decode_mixed(slot,raw) if slot in CODEC.DURATIONS else OLD.decode_tracks(raw,26)

    def test_all_bound_animation_resources_are_exact_full_track_exports(self):
        # The appender installs the new HUD/stock icon into its model copy.
        self.assertEqual(self.model, (self.processed_package/'character.bin').read_bytes())
        bindings = re.findall(r'Character\.edit_action_parameters\(SKELLINGTON,\s*([^,]+),\s*File\.SKELLINGTON_ANIM_(\w+),\s*([^,]+),\s*(0x[0-9A-Fa-f]+)\)', (OLD.PACKAGE / 'main.asm').read_text())
        action_ids = {'Idle': 0xA, 'Taunt': 0xBD, 'Walk1': 0xB, 'Walk2': 0xC, 'Walk3': 0xD,
                      'Dash': 0xF, 'Run': 0x10, 'RunBrake': 0x11, 'Turn': 0x12, 'TurnRun': 0x13,
                      'JumpSquat': 0x14, 'ShieldJumpSquat': 0x15, 'JumpF': 0x16, 'JumpB': 0x17,
                      'JumpAerialF': 0x18, 'JumpAerialB': 0x19, 'Fall': 0x1A, 'FallAerial': 0x1B,
                      'LandingLight': 0x1F, 'LandingHeavy': 0x20, 'ThrowF': 0xA9, 'ThrowB':0xAA,
                      'FallSpecial':0x3A,'LandingSpecial':0x3B,
                      'Crouch':0x1C,'CrouchIdle':0x1D,'CrouchEnd':0x1E,
                      'ShieldOn':0x98,'ShieldOff':0x9A,'RollF':0x9C,'RollB':0x9D}
        slots = set()
        for action_text, slot, script, expected_flags in bindings:
            action = action_ids[action_text.split('.')[1]] if action_text.startswith('Action.') else int(action_text, 0)
            record = (self.rom.block(self.labels['Character.SKELLINGTON_action_array'] + (action - 0xDC)*20, 20)
                      if action >= 0xDC else self.rom.data[0xA45D8 + action*20:0xA45D8 + (action+1)*20])
            index = struct.unpack_from('>H', record)[0] >> 6
            animation, moveset, flags = struct.unpack('>III', self.rom.block(self.rom.word(self.own_struct + 0x64) + index*12, 12))
            resource = bytes(self.table[animation].extract('data'))
            with self.subTest(slot=slot):
                self.assertEqual(resource, (OLD.PACKAGE / f'animations/{slot}.bin').read_bytes())
                self.assertEqual(flags, int(expected_flags,0))
                tracks = self.decode_selected_resource(slot,self.body_resource(slot,resource))
                self.assertEqual(set(tracks), set(range(26)))
                self.assertEqual(all(track.loop for track in tracks.values()), self.bindings[slot]['loop'])
                if script.startswith('SkellingtonMovesData.'):
                    self.assertEqual(moveset, self.labels[script])
            slots.add(slot)
        slots.update(('CSS','VICTORY','CLAP','SHIELD','SHIELD_STUN'))
        if 'ENTRY_HILL'in self.bindings:slots.add('ENTRY') # retained original menu-only entry
        self.assertEqual(slots,set(self.bindings))


def main():
    parser=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    parser.add_argument('--capture',type=Path,required=True)
    parser.add_argument('--source-study',type=Path,required=True)
    parser.add_argument('--author-sha256',required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    context=SOURCE.require_study(args.source_study,args.author_sha256)
    capture=SOURCE.safe(args.capture)
    if args.output.exists() or args.output.absolute().is_relative_to(context['folder']) or args.output.absolute().is_relative_to(capture/'inputs'):
        raise ValueError('Fresh report disjoint from actual source/captured inputs required')
    if SOURCE.inventory(capture/'inputs')!=context['RAW']:
        raise ValueError('Actual complete107 captured input set differs from saved source authority')
    build=json.loads((capture/'build.json').read_text(encoding='utf-8-sig'))
    if build['package_sha256']!=context['RAW']:
        raise ValueError('Matching complete107 build ledger required')
    rom,symbols=Path(build['captured_rom']),capture/'symbols.log'
    if SOURCE.sha(rom).lower()!=build['rom_sha256'].lower() or SOURCE.sha(symbols).lower()!=build['symbols_sha256'].lower():
        raise ValueError('Actual matching ROM/symbols required')
    controls={str(p):SOURCE.sha(p)for p in (rom,symbols,capture/'build.json',Path(__file__),Path(BASE.__file__),Path(OLD.__file__),Path(CODEC.__file__),Path(SOURCE.__file__))}
    OLD.CONFIG=argparse.Namespace(rom=rom,symbols=symbols) # Existing explicit test CLI configuration API.
    MovementSource70Tests.__unittest_skip__=False
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(MovementSource70Tests)
    ids=[test.id()for test in suite]
    if len(ids)!=33:
        raise ValueError('All33 inherited semantic case identities required')
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    SOURCE.unchanged(context)
    if SOURCE.inventory(capture/'inputs')!=context['RAW'] or any(SOURCE.sha(p)!=h for p,h in controls.items()):
        raise ValueError('Compiled/source/test readset changed')
    report=dict(schema='skellington-source70-compiled-movement33-with-declared-six-rotation-native16-v1',
        pass_all=bool(result.wasSuccessful()and not result.skipped and result.testsRun==33),
        tests_run=result.testsRun,actual_planned_ids=ids,skipped=[(x.id(),y)for x,y in result.skipped],
        failures=[(x.id(),y)for x,y in result.failures],errors=[(x.id(),y)for x,y in result.errors],
        source_author_sha256=args.author_sha256,source107_RAW=context['RAW'],ROM_sha256=SOURCE.sha(rom),
        symbols_sha256=SOURCE.sha(symbols),helpers_and_capture_RAW=controls,
        typed_decoder_scope=CODEC.ROTATIONS,original32_other_test_bodies_inherited=True,
        adapted_resource_test='Exact old body except declared typed decode dispatch and explicit OLD.PACKAGE reference',
        actual_native_fractional_parser_actor_physics_GPU_or_gameplay_accepted=False,
        scope='Compiled callbacks/resources with existing supplied FP and declared services; new native fraction comparison remains separate')
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2)+'\n',newline='\n')
    if not report['pass_all']:raise SystemExit(1)


if __name__=='__main__':main()
