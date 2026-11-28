"""Fail-closed support for the existing Cu builder's future42 branch.

No entry point, launcher, lease or install. Keep the historical35 builder.
Caller must supply the actually passed complete source repeat and35 backup.
The six captured methods are prepared; qualification requires their actual
named receipts, all29 original cases, complete19 resources and heap/boot.
"""
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
from scripts.cu_chulainn import hurley_contract as C
from scripts.cu_chulainn import hurley_runtime_context_v7 as R
from scripts.rodman.kit_case_reconcile import suite

ROOT=Path(__file__).resolve().parents[2]
OLD_MODULES=('test_cu_chulainn_package','test_cu_chulainn_shading','test_cu_chulainn_signatures')
OLD29_IDS_SHA='894d690533f297ffbf1d2e158658c08fc3bee61ca7344f56abfb93a6c51cd421'
NEW_MODULE='hurley_capture_tests'
NEW_CLASS='FreshCapturedHurleyTests'
REQUIRED_NATIVE_METHODS=(
 'test_01_actual19_Files_source27_and_native12_constructor_bodies',
 'test_02_own_initializer_delegates_old_and_native_tail_preserving_foreign_drawers',
 'test_03_full_body_parser_Size_physical_contact_and_group',
 'test_04_reflector_world_geometry_and_owner_lifetime',
 'test_05_projectile_manager_capabilities_and_overload',
 'test_06_real_victim_damage_priority_group_once_and_miss',
)
CANONICAL_INPUT_DELAY='a7bf31d8878f167f6038b6847d9a2f455515e92d619d2f78a7e4752cfe4f80d6'


def methods(path,module=None):
    path=Path(path);module=module or path.stem;tree=ast.parse(path.read_bytes())
    return{module+'.'+cls.name+'.'+fn.name for cls in tree.body if isinstance(cls,ast.ClassDef)for fn in cls.body if isinstance(fn,(ast.FunctionDef,ast.AsyncFunctionDef))and fn.name.startswith('test_')}


def case_inventory(require_complete=True):
    old={m:methods(ROOT/'tests'/(m+'.py'))for m in OLD_MODULES};old_ids=set().union(*old.values());native={i for i in old_ids if i.startswith('test_cu_chulainn_signatures.CuCompiledTests.')};data=old_ids-native
    if len(old_ids)!=29 or len(native)!=14 or len(data)!=15 or C.digest(C.encode(sorted(old_ids)))!=OLD29_IDS_SHA:raise ValueError('All29 original Cu case IDs (15data/14native) must remain exact')
    path=ROOT/'scripts/cu_chulainn/hurley_capture_tests.py';actual=methods(path,NEW_MODULE);wanted={NEW_MODULE+'.'+NEW_CLASS+'.'+n for n in REQUIRED_NATIVE_METHODS};missing=sorted(wanted-actual);extra=sorted(actual-wanted)
    if extra or(require_complete and missing):raise ValueError('Complete actual six-case captured hurley adapter required before public build: missing='+str(missing)+' extra='+str(extra))
    return dict(predecessor29_ids=sorted(old_ids),predecessor15_data_ids=sorted(data),predecessor14_native_ids=sorted(native),legacy_captured17_ids=sorted(old['test_cu_chulainn_signatures']),new_native_ids=sorted(actual),required_new_native_ids=sorted(wanted),missing_new_native_ids=missing,complete_new_native_adapter=not missing,declared_full_unique_checks=35,declared_full_data_checks=15,declared_full_native_checks=20)


def dependency_files():
    seeds=[ROOT/'character_appender.py',ROOT/'scripts/cu_chulainn/build.py',ROOT/'scripts/cu_chulainn_pipeline.py',ROOT/'scripts/cu_chulainn/hurley_build_support.py',ROOT/'scripts/cu_chulainn/hurley_capture_tests.py',ROOT/'scripts/cu_chulainn/hurley_build.py',ROOT/'scripts/cu_chulainn/hurley_pipeline.py',ROOT/'scripts/cu_chulainn/verify_hurley_animation_heap.py',ROOT/'scripts/cu_chulainn/check_build.py',*(ROOT/'tests'/(m+'.py')for m in OLD_MODULES)];pending=list(seeds);seen=set()
    def module_file(parts):
        path=ROOT.joinpath(*parts)
        for candidate in(path.with_suffix('.py'),path/'__init__.py'):
            if candidate.is_file():pending.append(candidate)
    while pending:
        path=pending.pop().resolve()
        if path in seen:continue
        if not path.is_relative_to(ROOT):raise ValueError('Build helper escaped repository')
        seen.add(path);tree=ast.parse(path.read_bytes());package=list(path.parent.relative_to(ROOT).parts)
        for node in ast.walk(tree):
            if isinstance(node,ast.Import):
                for alias in node.names:module_file(alias.name.split('.'))
            elif isinstance(node,ast.ImportFrom):
                base=package[:len(package)-node.level+1]if node.level else[];base+=node.module.split('.')if node.module else[];module_file(base)
                for alias in node.names:
                    if alias.name!='*':module_file(base+alias.name.split('.'))
    # Appender plugins are dynamically imported; freeze the shared processor
    # package rather than pretending static AST discovery covers that boundary.
    seen.update(p.resolve()for p in(ROOT/'smashremix_extra').rglob('*.py'))
    seen.update(R.production_dependency_files())
    seen.add(ROOT/'scripts/build-cu-chulainn.ps1');seen.add(ROOT/'patch_extra.bat');seen.add(ROOT/'src/InputDelay.asm');seen.add(ROOT/'smashremix/src/InputDelay.asm')
    return{p.relative_to(ROOT).as_posix():C.sha(p)for p in sorted(seen)}


def source_prerequisites(package,repeat_path,repeat_sha256,backup35):
    package,repeat_path,backup35=map(Path,(package,repeat_path,backup35));proof,raw=C.guard(package)
    if re.fullmatch('[0-9a-f]{64}',repeat_sha256)is None or C.sha(repeat_path)!=repeat_sha256:raise ValueError('Explicit actual canonical-only full42 repeat receipt hash required')
    outer=C.read(repeat_path);authority=ROOT/'extra_characters/CuChulainn/cu_chulainn.blend'
    if not outer['pass_all']or outer.get('schema')!='cu-current42-canonical-source-stage-v1'or not outer.get('routine_canonical_only')or Path(outer['source_authority']).resolve()!=authority.resolve()or outer.get('actual_export_exit_code')!=0 or outer['all42_RAW']!=raw:raise ValueError('Actual installed canonical source invocation/outer42 repeat receipt required; a staged-source repeat is insufficient')
    command=outer['actual_export_command']
    if '--package'not in command or Path(command[command.index('--package')+1]).resolve()!=package.resolve()or package.resolve()!=authority.parent.resolve():raise ValueError('Repeat must execute actual installed canonical42, not an ignored stage')
    actual=Path(outer['actual_source_reexport'])
    if C.sha(actual)!=outer['actual_source_reexport_sha256']:raise ValueError('Actual canonical exporter child receipt differs')
    repeat=C.read(actual)
    if not repeat['pass_all']or not repeat['canonical_only']or not repeat['all42_RAW_equal_before']or repeat['all42_RAW']!=raw or(repeat['source_Actions'],repeat['native_clips'])!=(27,16)or repeat['source_sha256']!=C.SOURCE or repeat['helper_sha256']!=C.sha(ROOT/'scripts/cu_chulainn/export_current_hurley_kit.py')or outer['actual_export_helper_sha256']!=repeat['helper_sha256']:raise ValueError('Actual source27/native16 canonical full42 reproduction required')
    if C.inventory(Path(outer['stage']))!=raw or C.inventory(actual.parent/'package')!=raw or C.inventory(backup35)!=proof['predecessor35_RAW']:raise ValueError('Complete actual repeated42 and original35 backup required, including images/source')
    for name,entry in repeat['actual_source_exports'].items():
        if C.sha(actual.parent/'actual-source-export'/name)!=entry['sha256']or C.sha(package/name)!=entry['sha256']:raise ValueError('Actual source-export payload differs from current42')
    return proof,raw,outer


def begin_snapshot(package,capture,repeat_path,repeat_sha256,backup35):
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Existing public Cu wrapper must own the sole lease')
    package,capture=Path(package),Path(capture);proof,raw,repeat=source_prerequisites(package,repeat_path,repeat_sha256,backup35);cases=case_inventory();helpers=dependency_files()
    if any(C.sha(ROOT/n)!=CANONICAL_INPUT_DELAY for n in('src/InputDelay.asm','smashremix/src/InputDelay.asm')):raise ValueError('Canonical InputDelay required')
    if capture.exists():raise FileExistsError('Fresh public capture required')
    capture.mkdir(parents=True);shutil.copytree(package,capture/'source-inputs')
    for name,h in helpers.items():
        path=capture/'helpers'/name;path.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,path)
        if C.sha(path)!=h:raise ValueError('Start-frozen helper copy differs')
    record=dict(source42_RAW=raw,physical_input_count=42,source_sha256=C.SOURCE,first_source_proof_sha256=C.FIRST_MATCHED_PROOF,canonical_repeat_sha256=repeat_sha256,baseline35_backup=str(Path(backup35).resolve()),predecessor35_RAW=proof['predecessor35_RAW'],tests_sha256={n:h for n,h in helpers.items()if n.startswith('tests/test_cu_chulainn')},frozen_helpers=helpers,case_inventory=cases,actual_source_Actions=27,actual_native_clips=16,expected_resources=19,canonical_inputdelay_sha256=CANONICAL_INPUT_DELAY,new_compiled_hurley_qualification_pending=True,live_gameplay_verified=False)
    record['production_context_v7']=R.adoption_record()
    (capture/'case-inventory.json').write_bytes(C.encode(cases));(capture/'start-subject.json').write_bytes(C.encode(record));assert_frozen(package,capture,record);return record


def assert_frozen(package,capture,record):
    capture=Path(capture)
    if C.inventory(Path(package))!=record['source42_RAW']or C.inventory(capture/'source-inputs')!=record['source42_RAW']:raise ValueError('Current/captured complete42 inputs changed')
    for name,h in record['frozen_helpers'].items():
        if C.sha(ROOT/name)!=h or C.sha(capture/'helpers'/name)!=h:raise ValueError('Actual start-frozen helper changed: '+name)
    if case_inventory()!=record['case_inventory']:raise ValueError('Named public inventory changed after start')


def reconcile_complete_capture(package,capture,record):
    capture=Path(capture);assert_frozen(package,capture,record);expected=record['case_inventory'];unit=suite(capture/'unit.stderr.log');old=suite(capture/'callbacks.stderr.log','test_cu_chulainn_signatures');new=suite(capture/'hurley-callbacks.stderr.log',NEW_MODULE)
    if set(unit['successful_ids'])!=set(expected['predecessor15_data_ids'])or set(unit['skipped_ids'])!=set(expected['predecessor14_native_ids']):raise ValueError('All15 original data successes/14 native discovery skips required')
    if set(old['successful_ids'])!=set(expected['legacy_captured17_ids'])or old['skipped_ids']or set(new['successful_ids'])!=set(expected['required_new_native_ids'])or new['skipped_ids']:raise ValueError('All14 old native and six new native cases must actually pass without skips')
    build=C.read(capture/'build.json');native=C.read(capture/'hurley-native/native-hurley-capture.json');boot=C.read(capture/'verify.json');heap=C.read(capture/'animation-heap.json')
    context=native.get('native_context_v7')
    if not isinstance(context,dict)or not context.get('pass_all')or context.get('schema')!='cu-production-native-context-v7'or len(context.get('actual_positive_overload_contexts',[]))!=2 or len(context.get('independent_actual_native_LCG_controls',[]))!=9 or len(context.get('independent_actual_native_lookup_controls',[]))!=26 or context.get('actual_particle_or_effect_objects_allocated')!=0 or not context.get('declared_zero_capacity_AV_allocators')or context.get('adopted_overload4_sha256')!=record['production_context_v7']['overload4_sha256']or context.get('adopted_case05_sha256')!=record['production_context_v7']['case05_sha256']or context.get('original_six_method_AST_sha256')!=record['production_context_v7']['original_six_method_AST_sha256']:raise ValueError('Fresh actual typed-NULL/Main-part0/native-startup context must match reviewed V7 pins')
    if not native['pass_all']or not native['complete_hurley_native_qualification']or native['tests_run']!=6 or native['actual_resources']!=19 or native['source42_RAW']!=record['source42_RAW']or native['rom_sha256']!=build['rom_sha256']:raise ValueError('Complete actual fresh File19/body/initializer/physical/reflection/victim gates required')
    if not heap.get('pass_all')or heap['rom_sha256']!=build['rom_sha256']or heap['native_fighters_scanned']!=98 or heap['fighter_id'].lower()!=build['fighter_id'].lower()or[ r['flags']for r in heap['allocations']]!=[2,1,3]or boot['rom_sha256']!=build['rom_sha256']or not boot['offline_boot_checks_passed']:raise ValueError('Same-ROM actual98-fighter native heap/allocation and boot required')
    return dict(unique_checks=35,data_checks=15,native_checks=20,all29_predecessor_case_ids_retained=True,unit=unit,old_captured=old,new_captured=new,source42_RAW=record['source42_RAW'],qualification_receipt_still_required=True)
