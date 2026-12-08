"""Checked source/playback contract for Bomberman's explicit Hero audio profile."""
import hashlib
import json
import math
from pathlib import Path
import struct
import yaml

from smashremix_extra.audio import vadpcm

SCHEMA='hero-normal29-linear2x-16k-v1'
SOUND='hero_normal_explosion_29'
SYMBOL='Bomberman.FGM.HERO_NORMAL_EXPLOSION_29'
INPUTS=('hero-normal29-original-8k.aifc','hero-normal29-playback-16k.aifc','profile.json')
ANCHOR=b'lli a0, 0 // retain the current small-explosion sound once'
REPLACEMENT=('lli a0, '+SYMBOL+' // Hero normal explosion, explicit stock16k derivative').encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def runtime(template):
    if template.count(ANCHOR)!=1:
        raise ValueError('Exact one-shot explosion audio anchor required')
    return template.replace(ANCHOR,REPLACEMENT,1)


def marker(profile_bytes):
    return dict(schema=SCHEMA,profile_sha256=sha(profile_bytes),source_directory='audio_source',symbol=SYMBOL)


def check_source(source,manifest):
    source=Path(source)
    enabled=manifest.get('owned_audio')
    directory=source/'audio_source'
    if enabled is None:
        cfg=yaml.safe_load((source/'config.yaml').read_bytes())
        managed_audio=any(name.startswith(('audio_source/','sounds/')) for name in manifest.get('files',{}))
        if directory.exists() or (source/'sounds').exists() or managed_audio or cfg.get('sounds') or cfg.get('sounds_special'):
            raise ValueError('Audio inputs or mappings lack an explicit selected profile')
        return None
    if enabled.get('schema')!=SCHEMA or set(p.name for p in directory.iterdir())!=set(INPUTS):
        raise ValueError('Incomplete or unknown Hero audio source profile')
    profile_bytes=(directory/'profile.json').read_bytes()
    if enabled!=marker(profile_bytes):raise ValueError('Selected audio profile identity differs')
    cfg=yaml.safe_load((source/'config.yaml').read_bytes())
    if cfg.get('sounds') not in (None,{}, {'7FF0':SOUND}):
        raise ValueError('Unrelated source sound mappings require a separate matched update')
    settings={'7FF0':dict(sample_rate=16000,fgm_type='VOICE',reverb=0,length=-1,loop=False)}
    if cfg.get('sounds_special') not in (None,{},settings):
        raise ValueError('Unrelated source sound settings require a separate matched update')
    sounds=source/'sounds'
    if sounds.exists() and set(p.name for p in sounds.iterdir())!={SOUND+'.aifc'}:
        raise ValueError('Unexpected source sound files outside the selected profile')
    profile=json.loads(profile_bytes)
    if profile.get('schema')!=SCHEMA or profile.get('passed') is not True or profile.get('source_ROM_sha256')!='e021ec484a88c528256dbff80617e599768b074b0918dcec081ecbf365386542':
        raise ValueError('Qualified source Hero audio profile required')
    original=(directory/INPUTS[0]).read_bytes();playback=(directory/INPUTS[1]).read_bytes()
    if sha(original)!=profile['original_aifc_sha256'] or sha(playback)!=profile['playback_aifc_sha256']:
        raise ValueError('Audio input bytes changed')
    if sounds.exists() and (sounds/(SOUND+'.aifc')).read_bytes()!=playback:
        raise ValueError('Mapped sound differs from the checked playback input')
    if sha(original[0x100:])!='c9cd199a56ff50dd5b7f63f5a0366f78c8efb446ca3c968f989f302f06999942':
        raise ValueError('Original Hero sample identity differs')
    src,rate=vadpcm.decode_aifc(original);decoded,out_rate=vadpcm.decode_aifc(playback)
    if rate!=8000 or len(src)!=5472 or out_rate!=16000 or len(decoded)!=10944:
        raise ValueError('Explicit source/playback rate and duration required')
    if sha(struct.pack('>5472h',*src))!='e74e0a71b502f1b8d98c673c945581c994a496ecd3670adf7a1908c445563da7':
        raise ValueError('Original decoded source identity differs')
    target=[]
    for i,value in enumerate(src):target.extend((value,round((value+(src[i+1] if i+1<len(src) else value))/2)))
    for reference,actual in ((target,decoded),(src,decoded[::2])):
        signal=sum(x*x for x in reference);error=sum((x-y)**2 for x,y in zip(reference,actual))
        if error and 10*math.log10(signal/error)<25:raise ValueError('Playback fell below the declared25dB gate')
    if any(abs(x)>=32767 for x in decoded) or profile['additional_pitch_scale']!=1.0 or profile['gain']!=1.0 or profile['trim'] or profile['loop']:
        raise ValueError('Unqualified audio gain, loop, pitch or clipping change')
    return dict(marker=enabled,profile=profile,files={name:sha((directory/name).read_bytes()) for name in INPUTS})
