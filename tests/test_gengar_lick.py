"""Decode the native lick attack independently and check packed-pose alignment."""
import json
import math
import struct
import unittest

from scripts.gengar_action_contract import PACKAGE
from scripts.gengar_figatree_runtime import decode_tracks, simulate
from scripts.gengar_runtime_layout import CHARACTER
from scripts.gengar_model_geometry import transform


class GengarLickTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.book = json.loads((PACKAGE / 'ghost-pose-book.json').read_text())['clips']
        cls.attack = (PACKAGE / 'moveset/LICK.bin').read_bytes()
        cls.anim = (PACKAGE / 'animations/DSPG.bin').read_bytes()

    def events(self):
        # Primary native FTMotionEventMakeAttack bit layout, independently of
        # the generator: 6opcode/3attack/3group/7joint/8damage/1rebound/4element.
        # https://github.com/VetriTheRetri/ssb-decomp-re/blob/main/src/ft/fttypes.h
        frame, cursor, result = 0, 0, []
        while cursor < len(self.attack):
            word = struct.unpack_from('>I', self.attack, cursor)[0]
            opcode = word >> 26
            if opcode == 0: return result
            if opcode == 2: frame = word & 0x3FFFFFF
            elif opcode == 3:
                data = struct.unpack_from('>5I', self.attack, cursor)
                offset = struct.unpack_from('>3h', self.attack, cursor + 6)
                result.append(dict(frame=frame, attack=(word >> 23) & 7,
                                   group=(word >> 20) & 7, joint=(word >> 13) & 127,
                                   damage=(word >> 5) & 255, rebound=(word >> 4) & 1,
                                   element=word & 15, radius=(data[1] >> 16) / 2,
                                   offset=offset, angle=data[3] >> 22,
                                   scaling=(data[3] >> 12) & 1023,
                                   fixed=(data[3] >> 2) & 1023,
                                   targets=data[3] & 3, base=(data[4] >> 7) & 1023))
                cursor += 16
            elif opcode == 6: result.append(dict(frame=frame, clear=True))
            else: self.fail(f'unexpected donor or control event {opcode:#x}')
            cursor += 4
        self.fail('unterminated attack stream')

    def test_single_normal_hit_window_with_four_same_group_tongue_spheres(self):
        events = self.events()
        boxes = [e for e in events if 'attack' in e]
        self.assertEqual(len(boxes), 4)
        self.assertEqual([b['attack'] for b in boxes], list(range(4)))
        self.assertEqual({b['group'] for b in boxes}, {0})
        self.assertEqual({b['joint'] for b in boxes}, {19})
        self.assertEqual({b['frame'] for b in boxes}, {12})
        for box in boxes:
            self.assertEqual((box['damage'], box['element'], box['targets']), (12, 0, 3))
            self.assertEqual((box['angle'], box['scaling'], box['fixed'], box['base']), (90, 80, 0, 40))
        self.assertEqual(events[-1], dict(frame=20, clear=True))

    def test_ground_air_pose_and_hitbox_contract_are_identical(self):
        # Required unused auxiliary36 retains its distinct native source;
        # every actual model-joint pose must be identical during transitions.
        self.assertEqual(decode_tracks(self.anim, self.book['DSPG']['flags']),
                         decode_tracks((PACKAGE / 'animations/DSPA.bin').read_bytes(), self.book['DSPA']['flags']))
        for stem in ('DSPG', 'DSPA'):
            entry = self.book[stem]
            self.assertEqual((entry['family'], entry['duration'], entry['loop']), ('lick', 40, False))
            self.assertEqual(entry['attack_events'], [12])
            self.assertEqual({e['engine_joint'] for e in entry['gameplay_event_records']}, {19})
            self.assertEqual({e['moveset'] for e in entry['gameplay_event_records']}, {'Lick.MOVESET'})

    def test_active_spheres_overlap_and_follow_a_long_forward_tongue(self):
        boxes = [e for e in self.events() if 'attack' in e]
        for frame in range(12, 20):
            pose = simulate(self.anim, CHARACTER.read_bytes(), frame, self.book['DSPG']['flags'])
            tongue, body = pose['world'][15], pose['world'][1]
            centers = [transform(tongue, box['offset']) for box in boxes]
            with self.subTest(frame=frame):
                self.assertTrue(all(center[2] > body[2][3] + 75 for center in centers))
                self.assertGreater(centers[-1][2] - body[2][3], 500)
                # The whole extension keeps its horizontal direction: torso
                # pitch must not send the lick behind him or into the floor.
                self.assertLess(abs(centers[-1][1] - centers[0][1]), 25)
                for index in range(3):
                    self.assertLess(math.dist(centers[index], centers[index + 1]), boxes[index]['radius'] + boxes[index + 1]['radius'])
                # Actual mesh's tip (335.5 native local Z) stays in tip sphere.
                tip = transform(tongue, (0, 10.3, 335.5))
                self.assertLess(math.dist(tip, centers[-1]), boxes[-1]['radius'])

    def test_every_action_resets_tongue_scale_after_an_interrupted_lick(self):
        for stem, entry in self.book.items():
            rows = decode_tracks((PACKAGE / 'animations' / f'{stem}.bin').read_bytes(), entry['flags'])[15]
            with self.subTest(stem=stem):
                self.assertEqual({len(row) for row in rows}, {9})
                if stem.startswith('DSP'):
                    self.assertEqual(rows[0][6:9], (4096,) * 3)
                    self.assertEqual(rows[-1][6:9], (4096,) * 3)
                    self.assertGreater(max(row[8] / 4096 for row in rows), 1.59)
                    self.assertEqual(rows[6][8], 512)
                    self.assertEqual(rows[25][8], 512)
                else:
                    self.assertEqual({row[6:9] for row in rows}, {(4096,) * 3})


if __name__ == '__main__': unittest.main()
