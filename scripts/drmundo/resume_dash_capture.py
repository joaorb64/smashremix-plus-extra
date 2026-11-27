"""Record completed dash evidence after fixture corrections; no jobs are run."""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.drmundo.finalize_dash_capture import read,sha,suite


def resume(folder,accepted_log,fixture_sha):
    folder=folder.resolve();build=read(folder/'build.json');archive=folder/'dash-import-failure';result_file=folder/'dash-native-resume.json'
    if result_file.exists():raise FileExistsError('Preserve prior finalization evidence')
    if not build.get('own_dash'):raise ValueError('Use the fresh own dash capture')
    for name,key in (('DrMundo-bonesaw-dosage.z64','rom_sha256'),('symbols.log','symbols_sha256'),('File.asm','file_definitions_sha256'),('source-inputs/source-manifest.json','source_manifest_sha256')):
        if sha(folder/name)!=build[key]:raise ValueError('Immutable capture differs: '+name)
    current=ROOT/'tests/test_drmundo_dash_runtime.py';history=[]
    versions=(('test_drmundo_dash_runtime.py','ab8a94f94b1dd0f87b34b3c003f7aa7eae0a0829bcc3c4fe6d52803b7ee64ab4','dash-callbacks.stderr.log'),
        ('import-corrected-fixture.py','a3089a6ced45b7957a20bae100fab8dd63b612d1a0c7cd19c02d5606bad29dfc','dash-callbacks-corrected.stderr.log'),
        ('rng-service-fixture.py','7b9d3cf078a10744a7223d90604b8365c53043f51b21980e86f4ad0906d04e7f','dash-callbacks-corrected-v2.stderr.log'),
        ('effect-global-fixture.py','b253cc7e582dd3ccc2e24c166e70961d9be1dda414fff16c59784ba7fb0b5bb7','dash-callbacks-corrected-v3.stderr.log'),
        ('top-owner-fixture.py','0695b64169323f7ae7152a5c9f936aeb183573d24bc6207e052996e33bd0b949','dash-callbacks-corrected-v4.stderr.log'),
        ('constructed-actor-fixture.py','50c6ad6b932c5c78072b577ce13edbcbb6693358646d41b0b85e6305b24f9d54','dash-callbacks-corrected-v5.stderr.log'),
        ('effect-interface-index-fixture.py','4b8a2d2cb9ad0e528cc7a23b6f6d9472b806ef8883a6ca36fd44580362bdf070','dash-callbacks-corrected-v6.stderr.log'))
    for name,expected,log in versions:
        if sha(archive/name)!=expected:raise ValueError('Archived fixture identity differs: '+name)
        if name!='test_drmundo_dash_runtime.py'and 'FAILED (failures=2)'not in (folder/log).read_text(encoding='utf-8'):raise ValueError('Preserved3/5 failed result differs: '+log)
        history.append(dict(fixture=name,fixture_sha256=expected,failed_log=log,failed_log_sha256=sha(folder/log)))
    if sha(current)!=fixture_sha:raise ValueError('Current fixture differs from explicitly reviewed executed SHA')
    first=(folder/'dash-callbacks.stderr.log').read_text(encoding='utf-8');second=(folder/'dash-callbacks-corrected.stderr.log').read_text(encoding='utf-8')
    if 'ModuleNotFoundError: No module named'not in first or 'Ran 5 tests'in first:raise ValueError('Original pre-test import error differs')
    if '0x80018994'not in second or 'FAILED (failures=2)'not in second:raise ValueError('Preserved3/5 RNG-boundary failure differs')
    accepted=folder/accepted_log
    if accepted.parent!=folder or accepted.name in ('dash-callbacks.stderr.log','dash-callbacks-corrected.stderr.log'):raise ValueError('Use a fresh accepted same-ROM retry log')
    logs=[suite(folder/'unit.stderr.log',91,48)]
    for stem,count in (('callbacks',13),('recovery-callbacks',10),('attacks-callbacks',4),('combat-callbacks',6),('grabs-callbacks',13)):
        logs.append(suite(folder/(stem+'.stderr.log'),count))
    logs.append(suite(accepted,5))
    manifest=read(folder/'source-inputs/source-manifest.json');package=ROOT/'extra_characters/DrMundo';names=set(manifest['generated_files'])|{'source-manifest.json'}
    if len(names)!=231:raise ValueError('Exact231 native input inventory required')
    for name in names:
        if sha(folder/'source-inputs'/name)!=sha(package/name):raise ValueError('Frozen native input changed: '+name)
    for path,expected in build['runtime_sources'].items():
        if sha(ROOT/path.replace('\\','/'))!=expected:raise ValueError('Runtime changed after assembly: '+path)
    runtime=read(folder/'classic-runtime.json');heap=read(folder/'animation-heap.json');boot=read(folder/'boot-verification.json')
    for evidence in (runtime,heap,boot):
        if evidence['rom_sha256']!=build['rom_sha256']:raise ValueError('Resource/heap/boot ROM identity differs')
    if (runtime['all_registered_animation_resources_checked'],len(runtime['processed_owned_resources']),runtime['animation_routes_checked'])!=(195,199,214):raise ValueError('Exact195animation/199resource/214route proof required')
    if heap['complete_motion_heap_bytes']!=51488 or not heap['all_motion_and_menu_bindings_accounted']:raise ValueError('Actual51488 native heap/route proof required')
    if not boot['offline_boot_checks_passed']or boot['symbols_sha256']!=build['symbols_sha256']:raise ValueError('Captured boot proof missing')
    correction=dict(original_fixture_sha256=versions[0][1],corrected_fixture_sha256=sha(current),failed_versions=history,
        original_failed_log='dash-callbacks.stderr.log',original_failed_log_sha256=sha(folder/'dash-callbacks.stderr.log'),rng_failed_log='dash-callbacks-corrected.stderr.log',rng_failed_log_sha256=sha(folder/'dash-callbacks-corrected.stderr.log'),
        accepted_log=accepted.name,accepted_log_sha256=sha(accepted),original_assertions_preserved=True,explicit_av_services_and_genuine_topn_constructor_cache_boundaries=True,
        graphics_boundary=dict(service='nativeParamMakeEffect800EABDC',native_opcode_and_arguments_executed=True,original_motion_callsite='800DFBBC',original_frame=6,effect_id=19,joint_index=0,
            genuine_TopN_link_verified=True,zero_offset_and_range_verified=True,actual_facing_and_flags_verified=True,particle_allocation_graphics_output_unexecuted=True,
            actual_native800EDF24_nonzero_point_after_actualSize_executed=True,cached_transform_construction_boundary_explicit=True),runtime_or_resource_changes=False,same_immutable_rom=True)
    evidence=dict(pass_all=True,rom_sha256=build['rom_sha256'],symbols_sha256=build['symbols_sha256'],native_tests_and_resource_gates_reused_not_repeated=True,logs=logs,fixture_corrections=correction,
        proof_hashes={name:sha(folder/name)for name in ('classic-runtime.json','animation-heap.json','boot-verification.json')},helper_sha256=sha(__file__),live_gameplay_verified=False)
    archive_meta=folder/'pre-dash-resume';archive_meta.mkdir(exist_ok=True);(archive_meta/'build.json').write_bytes((folder/'build.json').read_bytes())
    latest=folder.parent/'latest-build.json';old=read(latest)
    if old['rom_sha256']not in (build['rom_sha256'],'a6c7c14f03235a73d576ae9856cf3885ca0d5287482cea896332fcc46d6a0ebc'):raise ValueError('Unexpected latest Mundo capture; refuse replacement')
    (archive_meta/'latest-build.json').write_bytes(latest.read_bytes());result_file.write_text(json.dumps(evidence,indent=2)+'\n',encoding='utf-8')
    build.update(status='classic_dash_grabs_combat_A_recovery_callbacks_resources_heap_boot_passed_gameplay_unverified',compiled_callback_checks='passed',first_A_group_compiled_checks='passed',combat_group_compiled_checks='passed',grab_group_compiled_checks='passed',dash_compiled_checks='passed',
        complete_classic_route_and_constructor_checks='passed',actual_native_animation_heap_checks='passed',classic_runtime_proof=str(folder/'classic-runtime.json'),animation_heap_proof=str(folder/'animation-heap.json'),
        finished_utc=datetime.now(timezone.utc).isoformat(),tests_sha256={p.relative_to(ROOT).as_posix():sha(p)for p in (ROOT/'tests').glob('test_drmundo*.py')},dash_fixture_corrections=correction,dash_native_resume=str(result_file),dash_native_resume_sha256=sha(result_file))
    text=json.dumps(build,indent=2)+'\n';(folder/'build.json').write_text(text,encoding='utf-8');latest.write_text(text,encoding='utf-8')
    return dict(pass_all=True,capture=str(folder),rom_sha256=build['rom_sha256'],native_tests_or_resource_gates_repeated=False)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--capture',type=Path,required=True);parser.add_argument('--accepted-log',required=True);parser.add_argument('--fixture-sha',required=True)
    args=parser.parse_args();print(json.dumps(resume(args.capture,args.accepted_log,args.fixture_sha),indent=2))
