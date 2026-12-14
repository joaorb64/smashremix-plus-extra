"""Disabled public activation; explicit required285 owned69 source contract.

Routine guard reads only its source and locked supported code. It never opens
private study/readiness/export receipts. The one-time projector is separate.
"""
import hashlib,json,stat
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
SCHEMA='bomberman-owned69-EntryWait-IDLE-closed285-source-v2'
PROFILE='run_followthrough_source/profile.json';SCENE='run_followthrough_source/bomberman-run69.blend';BACKUP='bomberman.blend1'
SCENE_SHA='9db6443def0bccbc03b0ce43725af72c6148375b034e0d1484881b5caa7a1d99'
RUN_SHA='cc15fba803145e4d622432f88d7949bf86a23d5f46aa5f6b576622857eb861b4'
OLD_RUN_SHA='6d0ba67a7444f09e65e316eee63164137e23c1dd1fe970343247a6219fc35523'
PAYLOAD_MAP_SHA='6600436c1803363ec91a9051e0d00182248606f526fa1961803a45c32546cbe8'
ACTION='BOMBERMAN_RUN_FOLLOW_V7'
OLD12=('JAB1','JAB2','JAB3','FTILT','FSMASH','JUMP_SQUAT','JUMP','JUMP_AERIAL','FALL','LAND','NSP_GROUND','NSP_AIR')
SLOTS=(*OLD12,'RUN')
PUBLIC_QUALIFICATION_SHA='ba9370d9c37497eeca5768e1340e2e103fa00afdad77c24658015ea0006266ad'
PUBLIC_PROFILE_SHA='2d4bca3aee03e2ea5b579debef3bb9be48854c55e4e709619d83a1dccb10876d'
PUBLIC_MANIFEST_SHA='08f969b8d8d7ef236ffd3b5383d665f3790ee967a76bd3b63d56f6d1933d9a28'
# The same owned scene and motion set are used by R6 and the larger-bomb package.
# Each row binds the payload inventory to its matching profile and manifest.
PACKAGE_REVISIONS = {
    PAYLOAD_MAP_SHA: (PUBLIC_PROFILE_SHA, PUBLIC_MANIFEST_SHA),
    '3a015b873785211c67a2d2d130dd5887f13b43170e3b946c85e1faa8c6df1260': (
        '26707f4e024c8c9bc989f61a1cc8bf305d3e859cbe87705e5adacb7e3b717fa1',
        '172184b94931b80e4b85603c9e58ca55150eee4bc98f717da4f5355ef44d9ead',
    ),
}
def need(x,m):
    if not x:raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def encoded(x):return(json.dumps(x,indent=2,allow_nan=False)+'\n').encode()
def safe(p):
    p=Path(p).absolute()
    for a in[*reversed(p.parents),p]:
        if a.exists():need(not a.is_symlink()and not getattr(a.lstat(),'st_file_attributes',0)&0x400,'Reparse path refused')
    return p
def source_files(source):
    source=safe(source);out={}
    for f in sorted(source.rglob('*')):
        safe(f)
        if f.is_file():out[f.relative_to(source).as_posix()]=f.read_bytes()
        need(len(out)<=286,'Owned69 exact source domain exceeded')
    return out
def source_payload(source):
    """Structural source identity only; never public/native authorization."""
    f=source_files(source);need(len(f)==285+(BACKUP in f),'Exactly required285 plus named optional backup')
    p=json.loads(f[PROFILE]);need(p['schema']==SCHEMA and p['actual_source_Actions']==69 and p['original_source_Actions']==68 and p['new_Action']==ACTION,'Explicit owned69 role required; feedback68/private69 projection forbidden')
    if BACKUP in f:need(sha(f[BACKUP])==p['optional_backup_SHA256'],'Named optional original backup must remain exact if present')
    actual={n:sha(b)for n,b in f.items()if n not in(PROFILE,'source-manifest.json',BACKUP)}
    need(len(actual)==283 and sha(canonical(actual)) in PACKAGE_REVISIONS and actual==p['required283_payload_SHA256'],'Entire exact source/native payload identity differs')
    need(sha(f[SCENE])==p['active_scene_sha256']==SCENE_SHA and p['active_scene']==SCENE and sha(f['animations/RUN.bin'])==RUN_SHA,'Actual qualified source69 scene/RUN differs')
    need(sum(n.startswith('animations/')and n.endswith('.bin')for n in f)==199,'Complete199 motion set required')
    need(len(p['complete69_Action_record_SHA256'])==69 and p['complete69_Action_record_SHA256'][ACTION]==p['new_Action_record_SHA256'],'Complete69 record identity required')
    need(set(p['source129_local_matrix_SHA256'])=={'OLD','NEW'}and all(set(v)=={str(i/4)for i in range(129)}for v in p['source129_local_matrix_SHA256'].values()),'Complete old/new129 source matrix identities required')
    need(len(p['immutable_boot_debt_keys'])==58 and {x[3]for x in p['immutable_boot_debt_keys']}=={18,23},'Exact58 inherited boot observation identities required')
    need(p['old_RUN_SHA256']==OLD_RUN_SHA and p['global_fractional2_accepted']is False and p['integer_bound']==p['changed_geometry_quarter_bound']==p['floor_bound']==2 and p['TS_bound']==2e-5,'Exact source quality contract required')
    need(all((ROOT/n).is_file()and sha((ROOT/n).read_bytes())==h for n,h in p['routine_code_SHA256'].items()),'Exact supported sampler/producer code differs')
    m=json.loads(f['source-manifest.json']);marker=m['owned_RUN69'];need(marker['schema']==SCHEMA and marker['profile']==PROFILE and marker['profile_sha256']==sha(f[PROFILE])and marker['actual_source_Actions']==69,'Owned69 manifest/marker join differs')
    need(m['active_source_scene']==SCENE and m['blend_sha256']==SCENE_SHA and all(n in f and sha(f[n])==h for n,h in m['files'].items()),'Every managed payload differs')
    return dict(files=f,profile=p,manifest=m,required_core_files=285,physical_files=len(f),public_or_native_authorization=False)
def guard(source):
    need(all(type(x)is str and len(x)==64 for x in(PUBLIC_QUALIFICATION_SHA,PUBLIC_PROFILE_SHA,PUBLIC_MANIFEST_SHA)),'Owned69 public route disabled pending actual combined source/media/native/default qualification')
    checked=source_payload(source)
    revision = sha(canonical(checked['profile']['required283_payload_SHA256']))
    identity = sha(checked['files'][PROFILE]), sha(checked['files']['source-manifest.json'])
    need(identity == PACKAGE_REVISIONS[revision], 'Profile and manifest must match the exact owned69 package revision')
    return checked
