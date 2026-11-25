"""Prepare Boris's supplied voice clip without changing its playback speed.

One-time authoring tool, run with the project's installed Blender so Audaspace
can decode M4A and provide its highest-quality sample-rate conversion. Builds
consume the resulting WAV and use the existing appender's VADPCM encoder.

Example (replace the explicit input path):
  blender --background --factory-startup --disable-autoexec --python-exit-code 1
    --python scripts/boris/prepare_taunt_audio.py -- --input /path/to/voice.m4a
    --output extra_characters/Boris/sounds/i_am_invincible.wav
    --evidence-dir artifacts/boris/taunt/audio

The input, exact decoded float samples, decoded PCM reference, and a VADPCM
round trip are retained in the evidence directory. No packages are installed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import wave

import aud
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from smashremix_extra.audio import vadpcm


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def levels(samples):
    values = np.asarray(samples, dtype=np.float64)
    peak = float(np.max(np.abs(values)))
    rms = float(np.sqrt(np.mean(values * values)))
    return {
        'peak_dbfs': float(20 * np.log10(peak)) if peak else None,
        'rms_dbfs': float(20 * np.log10(rms)) if rms else None,
        'peak_linear': peak,
        'first_samples': values[:4].tolist(),
        'last_samples': values[-4:].tolist(),
        'samples_at_or_above_full_scale': int(np.count_nonzero(np.abs(values) >= 1)),
    }


def pcm16(samples):
    return np.clip(np.rint(samples * 32768), -32768, 32767).astype('<i2')


def write_pcm(path, samples, rate):
    data = np.asarray(samples, dtype='<i2')
    if data.ndim == 1:
        data = data[:, None]
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), 'wb') as wav:
        wav.setnchannels(data.shape[1])
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(data.tobytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--evidence-dir', type=Path, required=True)
    parser.add_argument('--sample-rate', type=int, choices=(16000, 32000), default=16000)
    parser.add_argument('--edge-fade-ms', type=float, default=3.0)
    parser.add_argument('--end-second', type=float,
                        help='Keep only audio before this time, then fade out')
    parser.add_argument('--fade-out-ms', type=float, default=100.0,
                        help='Fade-out length applied when --end-second trims the clip')
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    args = parser.parse_args(argv)
    source, output, evidence = (p.resolve() for p in
                               (args.input, args.output, args.evidence_dir))
    if source == output or output.suffix.lower() != '.wav':
        raise ValueError('Output must be a separate PCM WAV file')
    if not 0 <= args.edge_fade_ms <= 5:
        raise ValueError('Edge fade must be between 0 and 5 milliseconds')
    source_hash = sha256(source)
    sound = aud.Sound(str(source))
    source_rate, channels = sound.specs
    source_rate = int(source_rate)
    decoded = sound.data()
    if (decoded.ndim != 2 or channels not in (1, 2) or decoded.shape[1] != channels
            or len(decoded) < 32 or not np.isfinite(decoded).all()):
        raise ValueError('Expected a nonempty finite mono/stereo audio source')
    if np.max(np.abs(decoded)) >= 1:
        raise ValueError('Source reaches full scale; inspect clipping before conversion')
    evidence.mkdir(parents=True, exist_ok=True)
    retained_source = evidence / ('source' + source.suffix.lower())
    if retained_source != source:
        shutil.copy2(source, retained_source)
    np.save(evidence / 'source-decoded-float32.npy', decoded)
    write_pcm(evidence / 'source-decoded-reference.wav', pcm16(decoded), source_rate)

    # A reviewed edit trims at a measured low-energy point; the fade-out then
    # lands the ending in silence instead of clipping the line's decay.
    trimmed_samples = 0
    if args.end_second is not None:
        keep = round(args.end_second * source_rate)
        if not 32 <= keep < len(decoded):
            raise ValueError('--end-second must keep a nonempty strict prefix')
        trimmed_samples = len(decoded) - keep
        decoded = np.ascontiguousarray(decoded[:keep])

    # Arithmetic mean avoids a gain boost. Preserve the exact decoded float
    # samples until the final 16-bit quantization after filtered resampling.
    mono = np.ascontiguousarray(decoded.mean(axis=1, keepdims=True), dtype=np.float32)
    converted = aud.Sound.buffer(mono, source_rate).resample(args.sample_rate, 3).data()
    converted = np.array(converted[:, 0], dtype=np.float64, copy=True)
    source_seconds = len(decoded) / source_rate
    if abs(len(converted) / args.sample_rate - source_seconds) > 1 / args.sample_rate:
        raise ValueError('Sample-rate conversion changed duration by more than one sample')
    before_fades = levels(converted)
    fade_samples = min(round(args.edge_fade_ms * args.sample_rate / 1000), len(converted) // 2)
    fades = {'requested_ms': args.edge_fade_ms, 'start_samples': 0, 'end_samples': 0}
    if fade_samples >= 2:
        ramp = (1 - np.cos(np.linspace(0, np.pi, fade_samples))) / 2
        # Smooth a discontinuous edge only when it exceeds one PCM quantization
        # step. These short fades neither trim nor pad the supplied recording.
        if abs(converted[0]) > 1 / 32768:
            converted[:fade_samples] *= ramp
            fades['start_samples'] = fade_samples
        if abs(converted[-1]) > 1 / 32768:
            converted[-fade_samples:] *= ramp[::-1]
            fades['end_samples'] = fade_samples
    if trimmed_samples:
        out_samples = min(round(args.fade_out_ms * args.sample_rate / 1000), len(converted) // 2)
        if not 2 <= out_samples:
            raise ValueError('Fade-out must span at least two output samples')
        ramp = (1 - np.cos(np.linspace(0, np.pi, out_samples))) / 2
        converted[-out_samples:] *= ramp[::-1]
        fades['fade_out_samples'] = out_samples
    if not np.isfinite(converted).all() or np.max(np.abs(converted)) >= 1:
        raise ValueError('Prepared sample clips or contains invalid samples')
    final_pcm = pcm16(converted)

    # Exercise the same encoder the appender uses, writing diagnostics only.
    # The package's generated AIFC remains the build's responsibility.
    encoded = vadpcm.encode(final_pcm.tolist(), args.sample_rate)
    roundtrip_pcm, roundtrip_rate = vadpcm.decode_aifc(encoded)
    padding = len(roundtrip_pcm) - len(final_pcm)
    if roundtrip_rate != args.sample_rate or not 0 <= padding < 16:
        raise ValueError('VADPCM round trip changed sample rate or exceeded frame padding')
    roundtrip = np.asarray(roundtrip_pcm, dtype=np.float64) / 32768
    if np.any(np.abs(roundtrip) >= 32767 / 32768):
        raise ValueError('VADPCM round trip reaches the decoder saturation level')
    roundtrip_path = evidence / 'i_am_invincible-roundtrip.aifc'
    roundtrip_path.write_bytes(encoded)
    write_pcm(evidence / 'i_am_invincible-roundtrip.wav', roundtrip_pcm, roundtrip_rate)
    reference = final_pcm.astype(np.float64) / 32768
    error = roundtrip[:len(reference)] - reference
    snr = float(10 * np.log10(np.sum(reference * reference) / np.sum(error * error)))
    if sha256(source) != source_hash:
        raise RuntimeError('Source audio changed during preparation')
    write_pcm(output, final_pcm, args.sample_rate)
    with wave.open(str(output), 'rb') as wav:
        if (wav.getnchannels(), wav.getsampwidth(), wav.getframerate(), wav.getnframes()) != (
                1, 2, args.sample_rate, len(final_pcm)):
            raise RuntimeError('Written WAV does not match prepared mono PCM')

    report = {
        'source': {'path': str(source), 'sha256': source_hash, 'sample_rate': source_rate,
                   'channels': channels, 'decoded_frames': len(decoded),
                   'duration_seconds': source_seconds, 'levels': levels(decoded)},
        'downmix': {'method': 'arithmetic mean', 'levels': levels(mono),
                    'channel_correlation': float(np.corrcoef(decoded.T)[0, 1])
                    if channels == 2 else None},
        'preparation': {'decoder': 'installed Blender Audaspace', 'resampler_quality': 3,
                        'speed_multiplier': 1.0, 'gain_multiplier': 1.0,
                        'end_second': args.end_second,
                        'trimmed_samples': trimmed_samples, 'before_fades': before_fades,
                        'edge_fades': fades},
        'output': {'path': str(output), 'sha256': sha256(output), 'channels': 1,
                   'bits_per_sample': 16, 'sample_rate': args.sample_rate,
                   'frames': len(final_pcm), 'duration_seconds': len(final_pcm) / args.sample_rate,
                   'ticks_at_60fps': len(final_pcm) * 60 / args.sample_rate,
                   'levels': levels(reference)},
        'vadpcm_roundtrip': {'path': str(roundtrip_path), 'sha256': sha256(roundtrip_path),
                             'sample_rate': roundtrip_rate, 'frames': len(roundtrip_pcm),
                             'duration_seconds': len(roundtrip_pcm) / roundtrip_rate,
                             'padding_samples': padding, 'snr_db': snr,
                             'levels': levels(roundtrip)},
        'validation_scope': 'Offline signal, format, duration and codec checks; no listening or live gameplay claim.',
    }
    (evidence / 'preparation-report.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
