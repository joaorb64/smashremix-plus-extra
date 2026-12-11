"""Qualified portable owned130 contract; legacy129 has no new export defaults.

Routine paths use only the owned package, embedded contract, tracked helpers and
an explicit freshly prepared donor. No previous artifact receipt is opened.
"""
from pathlib import Path
import hashlib
import json
import os
import stat

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]if HERE.name=='boris'and HERE.parent.name=='scripts'else HERE.parents[2]
MARKER='ready_recovery_source.json'
PUBLIC='boris-owned130-public-export-source-v1'
PRIVATE='boris-owned130-source-private-v1'
SEED_DIGEST='50d1e265ac1860a5e9cec8a08d4efad8cc1ebc921374c86f8bff098463a9a49a'
PARENT_DIGEST='eba0b437ebf6fa261c897510d5dc04f3ee1a0b26c9c258c1b30eacbb9525d1fa'
RECORD_DIGEST='cb525e46a7d475a91f2556dd49ec50b850fd6648db332dc81918b7cbdf2b856a'
SCENE='8fa6c9ae3d5b796d58dc2fcfa9b44afe67cfa1449fce2824db7abd444b1d670a'
AIFC='sounds/i_am_invincible.aifc'
ROOT_PUBLIC_EXPORT_ENABLED=True
ROOT_NATIVE_REVIEW_SHA='8e6f1c763fcaf4a032b95781a49e72ed742109c82a12e5e52793241dbbb58aa6'
NORMAL_MATRIX_SHA='d39230c2fba50ba7b81a0b642e10d3961cd4f7343d0d8d8be1e43d24147b9c82'
RATE_REFERENCE_SHA='bf32d9ced070c5f250d7ba96b1b05a2d9b57c3f9a7b16388bdf39b441be0019e'
RATE_CANDIDATE_SHA='7a4e0858733266292f439a18d80a02489de6f0da398d684ffb0d7a125da79ac6'
LATE_REFERENCE_SHA='9010d7d49fc17d2231da0ee8cc316c7d00cdb21ad5a16e67f3443c33fed3a50d'
LATE_CANDIDATE_SHA='01bef2da96ee5983aa5c1b1ed4c47f83ebc9b4aacb52fbd5308565401333033d'
PUBLIC_COMPILE_PARITY_SHA=None
EXPECTED_ASSERTS={
 'blender_boris_melee.py':(27,'ef139f181f7f6ab3d784069c2e7e41ec392efc18ffc6faf5e809478cbf40ea6d'),
 'blender_boris_polish.py':(10,'ff310c6da78da9ce50c68952c06d192c74192390ab60eb472b21200655e8e5c3')}
TRACKED_HELPERS=('SSB.py', 'scripts/boris/create_melee_actions.py', 'scripts/boris/firing.py', 'scripts/boris/ledge_motion.py', 'scripts/boris/lifecycle.py', 'scripts/boris/melee.py', 'scripts/boris/projectile.py', 'scripts/boris/source_snapshot.py', 'scripts/boris/taunt.py', 'scripts/boris/up_special.py', 'scripts/boris/weapons.py', 'scripts/humanoid/animation.py', 'scripts/humanoid/bindings.py', 'scripts/humanoid/export_animation.py', 'scripts/humanoid/export_model.py', 'scripts/humanoid/export_package.py', 'scripts/humanoid/knife_throw.py', 'scripts/humanoid/locomotion.py', 'scripts/humanoid/model.py', 'scripts/humanoid/neutral_special.py', 'scripts/humanoid/profile.py', 'scripts/humanoid/rig.py', 'scripts/humanoid/scene.py', 'scripts/humanoid/textures.py', 'scripts/humanoid_pipeline.py', 'smashremix_extra/audio/vadpcm.py', 'tests/blender_boris_melee.py', 'tests/blender_boris_polish.py')
FUTURE_OWNED_HELPERS=('scripts/boris/public_owned130.py','scripts/boris/export_owned130.py','scripts/boris/blender_owned130.py')


def need(ok,message):
    if not ok:raise ValueError(message)


def encoded(value):
    return (json.dumps(value,indent=2,allow_nan=False)+'\n').encode()


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def safe(path):
    path=Path(path).absolute();need('..'not in path.parts,'Parent traversal refused')
    for p in(path,*path.parents):
        if p.exists():
            s=p.lstat();need(not stat.S_ISLNK(s.st_mode)and not getattr(s,'st_file_attributes',0)&0x400,'Reparse path refused: '+str(p))
    return path


def inventory(path):
    path=safe(path);need(path.is_dir(),'Complete owned input directory required')
    return {p.relative_to(path).as_posix():sha(safe(p))for p in sorted(path.rglob('*'))if p.is_file()}


def fresh(path,inputs):
    path=safe(path);need(not path.exists()and path.is_relative_to(ROOT/'artifacts/boris'),'Fresh own export output required')
    need(all(not path.is_relative_to(safe(p))and not safe(p).is_relative_to(path)for p in inputs),'Output overlaps input')
    return path


def qualification():
    pins=dict(root_review=ROOT_NATIVE_REVIEW_SHA,normal=NORMAL_MATRIX_SHA,rate_reference=RATE_REFERENCE_SHA,
              rate_candidate=RATE_CANDIDATE_SHA,late_reference=LATE_REFERENCE_SHA,late_candidate=LATE_CANDIDATE_SHA)
    need(ROOT_PUBLIC_EXPORT_ENABLED is True and all(isinstance(h,str)and len(h)==64 for h in pins.values()),
         'HELD: actual complete source-only native/controller matrices and Root public-export review pending')
    return pins


def header(marker):
    need(isinstance(marker,dict)and marker.get('schema')==PUBLIC and marker.get('role')=='owned130',
         'Private/stale/foreign source marker cannot enter public or legacy route')
    need(set(marker)=={'schema','role','source_contract','payload129_RAW','helper_RAW','donor_RAW',
          'derived_AIFC_RAW','qualification','validation_scope'},'Partial or unknown public marker fields')
    need(marker['validation_scope']==dict(active=33,historical_melee=35,old_recorded=80,total=82,
         original_assertions=37,full_RNA_identity=False,GPU_or_manual=False), 'Typed source/validation scope differs')


def source_expected(marker):
    seed=marker['source_contract']
    need(digest(seed)==SEED_DIGEST and digest(seed['parent129_RAW'])==PARENT_DIGEST and
         digest(seed['original80_recorded_snapshot'])==RECORD_DIGEST and seed['scene_SHA256']==SCENE,
         'Stale or changed embedded source/history contract')
    expected=dict(seed['parent129_RAW']);need(len(expected)==129,'Original complete129 census differs')
    expected.update({'boris.blend':SCENE,'animation_sources.json':seed['selected_binding_file_SHA256']})
    for slot in('JAB1','JAB2'):expected['animations/'+slot+'.bin']=seed['selected82_packet_RAW'][slot]
    need(marker['payload129_RAW']==expected,'Only four declared payload overlays are permitted')
    need(len(seed['generated98'])==98 and len(seed['managed97'])==97 and
         set(seed['generated98'])-set(seed['managed97'])=={AIFC},'97 managed/98 with derivedAIFC census differs')
    need(len(seed['original80_recorded_snapshot']['actions'])==80 and len(seed['selected_bindings'])==82,
         'Full old80/selected82 source contract required')
    for slot,old in seed['original_bindings'].items():
        selected=dict(old)
        if slot in seed['aliases']:selected['action']=seed['aliases'][slot]['active']
        need(seed['selected_bindings'][slot]==selected,'Undeclared binding/timing change')
    return seed,expected


def load_marker(package):
    path=safe(package)/MARKER;need(path.is_file()and 0<path.stat().st_size<=1024*1024,'Missing/oversized public marker')
    return json.loads(path.read_bytes())


def preflight(package):
    package=safe(package)
    if not(package/MARKER).exists():
        binding=package/'animation_sources.json'
        if binding.exists():
            rows=json.loads(binding.read_bytes())
            need(not any(isinstance(v,dict)and str(v.get('action','')).endswith('_READY_RECOVERY_V1')for v in rows.values()),
                 'Raw owned Action bindings without marker cannot fall into legacy route')
        return None
    marker=load_marker(package);header(marker);qualification()
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing sole Root lease required before full owned source/hash validation')
    return guard130(package)


def guard130(package):
    package=safe(package);marker=load_marker(package);header(marker)
    need(marker['qualification']==qualification(),'Public source-only native qualification pins differ')
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing sole Root lease required')
    seed,expected=source_expected(marker);actual=inventory(package)
    need(len(actual)==130 and set(actual)==set(expected)|{MARKER}and
         {k:v for k,v in actual.items()if k!=MARKER}==expected,'Exact whole public130 inventory differs')
    need(json.loads((package/'animation_sources.json').read_bytes())==seed['selected_bindings'],'Actual selected bindings differ')
    paths=set(TRACKED_HELPERS)|set(FUTURE_OWNED_HELPERS)
    need(set(marker['helper_RAW'])==paths,'Exact tracked/locked helper closure differs')
    for n,h in marker['helper_RAW'].items():
        need(not Path(n).is_absolute()and '..'not in Path(n).parts and not n.startswith('artifacts/')and sha(ROOT/n)==h,
             'Tracked helper changed or reached an archived artifact: '+n)
    need(set(marker['donor_RAW'])=={'main.bin','character.bin','BorisLedgeData.asm','ledge-report.json'}and
         isinstance(marker['derived_AIFC_RAW'],str)and len(marker['derived_AIFC_RAW'])==64,'Explicit donor/derivedAIFC contract differs')
    return marker,actual


def authorize(readiness):
    spec_path=safe(readiness);need(spec_path.stat().st_size<=512*1024,'Oversized current run specification')
    spec=json.loads(spec_path.read_bytes())
    need(spec['schema']=='boris-owned130-public-export-run-spec-v1','Only current fresh owned run specification required')
    marker,actual=guard130(spec['package'])
    need(spec_path==safe(spec['intended_outputs']['fresh_exports'])/'run-spec.json'and
         spec['source130_RAW']==actual and spec['donor_RAW']==marker['donor_RAW'],
         'Current run/source/donor specification differs')
    need(inventory(spec['donor'])==spec['donor_RAW'],'Explicit qualified donor bytes differ')
    need(not safe(spec['intended_outputs']['fresh_exports']).is_relative_to(safe(spec['package'])),
         'Run specification output overlaps source')
    return spec,marker['qualification']['root_review']


def child_output(args,spec,package,projection):
    parent=safe(spec['intended_outputs']['fresh_exports']);expected=parent/('generated98-'+args.role)if args.mode=='export'else parent/'active33-validation'
    need(safe(args.output)==expected,'Child is not its exact direct declared role')
    need(safe(package)==safe(spec['package']),'Child package differs from current explicit owned input')
    if args.mode=='export':need(args.donor is not None and safe(args.donor)==safe(spec['donor']),'Exact explicit donor required')
    return fresh(args.output,(package,projection,HERE,spec['donor']))


def public_marker(private_marker,helper_RAW,donor_RAW,derived_AIFC_RAW):
    pins=qualification()
    need(private_marker['schema']==PRIVATE and private_marker['public_accepted']is False,
         'Exact historical private130 marker required for one metadata-only successor')
    result=dict(schema=PUBLIC,role='owned130',source_contract=private_marker['source_contract'],
        payload129_RAW=private_marker['payload129_RAW'],helper_RAW=helper_RAW,donor_RAW=donor_RAW,
        derived_AIFC_RAW=derived_AIFC_RAW,qualification=pins,
        validation_scope=dict(active=33,historical_melee=35,old_recorded=80,total=82,
                              original_assertions=37,full_RNA_identity=False,GPU_or_manual=False))
    header(result);source_expected(result)
    need(set(helper_RAW)==set(TRACKED_HELPERS)|set(FUTURE_OWNED_HELPERS),'Exact portable tracked helper list required')
    return result


def active_melee_preview_config(config,bindings,marker):
    """Pure actual-binding selection, preserving every non-Action move field."""
    import copy
    seed,_=source_expected(marker)
    need(bindings==seed['selected_bindings'],'Preview must select actual current owned bindings')
    result=copy.deepcopy(config)
    for move in result['moves']:
        slot=move['slot'];need(slot in bindings,'Preview move lacks actual binding')
        if slot in seed['aliases']:move['action']=bindings[slot]['action']
    return result
