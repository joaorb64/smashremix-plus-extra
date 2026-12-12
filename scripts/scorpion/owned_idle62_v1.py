"""DISABLED proposed explicit Scorpion62 role; legacy61 is a distinct subject.

No study receipt, artifact fallback, historical checksum override or Blender
import belongs in this portable host guard. Publication remains Root-owned.
"""
import ast,copy,hashlib,json,os,stat
from pathlib import Path
from scripts.scorpion.source_contract import PACKAGE
ROOT=PACKAGE.parents[1]
MARKER='owned_idle_source.json'
SCHEMA='scorpion-owned62-neutral-Idle-closed183-source-v2'
ACTION='SCORPION_IDLE_NEUTRAL_ELBOWS_V2'
OVERLAYS={'scorpion.blend','animation_sources.json','animations/IDLE.bin','source-manifest.json'}
PUBLIC_QUALIFICATION_SHA=None
PUBLIC_MANIFEST_SHA=None
PUBLIC_PAYLOAD_SHA=None

def need(value,message):
    if not value:raise ValueError(message)
def sha(path):
    with Path(path).open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(value):return hashlib.sha256(canonical(value)).hexdigest()
def guard_code_AST():
    tree=ast.parse(Path(__file__).read_bytes());hits=set()
    for node in tree.body:
        if isinstance(node,ast.Assign)and len(node.targets)==1 and isinstance(node.targets[0],ast.Name)and node.targets[0].id in {'PUBLIC_QUALIFICATION_SHA','PUBLIC_MANIFEST_SHA','PUBLIC_PAYLOAD_SHA'}:
            hits.add(node.targets[0].id);node.value=ast.Constant(None)
    need(len(hits)==3,'Only the three publication constants are outside the guard recipe identity')
    return hashlib.sha256(ast.dump(tree,include_attributes=False).encode()).hexdigest()
def issha(value):return type(value)is str and len(value)==64 and all(c in'0123456789abcdef'for c in value)
def relative(name):
    p=Path(name);return type(name)is str and not p.is_absolute()and '\\'not in name and ':'not in name and '..'not in p.parts and p.as_posix()==name
def inventory(package):
    package=Path(package).absolute()
    for parent in [*reversed(package.parents),package]:
        if parent.exists():
            st=parent.lstat();need(not parent.is_symlink()and not getattr(st,'st_file_attributes',0)&stat.FILE_ATTRIBUTE_REPARSE_POINT,'Owned source path contains reparse component')
    need(package.is_dir(),'Explicit regular source directory required');files={}
    for folder,dirs,names in os.walk(package,followlinks=False):
        for name in [*dirs,*names]:
            p=Path(folder)/name;s=p.lstat();need(not p.is_symlink()and not getattr(s,'st_file_attributes',0)&stat.FILE_ATTRIBUTE_REPARSE_POINT,'Reparse/symlink is not an owned source input')
            if p.is_file():
                n=p.relative_to(package).as_posix();need(relative(n)and stat.S_ISREG(s.st_mode),'Regular owned relative input required');files[n]=p
    return files
def check_record(record):
    fields={'schema','qualification_SHA','payload_RAW','payload_SHA','original182_RAW','original61_fingerprints','current62_fingerprints','source_assets','original_bindings_text','binding_document','source_manifest','routine_code_RAW','guard_AST_SHA','history'}
    need(type(record)is dict and set(record)==fields and record['schema']==SCHEMA,'Exact explicit owned62 manifest schema/domain required')
    old,new=record['original182_RAW'],record['payload_RAW']
    need(type(old)is dict and type(new)is dict and len(old)==len(new)==182 and set(old)==set(new)and OVERLAYS<=set(old)and MARKER not in new,'Actual old182/current182 payload domain plus separate marker required')
    need(all(relative(n)and issha(h)for n,h in [*old.items(),*new.items()]),'Exact complete source payload identities required')
    need(all(new[n]==h for n,h in old.items()if n not in OVERLAYS),'Only scene/bindings/Idle/manifest can differ from actual current61')
    need(all(old[n]!=new[n]for n in OVERLAYS),'Exactly four public payload overlays required')
    need(record['payload_SHA']==digest(new),'Canonical complete182 payload aggregate differs')
    before,after=record['original61_fingerprints'],record['current62_fingerprints']
    need(type(before)is dict and type(after)is dict and len(before)==61 and set(after)==set(before)|{ACTION}and ACTION not in before,'All61 complete records plus the single new62 Action required')
    need(all(issha(h)for h in [*before.values(),*after.values()])and all(after[n]==h for n,h in before.items()),'Any original Action identity change is forbidden')
    bindings=record['binding_document'];need(type(bindings)is dict and type(bindings.get('bindings'))is dict and len(bindings['bindings'])==58 and bindings['bindings']['IDLE']['action']==ACTION,'Actual58 bindings and explicit new Idle source Action required')
    original=record['original_bindings_text'];need(type(original)is str and hashlib.sha256(original.encode('utf-8')).hexdigest()==old['animation_sources.json'],'Exact original58 binding document required')
    expected=copy.deepcopy(json.loads(original));expected['bindings']['IDLE']['action']=ACTION;need(expected==bindings,'Only Idle action alias may change in actual58 binding document')
    need(all(row['action']in after for row in bindings['bindings'].values()),'Active bindings must name actual saved Actions')
    manifest=record['source_manifest'];need(type(manifest)is dict and manifest.get('schema')=='scorpion-owned62-matched-neutral-Idle-v1'and manifest.get('own_idle62')is True and manifest.get('private_Idle_loop_source62')is not True,'Actual public62 metadata; no private/legacy schema projection')
    need(set(manifest['animations'])==set(bindings['bindings'])and manifest['animations']['IDLE']['sha256']==new['animations/IDLE.bin']and manifest['blend_sha256']==new['scorpion.blend']and manifest['bindings_sha256']==new['animation_sources.json'],'Current manifest actual source/packet/bindings joins required')
    need(type(record['source_assets'])is dict and set(record['source_assets'])=={'meshes','materials','material_properties','bones','rig_transform','rotation_modes','packed_images'},'Complete original selected scene/rig/asset contract required')
    code=record['routine_code_RAW'];need(type(code)is dict and code and all(relative(n)and n.startswith('scripts/')and issha(h)for n,h in code.items()),'Locked supported routine implementation identities required')
    need('scripts/scorpion/owned_idle62_v1.py'not in code and issha(record['guard_AST_SHA']),'Guard uses the exact AST with three publication constants excluded; no RAW hash cycle')
    need(issha(record['qualification_SHA']),'Actual combined qualification digest required, without loading artifact receipts')
    history_record(record)
    return record
def guard(package):
    package=Path(package)
    if not(package/MARKER).exists():
        need(not(package/'private_idle_loop_source.json').exists(),'Private source62 cannot fall through to the historical default exporter')
        return None
    need(all(issha(x)for x in(PUBLIC_QUALIFICATION_SHA,PUBLIC_MANIFEST_SHA,PUBLIC_PAYLOAD_SHA)),'Owned62 public/native qualification remains disabled')
    files=inventory(package);need(MARKER in files and sha(files[MARKER])==PUBLIC_MANIFEST_SHA,'Exact final public marker required')
    record=check_record(json.loads(files[MARKER].read_bytes()));need(record['qualification_SHA']==PUBLIC_QUALIFICATION_SHA and record['payload_SHA']==PUBLIC_PAYLOAD_SHA,'Exact accepted public role required')
    need(record['guard_AST_SHA']==guard_code_AST(),'Exact supported source guard methods required')
    need(set(files)==set(record['payload_RAW'])|{MARKER}and len(files)==183,'No missing/extra/stale183 source inputs allowed')
    need(all(sha(files[n])==h for n,h in record['payload_RAW'].items()),'Complete current182 source payload differs')
    need(json.loads(files['animation_sources.json'].read_bytes())==record['binding_document']and json.loads(files['source-manifest.json'].read_bytes())==record['source_manifest'],'Actual current metadata differs from owned role')
    need(all(sha(ROOT/n)==h for n,h in record['routine_code_RAW'].items()),'Supported routine code differs')
    alpha_model_identity(package,record)
    return dict(files=files,record=record,source_Actions=62,active_native_clips=58,physical_inputs=183,legacy61_eligibility=False)


def history_record(record):
    """Lossless documentary identities; never bytes or eligibility for old scene."""
    h=record['history'];need(type(h)is dict and set(h)=={'original_manifest_text','original_Idle_hex','private183_RAW'},'Exact typed historical identity fields required')
    text=h['original_manifest_text'];need(type(text)is str and hashlib.sha256(text.encode()).hexdigest()==record['original182_RAW']['source-manifest.json'],'Original182 manifest text differs')
    prior=json.loads(text);need(prior['schema']=='scorpion-mk4-matched-spear-growth-v17'and prior['own_grounded_entry']is True and len(prior['animations'])==58,'Exact original61/58 role history required')
    old=bytes.fromhex(h['original_Idle_hex']);need(len(old)==16292 and hashlib.sha256(old).hexdigest()==record['original182_RAW']['animations/IDLE.bin'],'Historical Idle packet identity differs')
    private=h['private183_RAW'];need(type(private)is dict and len(private)==183 and set(private)==set(record['original182_RAW'])|{'private_idle_loop_source.json'}and all(relative(n)and issha(v)for n,v in private.items()),'Exact inert private183 evidence ledger required')
    need(all(private[n]==record['payload_RAW'][n]for n in private if n not in {'private_idle_loop_source.json','source-manifest.json'}),'Public payload must equal the accepted private scene/packets/assets; only marker/manifest metadata changes')
    current=record['source_manifest'];expected=copy.deepcopy(prior)
    expected.update(schema='scorpion-owned62-matched-neutral-Idle-v1',own_idle62=True,blend_sha256=record['payload_RAW']['scorpion.blend'],bindings_sha256=record['payload_RAW']['animation_sources.json'])
    # Existing matched-byte metadata is changed for precisely the three real
    # resource/source overlays. The new marker is an explicit separate role.
    for n in ('scorpion.blend','animation_sources.json','animations/IDLE.bin'):expected['matched_outputs'][n]=copy.deepcopy(current['matched_outputs'][n])
    expected['animations']['IDLE']=copy.deepcopy(current['animations']['IDLE'])
    need(current==expected,'Owned62 manifest changes unrelated historical metadata')
    need(current['animations']['IDLE']['duration_ticks']==275 and current['animations']['IDLE']['markers']==prior['animations']['IDLE']['markers'],'Idle timing/markers remain the original275 tick loop')
    return h

def historical_facts(package):
    """Typed historical proof facts attached to a validated CURRENT62 role.

    No old Blender bytes are reconstructed, checksum overridden or current
    source62 role presented to a legacy source61 baseline_subject function.
    """
    view=guard(package);need(view is not None,'Explicit current owned62 role required')
    r=view['record'];h=history_record(r)
    return dict(role='current-owned62-with-typed-historical-proof-facts',current=view,
        original_manifest=json.loads(h['original_manifest_text']),
        original_scene_identity=dict(SHA=r['original182_RAW']['scorpion.blend'],Action_fingerprints=r['original61_fingerprints'],bytes_not_available=True,current_scene_is_not_historical_scene=True),
        original_Idle=bytes.fromhex(h['original_Idle_hex']))

def historical_layer(package,label):
    facts=historical_facts(package)
    modules={'entrance':('entrance_contract','entrance-source.json'),'icons':('icon_contract','stock-hud-source.json'),'portrait':('portrait_contract','portrait-source.json'),'menus':('menu_contract','menu-source.json'),'taunt':('taunt_contract','taunt-source.json'),'continuity':('special_air_contract','continuity-source.json'),'air':('air_contract','air-source.json'),'motion':('motion_contract','motion-source.json')}
    need(label in modules,'Explicit historical layer only')
    import importlib
    name,leaf=modules[label];module=importlib.import_module('scripts.scorpion.'+name)
    proof=json.loads((Path(package)/leaf).read_bytes());prior,evidence=module.validate_proof(proof)
    return dict(role='historical-proof-facts-from-current-owned62',label=label,proof=proof,prior=prior,evidence=evidence,current_role=facts['current'],old_scene_identity=facts['original_scene_identity'])

def historical_raw_identity(package,name):
    """Return a historical RAW digest, never fabricated file contents."""
    facts=historical_facts(package);r=facts['current']['record']
    need(relative(name)and name in r['original182_RAW'],'Only recorded original182 identity is available')
    return r['original182_RAW'][name]

def alpha_model_identity(package,record):
    """Reproduce only the unchanged selected13-material model correction.

    This does not materialize a predecessor scene/package or earn its guards.
    """
    p=Path(package);profile=json.loads((p/'render_source/alpha-edge-profile.json').read_bytes())
    need(profile['schema']=='mk4-native-coverage-texture-edge-v1'and profile['character']=='Scorpion'and profile['cutout_materials']==13,'Explicit selected Scorpion13 material role required')
    raw=(p/'character.bin').read_bytes();need(len(raw)==198352 and hashlib.sha256(raw).hexdigest()==profile['model_after_sha256']==record['payload_RAW']['character.bin'],'Actual selected alpha-correct model identity differs')
    old=bytearray(raw);ranges=[]
    for row in profile['patches']:
        at=row['offset'];need(type(at)is int and at%8==0 and 0<=at<=len(old)-8 and len(bytes.fromhex(row['before']))==len(bytes.fromhex(row['after']))==8,'Exact inline8-byte alpha patch role required')
        need(old[at:at+8].hex()==row['after']and not any(max(at,a)<min(at+8,b)for a,b in ranges),'Actual alpha patch bytes overlap/differ')
        ranges.append((at,at+8));old[at:at+8]=bytes.fromhex(row['before'])
    need(hashlib.sha256(old).hexdigest()==profile['model_before_sha256'],'Actual retained before-alpha model identity differs')
    from scripts import ninja_alpha_edge as E
    need(profile['producer_sha256']==sha(Path(E.__file__)),'Exact alpha state producer changed')
    rebuilt,patches=E.patch(bytes(old),json.loads((p/'profile.json').read_bytes()))
    need(rebuilt==raw and patches==profile['patches'],'Only exact registered material-command correction is accepted')
    return dict(selected_model_exact=True,cutout_materials=13,geometry_UV_texture_rig_bytes_changed=False,historical_scene_or_runtime_visibility_accepted=False)
