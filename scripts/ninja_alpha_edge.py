"""Matched MK4 material correction with an exact, guarded predecessor.

Use coverage-based texture edges instead of thresholding antialiased coverage.
No geometry, texture, rig, animation, source scene or resource length changes.
The ordinary old guards remain strict and inspect a real reconstructed package.
"""
from pathlib import Path
from datetime import datetime,timezone
import argparse,base64,copy,hashlib,json,os,shutil,struct,subprocess,sys,tempfile
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import target,chain,read_donor

MARKER='native_alpha_edge_fix'
PROFILE='render_source/alpha-edge-profile.json'
SCHEMA='mk4-native-coverage-texture-edge-v1'
SUBJECTS={'SubZero':('export-manifest.json','1d65f72cfbb5a0528544bc51eb2f12956f865e7c9d786e75d9bbd4f584dac303'),
          'Scorpion':('source-manifest.json','aa51588706c91e8b80c479f9529cc4b1cd9ef5ffb77e9932a455ab657d9600b7')}
def sha(raw):return hashlib.sha256(raw).hexdigest()
def enc(value):return (json.dumps(value,indent=2,allow_nan=False)+'\n').encode()
def files(folder):return {p.relative_to(folder).as_posix():p.read_bytes()for p in folder.rglob('*')if p.is_file()}
def write(folder,name,data):
    p=folder/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
def old_guard(name,folder,stage=False):
    if name=='SubZero':
        from scripts.subzero.ground_compact_public_contract_v1 import guard
        return guard(folder)
    from scripts.scorpion.spear_damage_contract import verify_current
    return verify_current(folder,stage=stage)

def patch(raw,profile):
    """Change only inline RDP state; retain every offset/relocation and texel."""
    assert sha(raw)in {row[1]for row in SUBJECTS.values()},'Unknown MK4 model subject'
    out=bytearray(raw);roots=set()
    for level in ('high_offset','low_offset'):
        for joint in profile['joints']:
            root=target(raw,profile['descriptor'][level]+joint['index']*44+4)
            if root:roots.add(root) # NULL TopN/root rows own no display list.
    records=[];seen=set();cutouts=0
    for root in sorted(roots):
        if root in seen:continue
        saw_cutout=False;initialized=False;coverage=False;pending=False;last_combiner=None
        for pc in range(root,len(raw)-7,8):
            seen.add(pc);a,b=struct.unpack_from('>II',raw,pc);op=a>>24
            replacement=None
            if op==0xFC:last_combiner=pc
            if (a,b)==(0xE2001E01,1):
                assert initialized and not pending
                assert last_combiner is not None
                ca,cb=struct.unpack_from('>II',raw,last_combiner)
                assert (ca,cb)==(0xFC121824,0xFF33FFFF)
                # Cutout alpha comes from the texture. SHADE alpha is also
                # used by native fog, so it must not erase these texels.
                mask=(7<<21)|(7<<18)|(7<<12)|(7<<9)|(7<<3)|7
                new_cb=(cb&~mask)|(7<<21)|(7<<18)|(7<<12)|(1<<9)|(7<<3)|1
                old_combine=raw[last_combiner:last_combiner+8]
                new_combine=struct.pack('>II',ca|0x7E00,new_cb)
                out[last_combiner:last_combiner+8]=new_combine
                records.append(dict(offset=last_combiner,before=old_combine.hex(),after=new_combine.hex()))
                replacement=(a,0);saw_cutout=True;pending=True;cutouts+=1
            elif a==0xF9000000 and pending:
                assert b==0x80
                # Set only CVG_X_ALPHA. The native fighter blender, fog,
                # depth, coverage selection and antialiasing stay inherited.
                replacement=(0xE2001300,0x1000);coverage=True;pending=False
            elif (a,b)==(0xE2001E01,0):
                initialized=True
                if saw_cutout:replacement=(0xE2001300,0);coverage=False
            elif op==0xDE:
                raise ValueError('Nested material DL requires an explicit extension')
            if replacement:
                before=raw[pc:pc+8];after=struct.pack('>II',*replacement)
                assert before!=after;out[pc:pc+8]=after
                records.append(dict(offset=pc,before=before.hex(),after=after.hex()))
            if op==0xDF:
                assert not coverage and not pending,'Material coverage state leaks outside part'
                break
        else:raise ValueError('Unterminated owned part display')
    assert cutouts==13
    candidates={i for i in range(0,len(raw)-15,8)if raw[i:i+16]==bytes.fromhex('E2001E0100000001F900000000000080')}
    assert len(candidates)==13 and candidates<=seen
    assert chain(raw,8)==chain(out,8),'Relocation chain changed'
    changed={i for row in records for i in range(row['offset'],row['offset']+8)}
    assert len(raw)==len(out)and all(a==b for i,(a,b)in enumerate(zip(raw,out))if i not in changed)
    return bytes(out),records

def layer(name,old):
    manifest_name,_=SUBJECTS[name];old_model=old['character.bin']
    new_model,records=patch(old_model,json.loads(old['profile.json']))
    profile=dict(schema=SCHEMA,character=name,producer_sha256=sha(Path(__file__).read_bytes()),
        predecessor_SHA256={n:sha(b)for n,b in old.items()},
        predecessor_manifest_base64=base64.b64encode(old[manifest_name]).decode(),
        model_before_sha256=sha(old_model),model_after_sha256=sha(new_model),patches=records,
        model_bytes=len(new_model),cutout_materials=13,resource_length_unchanged=True,
        meshes_texels_rig_Actions_animation_packets_Main_unchanged=True,
        source='Nintendo RDP Programming12.7.4: G_AC_NONE with TEX_EDGE',
        hardware_acceptance=False)
    proof=enc(profile);manifest=copy.deepcopy(json.loads(old[manifest_name]))
    manifest[MARKER]=dict(schema=SCHEMA,profile=PROFILE,profile_sha256=sha(proof),
        model_sha256=sha(new_model),historical_guards_apply_to_exact_reconstructed_predecessor=True,
        actual_Gfx_GPU_readback_required=True,hardware_acceptance=False)
    if name=='SubZero':
        manifest['files']['character.bin']['sha256']=sha(new_model)
        manifest['files'][PROFILE]=dict(bytes=len(proof),sha256=sha(proof))
        manifest['model']['character_sha256']=sha(new_model)
    else:
        manifest['character_sha256']=sha(new_model)
        manifest['matched_outputs']['character.bin'].update(sha256=sha(new_model),raw_stage_sha256=sha(new_model))
        manifest['reference_files'][PROFILE]=dict(bytes=len(proof),sha256=sha(proof),raw_stage_sha256=sha(proof),raw_source_asset=False)
    result=dict(old);result.update({'character.bin':new_model,PROFILE:proof,manifest_name:enc(manifest)})
    return result

def predecessor(name,current):
    manifest_name,_=SUBJECTS[name];p=json.loads(current[PROFILE]);assert p['schema']==SCHEMA and p['character']==name
    assert p['producer_sha256']==sha(Path(__file__).read_bytes())
    raw=bytearray(current['character.bin'])
    for row in p['patches']:
        at=row['offset'];assert raw[at:at+8].hex()==row['after'];raw[at:at+8]=bytes.fromhex(row['before'])
    assert sha(raw)==p['model_before_sha256']
    old={n:b for n,b in current.items()if n!=PROFILE};old['character.bin']=bytes(raw)
    old[manifest_name]=base64.b64decode(p['predecessor_manifest_base64'],validate=True)
    assert {n:sha(b)for n,b in old.items()}==p['predecessor_SHA256']
    assert layer(name,old)==current,'Whole corrected package differs from its recipe'
    return old

def guard(folder,*,check_old=True):
    folder=Path(folder);current=files(folder);name=json.loads(current[PROFILE])['character']
    old=predecessor(name,current)
    if check_old:
        with tempfile.TemporaryDirectory(prefix='mk4-original-')as tmp:
            projection=Path(tmp)/name
            for n,b in old.items():write(projection,n,b)
            old_guard(name,projection)
    return dict(name=name,files=current,old=old)

def prepare(name,source,out):
    assert not out.exists();old_guard(name,source);old=files(source)
    for n,b in layer(name,old).items():write(out,n,b)
    assert guard(out)['old']==old

def export(source,out,*,blender='C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'):
    assert os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1'and not out.exists()
    view=guard(source);name=view['name'];out.mkdir(parents=True)
    original=out/'predecessor'
    for n,b in view['old'].items():write(original,n,b)
    if name=='Scorpion':
        from scripts.scorpion.spear_damage_pipeline import export as repeat
        repeat(original,out/'source-repeat/package',blender=blender)
        repeated=out/'source-repeat/package';old_guard(name,repeated,stage=True)
    else:
        _,main,model=read_donor(ROOT/'smashremix/roms/original.z64');donor=out/'donor'
        write(donor,'main.bin',main);write(donor,'character.bin',model)
        # The frozen source65 public exporter deliberately permits only its
        # character's artifact root. Preserve that check without rebasing it.
        # Frozen nested source projections have long descriptive filenames;
        # keep the top-level scratch name short for Blender's Windows I/O.
        repeat_out=ROOT/'artifacts/subzero'/('ae'+datetime.now(timezone.utc).strftime('%H%M%S%f'))
        args=[str(blender),'--background','--threads','2','--factory-startup','--disable-autoexec','--python-exit-code','1',
            '--python',str(ROOT/'scripts/subzero/export_ground_compact_public_v1.py'),'--','--package',str(original),
            '--donor-dir',str(donor),'--output-dir',str(repeat_out)]
        with(out/'source.stdout.log').open('wb')as so,(out/'source.stderr.log').open('wb')as se:
            subprocess.run(args,cwd=ROOT,stdout=so,stderr=se,check=True)
        repeated=repeat_out/'package';old_guard(name,repeated)
    raw=files(repeated)
    assert {n:raw[n]for n in view['old']}==view['old']and set(raw)-set(view['old'])<= {'report.json'}
    fresh=layer(name,{n:raw[n]for n in view['old']});assert fresh==view['files']
    for n,b in fresh.items():write(out/'package',n,b)
    assert guard(source)['files']==guard(out/'package')['files']==fresh
    result=dict(passed=True,character=name,files=len(fresh),fresh_source_repeat_exact=True,
        material_patch_repeated=True,model_geometry_texture_animation_Main_unchanged=True,installed=False,
        actual_source_repeat=str(repeated))
    write(out,'export.json',enc(result));return result

def install(stage,target,backup):
    view=guard(stage);assert files(target)==view['old']and not backup.exists()
    for n,b in view['old'].items():write(backup,n,b)
    for n,b in view['files'].items():
        if view['old'].get(n)!=b:write(target,n,b)
    assert guard(target)['files']==view['files']

def run_pipeline(args,package):
    assert os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1'
    legacy=('create_if_missing','source_candidate','install_staged','author_ice_shot','replace_ice_shot','grab_runtime',
            'motion_audit','air_evidence','taunt_evidence','menu_evidence','entry_study','entry_capture','blend','runtime_update',
            'install_stage','icon_study','icon_capture','portrait_study','portrait_capture','menu_study','taunt_study',
            'taunt_voice_proof','special_air_study','air_study','motion_study','dash_study','special_study','runtime_update_evidence')
    assert not any(getattr(args,n,None)for n in legacy),'Corrected material export uses owned source only'
    name=guard(package)['name'];out=ROOT/'artifacts'/name.lower()/'alpha-edge-exports'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f')
    result=export(package,out,blender=str(getattr(args,'blender','C:/Program Files/Blender Foundation/Blender 5.2/blender.exe')))
    print(json.dumps(dict(result,stage=str(out/'package'),canonical_unchanged=True)))

def main():
    p=argparse.ArgumentParser();p.add_argument('mode',choices=('prepare','export','guard'));p.add_argument('--fighter',choices=tuple(SUBJECTS))
    p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path);a=p.parse_args()
    assert os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1'
    if a.mode=='prepare':prepare(a.fighter,a.source,a.output)
    elif a.mode=='export':print(json.dumps(export(a.source,a.output)))
    else:print(json.dumps(dict(passed=True,character=guard(a.source)['name'])))
if __name__=='__main__':main()
