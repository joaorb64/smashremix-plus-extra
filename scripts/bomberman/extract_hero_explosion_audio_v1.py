"""Target only Hero's source-traced normal-bomb explosion29, read-only ROM.

No canonical installation, gain, trimming, resampling or re-encoding. The
container retains the original compressed frames and predictor coefficients.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from smashremix_extra.audio import vadpcm

ROM_SHA = 'e021ec484a88c528256dbff80617e599768b074b0918dcec081ecbf365386542'
COMMIT = 'a07c57e1ee9bd20d054a7180017d30f5aa86d70f'


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rom', type=Path, required=True)
    p.add_argument('--primary', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1' or a.output.exists():
        raise ValueError('Existing sole lease and fresh output required')
    rom = a.rom.read_bytes()
    if sha(rom) != ROM_SHA:
        raise ValueError('Exact source Hero US ROM required')
    sources = json.loads((a.primary/'downloads.json').read_bytes())
    evidence = []
    for name in ('src/code/69AA0.c','src/code/70C40.c','src/boot/17930.c','src/boot/38D0.c'):
        row = next(r for r in sources if r['path']==name)
        local = a.primary/('38D0.c' if name=='src/boot/38D0.c' else name.replace('/','__'))
        data = local.read_bytes()
        if sha(data)!=row['sha256'] or hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()!=row['blob']:
            raise ValueError('Pinned primary source hash mismatch')
        evidence.append(dict(row,url=f'https://github.com/bomberhackers/bmhero/blob/{COMMIT}/{name}'))
    def word(at):
        return struct.unpack_from('>I',rom,at)[0]
    # Actual main-code segment is RAM=ROM+8000DAE0. Retain every compiled
    # sound call in this constructor rather than picking a nearby constant.
    target = 0x0C000000 | ((0x800177D8 >> 2) & 0x03FFFFFF)
    calls = []
    for ram in range(0x8007E76C,0x8007EBEC,4):
        at = ram-0x8000DAE0
        if word(at)==target:
            calls.append(dict(PC=hex(ram),ROM=hex(at),words=[hex(word(at+i)) for i in range(-16,12,4)]))
    if len(calls)!=4:
        raise ValueError('Exact four source-supported explosion sound branches required')
    mapping = rom[0x229650:0x229A60]
    control = rom[0x229A60:0x230D50]
    if struct.unpack_from('>HH',mapping)!=(0x5431,129) or struct.unpack_from('>HH',control)!=(0x4231,2):
        raise ValueError('Exact Hero mapping/control revisions and counts required')
    record = mapping[4+0x29*8:4+0x29*8+8]
    if record.hex()!='0029003000001f40':
        raise ValueError('Source-traced normal explosion29 record changed')
    bank_id, program, sound_index, flags, reserved, pitch = struct.unpack('>4B2H',record)
    def field(at, size):
        if not 0<=at<=len(control)-size:
            raise ValueError('Control pointer escaped proven bank extent')
        return control[at:at+size]
    def u32(at):
        return struct.unpack('>I',field(at,4))[0]
    bank = u32(4+bank_id*4)
    instruments, bank_flags, pad, rate, percussion = struct.unpack('>HBBII',field(bank,12))
    if (bank,instruments,bank_flags,pad,rate,percussion)!=(0x70D0,128,0,0,32000,0) or program>=instruments:
        raise ValueError('Unexpected native selected bank header')
    instrument = u32(bank+12+program*4)
    count = struct.unpack('>H',field(instrument+14,2))[0]
    if instrument!=0x2518 or count!=1 or sound_index>=count:
        raise ValueError('Unexpected selected instrument/count')
    sound = u32(instrument+16+sound_index*4)
    envelope,keymap,wavetable = struct.unpack('>3I',field(sound,12))
    if (sound,envelope,keymap,wavetable)!=(0x2508,0x2450,0x2460,0x24F0):
        raise ValueError('Selected ALSound graph differs')
    env = field(envelope,16); key = field(keymap,6)
    base,length,kind,wflags,padding,loop,book = struct.unpack('>IIBBHII',field(wavetable,20))
    if (base,length,kind,wflags,padding,loop,book)!=(0x5F4F8,0xC06,0,0,0,0,0x2468):
        raise ValueError('Unsupported selected wave encoding/layout')
    order,predictors = struct.unpack('>II',field(book,8))
    if (order,predictors)!=(2,4):
        raise ValueError('Exact supported predictor dimensions required')
    coefficients = field(book+8,8*order*predictors*2)
    sample_at = 0x230D50+base
    if length%9 or not 0x230D50<=sample_at<sample_at+length<=0x38A1F0:
        raise ValueError('Selected sample escapes conservative next-region bound')
    sample = rom[sample_at:sample_at+length]
    if any(header>>4>12 or header&15>=predictors for header in sample[::9]):
        raise ValueError('Unsupported original VADPCM frame header')
    frames = length//9*16
    table = [[list(struct.unpack_from('>8h',coefficients,(p*order+j)*16)) for j in range(order)] for p in range(predictors)]
    # Existing fixed-layout writer supplies the container only. Replace its
    # dummy payload with the exact original encoded bytes; no sample encode.
    header = bytearray(vadpcm.encode([0]*16,pitch,(order,predictors,table))[:0x100])
    struct.pack_into('>I',header,4,frames*2+46)
    struct.pack_into('>I',header,0x16,frames)
    struct.pack_into('>I',header,0xF4,length+8)
    if header[0x70:0xF0]!=coefficients:
        raise ValueError('Container changed the original predictor coefficients')
    packed = bytes(header)+sample
    decoded, decoded_rate = vadpcm.decode_aifc(packed)
    if decoded_rate!=pitch or len(decoded)!=frames:
        raise ValueError('Existing decoder did not consume the complete original sample')
    a.output.mkdir(parents=True)
    (a.output/'hero-normal-explosion-29.aifc').write_bytes(packed)
    vadpcm.write_wav(a.output/'hero-normal-explosion-29.wav',decoded,pitch)
    pcm = struct.pack('>'+str(len(decoded))+'h',*decoded)
    report = dict(passed=True,schema='bomberman-Hero-normal-explosion29-source-extraction-v1',
        ROM_sha256=ROM_SHA,source_commit=COMMIT,primary_sources=evidence,compiled_constructor_sound_calls=calls,
        event='normal bomb objID8, type0 explosion, gFireCount<2 => ID29; other types/counts use distinct branches',
        mapping_sha256=sha(mapping),control_sha256=sha(control),mapping_record=record.hex(),mapping_control_byte3_uninterpreted=flags,
        bank=hex(bank),program=program,sound=hex(sound),envelope=hex(envelope),keymap=hex(keymap),wavetable=hex(wavetable),
        envelope_sha256=sha(env),keymap_bytes=key.hex(),book_sha256=sha(field(book,8)+coefficients),
        sample_ROM_begin=hex(sample_at),sample_ROM_end=hex(sample_at+length),sample_bytes=length,sample_sha256=sha(sample),
        order=order,predictors=predictors,loop_pointer=None,decoded_capacity=frames,decoded_samples=len(decoded),
        nominal_bank_rate=rate,event_pitch_numerator=pitch,event_pitch_denominator=32000,event_pitch_ratio=pitch/32000,
        decoded_audition_rate=pitch,decoded_PCM_sha256=sha(pcm),peak=max(abs(x) for x in decoded),
        decoded_saturation_count=sum(abs(x)>=32767 for x in decoded),
        original_compressed_frames_and_predictor_bytes_preserved=True,source_ROM_unchanged=sha(a.rom.read_bytes())==ROM_SHA,
        gain_or_trim_or_resample_or_reencode=False,gameplay_spatial_mix_or_RSP_playback_reconstructed=False,
        canonical_install=False,manual_audition_accepted=False)
    (a.output/'qualification.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=True,samples=len(decoded),rate=pitch,duration=len(decoded)/pitch,peak=report['peak'])),flush=True)


if __name__=='__main__':
    main()
