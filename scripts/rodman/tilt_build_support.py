"""Start-frozen complete69 snapshot and actual40-case final reconciliation."""
import ast
import os
from pathlib import Path
import re
import shutil
from scripts.rodman import tilt_contract as C
from scripts.rodman.kit_case_reconcile import inventory as old_inventory,reconcile as old_reconcile,suite

ROOT=Path(__file__).resolve().parents[2]
OLD34_IDS_SHA='201522922f18540711b41a540fe62f7a854ce0d90c30329cc79e0baba63fb4de'
NEW_MODULE='rodman_tilt_capture'
NEW_CLASS='CapturedTiltTests'
REQUIRED=(
 'test_01_actual19_Files_and12_native_angle_constructor_bodies',
 'test_02_actual48_inputs_392_body_events_and36_finite_Idle_joins',
 'test_03_actual144_hand_Size_point_cloud_and_damage_coefficients',
 'test_04_actual78_victim_sweep_damage_statistics_and_pair_group_once',
 'test_05_actual60_empty_hand_draws_and24_unrelated_hook_guards',
 'test_06_actual24_native_ground_physics_map_and_Fall_transitions',
)
CANONICAL='a7bf31d8878f167f6038b6847d9a2f455515e92d619d2f78a7e4752cfe4f80d6'


def cases():
    old=old_inventory(ROOT/'tests');ids=sorted(old['data_ids']+old['native_ids'])
    if C.map_digest(ids)!=OLD34_IDS_SHA:raise ValueError('All34 original named Rodman cases must remain exact')
    tree=ast.parse((ROOT/'scripts/rodman/tilt_capture_tests.py').read_bytes())
    actual={n.name for cls in tree.body if isinstance(cls,ast.ClassDef)and cls.name==NEW_CLASS for n in cls.body if isinstance(n,ast.FunctionDef)and n.name.startswith('test_')}
    if actual!=set(REQUIRED):raise ValueError('All six concrete new captured methods required; no placeholder or skip fallback')
    new=[NEW_MODULE+'.'+NEW_CLASS+'.'+n for n in REQUIRED]
    return dict(old34=old,original34_ids=ids,new6_native_ids=new,unique_checks=40,data_checks=15,native_checks=25)


def dependencies():
    seeds=['character_appender.py','scripts/rodman/build.py','scripts/rodman_pipeline.py','scripts/rodman/tilt_build.py',
           'scripts/rodman/tilt_build_support.py','scripts/rodman/tilt_capture_tests.py','scripts/rodman/export_tilt_kit.py',
           'scripts/rodman/verify_animation_heap.py']
    pending=[ROOT/n for n in seeds]+list((ROOT/'tests').glob('test_rodman*.py'));seen=set()
    def module(parts):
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
                for alias in node.names:module(alias.name.split('.'))
            elif isinstance(node,ast.ImportFrom):
                base=package[:len(package)-node.level+1]if node.level else[];base+=node.module.split('.')if node.module else[];module(base)
                for alias in node.names:
                    if alias.name!='*':module(base+alias.name.split('.'))
    seen.update(p.resolve()for p in(ROOT/'smashremix_extra').rglob('*.py'))
    # The appender recreates src/ and edits its Character.asm per fighter.
    # Freeze its real source templates, not generated files it must replace.
    seen.update(ROOT/n for n in('scripts/build-rodman.ps1','patch_extra.bat','src/InputDelay.asm','smashremix/src/InputDelay.asm','smashremix/src/Moveset.asm','smashremix/src/Character.asm'))
    return{p.relative_to(ROOT).as_posix():C.sha(p)for p in sorted(seen)}


def prerequisites(package,repeat_path,repeat_sha,backup63,baseline):
    package,repeat_path,backup63,baseline=map(Path,(package,repeat_path,backup63,baseline));proof,raw=C.guard(package)
    if not re.fullmatch('[0-9a-f]{64}',repeat_sha)or C.sha(repeat_path)!=repeat_sha:raise ValueError('Actual canonical-only full69 repeat receipt and explicit hash required')
    outer=C.read(repeat_path);authority=ROOT/'extra_characters/Rodman/rodman.blend'
    if (not outer['pass_all']or outer.get('schema')!='rodman-current69-canonical-source-stage-v1'or not outer.get('routine_canonical_only')
            or Path(outer['source_authority']).resolve()!=authority.resolve()or outer.get('actual_export_exit_code')!=0 or outer['all69_RAW']!=raw):
        raise ValueError('Actual installed canonical source invocation/full69 repeat required; staged-source repetition is insufficient')
    command=outer['actual_export_command']
    if '--canonical'not in command or '--package'not in command or Path(command[command.index('--package')+1]).resolve()!=package.resolve()or package.resolve()!=authority.parent.resolve():
        raise ValueError('Actual canonical69 scene must be exporter authority')
    actual=Path(outer['actual_source_reexport'])
    if C.sha(actual)!=outer['actual_source_reexport_sha256']:raise ValueError('Actual source-export child receipt changed')
    repeat=C.read(actual)
    if (not repeat['pass_all']or not repeat['canonical_only']or not repeat['full69_RAW_repeat_exact']or repeat['source_sha256']!=C.SOURCE
            or(repeat['source_Actions'],repeat['native_clips'])!=(25,16)or repeat['helper_sha256']!=C.sha(ROOT/'scripts/rodman/export_tilt_kit.py')
            or outer['actual_export_helper_sha256']!=repeat['helper_sha256']):raise ValueError('Actual saved source25/native16 canonical reproduction required')
    if C.inventory(Path(outer['stage']))!=raw or C.inventory(actual.parent/'package')!=raw or C.inventory(backup63)!=proof['predecessor63_RAW']:
        raise ValueError('Complete69 repeat and original63 backup including all images/support required')
    for name,row in repeat['files'].items():
        if C.sha(actual.parent/name)!=row['sha256']or C.sha(package/name)!=row['sha256']:raise ValueError('Actual current source export differs: '+name)
    old=C.read(baseline/'build.json')
    if (C.sha(baseline/'visual-qualification.json')!=C.QUALIFIED63 or C.inventory(baseline/'source-inputs')!=proof['predecessor63_RAW']
            or C.sha(old['rom'])!=old['rom_sha256']or C.sha(old['symbols'])!=old['symbols_sha256']):raise ValueError('Actual immutable qualified63 baseline required')
    return proof,raw,outer


def begin(package,capture,repeat,repeat_sha,backup63,baseline):
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Existing public Rodman sole lease required')
    package,capture=Path(package),Path(capture);proof,raw,outer=prerequisites(package,repeat,repeat_sha,backup63,baseline)
    inventory=cases();helpers=dependencies()
    if any(C.sha(ROOT/n)!=CANONICAL for n in('src/InputDelay.asm','smashremix/src/InputDelay.asm')):raise ValueError('Canonical InputDelay required')
    if capture.exists():raise FileExistsError('Fresh actual Rodman69 capture required')
    capture.mkdir(parents=True);shutil.copytree(package,capture/'source-inputs')
    for name,h in helpers.items():
        target=capture/'helpers'/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,target)
        if C.sha(target)!=h:raise ValueError('Start helper archive differs')
    (capture/'case-inventory.json').write_bytes(C.encode(inventory))
    return dict(source69_RAW=raw,physical_input_count=69,source_sha256=C.SOURCE,actual_source_Actions=25,actual_native_clips=16,
                expected_resources=19,tests_sha256={n:h for n,h in helpers.items()if n.startswith('tests/test_rodman')},frozen_helpers=helpers,
                case_inventory=inventory,canonical_repeat_sha256=repeat_sha,first_matched69_proof_sha256=C.FIRST_MATCHED_PROOF,
                original63_backup=str(Path(backup63).resolve()),baseline63_capture=str(Path(baseline).resolve()),own_physical_kit=True,
                own_photo_visual_layer=True,own_regular_A_tilts=True,new_compiled_tilt_qualification_pending=True,live_gameplay_verified=False)


def assert_frozen(package,capture,record):
    if C.inventory(Path(package))!=record['source69_RAW']or C.inventory(Path(capture)/'source-inputs')!=record['source69_RAW']:
        raise ValueError('Complete start-frozen69 source/current inputs changed')
    if any(C.sha(ROOT/n)!=h or C.sha(Path(capture)/'helpers'/n)!=h for n,h in record['frozen_helpers'].items()):
        raise ValueError('Actual start-frozen helper bytes changed')
    if cases()!=record['case_inventory']:raise ValueError('Actual named40 method inventory changed')


def reconcile(package,capture,record):
    capture=Path(capture);assert_frozen(package,capture,record)
    old=old_reconcile(ROOT/'tests',capture,record['case_inventory']['old34'])
    new=suite(capture/'tilt-callbacks.stderr.log',NEW_MODULE)
    if new['successful_ids']!=sorted(record['case_inventory']['new6_native_ids'])or new['skipped_ids']:raise ValueError('Every actual new captured six native case must pass, no skips')
    receipt=C.read(capture/'tilt-native/native-tilt-capture.json')
    if not receipt['pass_all']or not receipt['actual_new_compiled69_native6_complete']or(receipt['actual_cases'],receipt['actual_skips'],receipt['actual_errors'],receipt['actual_failures'])!=(6,0,0,0):
        raise ValueError('Actual complete new six-case native receipt required')
    expected=(12,476,144,78,84,24)
    for name,count in zip(REQUIRED,expected):
        keys=[k for k in receipt['rows']if k.endswith('.'+name)]
        if len(keys)!=1 or len(receipt['rows'][keys[0]])!=count:raise ValueError('Actual nonstub row receipt incomplete: '+name)
    if len(receipt['all19_actual_resources'])!=19 or receipt['compiled69_Source_inputs']!=record['source69_RAW']:
        raise ValueError('Actual new19 Files/current69 reader result required')
    native=sorted(set(old['native_ids'])|set(new['successful_ids']))
    if len(native)!=25 or old['data_checks']!=15:raise ValueError('Actual40=15data+25native named cases required')
    return dict(unique_checks=40,data_checks=15,native_checks=25,old34=old,new6=new,data_ids=old['data_ids'],native_ids=native,
                all34_original_intents_retained=True,all6_new_real_native_methods_passed=True)
