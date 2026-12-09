"""Closed, uninstalled104 successor over immutable current public102.

Full visual pins remain unset until the actual complete transition review.
No native/allocation/public authority is inferred from this source contract.
"""
import copy
import hashlib
import json
from pathlib import Path
import struct
from scripts.subzero import entry_low_ready_public_contract_v1 as P
C=P.C

SCHEMA='subzero-ground-compact-private104-source65-v1'
PROFILE='motion_source/profile.json'
SCENE='motion_source/subzero-run-transitions-source65-v3.blend'
MARKER='own_ground_compact_private'
SOURCE='3e60f78e6b5c6bd306f01f19a2873b0930b6b42f8ee246fa4270ceda67cf2d88'
PREDECESSOR='451f67acf16cdc57fa893b64f2ca054a6e3522e2f84634eae0146c3964727e88'
AUTHOR='da195b2d05fb81950fcd47d81625f80092117df036b4d7fda414fe160b56e696'
SAVED_GEOMETRY='a61657ec7cfc2966fd75311fc483253deae72b70540ce5f1ed5da87405135d62'
SEAMS='c4c1efae17c8ea89def7d3e76370be496fa0fb29b7056cde4959011ff1650238'
FULL_VISUAL_REVIEW_SHA='8366220250dab6b50c694526d913fa586247d1b79a85cb05740847045f04d6d1'
FULL_VISUAL_CORE={'schema': 'subzero-source65-V3-root-complete-transition-critical-review-v1',
 'decision': 'ACCEPT_SOURCE65_GROUND_TRANSITIONS_FOR_PRIVATE104_EXPORT_ONLY',
 'source65_sha256': '3e60f78e6b5c6bd306f01f19a2873b0930b6b42f8ee246fa4270ceda67cf2d88',
 'authoring_sha256': 'da195b2d05fb81950fcd47d81625f80092117df036b4d7fda414fe160b56e696',
 'encodings_sha256': {'DASH': 'e4151172f93fdbf748330ca8fb1fb70e02e40e7c2473d05ad388b7cf8349b232',
                      'RUN_BRAKE': 'ec478e0d458075bb4d21c6eb6df0712e8e553c9b564e99f567c08dacf7155020'},
 'worker_independent_review_sha256': '00d4ebcd6edc888f1c7d186edf993e9aa2e6c075d5f121a5e7ef4b33bf53bab0',
 'native_actor_animation_heap_GC_AObj_File_GPU_public_manual_accepted': False,
 'required_next': 'Closed104 repeat export then matching native3-role consumer/real allocation, RUN2wraps and '
                  'explicitBRAKE STEP20; canonical102 unchanged.',
 'boards_personally_viewed': {'count': 32,
                              'canonical_JSON_sha256': '1e7c6ffc859f6e4cb6234b18db0a8bf26281e9a7dec35ae6ceae95969ce4dabd'},
 'represented_RAW_images_hash_checked': {'count': 488,
                                         'canonical_JSON_sha256': '7b976229bf4b00803114ea7f6a8a4008ccee262a668051e5826343a4cbe6baf0'},
 'GIFs_hash_checked': {'count': 16,
                       'canonical_JSON_sha256': '656b137b9007dbaf14ad0c96c9738ea2c1d9efde7a0aae030d075daefae3cd37'},
 'full_size_keys_personally_viewed': {'count': 18,
                                      'canonical_JSON_sha256': '5fbe7cea888b2984401e437d7e10348e19db1bd1b15ce94d036ba3a457ab451c'}}
MOTIONS={
 'RUN':dict(action='SUBZERO_RUN_EXACT_PLANE_CUBIC_V6',duration=20,loop=True,bytes=4876,
    sha256='d07e112169bc081a77c0eb7533481801420d10b2551748121a3ce90d4a908fc0',codec='subzero-four-arm-rotation-CUBIC-native16-v1'),
 'DASH':dict(action='SUBZERO_DASH_CANONICAL_TAIL_CUBIC_V3',duration=29,loop=False,bytes=7448,
    sha256='5b05093cbc414f5abee824180ae229b283787d68ace483fe850f5ef09ad5a688',codec='subzero-transition-six-rotation-CUBIC-native16-v1'),
 'RUN_BRAKE':dict(action='SUBZERO_BRAKE_CANONICAL_TAIL_CUBIC_V3',duration=30,loop=False,bytes=6788,
    sha256='b52a23b013cf52f8c87365961f44c73c073eea4672459ad0c70c05546e0b5325',codec='subzero-six-rotation-CUBIC-prefix-canonical-BRAKE20-LIN-v1')}
ARRAYS={
 'RUN':dict(shape=[81,26,9],sha256='10d9ab2bbab8d1bf3e81f7871fd5cbfe98bffc0eb6336766bb6a26c218bc97b7'),
 'DASH':dict(shape=[117,26,9],sha256='f25e3534c8b498069f03b34a3d597190e2cb2b29fc8093d32a38bf73dcdb712b'),
 'RUN_BRAKE':dict(shape=[121,26,9],sha256='34714f0fd6afb7a09cc1b4500686fa2e4d311f71d288d6e885c5b3b6c9f384f1')}
METADATA={'animation_sources.json','export-manifest.json'}
OVERLAYS=METADATA|{'animations/'+s+'.bin'for s in MOTIONS}
ADDITIONS={SCENE,PROFILE}


def equal(a,b):return json.dumps(a,sort_keys=True,allow_nan=False)==json.dumps(b,sort_keys=True,allow_nan=False)


def complete_pins():
    value=FULL_VISUAL_REVIEW_SHA
    if(type(value)is not str or len(value)!=64 or any(c not in'0123456789abcdef'for c in value)
            or type(FULL_VISUAL_CORE)is not dict or not FULL_VISUAL_CORE):
        raise ValueError('Actual complete source65 transition visual authority remains pending')


def validate_visual(raw):
    complete_pins()
    if type(raw)is not bytes or C.digest(raw)!=FULL_VISUAL_REVIEW_SHA:raise ValueError('Exact full coordinator visual review RAW required')
    core=visual_core(json.loads(raw))
    if not equal(core,FULL_VISUAL_CORE):raise ValueError('Actual full review subject/readset/scope differs')
    return core


def visual_core(review):
    if type(review)is not dict:raise ValueError('Actual root review object required')
    result={key:review[key]for key in('schema','decision','source65_sha256','authoring_sha256','encodings_sha256',
        'worker_independent_review_sha256','native_actor_animation_heap_GC_AObj_File_GPU_public_manual_accepted','required_next')}
    for key in('boards_personally_viewed','represented_RAW_images_hash_checked','GIFs_hash_checked','full_size_keys_personally_viewed'):
        rows=review[key]
        if type(rows)is not list:raise ValueError('Actual root readset list required')
        result[key]=dict(count=len(rows),canonical_JSON_sha256=C.digest(json.dumps(rows,sort_keys=True,separators=(',',':'),allow_nan=False).encode()))
    return result


def array_digest(values):
    import numpy as np
    a=np.asarray(values,dtype=float)
    if a.ndim!=3 or a.shape[1:]!=(26,9)or not np.isfinite(a).all():raise ValueError('Exact finite26x9 desired source arrays required')
    flat=[0. if float(v)==0. else float(v)for v in a.flat]
    return dict(shape=list(a.shape),sha256=hashlib.sha256(struct.pack('>'+str(len(flat))+'d',*flat)).hexdigest())


def report_for(slot):
    row=MOTIONS[slot];n=4 if slot=='RUN'else 6;emitted=(20 if slot=='RUN_BRAKE'else row['duration'])*n
    return dict(schema='subzero-ground-compact-typed-motion-report-v1',source_action=row['action'],duration_ticks=row['duration'],
        loop=row['loop'],native_flags=1,ordinary_body_DObjs=25,source_programs=26,packet_bytes=row['bytes'],packet_sha256=row['sha256'],
        codec=row['codec'],desired_source_array_digest=ARRAYS[slot],source_writer_control_rows=26*(row['duration']+1),
        source_fit_interval_records=row['duration']*n,emitted_CUB_intervals=emitted,non_emitted_source_fit_intervals=row['duration']*n-emitted,
        integer_endpoint_authority='source writer before20; canonical STEP/LIN from20 through30+8suffix'if slot=='RUN_BRAKE'else'source writer throughout',
        all_source_writer_integer_packet_codes_exact=slot!='RUN_BRAKE',new_native_allocation_compiled_or_public_accepted=False)


def validate_profile(profile):
    complete_pins()
    keys={'schema','scene','source65_sha256','predecessor102_RAW','predecessor_bindings_RAW','predecessor_manifest_patch','predecessor_packet_hex','source_authorities','proposal'}
    if type(profile)is not dict or set(profile)!=keys:raise ValueError('Exact closed104 owned profile fields required')
    if profile['schema']!=SCHEMA or profile['scene']!=SCENE or profile['source65_sha256']!=SOURCE:raise ValueError('Unknown source65 role/schema')
    raw=profile['predecessor102_RAW'];text=profile['predecessor_bindings_RAW'];patch=profile['predecessor_manifest_patch'];packets=profile['predecessor_packet_hex']
    if type(raw)is not dict or len(raw)!=102 or raw.get('export-manifest.json')!=PREDECESSOR or set(packets)!=set(MOTIONS):raise ValueError('Actual complete public102 reverse projection required')
    if type(text)is not str or C.digest(text.encode())!=raw['animation_sources.json']:raise ValueError('Historical bindings RAW differs')
    for slot,text in packets.items():
        if type(text)is not str or C.digest(bytes.fromhex(text))!=raw['animations/'+slot+'.bin']:raise ValueError('Historical native packet differs')
    if(type(patch)is not dict or set(patch)!={'schema','animations','files'}or patch['schema']!=P.SCHEMA
            or set(patch['animations'])!=set(MOTIONS)or set(patch['files'])|{'export-manifest.json'}!=set(raw)
            or any(row['sha256']!=raw[name]for name,row in patch['files'].items())):raise ValueError('Exact public102 manifest reverse operands required')
    auth=profile['source_authorities']
    if set(auth)!={'authoring_sha256','saved_geometry_sha256','physical_seams_sha256','full_visual_review_core','full_visual_review_sha256'}:raise ValueError('Unknown source authority fields')
    if(auth['authoring_sha256']!=AUTHOR or auth['saved_geometry_sha256']!=SAVED_GEOMETRY or auth['physical_seams_sha256']!=SEAMS
            or auth['full_visual_review_sha256']!=FULL_VISUAL_REVIEW_SHA):raise ValueError('Actual saved source geometry/seam authority differs')
    if not equal(auth['full_visual_review_core'],FULL_VISUAL_CORE):raise ValueError('Owned compact actual root-review core differs')
    expected=dict(source_actions=65,protected_parent_actions=63,active_animation_roles=61,native_flags=1,ordinary_body_DObjs=25,
        source_programs=26,source_desired_array_digests=ARRAYS,all_source_writer_integer_codes_exact=False,
        native_allocation_compiled_GPU_public_manual_accepted=False)
    if not equal(profile['proposal'],expected):raise ValueError('Unknown codec/source scope or native-positive claim')
    return patch


def historical_manifest(current,profile):
    patch=validate_profile(profile);old=copy.deepcopy(current)
    if old.pop(MARKER,None)is None:raise ValueError('Explicit current104 marker required for reverse projection')
    old['schema']=patch['schema'];old['files']=patch['files']
    for slot,row in patch['animations'].items():old['animations'][slot]=row
    if C.digest(C.encode(old))!=PREDECESSOR:raise ValueError('Whole predecessor102 manifest cannot be recovered RAW exact')
    P.validate_review(old[P.MARKER]['root_review_RAW'].encode())
    return old


def bindings(profile):
    validate_profile(profile);result=json.loads(profile['predecessor_bindings_RAW'])
    if MARKER in result:raise ValueError('Predecessor already has a ground successor')
    active={s:r for s,r in result.items()if isinstance(r,dict)and'action'in r}
    if len(active)!=61:raise ValueError('Exact61 predecessor roles required')
    for slot,row in MOTIONS.items():
        if active[slot]['loop']is not row['loop']:raise ValueError('Original ground clock/loop changed')
        result[slot]=dict(action=row['action'],loop=row['loop'])
    result['_status']='Private source65 compact ground-motion trial. Actual source geometry/visual approved; matching native consumer, allocation, compiled, public and manual acceptance pending. Predecessor RUN claims are historical for these3roles.'
    result[MARKER]=dict(scene=SCENE,source_sha256=SOURCE,role_actions={s:r['action']for s,r in MOTIONS.items()},native_flags=1,
        predecessor102_metadata_historical_for_ground_roles=True,native_allocation_GPU_public_manual_accepted=False)
    return result


def manifest(package,profile):
    validate_profile(profile);current=C.read(C.safe(package,'export-manifest.json'))
    old=current if C.digest(C.encode(current))==PREDECESSOR else historical_manifest(current,profile)
    result=copy.deepcopy(old);result['schema']=SCHEMA
    for slot,row in MOTIONS.items():result['animations'][slot]=dict(action=row['action'],report=report_for(slot),markers=old['animations'][slot]['markers'])
    result[MARKER]=dict(profile=PROFILE,profile_sha256=C.sha(C.safe(package,PROFILE)),source65_sha256=SOURCE,
        predecessor_public102_manifest_sha256=PREDECESSOR,source_authoring_sha256=AUTHOR,full_visual_review_sha256=FULL_VISUAL_REVIEW_SHA,
        native_allocation_compiled_GPU_public_manual_accepted=False)
    result['files']={name:dict(bytes=C.safe(package,name).stat().st_size,sha256=C.sha(C.safe(package,name)))for name in sorted((set(profile['predecessor102_RAW'])|ADDITIONS)-{'export-manifest.json'})}
    return result


def guard(package):
    package=Path(package);profile=C.read(C.safe(package,PROFILE));validate_profile(profile);actual=C.inventory(package);old=profile['predecessor102_RAW']
    if set(actual)!=set(old)|ADDITIONS or len(actual)!=104:raise ValueError('Exact predecessor102 plus two owned source paths required')
    if any(actual[n]!=h for n,h in old.items()if n not in OVERLAYS):raise ValueError('Protected97 predecessor payloads changed')
    if actual[SCENE]!=SOURCE:raise ValueError('Actual saved source65 changed')
    for slot,row in MOTIONS.items():
        if actual['animations/'+slot+'.bin']!=row['sha256']:raise ValueError('Reviewed typed ground packet changed')
    if(C.safe(package,'animation_sources.json').read_bytes()!=C.encode(bindings(profile))or C.safe(package,'export-manifest.json').read_bytes()!=C.encode(manifest(package,profile))):raise ValueError('Complete104 bindings/metadata ledger differs')
    return dict(profile=profile,RAW=actual)


def project_public102(package,output,profile):
    package,output=Path(package),Path(output);validate_profile(profile)
    if output.exists():raise FileExistsError('Preserve every owned predecessor projection')
    output.mkdir(parents=True)
    old=historical_manifest(C.read(C.safe(package,'export-manifest.json')),profile)
    replacements={'animation_sources.json':profile['predecessor_bindings_RAW'].encode(),'export-manifest.json':C.encode(old)}
    replacements.update({'animations/'+s+'.bin':bytes.fromhex(text)for s,text in profile['predecessor_packet_hex'].items()})
    for name,h in profile['predecessor102_RAW'].items():
        data=replacements[name]if name in replacements else C.safe(package,name).read_bytes()
        if C.digest(data)!=h:raise ValueError('Owned public102 projection differs: '+name)
        path=output/name;path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb')as stream:stream.write(data)
    view=P.guard(output)
    if view['RAW']!=profile['predecessor102_RAW']:raise ValueError('Full unchanged public102 guard/projection failed')
    return view
