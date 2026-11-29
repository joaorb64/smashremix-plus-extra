"""Actual Zangief SetStatus fragments; pending status is A0C, not anim_heap9D0."""
from scripts.rodman.kit_native_fixture import FP,O,remember_fault

FIELD_AUDIT='805b48980c94324740323d81ec12263de727cf203dcbd3de77c6a1c9faa5c405'
ALLOWED={0xBE:0x8014EA04}
WORDS={0x8014EA70:0xAE0F0A0C,0x8014FD40:0xAF0F0A0C,0x800E6F9C:0xAE2B0024,
    0x800E6FB4:0x320E0001,0x800E6FB8:0x55C00008,0x800E6FC0:0x8E2F018C,
    0x800E6FC8:0x53000004,0x800E6FD0:0x0C03A146,
    0x800E7448:0x96050000,0x800E7468:0x0C03A97A,0x800E74AC:0x0C03A9DE,
    0x800E74B4:0x8E220A0C,0x800E74B8:0x50400005,0x800E74C0:0x0040F809,
    0x800E74BC:0x02202025,0x800E74C4:0x8FA40090,0x800E74C8:0xAE200A0C,
    0x800E74CC:0x02202025}


def before_resource_load(player,state,row,preserve):
    """Native store/clear → real row motion/stat → actual A0C JALR/clear.

    No expected initialization fields or postclock are assigned. Register
    preservation encloses supplied resource construction; guest RAM persists.
    Unknown pending callbacks or another primary fragment fail closed.
    """
    if any(player.rom.word(pc)!=word for pc,word in WORDS.items()):
        raise ValueError('Actual Zangief status-store/motion/stat/A0C ABI differs')
    pending=state.read(FP+0xA0C)
    if pending not in (0,ALLOWED.get(row['action'],-1)):
        raise ValueError('Unprovided actual Zangief pending initializer: '+hex(pending))
    record=dict(action=row['action'],slot=row['slot'],actual_callback_field='FP+A0C',
        actual_pending_callback=hex(pending),actual_native_row=hex(row['row_address']),
        anim_heap9D0_before=state.read(FP+0x9D0),clock_before=state.float_at(O+0x78),
        native_order=['status_store800E6F9C','conditional_hit_clear800E6FB4..6FDC',
            'actual_row_motion_stat800E7448..74B8','A0C_NULL_or_JALR_clear800E74B8..74D0'])
    saved=state.r.copy(),state.f.copy(),state.hi,state.lo,state.condition
    try:
        state.r[29]-=0x100;state.r[17]=FP;state.r[11]=row['action']
        state.ordinary(0x800E6F9C)
        state.r[16]=preserve;state.write(state.r[29]+0x90,O)
        state.run(0x800E6FB4,stop_at=0x800E6FDC,limit=160000)
        base=0x80128DD8 if row['action']<0xDC else player.labels['Character.ZANGIEF_action_array']
        index=row['action']if row['action']<0xDC else row['action']-0xDC
        if row['row_address']!=base+index*20:
            raise ValueError('Actual Zangief status row/base/index identity differs')
        state.r[3]=base;state.r[16]=row['row_address'];state.r[17]=FP
        state.write(state.r[29]+0x80,index*20)
        state.run(0x800E7448,stop_at=0x800E74B8,limit=240000)
        if state.r[2]!=pending:
            raise ValueError('Actual Zangief converged A0C callback differs')
        # Execute the real likely-branch and its delay slot for NULL too.
        # Both paths converge at74D0, before the following1P-stat call.
        state.run(0x800E74B8,stop_at=0x800E74D0,limit=240000)
        if state.read(FP+0xA0C)!=0 or state.read(FP+0x9D0)!=record['anim_heap9D0_before']:
            raise ValueError('Native Zangief callback did not clear A0C or altered unrelated animation heap')
        record.update(actual_pending_field_cleared=True,actual_callback_invoked=bool(pending),
            actual_callback_returned=bool(pending),actual_NULL_branch_taken=not bool(pending),anim_heap9D0_unchanged=True,
            actual_NULL_or_callback_branch_executed=True,
            clock_after=state.float_at(O+0x78),actual_status_after=state.read(FP+0x24))
        if record['clock_after']!=record['clock_before'] or record['actual_status_after']!=row['action']:
            raise ValueError('Zangief status initialization changed unrequested action/clock before resource load')
        state.status_lifecycle.append(record)
    except BaseException:
        remember_fault(state,'Zangief actual status-store/conditional-clear/rowMotionID/stat/A0C before resource load')
        raise
    finally:
        state.r[:],state.f[:],state.hi,state.lo,state.condition=saved


def require_record(request):
    row=request['actual_pending_status_lifecycle']
    expected=ALLOWED.get(request['action'],0)
    if (row['actual_pending_callback']!=hex(expected) or row['actual_callback_field']!='FP+A0C' or
            not row['actual_pending_field_cleared'] or not row['anim_heap9D0_unchanged'] or
            row['actual_callback_invoked']!=bool(expected) or row['actual_callback_returned']!=bool(expected) or
            row['actual_NULL_branch_taken']!= (not bool(expected)) or
            not row['actual_NULL_or_callback_branch_executed'] or
            row['clock_before']!=row['clock_after'] or row['actual_status_after']!=request['action']):
        raise ValueError('Actual native initializer/order/clear record missing or changed')
    return row
