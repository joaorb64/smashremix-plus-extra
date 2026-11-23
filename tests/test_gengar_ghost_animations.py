"""Independent packed-interpolation and ghost authoring contract regressions."""
import json
import struct
import unittest

from scripts.build_gengar_ghost_animations import (PACKAGE,SOURCES,ANIMATIONS,encode_samples,
    build_clip,installed_bindings)
from scripts.gengar_action_contract import FT,directory
from scripts.gengar_figatree_runtime import decode_tracks,serialize_tracks
from scripts.gengar_runtime_layout import BIND_LOCAL,MODEL_ROOT_TRANSFORM


class GengarGhostAnimationTests(unittest.TestCase):
    def fixture(self,body):
        return serialize_tracks({0:encode_samples([MODEL_ROOT_TRANSFORM]*5,False),1:body})

    def test_constant_wait_track_has_real_duration(self):
        data=self.fixture(encode_samples([(1,2,3)]*21,False))
        pointers,links=directory(data)
        result=FT.play(data,links,pointers[1],dict(rx=0,ry=0,rz=0,tx=0,ty=0,tz=0,sx=1,sy=1,sz=1))
        self.assertEqual(result['frames'],20)
        self.assertEqual(len(result['samples']['rz']),21)
        self.assertEqual(set(decode_tracks(data)[1]),{(1,2,3)})

    def test_sparse_linear_is_interpolated_instead_of_repeated_endpoint(self):
        # ry0 -> ry1radian in4frames; unkeyed rx/rz must come from descriptor.
        body=struct.pack('>HhHHhH',(10<<11)|(2<<1),0,(2<<11)|(2<<1)|1,4,512,0)
        body+=bytes((-len(body))%4)
        rows=decode_tracks(self.fixture(body))[1]
        self.assertEqual([row[1] for row in rows],[0,128,256,384,512])
        self.assertTrue(all(abs(row[0]/512-BIND_LOCAL[1][3])<.001 for row in rows))

    def test_native_cubic_zero_rates_are_smoothly_played(self):
        body=struct.pack('>HhHHhhH',(10<<11)|2,0,(4<<11)|2|1,4,512,0,0)
        body+=bytes((-len(body))%4)
        self.assertEqual([row[0] for row in decode_tracks(self.fixture(body))[1]],[0,80,256,432,512])

    def test_native_jab_reuse_beats_have_alternating_hand_strikes(self):
        book=json.loads((PACKAGE/'ghost-pose-book.json').read_text())
        entry=book['clips']['JAB_2_LOOP']
        self.assertEqual(entry['attack_events'],[2,10,18,26,34,42])
        rows=decode_tracks((ANIMATIONS/'JAB_2_LOOP.bin').read_bytes(),entry['flags'])
        right=[rows[3][time][2] for time in entry['attack_events']]
        self.assertEqual(right[::2],[right[0]]*3)
        self.assertEqual(right[1::2],[right[1]]*3)
        self.assertGreater(abs(right[0]-right[1]),100)

    def test_selected_resources_regenerate_exactly_from_preserved_sources(self):
        art=json.loads((PACKAGE/'assets/animation-direction-sources.json').read_text())
        rows=installed_bindings()
        for stem in ('HOVER_IDLE','NSPG_SHOOT','ATTACK_AIR_F','ENTRY_R','FLIGHT_LIFT_5'):
            with self.subTest(stem=stem):
                source='HOVER_JUMP' if stem.startswith('FLIGHT_LIFT_') else stem
                encoded,_=build_clip(stem,[r for r in rows if r['animation']==stem],(SOURCES/f'{source}.bin').read_bytes(),art)
                self.assertEqual(encoded,(ANIMATIONS/f'{stem}.bin').read_bytes())


if __name__=='__main__':unittest.main()
