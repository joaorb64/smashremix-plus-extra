"""Copy-only complete uninstalled Hero grab proposal; never copy to canonical."""
import argparse,hashlib,json,os,re,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman.prepare import PACKAGE,load_folder
from scripts.bomberman.grab_data import TAKES,FLAGS,BOUND_ACTIONS,moveset
import figatree as FT
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Existing root sole lease required')
    p=argparse.ArgumentParser();p.add_argument('--readiness',type=Path,required=True);p.add_argument('--study',type=Path,required=True);p.add_argument('--author-sha256',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    ready=json.loads(a.readiness.read_bytes())
    for name,want in {**ready['helper_sha256'],**ready['baseline_RAW']}.items():
        if sha(ROOT/name)!=want:raise ValueError('Frozen Bomberman input changed '+name)
    study=a.study.resolve();out=a.output.resolve();author=json.loads((study/'authoring.json').read_bytes())
    if out.exists()or not out.is_relative_to(ROOT/'artifacts/bomberman'):raise ValueError('Fresh own artifact stage required')
    if sha(study/'authoring.json')!=a.author_sha256 or not author['pass_all']or author['source_Actions']!=53 or len(author['all48_reference_Actions'])!=48 or len(author['new5_Actions'])!=5 or len(author['old48_native_exports_exact'])!=48 or len(author['source_joins'])!=9:raise ValueError('Actual complete source53 and nine source boundaries required')
    before={q.relative_to(PACKAGE).as_posix():sha(q)for q in PACKAGE.rglob('*')if q.is_file()}
    if before!=author['baseline_package_RAW']or sha(author['candidate'])!=author['candidate_sha256']:raise ValueError('Matched exact source/canonical baseline required')
    if not out.is_relative_to(study):raise ValueError('Mirrored proposal must stay within fresh own study')
    shutil.copytree(PACKAGE,out);shutil.copyfile(author['candidate'],out/'bomberman.blend')
    transported=[]
    for record in author['image_transport']:
        if not record['filepath'].startswith('//'):continue
        source=Path(record['source']);target=(out/record['filepath'][2:]).resolve()
        if not target.is_relative_to(study)or not source.is_file()or sha(source)!=record['sha256']:raise ValueError('Invalid exact staged image transport')
        target.parent.mkdir(parents=True,exist_ok=True)
        if target.exists():
            if sha(target)!=record['sha256']:raise ValueError('Preserve different existing staged image')
        else:shutil.copyfile(source,target)
        if sha(target)!=record['sha256']:raise ValueError('Staged reference image bytes differ')
        transported.append(dict(name=record['name'],path=str(target),sha256=record['sha256']))
    f=load_folder(out)
    bindings=json.loads((out/'animation_sources.json').read_bytes());old_owned=dict(bindings['owned'])
    if len(old_owned)!=48:raise ValueError('Original48 own entries required')
    newmeta={}
    for slot,spec in TAKES.items():
        source=study/'animations'/(slot+'.bin');row=author['animations'][slot]
        if sha(source)!=row['sha256']:raise ValueError('Actual new packet changed')
        parsed=FT.load(f,source.read_bytes(),flags=FLAGS)
        if parsed['entries']!=25 or parsed['frames']!=spec['duration']+1 or parsed['loop']!=spec['loop']or parsed['note']or FT.joint_order(f,FLAGS)!=list(range(4,29)):raise ValueError('Real capture25/finite or held reference loop contract differs')
        shutil.copyfile(source,out/'animations'/(slot+'.bin'))
        newmeta[slot]=dict(action=spec['action'],frames=parsed['frames'],ticks=spec['duration'],loop=spec['loop'],flags=FLAGS,bytes=source.stat().st_size,sha256=sha(source),unbound_native_preparation_only=True,descriptorless_reference=bool(spec.get('descriptorless_reference')))
    if set(newmeta)&set(old_owned):raise ValueError('New packet identities must be disjoint')
    raw=(PACKAGE/'main.asm').read_bytes();newline=b'\r\n'if b'\r\n'in raw else b'\n';needle=b'include "./moves_data.asm"'
    if raw.count(needle)!=1 or raw.rstrip().splitlines()[-1]!=b'}':raise ValueError('Exact existing Bomberman main scope/include required')
    added=[f'Character.edit_action_parameters(BOMBERMAN,0x{action:X},File.BOMBERMAN_ANIM_{slot},BombermanGrabsData.{slot.lower()},0x{FLAGS:08X})'for slot,action in BOUND_ACTIONS.items()]
    changed=raw.replace(needle,needle+newline+b'include "./grabs_data.asm"');last=changed.rfind(b'}');changed=changed[:last]+newline+newline.join(x.encode('ascii')for x in added)+newline+changed[last:]
    if re.search(rb'Character\.edit_action_parameters\(BOMBERMAN,(?:Action\.GrabWait|0xA8)',changed):raise ValueError('No fictitious descriptor/File for native GrabWait')
    (out/'main.asm').write_bytes(changed);(out/'grabs_data.asm').write_bytes(moveset(author['geometry']))
    bindings['owned'].update(newmeta);bindings['grab_study']=dict(actual_author_sha256=a.author_sha256,source53=True,protected_old48_packets=True,source_held_reference='GRAB_WAIT_REFERENCE_V1',native_A8_has_no_descriptor_or_File=True,old_four_native_callbacks_unchanged=True,actual_native_or_install_positive=None)
    (out/'animation_sources.json').write_text(json.dumps(bindings,indent=2)+'\n',encoding='utf-8',newline='\n')
    proof=dict(schema='bomberman-uninstalled-catch-pull-held-toss-source53-proposal-v1',actual_author_sha256=a.author_sha256,source_sha256=author['candidate_sha256'],baseline_package_RAW=before,protected48=author['old48_native_exports_exact'],new5=newmeta,geometry=author['geometry'],source_joins=author['source_joins'],actual_source_quarter_geometry_or_full_visual_or_native_positive=None,installed=False)
    (out/'grabs-source.json').write_text(json.dumps(proof,indent=2)+'\n',encoding='utf-8',newline='\n')
    # Exact already-qualified old48 Float32 source samples plus new5 sampled
    # from this saved candidate; all old48 source packets were reexported twice.
    reference=ROOT/'artifacts/bomberman/exports/20261206-182419-871943/work/owned-actions.json'
    if sha(reference)!=ready['baseline_RAW'][reference.relative_to(ROOT).as_posix()]:raise ValueError('Original actual source48 sample identity changed')
    source_samples=json.loads(reference.read_bytes())
    if set(source_samples)!=set(old_owned):raise ValueError('Exact original48 source sample names required')
    for slot,row in author['animations'].items():source_samples[slot]=dict(row['source'],loop=TAKES[slot]['loop'],ticks=TAKES[slot]['duration'],action=TAKES[slot]['action'])
    if len(source_samples)!=53:raise ValueError('Complete matched53 source sample identities required')
    (out.parent/(out.name+'-source-integer-actions.json')).write_text(json.dumps(source_samples)+'\n',encoding='utf-8',newline='\n')
    manifest=json.loads((PACKAGE/'source-manifest.json').read_bytes());managed=set(manifest['files'])|{f'animations/{s}.bin'for s in TAKES}|{'grabs_data.asm','grabs-source.json'}
    manifest.update(blend_sha256=author['candidate_sha256'],owned_clips=len(bindings['owned']),grab_source53_proposal=True,installed=False,actual_new_native_or_install_positive=None,files={n:sha(out/n)for n in sorted(managed)})
    (out/'source-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8',newline='\n')
    changed_allowed={'bomberman.blend','main.asm','animation_sources.json','source-manifest.json'}
    after={q.relative_to(out).as_posix():sha(q)for q in out.rglob('*')if q.is_file()}
    if any(after[n]!=h for n,h in before.items()if n not in changed_allowed):raise ValueError('Old source/model/runtime/texture/bomb/Jet/native byte changed')
    if before!={q.relative_to(PACKAGE).as_posix():sha(q)for q in PACKAGE.rglob('*')if q.is_file()}:raise ValueError('Canonical package changed during uninstalled stage')
    result=dict(schema='bomberman-uninstalled-grab-stage-v1',stage=str(out),installed=False,complete_files=after,physical_files=len(after),old_physical_files=len(before),declared_overlays=sorted(changed_allowed),additions=sorted(set(after)-set(before)),unchanged_old_files=len(before)-len(changed_allowed),old_owned_packets=48,new_owned_packet_identities=5,total_owned=53,ordinary_bound45_plus_four_native_grab_rows=49,compatibility=len(bindings['compatibility']),all_native_animation_files=len(list((out/'animations').glob('*.bin'))),body_model_and_all_old_native_RAW_exact=True,source_quarter_geometry_full_visual_native_capture_victim_and_public_pending=True)
    (out.parent/(out.name+'-report.json')).write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n');print(json.dumps({k:v for k,v in result.items()if k!='complete_files'}))
if __name__=='__main__':main()
