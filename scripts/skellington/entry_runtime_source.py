"""Prepare one character-owned, uninstalled entry runtime candidate.

Uses the reviewed pointer kernel and derived immutable resource. Its generated
file is a draft until assembled lifecycle/caller-state tests and matched export
qualify it; this helper never edits the working fighter.
"""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.skellington import entrance_study as base

CALLER=((2,'v0'),(3,'v1'),(4,'a0'),(5,'a1'),(6,'a2'),(7,'a3'),*( (i,f't{i-8}')for i in range(8,16)),(24,'t8'),(25,'t9'))


def save_caller():
    text=''.join(f'        sw {name}, {0x20+i*4:#x}(sp)\n'for i,(_,name)in enumerate(CALLER))
    text+=''.join(f'        swc1 f{i}, {0x60+i*4:#x}(sp)\n'for i in range(32))
    return text+'''        mfhi t8
        sw t8, 0xE0(sp)
        mflo t8
        sw t8, 0xE4(sp)
        cfc1 t8, f31
        sw t8, 0xE8(sp)
'''


def restore_caller():
    text='''        lw t8, 0xE0(sp)
        mthi t8
        lw t8, 0xE4(sp)
        mtlo t8
        lw t8, 0xE8(sp)
        ctc1 t8, f31
'''
    text+=''.join(f'        lwc1 f{i}, {0x60+i*4:#x}(sp)\n'for i in range(32))
    return text+''.join(f'        lw {name}, {0x20+i*4:#x}(sp)\n'for i,(_,name)in enumerate(CALLER))


def make(report,context):
    if not report.get('derived_double_winding')or report['bytes']!=251216:raise ValueError('Requires qualified separate immutable cull-preserving hill')
    if not context.get('pass_all')or context['resource_sha256']!=report['sha256']or context['actual_master_lighting_restore_mask']!=0x20000:raise ValueError('Actual native renderer context is missing or mismatched')
    kernel=(ROOT/'scripts/skellington/entry_display_study.asm').read_text()
    definitions=dict(OWN_KIND='Character.id.SKELLINGTON',RESOURCE_BYTES=report['bytes'],INVERSE_OFFSET=report['inverse_root_matrix_offset'],POSE_STRIDE=4112,POSE0_DL=3328,
        GEOMETRY_RESTORE_MASK=context['actual_master_lighting_restore_mask'])
    constants=''.join(f'    constant {name}({value})\n'for name,value in definitions.items())
    kernel=kernel.replace('scope SkellingtonEntry {','scope SkellingtonEntry {\n'+constants,1)
    # The initial-script table's v1 is the original FP. The existing source
    # initializer remains authoritative for all previous head/special behavior.
    members='''
    scope initial_script_: {
        lw t0, 4(v1)
        lw t1, 8(v1)
        lli t2, OWN_KIND
        bne t1, t2, _original
        nop
        lw t1, 0x84(t0)
        bne t1, v1, _original
        nop
        lw t1, 0x2C(t0)
        li t2, SkellingtonVisuals.NATIVE_DISPLAY
        beq t1, t2, _install
        nop
        li t2, SkellingtonVisuals.display_
        bne t1, t2, _original
        nop
        _install:
        li t1, display_
        sw t1, 0x2C(t0)
        _original:
        j SkellingtonSpecial.initial_script_
        nop
    }

    // entry_script points into the native initializer, not a callable routine.
    // Preserve its exact original stack, a/v/s registers and FPU before rejoin.
    scope entry_begin_: {
        addiu sp, sp, -0x30
'''
    members+=''.join(f'        sw t{i}, {i*4:#x}(sp)\n'for i in range(8))
    members+='''        lw t0, 8(s0)
        lli t1, OWN_KIND
        bne t0, t1, _return
        nop
        lw t0, 4(s0)
        bne t0, s1, _return
        nop
        lw t0, 0x84(s1)
        bne t0, s0, _return
        nop
        lbu t0, 0xD(s0)
        sltiu t1, t0, 4
        beqz t1, _return
        nop
        sll t0, t0, 5
        li t1, cache
        addu t1, t1, t0
        sw s0, 0(t1)
        sw s1, 4(t1)
        sw r0, 8(t1)
        _return:
'''
    members+=''.join(f'        lw t{i}, {i*4:#x}(sp)\n'for i in range(8))
    members+='''        addiu sp, sp, 0x30
        j 0x8013DD68
        nop
    }

    scope display_: {
        addiu sp, sp, -0x130
        sw ra, 0x14(sp)
        sw a0, 0x120(sp)
        sw r0, 0x114(sp)
'''+save_caller()+'''        beqz a0, _no_actor
        nop
        lw t0, 0x84(a0)
        beqz t0, _no_actor
        nop
        lw t1, 8(t0)
        lli t2, OWN_KIND
        bne t1, t2, _native_only
        nop
        lw t1, 4(t0)
        bne t1, a0, _native_only
        nop
        li a1, Character.SKELLINGTON_file_6_ptr
        lw a1, 0(a1)
        li a2, RESOURCE_BYTES
        jal prepare_
        addiu a3, sp, 0x100
'''+restore_caller()+'''        jal SkellingtonVisuals.display_
        nop
        b _cleanup
        nop
        _native_only:
'''+restore_caller()+'''        jal SkellingtonVisuals.NATIVE_DISPLAY
        nop
        _cleanup:
'''+save_caller()+'''        lw a0, 0x120(sp)
        jal restore_
        addiu a1, sp, 0x100
        _no_actor:
'''+restore_caller()+'''        lw ra, 0x14(sp)
        jr ra
        addiu sp, sp, 0x130
    }
'''
    return kernel.rsplit('}',1)[0]+members+'}\n'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('resource-dir','render-context','output-dir'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();report=json.loads((a.resource_dir/'entry-hill-report.json').read_text());context=json.loads(a.render_context.read_text())
    if base.sha(a.resource_dir/'entry_hill.bin')!=report['sha256']:raise ValueError('Derived resource differs')
    folder=a.output_dir.resolve()
    if folder.exists():raise FileExistsError('Use a fresh preparation directory')
    folder.mkdir(parents=True);runtime=folder/'SkellingtonEntry.asm';runtime.write_text(make(report,context))
    result=dict(schema='skellington-uninstalled-owned-entry-runtime-v1',installed=False,source_sha256=base.sha(runtime),kernel_sha256=base.sha(ROOT/'scripts/skellington/entry_display_study.asm'),
        resource_sha256=report['sha256'],actual_context_receipt_sha256=base.sha(a.render_context),frame_bytes=0x130,
        prepares_only_E0_E1=True,restores_original_caller_before_delegation=True,restores_delegate_result_after_cleanup=True,all32_fpu_HILO_FCSR_saved=True,
        entry_inner_continuation='0x8013DD68',ordinary_foreign_actor_delegates_native=True,existing_visuals_source_unmodified=True,
        pending=['Assembly/complete caller FCSR+HILO and native initialization/lifecycle tests','Actual production File6 resource ownership/loading/heap capacity','Matched source/export/install/build and manual GPU/camera acceptance'])
    (folder/'runtime-preparation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))


if __name__=='__main__':main()
