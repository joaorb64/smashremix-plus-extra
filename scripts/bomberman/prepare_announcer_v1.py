"""Generate an explicitly synthetic offline Bomberman announcer call."""
import argparse
import base64
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from smashremix_extra.audio.vadpcm import read_wav, write_wav, wav_to_aifc, decode_aifc

TEXT = 'Bomberman!'
SSML = ('<speak version="1.0" xml:lang="en-US"><prosody rate="-4%" volume="x-loud">'
        '<emphasis level="strong">Bomberman!</emphasis></prosody></speak>')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def synthesize(path):
    script = f'''
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$synth = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {{
    $synth.SelectVoice('Microsoft David Desktop')
    $format = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(16000,[System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen,[System.Speech.AudioFormat.AudioChannel]::Mono)
    $synth.SetOutputToWaveFile('{str(path).replace("'", "''")}',$format)
    $synth.SpeakSsml('{SSML.replace("'", "''")}')
}} finally {{ $synth.Dispose() }}
'''
    encoded = base64.b64encode(script.encode('utf-16-le')).decode('ascii')
    shell = shutil.which('pwsh') or shutil.which('powershell.exe')
    result = subprocess.run([shell, '-NoProfile', '-NonInteractive', '-EncodedCommand', encoded],
        timeout=30, capture_output=True, text=True,
        creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0)|getattr(subprocess, 'BELOW_NORMAL_PRIORITY_CLASS', 0))
    if result.returncode:
        raise RuntimeError(result.stderr[-1500:])


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--aifc', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or args.output.exists():
        raise ValueError('Existing lease and fresh output required')
    args.output.mkdir(parents=True)
    source = args.output/'source.wav'
    synthesize(source)
    samples, rate = read_wav(source)
    peak = max(map(abs, samples), default=0)
    audible = [i for i, value in enumerate(samples) if abs(value) > peak*.008]
    if not audible:
        raise ValueError('Synthetic announcer is silent')
    first = max(0, audible[0]-round(rate*.025))
    last = min(len(samples), audible[-1]+round(rate*.070)+1)
    samples = samples[first:last]
    mean = sum(samples)/len(samples)
    gain = 32767*.80/max(abs(value-mean) for value in samples)
    samples = [round((value-mean)*gain) for value in samples]
    fade = min(round(rate*.004), len(samples)//2)
    for i in range(fade):
        samples[i] = round(samples[i]*i/fade)
        samples[-1-i] = round(samples[-1-i]*i/fade)
    wav = args.output/'announcer.wav'
    write_wav(wav, samples, rate)
    args.aifc.parent.mkdir(parents=True, exist_ok=True)
    wav_to_aifc(wav, args.aifc, 16000)
    decoded, decoded_rate = decode_aifc(args.aifc.read_bytes())
    if decoded_rate != 16000 or not decoded:
        raise ValueError('Encoded announcer failed to decode')
    write_wav(args.output/'announcer-decoded.wav', decoded, decoded_rate)
    report = dict(schema='bomberman-announcer-source-v1', text=TEXT,
        kind='synthetic offline Windows speech', voice='Microsoft David Desktop', ssml=SSML,
        actor_imitation=False, source_sha256=sha(source), source_rate=rate,
        duration_seconds=len(samples)/rate, encoded_sample_rate=decoded_rate,
        peak=max(map(abs, samples)), rms=round(math.sqrt(sum(v*v for v in samples)/len(samples)), 3),
        wav_sha256=sha(wav), aifc_sha256=sha(args.aifc), aifc_bytes=args.aifc.stat().st_size,
        decoded_audition=str(args.output/'announcer-decoded.wav'))
    (args.output/'announcer.json').write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report, indent=2), flush=True)


if __name__ == '__main__':
    main()
