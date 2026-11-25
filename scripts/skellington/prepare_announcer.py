"""Prepare a small name call with the existing WAV/VADPCM pipeline.

The default is explicitly synthetic Microsoft Mark speech, not an actor or
Smash announcer imitation. An already recorded mono/stereo 16-bit WAV can be
supplied with --source instead. No network service or new dependency is used.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from smashremix_extra.audio.vadpcm import (read_wav, write_wav, wav_to_aifc,
                                         decode_aifc)

TEXT = 'Jack Skellington!'
SSML = ('<speak version="1.0" xml:lang="en-US"><prosody rate="-4%" '
        'volume="x-loud"><emphasis level="strong">Jack</emphasis>'
        '<break time="120ms"/><emphasis level="strong">'
        '<phoneme alphabet="ipa" ph="\u02c8sk\u025bl\u026a\u014bt\u0259n">Skellington</phoneme>!'
        '</emphasis></prosody></speak>')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def synthesize(path, voice):
    """Use installed Windows speech offline, in one bounded quiet process."""
    literal = lambda value: "'" + str(value).replace("'", "''") + "'"
    script = f'''
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$announcerSynth = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {{
    $announcerSynth.SelectVoice({literal(voice)})
    $announcerFormat = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000,[System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen,[System.Speech.AudioFormat.AudioChannel]::Mono)
    $announcerSynth.SetOutputToWaveFile({literal(path) },$announcerFormat)
    $announcerSynth.SpeakSsml({literal(SSML)})
}} finally {{ $announcerSynth.Dispose() }}
'''
    encoded = base64.b64encode(script.encode('utf-16-le')).decode('ascii')
    shell = shutil.which('pwsh') or shutil.which('powershell.exe')
    if not shell:
        raise RuntimeError('Windows PowerShell is required for offline synthesis')
    result = subprocess.run([shell, '-NoProfile', '-NonInteractive',
                             '-EncodedCommand', encoded], timeout=30,
                            capture_output=True, text=True,
                            creationflags=(getattr(subprocess, 'CREATE_NO_WINDOW', 0)
                                           | getattr(subprocess, 'BELOW_NORMAL_PRIORITY_CLASS', 0)))
    if result.returncode:
        raise RuntimeError('Speech synthesis failed: '+result.stderr[-1500:])


def prepare(source, output_dir, provenance, name='announcer', text=TEXT):
    samples, rate = read_wav(source)
    peak = max(map(abs, samples), default=0)
    if peak < 100:
        raise ValueError('Source has no usable speech')
    # Trim the long SAPI tail; retain the quiet initial consonant and final n.
    audible = [i for i, value in enumerate(samples) if abs(value) > peak*.008]
    first = max(0, audible[0]-round(rate*.025))
    last = min(len(samples), audible[-1]+round(rate*.070)+1)
    samples = samples[first:last]
    mean = sum(samples)/len(samples)
    gain = (32767*.80)/max(abs(value-mean) for value in samples)
    samples = [round((value-mean)*gain) for value in samples]
    fade = min(round(rate*.004), len(samples)//2)
    for i in range(fade):
        samples[i] = round(samples[i]*i/fade)
        samples[-1-i] = round(samples[-1-i]*i/fade)
    output_dir.mkdir(parents=True, exist_ok=True)
    wav = output_dir/(name+'.wav')
    aifc = output_dir/(name+'.aifc')
    write_wav(wav, samples, rate)
    wav_to_aifc(wav, aifc, 16000)
    decoded, decoded_rate = decode_aifc(aifc.read_bytes())
    if decoded_rate != 16000 or not decoded:
        raise ValueError('Encoded announcer failed to decode at 16kHz')
    # Keep decoded audition outside the package when called with its sounds dir.
    audition = ROOT/'artifacts/skellington/movie-polish/audio'
    audition.mkdir(parents=True, exist_ok=True)
    decoded_path = audition/(name+'-decoded.wav')
    write_wav(decoded_path, decoded, decoded_rate)
    report = dict(text=text, **provenance, source_sha256=sha(source),
                  source_rate=rate, trim_source_seconds=[first/rate, last/rate],
                  duration_seconds=len(samples)/rate, wav_sample_rate=rate,
                  encoded_sample_rate=decoded_rate,
                  peak=max(map(abs, samples)),
                  rms=round(math.sqrt(sum(v*v for v in samples)/len(samples)), 3),
                  wav_sha256=sha(wav), aifc_sha256=sha(aifc),
                  aifc_bytes=aifc.stat().st_size,
                  decoded_audition=str(decoded_path),
                  reverb='Not baked in; configured by the existing appender.')
    (output_dir/(name+'.json')).write_text(json.dumps(report, indent=2)+'\n')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path)
    parser.add_argument('--voice', default='Microsoft Mark')
    parser.add_argument('--output-dir', type=Path,
                        default=ROOT/'extra_characters/Skellington/sounds')
    args = parser.parse_args()
    if args.source:
        report = prepare(args.source.resolve(), args.output_dir,
                         dict(kind='recorded WAV', source=str(args.source)))
    else:
        with tempfile.TemporaryDirectory(prefix='skellington-announcer-') as temp:
            source = Path(temp)/'raw.wav'
            synthesize(source, args.voice)
            report = prepare(source, args.output_dir,
                             dict(kind='synthetic offline Windows speech',
                                  voice=args.voice, ssml=SSML,
                                  actor_imitation=False))
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
