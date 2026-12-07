"""Explicit16k derivative of the checked8k Hero explosion; no installation."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from smashremix_extra.audio import vadpcm


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1' or a.output.exists():
        raise ValueError('Existing sole lease and fresh output required')
    evidence=json.loads((a.source/'qualification.json').read_bytes())
    original=(a.source/'hero-normal-explosion-29.aifc').read_bytes()
    if not evidence['passed'] or evidence['ROM_sha256']!='e021ec484a88c528256dbff80617e599768b074b0918dcec081ecbf365386542':
        raise ValueError('Exact source-event extraction receipt required')
    if sha(original[0x100:])!=evidence['sample_sha256'] or len(original[0x100:])!=3078:
        raise ValueError('Original encoded sample changed')
    if sha(struct.pack('>II',2,4)+original[0x70:0xF0])!=evidence['book_sha256']:
        raise ValueError('Original predictor coefficients changed')
    source,rate=vadpcm.decode_aifc(original)
    source_pcm=struct.pack('>'+str(len(source))+'h',*source)
    if rate!=8000 or len(source)!=5472 or sha(source_pcm)!=evidence['decoded_PCM_sha256'] or max(map(abs,source))!=30921:
        raise ValueError('Exact decoded source identity required')
    target=[]
    for i,value in enumerate(source):
        following=source[i+1] if i+1<len(source) else value
        target.extend((value,round((value+following)/2)))
    if target[::2]!=source or len(target)!=10944:
        raise ValueError('Linear2x lost original even-grid values')
    playback=vadpcm.encode(target,16000)
    repeated=vadpcm.encode(target,16000)
    if playback!=repeated:
        raise ValueError('Existing encoder is not byte deterministic for these inputs')
    decoded,rate=vadpcm.decode_aifc(playback)
    if rate!=16000 or len(decoded)!=10944:
        raise ValueError('Derivative duration/rate contract differs')
    def snr(reference,actual):
        energy=sum(x*x for x in reference)
        error=sum((x-y)**2 for x,y in zip(reference,actual))
        return dict(db=10*math.log10(energy/error) if error else None,perfect=error==0,signal_energy=energy,error_energy=error)
    whole=snr(target,decoded);even=snr(source,decoded[::2])
    # This decoder clamps to +/-32767. Absence of rail values proves that no
    # output clamp occurred; a rail result is rejected rather than assumed safe.
    rails=sum(abs(x)>=32767 for x in decoded)
    passed=rails==0 and all(row['perfect'] or row['db']>=25 for row in (whole,even))
    a.output.mkdir(parents=True)
    (a.output/'hero-normal29-original-8k.aifc').write_bytes(original)
    (a.output/'hero-normal29-playback-16k.aifc').write_bytes(playback)
    vadpcm.write_wav(a.output/'hero-normal29-linear-reference-16k.wav',target,16000)
    vadpcm.write_wav(a.output/'hero-normal29-playback-decoded-16k.wav',decoded,16000)
    profile=dict(schema='hero-normal29-linear2x-16k-v1',passed=passed,
        source_extraction_sha256=sha((a.source/'qualification.json').read_bytes()),
        source_ROM_sha256=evidence['ROM_sha256'],event=evidence['event'],
        conversion='linear2x, nearest ties-to-even averages, final odd sample repeats final source',
        original_aifc_sha256=sha(original),original_adpcm_sha256=sha(original[0x100:]),
        original_book_sha256=sha(original[0x70:0xF0]),original_PCM_sha256=sha(source_pcm),
        target_PCM_sha256=sha(struct.pack('>'+str(len(target))+'h',*target)),
        playback_aifc_sha256=sha(playback),playback_adpcm_sha256=sha(playback[0x100:]),
        playback_book_sha256=sha(playback[0x70:0xF0]),
        decoded_PCM_sha256=sha(struct.pack('>'+str(len(decoded))+'h',*decoded)),
        source_rate=8000,source_samples=5472,playback_rate=16000,playback_samples=10944,duration_seconds=0.684,
        whole_clip_snr=whole,even_grid_snr=even,minimum_snr_db=25,decoder_rail_count=rails,
        decoded_peak=max(map(abs,decoded)),encoder_repeat_RAW_exact=True,
        original_archive_compressed_bytes_preserved=True,playback_is_lossless=False,
        additional_pitch_scale=1.0,gain=1.0,trim=False,loop=False,
        canonical_install=False,audition_accepted=False,compiled_readback=False,native_playback=False)
    (a.output/'profile.json').write_text(json.dumps(profile,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=passed,whole_SNR_db=whole['db'],even_SNR_db=even['db'],rails=rails,peak=profile['decoded_peak'])),flush=True)
    if not passed:
        raise ValueError('Derivative failed the predeclared25dB/no-rail gate; retained uninstalled')


if __name__=='__main__':
    main()
