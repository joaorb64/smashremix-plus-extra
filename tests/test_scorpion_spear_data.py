"""Native layout anchors and matched saved spear resources, no emulator."""
import hashlib
import json
from pathlib import Path
import struct
import unittest
from scripts.blitz_humanoid.animation import decode_tracks
from scripts.scorpion.spear_data import build_events,attribute_words,DURATION
from scripts.scorpion.source_contract import content_sha

ROOT=Path(__file__).resolve().parents[1]
PACKAGE=ROOT/'extra_characters/Scorpion'


class ScorpionSpearDataTests(unittest.TestCase):
    def test_actual_us_weapon_allocation_and_port_copy_anchors(self):
        rom=ROOT/'smashremix/roms/original.z64'
        if not rom.exists():self.skipTest('Owned native donor ROM is intentionally not in Git')
        data=rom.read_bytes()
        for offset,word in ((0xDFEF8,0x24045800),(0xDFF10,0x252502C0),
                            (0xE00D8,0x904C000D),(0xE00DC,0xA20C0011)):
            self.assertEqual(struct.unpack_from('>I',data,offset)[0],word)
        self.assertEqual(0x5800//32,0x2C0)
        self.assertLessEqual(0x2B8+4,0x2BC)
        self.assertEqual(0x2BC-0x29C,32)

    def test_two_native_spear_tracks_have_matching_duration_markers_and_endpoints(self):
        manifest=json.loads((PACKAGE/'source-manifest.json').read_text())
        bindings=json.loads((PACKAGE/'animation_sources.json').read_text())
        if manifest.get('custom_teleport_punch_implemented'):
            from scripts.scorpion.verify_specials import slots_for_manifest
            self.assertEqual(set(bindings['bindings']),set(slots_for_manifest(manifest)))
        else:self.assertEqual(set(bindings['bindings']),{'NSP_GROUND','NSP_AIR'})
        for slot in ('NSP_GROUND','NSP_AIR'):
            record=manifest['animations'][slot]
            data=(PACKAGE/'animations'/f'{slot}.bin').read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(),record['sha256'])
            self.assertEqual(record['duration_ticks'],56)
            self.assertEqual(record['markers'],dict(SPEAR_RELEASE=12,SPEAR_RETRACT=28,RECOVER_END=56))
            tracks=decode_tracks(data,26)
            self.assertEqual(len(tracks),26)
            for track in tracks.values():
                self.assertFalse(track.loop)
                self.assertEqual(track.duration,DURATION)
                self.assertEqual(track.sample(0),track.sample(56))
        for field,name in (('moves_sha256','moves_data.asm'),('projectile_data_sha256','projectile_data.asm'),
                           ('bindings_sha256','animation_sources.json'),('runtime_sha256','ScorpionSpear.asm'),
                           ('config_sha256','config.yaml'),('audio_sources_sha256','audio_sources.json'),
                           ('voice_sha256','sounds/get_over_here.wav')):
            if 'matched_outputs' in manifest and name in manifest['matched_outputs']:
                self.assertEqual(content_sha(PACKAGE/name),manifest['matched_outputs'][name]['sha256'])
            elif 'reference_files' in manifest and name in manifest['reference_files']:
                self.assertEqual(content_sha(PACKAGE/name),manifest['reference_files'][name]['sha256'])
            else:self.assertEqual(hashlib.sha256((PACKAGE/name).read_bytes()).hexdigest(),manifest[field])

    def test_marker_mismatch_is_rejected_before_native_event_generation(self):
        profile=json.loads((PACKAGE/'profile.json').read_text())
        with self.assertRaises(ValueError):build_events(profile,{'NSP_GROUND':dict(duration_ticks=55,markers={})})
        words=attribute_words()
        self.assertEqual(words[0]>>16,240)
        self.assertEqual((words[0]>>6)&1023,180)
        self.assertEqual((words[1]>>14)&255,5)


if __name__=='__main__':unittest.main()
