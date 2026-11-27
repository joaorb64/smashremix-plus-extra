"""Light qualification of existing43-clip native/resource/RAW portable evidence.

Runs no tests, exports or native routines. Only final capture/latest metadata is
written after every immutable evidence identity and executed count has passed.
"""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.drmundo.finalize_dash_capture import sha,read,suite
from scripts.drmundo.recovery_stage import validate


def finalize(capture,portable,visual_review):
    capture=capture.resolve();portable=portable.resolve();visual_review=visual_review.resolve();package=ROOT/'extra_characters/DrMundo'
    build=read(capture/'build.json');source=capture/'source-inputs';manifest=read(source/'source-manifest.json')
    if build.get('status')!='classic_major_ground_motions_and_full_kit_callbacks_resources_heap_boot_passed_gameplay_unverified'or not manifest.get('own_major_motions'):
        raise ValueError('Complete fresh own43-clip native build required')
    for field in('compiled_callback_checks','first_A_group_compiled_checks','combat_group_compiled_checks','grab_group_compiled_checks',
                 'dash_compiled_checks','major_ground_motion_compiled_checks','complete_classic_route_and_constructor_checks','actual_native_animation_heap_checks'):
        if build.get(field)!='passed':raise ValueError('Missing captured gate: '+field)
    for name,field in(('DrMundo-bonesaw-dosage.z64','rom_sha256'),('symbols.log','symbols_sha256'),('File.asm','file_definitions_sha256'),('source-inputs/source-manifest.json','source_manifest_sha256')):
        if sha(capture/name)!=build[field]:raise ValueError('Captured identity differs: '+name)
    report=validate(portable);names=set(manifest['generated_files'])|{'source-manifest.json'}
    if len(names)!=239 or len(manifest['animations'])!=43 or set(report['files'])!=names:raise ValueError('Exact239-file/43-clip portable set required')
    raw=[]
    for name in sorted(names):
        expected=sha(source/name)
        if sha(package/name)!=expected or sha(portable/name)!=expected:raise ValueError('Captured/canonical/portable RAW differs: '+name)
        raw.append(dict(path=name,bytes=(source/name).stat().st_size,sha256=expected))
    for path,expected in build['tests_sha256'].items():
        if sha(ROOT/path.replace('\\','/'))!=expected:raise ValueError('Captured test helper changed: '+path)
    for path,expected in build['runtime_sources'].items():
        if sha(ROOT/path.replace('\\','/'))!=expected:raise ValueError('Captured runtime changed: '+path)
    logs=[suite(capture/'unit.stderr.log',103,54)]
    for stem,count in(('callbacks',13),('recovery-callbacks',10),('attacks-callbacks',4),('combat-callbacks',6),('grabs-callbacks',13),('dash-callbacks',5),('motion-callbacks',6)):
        logs.append(suite(capture/(stem+'.stderr.log'),count))
    movement=read(capture/'motions-runtime.json')
    if not movement['pass_all']or movement['checks']!=6 or movement['errors']or movement['failures']or movement['rom_sha256']!=build['rom_sha256']:
        raise ValueError('Actual six-case same-ROM movement proof required')
    if movement['fixture_sha256']!=sha(ROOT/'tests/test_drmundo_motions_runtime.py'):raise ValueError('Executed native movement fixture differs')
    counts={key:len(movement[key])for key in('bindings','native_clock_rows','actual_native_run_rows','walk_phase_rows','turn_rows','transition_rows')}
    if counts!=dict(bindings=7,native_clock_rows=349,actual_native_run_rows=126,walk_phase_rows=72,turn_rows=26,transition_rows=28):
        raise ValueError('Actual native movement trace coverage differs: '+str(counts))
    if sum(row['actual_transition']for row in movement['transition_rows'])!=12:raise ValueError('Exact28-controls/12-positive transition bridge required')
    runtime=read(capture/'classic-runtime.json');heap=read(capture/'animation-heap.json');boot=read(capture/'boot-verification.json')
    for evidence in(runtime,heap,boot):
        if evidence['rom_sha256']!=build['rom_sha256']:raise ValueError('Compiled evidence ROM identity differs')
    if(runtime['all_registered_animation_resources_checked'],len(runtime['processed_owned_resources']),runtime['animation_routes_checked'])!=(202,206,214):
        raise ValueError('Complete202-animation/206-resource/214-route proof required')
    if not runtime['own_major_motions']or set(runtime['deliberate_ground_motion_overrides'])!={'WALK_SLOW','WALK_MEDIUM','WALK_FAST','DASH','RUN','RUN_BRAKE','TURN'}:
        raise ValueError('All seven actual compiled override routes required')
    if heap['native_fighters_scanned']!=98 or heap['complete_motion_heap_bytes']!=51488 or heap['menu_and_motion_heap_bytes']!=51488 or not heap['all_motion_and_menu_bindings_accounted']:
        raise ValueError('Fresh actual98-fighter/51488 motion+menu allocation proof required')
    if not boot['offline_boot_checks_passed']or boot['symbols_sha256']!=build['symbols_sha256']:raise ValueError('Captured boot/CRC proof required')
    visuals=read(visual_review)
    if not visuals['pass_all']or not visuals['all_seven_source_and_packed_movies_coordinator_accepted']or visuals['source_sha256']!=manifest['blend_sha256']:
        raise ValueError('Matched accepted source+packed visual receipt required')
    for stem in('source','packed'):
        if sha(Path(visuals[stem+'_review_path']))!=visuals[stem+'_review_sha256']:raise ValueError('Original visual review identity differs: '+stem)
    if(visuals['source_raw_frames'],visuals['packed_raw_frames'],visuals['decoded_packed_frames'],visuals['front_contacts'],visuals['side_contacts_extracted'])!=(342,342,338,49,49):
        raise ValueError('Complete accepted seven-movie visual inventory required')
    result=dict(schema='drmundo-classic-ground-motion-qualification-v1',character='DrMundo',capture=str(capture),
        rom_sha256=build['rom_sha256'],symbols_sha256=build['symbols_sha256'],fighter_id=build['fighter_id'],unique_checks=103,data_checks=49,native_checks=54,
        signatures_data_checks_repeated_in_compiled_command=3,logs=logs,movement_receipt_sha256=sha(capture/'motions-runtime.json'),movement_trace_counts=counts,
        original28_transition_control_intents_superseded_by_fresh_compiled_payload_cases=True,processed_resources=206,registered_animations=202,native_routes=214,
        native_fighters_scanned=98,native_animation_heap_bytes=51488,owned_clips=43,editable_actions=44,protected_original_clips=36,protected_original_actions=37,
        raw_portable_files=raw,raw_portable_exceptions=[],portable_stage=str(portable),source_sha256=manifest['blend_sha256'],
        visual_review=str(visual_review),visual_review_sha256=sha(visual_review),crc1=boot['crc1'],crc2=boot['crc2'],qualifier_sha256=sha(__file__),
        offline_qualified=True,live_gameplay_verified=False)
    latest_path=capture.parent/'latest-build.json';latest=read(latest_path)
    if latest['rom_sha256']!=build['rom_sha256']:raise ValueError('Unexpected latest capture; refuse metadata replacement')
    target=capture/'motion-qualification.json'
    if target.exists():raise FileExistsError('Preserve earlier qualification')
    archive=capture/'pre-motion-qualification';archive.mkdir(exist_ok=True)
    for name,path in(('build.json',capture/'build.json'),('latest-build.json',latest_path)):
        destination=archive/name
        if not destination.exists():destination.write_bytes(path.read_bytes())
    target.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    build.update(unique_checks=103,data_checks=49,native_checks=54,portable_raw_files=239,motion_qualification=str(target),motion_qualification_sha256=sha(target))
    text=json.dumps(build,indent=2)+'\n';(capture/'build.json').write_text(text,encoding='utf-8');latest_path.write_text(text,encoding='utf-8')
    return{k:v for k,v in result.items()if k not in('logs','raw_portable_files')}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--capture',type=Path,required=True);parser.add_argument('--portable-stage',type=Path,required=True);parser.add_argument('--visual-review',type=Path,required=True)
    args=parser.parse_args();print(json.dumps(finalize(args.capture,args.portable_stage,args.visual_review),indent=2))
