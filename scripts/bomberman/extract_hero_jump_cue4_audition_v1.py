"""Uninstalled dry Hero cue4 audition from qualified native source/event/rate."""
import argparse,hashlib,json,math,os,struct,sys,wave
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from smashremix_extra.audio import vadpcm
from scripts.bomberman.extract_hero_explosion_audio_v1 import ROM_SHA
sha=lambda b:hashlib.sha256(b).hexdigest()

def chunks(data):
    if data[:4]!=b'FORM'or data[8:12]!=b'AIFC'or int.from_bytes(data[4:8],'big')!=len(data)-8:raise ValueError('Ordinary audition FORM extent differs')
    out={};at=12
    while at<len(data):
        if at+8>len(data):raise ValueError('Partial IFF chunk header')
        name=data[at:at+4];size=int.from_bytes(data[at+4:at+8],'big');end=at+8+size
        if end+(size&1)>len(data)or name in out:raise ValueError('Truncated/duplicate IFF chunk')
        if size&1 and data[end]!=0:raise ValueError('Invalid IFF padding')
        out[name]=data[at+8:end];at=end+(size&1)
    if at!=len(data):raise ValueError('IFF chunks do not consume container')
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in('rom','inventory','native-length','native-jump','native-pitch','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1'or a.output.exists():raise ValueError('Existing sole lease and fresh audition required')
    raw=a.rom.read_bytes();inv=json.loads(a.inventory.read_bytes());length=json.loads(a.native_length.read_bytes());jump=json.loads(a.native_jump.read_bytes());pitch=json.loads(a.native_pitch.read_bytes())
    if sha(raw)!=ROM_SHA or not inv['all_graphs_valid']or len(inv['rows'])!=129 or not length['passed']or length['native_cases']!=129 or not jump['passed']or jump['native_cases']!=8 or not pitch['passed']or pitch['native_cases']!=2:raise ValueError('Complete actual graph/frame/jump/pitch prerequisites required')
    if any(x.get('ROM_SHA256',x.get('ROM_sha256',x.get('source_ROM_sha256')))!=ROM_SHA for x in(inv,length,jump,pitch))or length['inventory_sha256']!=sha(a.inventory.read_bytes())or pitch['inventory_SHA256']!=sha(a.inventory.read_bytes()):raise ValueError('Prerequisite source/inventory identities differ')
    for name,clip in[('ground-new-slow',6),('ground-new-fast',9)]:
        c=next(x for x in jump['cases']if x['name']==name)
        if [x['args']for x in c['sounds']]!=[['0x0','0x0','0x4','0xffffffff']]or c['actual_frame4_upward_velocity']!=33.33333206176758 or not any(s['name']=='animation_select'and s['args']==['0x0','0x0',hex(clip),'0x1']for s in c['services']):raise ValueError('Actual independent jump event anchors differ')
    row=inv['rows'][4];native=next(x for x in length['rows']if x['row_id']==4);rate_case=next(x for x in pitch['cases']if x['source_row']==4)
    if(row['sample_bytes'],row['adpcm_order'],row['adpcm_predictors'],row['loop_pointer'],native['native_wave_bytes'],native['whole_frames'],rate_case['native_ratio_word'],rate_case['declared_output_rate'])!=(2628,2,4,0,2628,292,'0x3f000000',32000):raise ValueError('Exact qualified no-tail/no-loop cue4 required')
    ratio=struct.unpack('>f',int(rate_case['native_ratio_word'],16).to_bytes(4,'big'))[0];rate=rate_case['declared_output_rate']*ratio
    if rate!=16000:raise ValueError('Actual native pitch result does not imply nominal16k')
    rate=int(rate);frames=native['whole_frames']*16;at=row['sample_ROM_begin'];sample=raw[at:at+row['sample_bytes']];control=raw[0x229A60:0x230D50];book=row['book_or_union_word'];coefficients=control[book+8:book+8+128]
    if len(coefficients)!=128 or sha(sample)!=row['encoded_sha256']or sha(control[book:book+136])!=row['book_sha256']or any(h>>4>12 or h&15>=4 for h in sample[::9]):raise ValueError('Source frames/book differ')
    table=[[list(struct.unpack_from('>8h',coefficients,(i*2+j)*16))for j in range(2)]for i in range(4)]
    header=bytearray(vadpcm.encode([0]*16,rate,(2,4,table))[:0x100]);struct.pack_into('>I',header,0x16,frames);struct.pack_into('>I',header,0xF4,len(sample)+8)
    # Standalone audition: proper compressed FORM size. This is deliberately
    # not FGM's decoded-size legacy container; no canonical sound is changed.
    packed=header+sample;struct.pack_into('>I',packed,4,len(packed)-8);packed=bytes(packed);parts=chunks(packed)
    if set(parts)!={b'COMM',b'INST',b'APPL',b'SSND'}:raise ValueError('Unexpected audition chunks')
    comm=parts[b'COMM'];channels,count,bits=struct.unpack_from('>HIH',comm);se=int.from_bytes(comm[8:10],'big');mantissa=int.from_bytes(comm[10:18],'big');extended=Fraction(mantissa,1<<63)*Fraction(2)**((se&0x7FFF)-16383)
    if(channels,count,bits,extended,comm[18:22])!=(1,4672,16,Fraction(16000),b'VAPC')or se&0x8000:raise ValueError('Independent COMM sample count/rate/type differs')
    appl=parts[b'APPL'];n=appl[4];pos=5+n+(1-(n&1));version,order,predictors=struct.unpack_from('>3H',appl,pos)
    if appl[:4]!=b'stoc'or appl[5:5+n]!=b'VADPCMCODES'or(version,order,predictors)!=(1,2,4)or appl[pos+6:]!=coefficients:raise ValueError('Independent original predictor bytes differ')
    offset,block=struct.unpack_from('>II',parts[b'SSND']);payload=parts[b'SSND'][8+offset:]
    if block!=0 or offset!=0 or payload!=sample or parts[b'INST']!=bytes(20):raise ValueError('Independent source SSND/no-loop container differs')
    decoded,decoded_rate=vadpcm.decode_aifc(packed);again,again_rate=vadpcm.decode_aifc(packed)
    if decoded!=again or decoded_rate!=again_rate or(decoded_rate,len(decoded))!=(16000,4672)or any(type(x)is not int or not -32768<=x<=32767 for x in decoded):raise ValueError('Complete deterministic tool decode differs')
    a.output.mkdir(parents=True);wav=a.output/'hero-jump-start-cue4-dry-uninstalled.wav';aifc=a.output/'hero-jump-start-cue4-audition-only.aifc';aifc.write_bytes(packed);vadpcm.write_wav(wav,decoded,rate)
    pcm=struct.pack('<'+str(len(decoded))+'h',*decoded)
    with wave.open(str(wav),'rb')as w:
        if(w.getnchannels(),w.getsampwidth(),w.getframerate(),w.getnframes(),w.getcomptype())!=(1,2,16000,4672,'NONE')or w.readframes(4673)!=pcm:raise ValueError('Independent WAV extent/PCM differs')
    wd=wav.read_bytes()
    if wd[:4]!=b'RIFF'or int.from_bytes(wd[4:8],'little')!=len(wd)-8 or len(pcm)!=9344:raise ValueError('WAV RIFF/data extent differs')
    report=dict(passed=True,schema='Hero-cue4-uninstalled-dry-audition-v1',source_ROM_sha256=ROM_SHA,prerequisites={n:dict(path=str(getattr(a,n.replace('-','_'))),sha256=sha(getattr(a,n.replace('-','_')).read_bytes()))for n in('inventory','native-length','native-jump','native-pitch')},source_mapping_entry=row['mapping_entry_hex'],source_sample_ROM=[at,at+len(sample)],encoded_bytes=2628,encoded_sha256=sha(sample),book_sha256=row['book_sha256'],original_coefficient_bytes=128,source_envelope_hex=row['envelope_hex'],sample_rate=16000,decoded_samples=4672,duration_seconds=.292,PCM_LE_sha256=sha(pcm),peak=max(abs(x)for x in decoded),RMS=math.sqrt(sum(x*x for x in decoded)/len(decoded)),clipped_samples=sum(x in(-32768,32767)for x in decoded),exact_leading_zero_samples=next((i for i,x in enumerate(decoded)if x),len(decoded)),exact_trailing_zero_samples=next((i for i,x in enumerate(reversed(decoded))if x),len(decoded)),container_sha256=sha(packed),WAV_sha256=sha(wd),decoder_sha256=sha(Path(vadpcm.__file__).read_bytes()),source_frames_reencoded=False,gain_trim_resample=False,ordinary_audition_FORM_size=len(packed)-8,FGM_legacy_decoded_FORM_size_if_future_game_container=frames*2+46,container_installable_under_current_FGM_contract=False,native_jump_start_request_association_under_typed_boundaries=True,tool_decoded_source_audio=True,native_PCM_output_equivalence=False,native_envelope_gain_pan_mix_or_hardware_playback_accepted=False,audible_voice_classification_or_install_accepted=False,canonical_changed=False,source_ROM_unchanged=sha(a.rom.read_bytes())==ROM_SHA)
    if not report['source_ROM_unchanged']:raise ValueError('Source ROM changed')
    (a.output/'audition.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(passed=True,samples=4672,rate=16000,duration=.292,installed=False)))

if __name__=='__main__':main()
