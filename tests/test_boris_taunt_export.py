"""Taunt synchronization must follow actual animation and encoded sound lengths."""
import math
from pathlib import Path
import struct
import tempfile
import unittest
import wave

from scripts.boris.taunt import action_schedule, build_taunt_data, encode_voice


MARKERS = dict(FISTS_UP=32, VOICE_START=28, VOICE_PEAK=73, VOICE_END=119, FISTS_DOWN=131)
TIMELINE = dict(source_start=0, source_end=157, duration_ticks=157, loop=False)
MODEL = dict(display_offsets={6: 0x1000, 12: 0x2000}, model_bytes=0x3000)
VOICE = dict(sample_rate=16000, encoded_samples=24081)


class TauntExportTests(unittest.TestCase):
    def test_schedule_follows_actual_cropped_and_resampled_timeline(self):
        expected = {**MARKERS, "TAUNT_DURATION": 157}
        self.assertEqual(action_schedule(MARKERS.items(), TIMELINE), expected)
        # The same output timing authored with a different origin and doubled
        # source frames must agree; source FPS is not an independent clock.
        moved = [(name, value * 2 + 10) for name, value in MARKERS.items()]
        shifted = {**TIMELINE, "source_start": 10, "source_end": 324}
        self.assertEqual(action_schedule(moved, shifted), expected)

    def test_malformed_events_and_looping_or_fractional_timelines_fail(self):
        for markers in (
                [], [(name, value) for name, value in MARKERS.items() if name != "VOICE_PEAK"],
                [*MARKERS.items(), ("VOICE_START", 28)],
                {**MARKERS, "VOICE_PEAK": 129}.items(),
                {**MARKERS, "VOICE_START": 0}.items(),
                {**MARKERS, "FISTS_UP": 0}.items(),
                {**MARKERS, "FISTS_DOWN": 157}.items(),
                {**MARKERS, "VOICE_PEAK": 73.5}.items(),
                {**MARKERS, "VOICE_END": float("nan")}.items(),
                {**MARKERS, "VOICE_START": True}.items()):
            with self.subTest(markers=markers), self.assertRaises(ValueError):
                action_schedule(markers, TIMELINE)
        for key, value in (("source_start", float("inf")), ("source_end", 0),
                           ("duration_ticks", True), ("duration_ticks", 65536),
                           ("loop", True), ("duration_ticks", 78)):
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                action_schedule(MARKERS.items(), {**TIMELINE, key: value})

    def test_sound_must_fit_including_vadpcm_padding(self):
        assembly, report = build_taunt_data(MARKERS.items(), TIMELINE, MODEL, VOICE)
        self.assertEqual(report["schedule"]["VOICE_END"], 119)
        self.assertEqual(report["hands"]["LEFT_HAND_DISPLAY"], 0x1000)
        self.assertIn(b"constant RIGHT_HAND_DISPLAY(0x00002000)", assembly)
        with self.assertRaisesRegex(ValueError, "exceeds"):
            build_taunt_data({**MARKERS, "VOICE_END": 115}.items(), TIMELINE, MODEL, VOICE)
        # A WAV can fit while the encoded final block crosses the marker.
        boundary = {**VOICE, "encoded_samples": 24267}
        with self.assertRaisesRegex(ValueError, "exceeds"):
            build_taunt_data(MARKERS.items(), TIMELINE, MODEL, boundary)

    def test_missing_or_invalid_original_hand_displays_fail(self):
        for displays in ({12: 0x2000}, {6: 0, 12: 0x2000}, {6: 0x1001, 12: 0x2000},
                         {6: 0x3000, 12: 0x2000}, {6: 0x1000, 12: True}):
            with self.subTest(displays=displays), self.assertRaisesRegex(ValueError, "hand display"):
                build_taunt_data(MARKERS.items(), TIMELINE, {**MODEL, "display_offsets": displays}, VOICE)

    def test_pcm_encoding_is_deterministic_and_reports_padded_playback_length(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "voice.wav"
            samples = [round(9000 * math.sin(i * .16)) for i in range(1025)]
            self.write_wav(path, samples)
            data, report = encode_voice(path)
            repeated, again = encode_voice(path)
            self.assertEqual(data, repeated)
            self.assertEqual(report, again)
            self.assertEqual(report["samples"], 1025)
            self.assertGreaterEqual(report["encoded_samples"], 1040)
            self.assertEqual(report["sample_rate"], 16000)
            self.assertEqual(data[0xF0:0xF4], b"SSND")

    def test_wrong_format_empty_and_silent_pcm_are_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "voice.wav"
            for samples, rate, channels in (([], 16000, 1), ([0] * 32, 16000, 1),
                                            ([100] * 32, 44100, 1), ([100] * 32, 16000, 2)):
                self.write_wav(path, samples, rate, channels)
                with self.subTest(rate=rate, channels=channels, samples=len(samples)), self.assertRaises(ValueError):
                    encode_voice(path)

    @staticmethod
    def write_wav(path, samples, rate=16000, channels=1):
        with wave.open(str(path), "wb") as output:
            output.setnchannels(channels)
            output.setsampwidth(2)
            output.setframerate(rate)
            output.writeframes(struct.pack(f"<{len(samples)}h", *samples))


if __name__ == "__main__":
    unittest.main()
