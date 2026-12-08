"""Exact uninstalled hurt-only overlay over an actually qualified229 prefix."""
import copy,hashlib,json,struct
from fractions import Fraction
from pathlib import Path
import yaml
from smashremix_extra.audio import vadpcm
from scripts.bomberman import audio_contract_v1 as EXPLOSION
from scripts.bomberman import physics_contract_v1 as PHYSICS

SCHEMA='bomberman-Hero-hurt0-prospective-role-v1'
PROFILE='hurt_audio_source/profile.json'
ORIGINAL='hurt_audio_source/hero-hurt0-original-16k.aifc'
SOUND='hero_hurt_0'
MAPPED='sounds/'+SOUND+'.aifc'
NEW_FILES={PROFILE,ORIGINAL,MAPPED}
SOURCE_ROW='0000003000003e80'
ENCODED_SHA='d61da4587b8b928d0bccc0787d213e5dfb4868644a6380db7a5892db92d668ac'
BOOK_SHA='3454c6ec26f678d7b9b4883282380e684185342e3b673835f39fec91681743b0'
ROM_SHA='e021ec484a88c528256dbff80617e599768b074b0918dcec081ecbf365386542'
PREFIX272_SHA='6f7263058bac6115901e4271a38b65079ed6741d92a90d30c61f80103882ffff'
PREFIX_MANIFEST_SHA='bd0aaf1e897b0a9ae34751036369440ce726d5159a0028a86f5e38f33a4c2844'
AUDITION_SHA='bbe1de89caa10ef511a3a486851a9c14eaa60c1a252d2df2065435198110a160'
AUDITION_CONTAINER_SHA='a371e8b3a03dca7230570fb47c389118159d5847b569145c7640dd542e85f5a1'
PREREQUISITES={'inventory':'3a58613acf6d01c95c8df7295043171e7eac6014fd15c456c773dbf0f2670a4f',
 'native-length':'8c8fc10aa338cc4fdbf3093a567d17decc29b27375e033363bd6088e75b09be4',
 'native-hurt':'ce7fa3bbc46a38656c91992b2a86c8b2dce3127f2b429e2c45e7c090351e18a2',
 'native-pitch':'c25ac7ee343a67a364a0c1ac721a0422d4e84495392cf3bb6218d2d62e722c7f'}


def sha(raw):return hashlib.sha256(raw).hexdigest()
def encode(value):return(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def inventory(folder):return{p.relative_to(folder).as_posix():sha(p.read_bytes())for p in sorted(Path(folder).rglob('*'))if p.is_file()}

def configuration(raw):
    cfg=yaml.safe_load(raw);before=copy.deepcopy(cfg)
    if cfg['attributes']['damaged_fgm']!='02B7'or cfg['sounds']!={'7FF0':EXPLOSION.SOUND}or cfg['sounds_special']!={'7FF0':dict(sample_rate=16000,fgm_type='VOICE',reverb=0,length=-1,loop=False)}:raise ValueError('Exact qualified NONE/7FF0 predecessor config required')
    cfg['attributes']['damaged_fgm']='7FF1';cfg['sounds']['7FF1']=SOUND;cfg['sounds_special']['7FF1']=dict(sample_rate=16000,fgm_type='VOICE',reverb=0,length=-1,loop=False)
    check=copy.deepcopy(cfg);check['attributes']['damaged_fgm']='02B7';del check['sounds']['7FF1'];del check['sounds_special']['7FF1']
    if check!=before:raise ValueError('Hurt overlay touched an unrelated config field')
    data=yaml.safe_dump(cfg,sort_keys=False,default_flow_style=None).encode('utf-8');return data.replace(b'\n',b'\r\n')if b'\r\n'in raw else data

def marker(raw):return dict(schema=SCHEMA,profile=PROFILE,profile_sha256=sha(raw),role='damaged_fgm',proposed_source_FGM='7FF1',audible_review_pending=True,installed=False)

def validate_legacy_asset(raw,audition):
    if len(raw)!=2326 or raw[:4]!=b'FORM'or raw[8:12]!=b'AIFC'or int.from_bytes(raw[4:8],'big')!=7406 or int.from_bytes(raw[0x16:0x1A],'big')!=3680 or raw[0xF0:0xF4]!=b'SSND'or int.from_bytes(raw[0xF4:0xF8],'big')!=2078 or raw[0xF8:0x100]!=bytes(8):raise ValueError('Exact legacy-FGM hurt0 layout/count required')
    if sha(raw[0x100:])!=ENCODED_SHA or sha(struct.pack('>II',2,4)+raw[0x70:0xF0])!=BOOK_SHA:raise ValueError('Source hurt0 payload/book changed')
    normal=raw[:4]+(len(raw)-8).to_bytes(4,'big')+raw[8:]
    if sha(normal)!=AUDITION_CONTAINER_SHA:raise ValueError('Legacy asset must change only the actual audition FORM word')
    parts={};at=12
    while at<len(raw):
        name=raw[at:at+4];size=int.from_bytes(raw[at+4:at+8],'big');end=at+8+size
        if at+8>len(raw)or end+(size&1)>len(raw)or name in parts:raise ValueError('Invalid independent IFF extent')
        parts[name]=raw[at+8:end];at=end+(size&1)
    if at!=len(raw)or set(parts)!={b'COMM',b'INST',b'APPL',b'SSND'}or parts[b'INST']!=bytes(20):raise ValueError('Exact no-loop original container roles required')
    comm=parts[b'COMM'];se=int.from_bytes(comm[8:10],'big');mantissa=int.from_bytes(comm[10:18],'big');rate=Fraction(mantissa,1<<63)*Fraction(2)**((se&0x7FFF)-16383)
    if struct.unpack_from('>HIH',comm)!=(1,3680,16)or comm[18:22]!=b'VAPC'or se&0x8000 or rate!=16000:raise ValueError('Independent mono3680/16bit/16k/VAPC COMM required')
    samples,rate=vadpcm.decode_aifc(raw)
    if(rate,len(samples))!=(16000,3680)or sha(struct.pack('<3680h',*samples))!=audition['PCM_LE_sha256']:raise ValueError('Legacy hurt0 tool-decoded source PCM/rate differs')
    if audition['source_ROM_sha256']!=ROM_SHA or audition['source_mapping_entry']!=SOURCE_ROW or not audition['passed']or audition['audible_voice_classification_or_install_accepted']:raise ValueError('Actual uninstalled source hurt0 audition required')
    return dict(encoded_bytes=2070,decoded_samples=3680,nominal_rate=16000,legacy_FORM=7406,source_frames_reencoded=False,PCM_LE_sha256=audition['PCM_LE_sha256'])

def validate_prefix(prefix):
    prefix=Path(prefix);manifest=json.loads((prefix/'source-manifest.json').read_bytes())
    if len(manifest['files'])!=229 or manifest.get('owned_hurt_audio')or any(n.startswith('hurt_audio_source/')for n in manifest['files']):raise ValueError('Actual unmodified qualified229 prefix required')
    if any(sha((prefix/n).read_bytes())!=h for n,h in manifest['files'].items()):raise ValueError('Prefix managed input mismatch')
    # These whole-package contracts apply to the real prefix before overlay.
    # The candidate is checked separately; it is never passed off as this prefix.
    audio=EXPLOSION.check_source(prefix,manifest);physics=PHYSICS.check_source(prefix,manifest)
    if audio is None or physics is None:raise ValueError('Both original selected profiles required')
    physical=inventory(prefix)
    if sha(encode(physical))!=PREFIX272_SHA or sha((prefix/'source-manifest.json').read_bytes())!=PREFIX_MANIFEST_SHA:raise ValueError('Exact actually qualified physical272 predecessor required')
    return manifest,physical


def validate_export(stage,prefix):
    """An export has229 managed files and two named producer reports, no scene."""
    stage,prefix=Path(stage),Path(prefix);manifest,physical=validate_prefix(prefix)
    if(stage/'source-manifest.json').read_bytes()!=(prefix/'source-manifest.json').read_bytes():raise ValueError('Fresh export manifest differs from full qualified predecessor')
    actual=inventory(stage);allowed=set(manifest['files'])|{'source-manifest.json','bomb-report.json','sprites-layout.json'}
    if set(actual)!=allowed or any(actual[n]!=physical[n]for n in manifest['files']):raise ValueError('Fresh229 export roles or exact managed source bytes differ')
    if EXPLOSION.check_source(stage,manifest)is None or PHYSICS.check_source(stage,manifest,prefix/'bomberman.blend')is None:raise ValueError('Fresh export lacks its qualified explosion/physics contracts')
    return manifest,actual

def expected_manifest(profile,profile_raw,config,asset):
    result=json.loads(profile['prefix_manifest_RAW']);result['files']['config.yaml']=sha(config)
    result['files'][ORIGINAL]=sha(asset);result['files'][MAPPED]=sha(asset);result['files'][PROFILE]=sha(profile_raw);result['owned_hurt_audio']=marker(profile_raw)
    return(json.dumps(result,indent=2)+'\n').encode()

def validate_candidate(candidate):
    candidate=Path(candidate);profile_raw=(candidate/PROFILE).read_bytes();profile=json.loads(profile_raw)
    if profile.get('schema')!=SCHEMA or profile.get('role')!='damaged_fgm'or profile.get('proposed_source_FGM')!='7FF1'or profile.get('audible_review_accepted')is not False or profile.get('installed')is not False:raise ValueError('Named uninstalled hurt role required')
    baseline=profile['prefix272_RAW'];actual=inventory(candidate)
    if sha(encode(baseline))!=PREFIX272_SHA or len(baseline)!=272 or set(actual)!=set(baseline)|NEW_FILES or set(baseline)&NEW_FILES:raise ValueError('Exact predecessor plus three declared hurt files required')
    for n,h in baseline.items():
        if n not in('config.yaml','source-manifest.json')and actual[n]!=h:raise ValueError('Hurt overlay changed protected input '+n)
    source_cfg=bytes.fromhex(profile['prefix_config_RAW_hex']);source_manifest=profile['prefix_manifest_RAW'].encode()
    if sha(source_cfg)!=baseline['config.yaml']or sha(source_manifest)!=baseline['source-manifest.json']:raise ValueError('Predecessor declarations do not match actual prefix inventory')
    audition_raw=profile['audition_RAW'].encode()
    if sha(audition_raw)!=AUDITION_SHA or json.loads(audition_raw)!=profile['audition']or {n:v['sha256']for n,v in profile['audition']['prerequisites'].items()}!=PREREQUISITES:raise ValueError('Actual source audition and native prerequisite identities required')
    config=configuration(source_cfg)
    if(candidate/'config.yaml').read_bytes()!=config:raise ValueError('Candidate config has undeclared deltas')
    asset=(candidate/ORIGINAL).read_bytes()
    if(candidate/MAPPED).read_bytes()!=asset:raise ValueError('Mapped hurt asset differs from source-role input')
    audio=validate_legacy_asset(asset,profile['audition'])
    if(candidate/'source-manifest.json').read_bytes()!=expected_manifest(profile,profile_raw,config,asset):raise ValueError('Candidate role/files/manifest differs from exact declaration')
    # Existing source and generated explosion input are byte-exact by the full
    # predecessor comparison above, without widening EXPLOSION's key guard.
    return dict(passed=True,schema=SCHEMA,physical_files=len(actual),managed_files=len(json.loads((candidate/'source-manifest.json').read_bytes())['files']),exact_new_paths=sorted(NEW_FILES),changed_prior_paths=['config.yaml','source-manifest.json'],hurt_audio=audio,old7FF0_and_physics_and_all_protected_inputs_RAW_exact=True,audible_voice_or_native_routing_or_install_accepted=False)
