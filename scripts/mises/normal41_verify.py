"""Read-only finished matched41 verification; never run missing checks/promote."""
from pathlib import Path

from scripts.mises import normal41_contract as C
from scripts.mises import normal41_build_support as B
from scripts.mises.normal41_compiled import CapturedNormals


def verify(capture):
    capture = Path(capture).resolve()
    build = C.read(capture / 'build.json')
    C.need(build['status'] == 'matched41_all29_actual19_native98_heap_boot_qualified_offline_gameplay_unverified' and
        build['all_gates_passed'] and C.sha(build['qualification']) == build['qualification_sha256'],
        'Actual completed same-capture all29/19/native98/boot qualification required')
    receipt = C.read(build['qualification'])
    context = CapturedNormals(capture)
    named = B.reconcile(C.PACKAGE, capture, build)
    heap = C.read(capture / 'animation-heap.json')
    boot = C.read(capture / 'boot-profile/boot.json')
    C.need(receipt['all_gates_passed'] and (receipt['actual_unique_cases'], receipt['actual_data_cases'], receipt['actual_native_cases']) == (29, 11, 18) and
        receipt['all41_RAW'] == context.raw and receipt['named_case_reconciliation'] == named and
        receipt['actual_resources'] == 19 and receipt['actual_native_clips'] == 17 and receipt['actual_source_Actions'] == 25 and
        heap['native_fighters_scanned'] == 98 and heap['all17_owned_animation_Files_scanned'] and
        heap['all_motion_and_menu_bindings_accounted'] and boot['offline_boot_checks_passed'],
        'Finished complete41 native/source/resource/allocation/boot evidence differs')
    return dict(character='Mises', passed_offline=True, fighter_id=hex(context.own_id), rom_sha256=build['rom_sha256'],
        complete_physical_inputs=41, actual_resources=19, source_Actions=25, native_clips=17,
        unique_checks=29, source_checks=11, native_checks=18, source_and_ROM_from_actual_capture=True,
        original23_ids_preserved=True, native_fighters_scanned=98, offline_boot_checks_passed=True,
        qualification_sha256=build['qualification_sha256'], GPU_or_live_gameplay_verified=False)
