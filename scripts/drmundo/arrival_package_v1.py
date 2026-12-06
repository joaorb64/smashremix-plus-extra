"""Complete matched269 arrival stage; no installer or fabricated predecessor FS.

The existing265 physical inputs contribute260 untouched files. Five declared
source/metadata overlays and four additions form269, plus report.json solely
as a stage transport. Old menu subjects stay exact embedded history.
"""
import copy
import hashlib
import json
from pathlib import Path
import shutil
from scripts.drmundo import arrival_entry_bindings_v1 as B
from scripts.drmundo.signature_data import artifact_digest

ROOT=Path(__file__).resolve().parents[2]
SOURCE='042b49c90749bb203ec2f79374e241dd4e8fd19319ca160f42a4a5f7628c0f81'
SCHEMA='drmundo-classic-original-arrival-v1'
PROOF='arrival-source.json'
ADDED={*(f'animations/{slot}.bin' for slot in B.SLOTS),'arrival_data.asm',PROOF}
OVERLAYS={'drmundo.blend','main.asm','animation_sources.json','classic-integration.json','source-manifest.json'}
RECORD_SHA=dict(authoring='58df3276dee670d020b66c54797ac03811e4717c8470d9cc2afc1f6e364b5de9',
    geometry='78f48a641394a0ce4146d9042e08bf7b41436582259c6be9255cbef36a5956e4',
    geometry_root='861bb7fb34bf8a4c4a0bade80846f934360e41027c8d7d79f2c46b131cda830d',
    visual='e45f2ab501332eeee1fb25fda6bdf869754aee1b1f2da5607fa0fdfa09676018',
    carrier='29b4bd5e8a60b26e7551885b17ffcb07221dea92fd14b448ba6b17ae7c8beb05',
    carrier_root='c38f50ad652aaadd92b76c5213f0661c8b377271fdf3d9a78b31aa4598791905',
    native='d9bb7c6be4a81e23dc118180e2ea929ee47515e869980c81b612d5ce6ca5cbe7',
    native_root='d34e44dddf621c0d51c4ed05d3a5105d299224c7a3f33acc6cfe8cc913d9deb6')
NATIVE_SCHEMA='drmundo-unbound-source61-native-entry-lifecycle-v2'
NATIVE_PATH='artifacts/drmundo/entrance-next-20261128/unbound-native-entry-lifecycle-v2/native-entry-lifecycle.json'
NATIVE_ROOT_PATH='artifacts/drmundo/entrance-next-20261128/unbound-native-entry-lifecycle-v2/root-unbound-entry-lifecycle-review-v1.json'
BODY_EXPORT_HELPER_SHA='de16401c027058f14898dd565fb6a09bdf16bfec51ef477a31bf01672c28b0a4'


def need(ok,message):
    if not ok:raise ValueError(message)


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def encode(value):return (json.dumps(value,indent=2,allow_nan=False)+'\n').encode('utf-8')
def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def inventory(package):
    return {p.relative_to(package).as_posix():sha(p) for p in sorted(Path(package).rglob('*'))
            if p.is_file() and p.relative_to(package).as_posix()!='report.json'}


def proof_guard(proof):
    need(all(v is not None for v in (*RECORD_SHA.values(),NATIVE_SCHEMA,BODY_EXPORT_HELPER_SHA)),
         'Actual unbound native/root and source producer literal pins required before matched staging')
    need(set(proof)=={'schema','subjects','previous265_manifest_text','previous265_sources','actual_source_export_text'} and
         proof['schema']=='drmundo-reviewed-source61-arrival-stage-v1' and set(proof['subjects'])==set(RECORD_SHA),
         'Exact arrival proof family required')
    records={}
    for name,expected in RECORD_SHA.items():
        raw=proof['subjects'][name].encode('utf-8')
        need(hashlib.sha256(raw).hexdigest()==expected,'Actual immutable arrival subject differs: '+name)
        records[name]=json.loads(raw)
    author,audit,native,review=(records[k] for k in ('authoring','geometry','native','native_root'))
    baseline=author['baseline265_RAW']
    need(len(baseline)==265 and len(author['old58_native_reexports'])==58 and author['pass_all'] and
         author['saved_reload_passed'] and author['source_actions']==61 and author['candidate_sha256']==SOURCE,
         'Actual source61 original59/58/265 preservation required')
    need(hashlib.sha256(proof['previous265_manifest_text'].encode()).hexdigest()==baseline['source-manifest.json'] and
         set(proof['previous265_sources'])=={'main.asm','animation_sources.json','classic-integration.json'},
         'Exact old265 manifest and narrowly typed old source texts')
    for name,text in proof['previous265_sources'].items():
        need(hashlib.sha256(text.encode()).hexdigest()==baseline[name],'Old source history changed: '+name)
    prior=json.loads(proof['previous265_manifest_text'])
    need(len(prior['animations'])==58 and len(prior['generated_files'])==260 and prior['own_menu_acting'],
         'Complete old261 managed+4 support physical265 subject')
    need(audit['pass_all'] and (audit['quarter_count'],audit['hurtbox_rows'],audit['actual_faces'],audit['actual_held_faces'])==
         (482,5302,5295,104) and audit['source_sha256']==SOURCE,
         'Full unchanged482 source/packed body audit required')
    need(records['geometry_root']['original_motion2_rigid003_grid9093266_and_per_vertex_triangle_closure_predicates_preserved'] and
         records['geometry_root']['maximum_evaluated_source_packed2_168154_is_not_a_TOTAL2_claim'] and
         records['visual']['all16_boards_personally_viewed'] and records['visual']['source_sha256']==SOURCE and
         records['carrier']['entry_flags']==B.FLAGS and records['carrier']['native_entry_order']==[1,*range(4,29)],
         'Mundo numerical policies, complete visual subject and typed26 transport required')
    need(native['schema']==NATIVE_SCHEMA and native['completed'] and native['pass_unbound_native_entry_lifecycle_only'] and
         (len(native['cases']),len(native['begin_controls']),native['body_rows'],native['role_observations'],
          native['ordinary_updates'],native['natural_Wait_calls'])==(2,5,242,6050,240,2) and native['source_sha256']==SOURCE and
         review['actual_result_sha256']==RECORD_SHA['native'] and review['accepted_for_first_matched_source61_stage_only'] and
         not review['compiled_File_or_GPU_or_install_accepted'],'Actual unbound lifecycle only; no compiled/GPU inference')
    exported=json.loads(proof['actual_source_export_text'])
    expected={**author['old58_native_reexports'],**{slot:row['sha256'] for slot,row in records['carrier']['resources'].items()}}
    need(exported['schema']=='drmundo-source61-matched-entry-source-export-v1' and exported['pass_all'] and
         exported['helper_sha256']==BODY_EXPORT_HELPER_SHA and exported['source_sha256']==SOURCE and
         (exported['source_actions'],exported['native_clips'])==(61,60) and
         exported['original59_actions_and58_native_exact'] and exported['actual5295_model_reexport_RAW_exact'] and
         exported['actual60_source_exports']==expected and exported['baseline265_RAW']==baseline and
         not exported['scene_saved'] and exported['canonical_inputs_unchanged'],
         'Actual complete source/model/old58/new2 producer record required')
    return records,prior,exported


def expected_bindings(proof):
    records,prior,unused=proof_guard(proof)
    result=json.loads(proof['previous265_sources']['animation_sources.json'])
    need(len(result['bindings'])==58,'All58 original bindings retained')
    result['bindings'].update({slot:B.binding(slot) for slot in B.SLOTS})
    result['original_arrival']=dict(source_actions=61,native_clips=60,slots=list(range(0xE0,0xE4)),
        timings=[90,30],unbound_study_timing_defaults=True,native_flags=B.FLAGS,neutral_TransN=True,
        old_menu_rows_unchanged=True,old_callbacks_and_physics_unchanged=True,live_acceptance_pending=True)
    return result


def expected_integration(proof,proof_sha):
    result=json.loads(proof['previous265_sources']['classic-integration.json'])
    for name,data in (('main.asm',B.main_overlay(proof['previous265_sources']['main.asm'].encode())),
                      ('animation_sources.json',encode(expected_bindings(proof)))):
        result['carried_files'][name]=hashlib.sha256(data).hexdigest()
    result['original_arrival_overlay']=dict(schema=SCHEMA,source_sha256=SOURCE,reviewed_proof_sha256=proof_sha,
        native_slots=list(B.SLOTS),native_flags=B.FLAGS,native_order=[1,*range(4,29)],
        only_four_parameter_rows_and_own_entry_script=True,new_car_effect_voice_or_physics=False)
    return result


def expected_manifest(proof,package):
    records,prior,exported=proof_guard(proof); package=Path(package)
    result=copy.deepcopy(prior)
    result.update(schema=SCHEMA,blend_sha256=SOURCE,own_original_arrival=True,
        original_arrival_authoring=records['authoring'],arrival_source_sha256=sha(package/PROOF),
        declared_original265_changes=sorted(OVERLAYS),original265_preserved_except_declared_source_and_bindings=True,
        classic_integration_sha256=sha(package/'classic-integration.json'))
    for slot,spec in B.MENU.items():
        source=records['authoring']['new_animation_reports'][slot]
        native=records['carrier']['resources'][slot]
        result['animations'][slot]=dict(action=spec['action'],report=dict(action=spec['action'],source_fps=60,game_fps=60,
            duration_ticks=spec['duration_ticks'],samples=spec['duration_ticks']+1,loop=False,pointer_count=26,
            bytes=native['bytes'],sha256=native['sha256']),ordinary_source_report=source['report'],
            native_flags=B.FLAGS,native_roles=[1,*range(4,29)],markers=[[name,tick] for name,tick in source['markers'].items()])
    for name in sorted((ADDED|OVERLAYS)-{'source-manifest.json'}):
        result['generated_files'][name]=artifact_digest(name,(package/name).read_bytes())
    return result


def outer_guard(package,supplied_manifest=None):
    package=Path(package); proof=read(package/PROOF); records,prior,exported=proof_guard(proof)
    manifest=read(package/'source-manifest.json'); baseline=records['authoring']['baseline265_RAW']
    actual=inventory(package)
    need(set(actual)==set(baseline)|ADDED and len(actual)==269 and
         all(actual[name]==value for name,value in baseline.items() if name not in OVERLAYS),
         'Complete actual269 including4 support; all260 protected old physical inputs RAW exact')
    need(sha(package/'drmundo.blend')==SOURCE and (package/'main.asm').read_bytes()==B.main_overlay(proof['previous265_sources']['main.asm'].encode()) and
         (package/'arrival_data.asm').read_bytes()==B.integration(),'Exact reviewed source61 and generated own four-row begin source')
    need((package/'animation_sources.json').read_bytes()==encode(expected_bindings(proof)) and
         (package/'classic-integration.json').read_bytes()==encode(expected_integration(proof,sha(package/PROOF))),
         'Exact actual entry bindings/integration required')
    need(set(manifest['animations'])==set(prior['animations'])|set(B.SLOTS) and
         len(manifest['generated_files'])==264 and manifest==expected_manifest(proof,package) and
         (package/'source-manifest.json').read_bytes()==encode(manifest), 'Complete265 managed/60 native deterministic entry ledger')
    need(all(sha(package/'animations'/(slot+'.bin'))==value for slot,value in exported['actual60_source_exports'].items()),
         'All60 actual packets, no resource projection')
    if supplied_manifest is not None:need(supplied_manifest==manifest,'Supplied entry manifest differs from actual269')
    return records,prior,exported


def compose(stage,package,source,export,proof):
    stage,package,source,export=map(Path,(stage,package,source,export))
    records,prior,exported=proof_guard(proof); baseline=records['authoring']['baseline265_RAW']
    need(not stage.exists() and inventory(package)==baseline and sha(source)==SOURCE,
         'First complete stage requires unchanged actual265 and reviewed source61')
    need(read(export/'source-export.json')==exported and (export/'character.bin').read_bytes()==(package/'character.bin').read_bytes() and
         all(sha(export/'animations'/(slot+'.bin'))==value for slot,value in exported['actual60_source_exports'].items()),
         'Actual source-derived complete model/60-file export required')
    shutil.copytree(package,stage); shutil.copyfile(source,stage/'drmundo.blend')
    for slot in B.SLOTS:shutil.copyfile(export/'animations'/(slot+'.bin'),stage/'animations'/(slot+'.bin'))
    (stage/PROOF).write_bytes(encode(proof)); (stage/'arrival_data.asm').write_bytes(B.integration())
    (stage/'main.asm').write_bytes(B.main_overlay(proof['previous265_sources']['main.asm'].encode()))
    (stage/'animation_sources.json').write_bytes(encode(expected_bindings(proof)))
    (stage/'classic-integration.json').write_bytes(encode(expected_integration(proof,sha(stage/PROOF))))
    (stage/'source-manifest.json').write_bytes(encode(expected_manifest(proof,stage)))
    outer_guard(stage)
    manifest=read(stage/'source-manifest.json'); physical=inventory(stage)
    report=dict(manifest,files={name:dict(bytes=(stage/name).stat().st_size,sha256=value) for name,value in physical.items()})
    (stage/'report.json').write_bytes(encode(report))
    need(inventory(package)==baseline,'Stage composition changed current265')
    return report


def validate_stage(package):
    package=Path(package); outer_guard(package); manifest=read(package/'source-manifest.json'); report=read(package/'report.json')
    need(set(report)==set(manifest)|{'files'} and all(report[k]==v for k,v in manifest.items()) and
         set(report['files'])==set(inventory(package)), 'Report-bearing complete269 stage transport required')
    need(all(row==dict(bytes=(package/name).stat().st_size,sha256=sha(package/name)) for name,row in report['files'].items()),
         'Every actual physical269 report row must match')
    return report


def repeat(stage,package,export):
    """Canonical-only source reexport precedes a physical269 repeat comparison.

    The first embedded source-export record stays historical. This run's real
    producer result remains outside the package; no ignored source path opens.
    """
    stage,package,export=map(Path,(stage,package,export))
    records,prior,previous_export=outer_guard(package); baseline=inventory(package)
    fresh=read(export/'source-export.json')
    need(not stage.exists() and fresh==previous_export and
         (export/'character.bin').read_bytes()==(package/'character.bin').read_bytes() and
         all(sha(export/'animations'/(slot+'.bin'))==value for slot,value in fresh['actual60_source_exports'].items()),
         'Fresh actual canonical61/model/all60 source export must reproduce first producer exactly')
    shutil.copytree(package,stage)
    for slot in fresh['actual60_source_exports']:
        shutil.copyfile(export/'animations'/(slot+'.bin'),stage/'animations'/(slot+'.bin'))
    need(inventory(stage)==baseline==inventory(package),'Every physical269 canonical-repeat byte must match')
    manifest=read(stage/'source-manifest.json')
    (stage/'report.json').write_bytes(encode(dict(manifest,files={name:dict(bytes=(stage/name).stat().st_size,sha256=value)
                                                               for name,value in baseline.items()})))
    return validate_stage(stage)


def qualified_menu_view(package):
    """Typed old menu metadata only after full actual269 validation; no fake FS."""
    records,prior,unused=outer_guard(package); proof=read(Path(package)/PROOF)
    return dict(manifest=prior,sources=proof['previous265_sources'],raw=records['authoring']['baseline265_RAW'])


def canonical_request(package,args):
    outer_guard(package)
    names=('create','source_blend','author_signatures','refine_bonesaw','runtime_reference','grab_runtime','motion_audit',
           'air_evidence','taunt_evidence','hud_evidence','hud_input','menu_study','menu_native_proof',
           'arrival_study','arrival_native_proof')
    need(not any(getattr(args,name,None) for name in names),
         'Installed original arrival export is canonical-only; all external source/proof overrides rejected')
    return True
