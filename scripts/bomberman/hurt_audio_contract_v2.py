"""Reproducible owned hurt source, distinct from the private V1 trial."""
import base64,json,os,stat
from dataclasses import dataclass
from pathlib import Path,PurePosixPath
from types import MappingProxyType
from scripts.bomberman import hurt_audio_contract_v1 as V1

SCHEMA='bomberman-owned-hurt-source-v2'
PRIVATE_PROFILE_SHA='d8c1317a055d15743c9200178177855bbab2773e3803e085d8c83bb46911c138'
PROFILE=V1.PROFILE
NEW_FILES=frozenset(V1.NEW_FILES)


def relative(name):
    if not isinstance(name,str)or not name or '\\'in name or any(c in name for c in '\0:<>|"*?'):raise ValueError('Invalid owned-source relative path')
    p=PurePosixPath(name)
    if p.is_absolute()or p.as_posix()!=name or any(s in('.', '..')or s.endswith((' ','.'))for s in p.parts):raise ValueError('Noncanonical owned-source path')
    return p.parts


def chain(path,missing=False):
    p=Path(path)
    if not p.is_absolute()or '..'in p.parts:raise ValueError('Absolute contained source/output path required')
    for at in(*reversed(p.parents),p):
        try:s=os.lstat(at)
        except FileNotFoundError:
            if missing:continue
            raise
        if stat.S_ISLNK(s.st_mode)or getattr(s,'st_file_attributes',0)&0x400:raise ValueError('Reparse/symlink source or output path '+str(at))
        if at!=p and not stat.S_ISDIR(s.st_mode):raise ValueError('Nondirectory source/output ancestor')
    return p


def snapshot(root,maximum=275):
    root=chain(root);result={};folded=set();pending=[root]
    if not root.is_dir():raise ValueError('Actual source directory required')
    while pending:
        folder=pending.pop()
        for entry in os.scandir(folder):
            p=chain(Path(entry.path));mode=os.lstat(p).st_mode
            if stat.S_ISDIR(mode):pending.append(p)
            elif stat.S_ISREG(mode):
                name=p.relative_to(root).as_posix();relative(name)
                if name.casefold()in folded:raise ValueError('Case-colliding owned source paths')
                folded.add(name.casefold());result[name]=p.read_bytes()
                if len(result)>maximum:raise ValueError('Source inventory exceeds its declared bound')
            else:raise ValueError('Unsupported source filesystem object')
    return result


def source_profile(private_raw):
    if V1.sha(private_raw)!=PRIVATE_PROFILE_SHA:raise ValueError('Exact actual qualified private source profile required')
    return dict(schema=SCHEMA,role='damaged_fgm',source_key=0x7FF1,audible_review_accepted=False,
      private_v1=dict(sha256=PRIVATE_PROFILE_SHA,RAW_base64=base64.b64encode(private_raw).decode('ascii')))


def marker(raw):
    return dict(schema=SCHEMA,profile=PROFILE,profile_sha256=V1.sha(raw),role='damaged_fgm',source_key=0x7FF1,audible_review_pending=True)


def unpack_profile(raw):
    value=json.loads(raw);private_raw=base64.b64decode(value['private_v1']['RAW_base64'],validate=True)
    if raw!=V1.encode(source_profile(private_raw)):raise ValueError('Exact deterministic owned V2 profile required')
    # All paths in the historical audition record remain provenance data.
    # Neither this guard nor canonical repetition opens those artifact paths.
    return json.loads(private_raw)


def manifest(private,profile_raw,config,asset):
    value=json.loads(V1.expected_manifest(private,profile_raw,config,asset));value['owned_hurt_audio']=marker(profile_raw)
    return(json.dumps(value,indent=2)+'\n').encode()


@dataclass(frozen=True)
class GuardedV2:
    source_root:Path
    source_files:object
    predecessor_files:object


def guard_v2(package):
    package=chain(Path(package));files=snapshot(package);raw=files[PROFILE];private=unpack_profile(raw);baseline=private['prefix272_RAW']
    if V1.sha(V1.encode(baseline))!=V1.PREFIX272_SHA or len(baseline)!=272 or set(files)!=set(baseline)|NEW_FILES or set(baseline)&NEW_FILES:raise ValueError('Exact275 owned source paths required')
    if any(V1.sha(files[n])!=h for n,h in baseline.items()if n not in('config.yaml','source-manifest.json')):raise ValueError('Owned hurt source changed a protected predecessor input')
    cfg=bytes.fromhex(private['prefix_config_RAW_hex']);base_manifest=private['prefix_manifest_RAW'].encode()
    if V1.sha(cfg)!=baseline['config.yaml']or V1.sha(base_manifest)!=V1.PREFIX_MANIFEST_SHA:raise ValueError('Authenticated predecessor config/manifest differ')
    config=V1.configuration(cfg);asset=files[V1.ORIGINAL]
    if files['config.yaml']!=config or files[V1.MAPPED]!=asset:raise ValueError('Owned hurt config/audio roles differ')
    V1.validate_legacy_asset(asset,private['audition'])
    if files['source-manifest.json']!=manifest(private,raw,config,asset):raise ValueError('Owned source marker/files/manifest differ')
    predecessor={n:(cfg if n=='config.yaml'else base_manifest if n=='source-manifest.json'else files[n])for n in baseline}
    if {n:V1.sha(b)for n,b in predecessor.items()}!=baseline:raise ValueError('Complete reconstructed272 differs from the qualified predecessor')
    return GuardedV2(package,MappingProxyType(files),MappingProxyType(predecessor))


def materialize_predecessor(checked,destination,forbidden_roots=()):
    dest=chain(Path(destination),missing=True);chain(dest.parent)
    for other in(checked.source_root,*map(Path,forbidden_roots)):
        other=chain(other,missing=True)
        if dest==other or dest.is_relative_to(other)or other.is_relative_to(dest):raise ValueError('Predecessor/source/output roots overlap')
    if len(checked.predecessor_files)!=272:raise ValueError('Complete verified272 snapshot required')
    dest.mkdir(exist_ok=False)
    for name,raw in checked.predecessor_files.items():
        target=dest.joinpath(*relative(name));target.parent.mkdir(parents=True,exist_ok=True);chain(target.parent)
        with target.open('xb')as f:f.write(raw)
    if snapshot(dest,272)!=checked.predecessor_files:raise ValueError('Materialized predecessor readback differs')
    return dest
