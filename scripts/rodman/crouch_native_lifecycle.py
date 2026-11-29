"""Actual saved-ROM SetStatus store/clear/proc_status fragments for new source29.

FP+9D0 is animation storage and is never treated as a callback. Pending status
initialization lives at FP+A0C in the actual captured Rodman ABI.
"""
from scripts.rodman.kit_native_fixture import FP,O,body_pose,remember_fault

PROC_STATUS=0xA0C
ATTACKLW3_INIT=0x8014FCCC
WORDS={0x8014FD40:0xAF0F0A0C,0x800E6F9C:0xAE2B0024,
    0x800E6FB4:0x320E0001,0x800E6FB8:0x55C00008,0x800E6FC0:0x8E2F018C,
    0x800E6FC8:0x53000004,0x800E6FD0:0x0C03A146,
    0x800E74B4:0x8E220A0C,0x800E74B8:0x50400005,0x800E74C0:0x0040F809,
    0x800E74C4:0x8FA40090,0x800E74C8:0xAE200A0C,
    0x800E7448:0x96050000,0x800E7468:0x0C03A97A,0x800E74AC:0x0C03A9DE}


def before_resource_load(player,state,row,preserve):
    """Run real status store, conditional hit-clear, and pending callback, in order."""
    if any(player.rom.word(pc)!=word for pc,word in WORDS.items()):
        raise ValueError('Actual Rodman status/proc_status ABI changed; no guessed callback field')
    proc=state.read(FP+PROC_STATUS)
    if proc not in (0,ATTACKLW3_INIT) or (proc and row['action']!=0xC9):
        raise ValueError('Undeclared actual pending status callback; refuse a generic result service')
    record=dict(action=row['action'],actual_pending_callback=hex(proc),actual_callback_field='FP+A0C',
        anim_heap_9D0_before=state.read(FP+0x9D0),source_clock_before=state.float_at(O+0x78),
        native_order=['status_id_store800E6F9C','conditional_clear800E6FB4..6FDC',
            'actual_row_motion_stat800E7448..74B8','proc_status800E74B8..74CC'])
    saved=state.r.copy(),state.f.copy(),state.hi,state.lo,state.condition
    try:
        state.r[29]-=0x100;state.r[17]=FP;state.r[11]=row['action']
        state.ordinary(0x800E6F9C)
        state.r[16]=preserve;state.write(state.r[29]+0x90,O)
        state.run(0x800E6FB4,stop_at=0x800E6FDC,limit=160000)
        # Real MotionID/StatUpdate precede proc_status. Use the untouched
        # actual row/base/byte-index, not proposed state fields or a sink.
        base=0x80128DD8 if row['action']<0xDC else player.labels['Character.RODMAN_action_array']
        offset=(row['action'] if row['action']<0xDC else row['action']-0xDC)*20
        if row['row_address']!=base+offset:raise ValueError('Actual status row/base/index identity differs')
        state.r[3]=base;state.r[16]=row['row_address'];state.r[17]=FP
        state.write(state.r[29]+0x80,offset)
        state.run(0x800E7448,stop_at=0x800E74B8,limit=240000)
        if state.r[2]!=proc:raise ValueError('Native converged pending callback is not actual FP+A0C')
        if proc:
            # The real JALR passes the GObj and clears A0C only after return.
            state.run(0x800E74B8,stop_at=0x800E74CC,limit=240000)
        if state.read(FP+PROC_STATUS)!=0 or state.read(FP+0x9D0)!=record['anim_heap_9D0_before']:
            raise ValueError('Native pending callback did not clear A0C or altered unrelated anim_heap')
        record.update(actual_callback_returned_and_cleared=True,anim_heap_9D0_unchanged=True,
            source_clock_after=state.float_at(O+0x78),actual_native_status=state.read(FP+0x24))
        if record['actual_native_status']!=row['action'] or record['source_clock_after']!=record['source_clock_before']:
            raise ValueError('Status initialization changed an unrequested action/clock before body resource load')
        state.status_lifecycle.append(record)
    except BaseException:
        remember_fault(state,'actual source29 native status-store/hit-clear/A0C callback before resource load')
        raise
    finally:
        state.r[:],state.f[:],state.hi,state.lo,state.condition=saved
