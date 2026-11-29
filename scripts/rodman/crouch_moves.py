"""Owned source29 crouch/low-hand parameters; original native callbacks remain.

DownTilt tuning is a reversible first pass, not Hangtime damage/animation data.
"""
import math
from scripts.rodman.crouch_motion_data import TAKES

NATIVE_ACTIONS = {'CROUCH_DOWN':0x1C,'CROUCH_WAIT':0x1D,'CROUCH_UP':0x1E,'DOWN_TILT':0xC9}
CALLBACKS = {
    'CROUCH_DOWN':(0x80142ED8,0x80142EFC,0x800D8BB4,0x800DDEC4),
    'CROUCH_WAIT':(0x8014314C,0x80143154,0x800D8BB4,0x800DDEC4),
    'CROUCH_UP':(0x800D94C4,0x80143394,0x800D8BB4,0x800DDEC4),
    'DOWN_TILT':(0x8014FBF0,0x8014FC40,0x800D8CCC,0x800DDF44),
}
TUNING = dict(damage=7,angle=30,base=28,scaling=70)


def move_data(audit):
    if (not audit['pass_all'] or (audit['quarter_rows'],audit['hurt_rows_count'],audit['join_rows']) != (840,9240,9)
            or audit['maximum_TOTAL']>2 or audit['maximum_motion']>2 or audit['maximum_rigid_skin']>.003
            or audit['maximum_absolute_sole']>2 or audit['maximum_sole_delta']>2
            or audit['maximum_source_shoulder_gap']>.05 or audit['maximum_native_shoulder_gap']>2
            or not audit['constant_Wait641_channels_exact']):
        raise ValueError('Actual unchanged840 world/ground/shoulder/Wait/9-join evidence required')
    samples=audit['active_hand_surface_rows'];size=audit['default_size_applied_once']
    if ([(r['slot'],r['tick'],r['side'])for r in samples] != [('DOWN_TILT',q/4,'R')for q in range(40,56)]
            or any(r['actual_engine_joint']!=16 for r in samples) or not 1.04999<size<1.05001):
        raise ValueError('Exactly16 actual right-hand10..13.75/Size-once rows required')
    centers=[r['actual_native_local_center']for r in samples]
    if any(c!=centers[0]for c in centers):raise ValueError('Stable actual source hand center required')
    center=list(map(round,centers[0]));measured=max(r['actual_native_local_surface_radius']+math.dist(center,r['actual_native_local_center'])for r in samples)
    radius=math.ceil(measured*size)+4
    if not 0<radius<=255:raise ValueError('Actual low-hand volume exceeds packed native radius')
    contact=dict(joint=16,index=0,group=0,side='R',center=center,radius=radius,
        measured_unscaled_surface_and_rounding_radius=measured,default_Size_applied_once=size,
        minimum_default_radial_margin=radius-measured*size,**TUNING)
    lines=['// Original reversible low right-hand check, ordinary0/shared group0.',
        '// Owned31-tick crouch endpoints; no ball/projectile/armor/new input/ready.',
        'scope RodmanCrouchData {','    down_tilt:','    Moveset.END_HITBOXES()',
        '    dw 0xBC000001 // retained original down-tilt slope contour before contact',
        '    Moveset.WAIT(8)','    dw 0xBC000004 // retained original non-contact contour change at8',
        '    Moveset.WAIT(2)',
        '    Moveset.HITBOX(16,0,0,%d,%d,%d,%d,1,1,7,0,0,1,28,0,70,30,0,1)'%(*center,radius),
        '    Moveset.WAIT(4)','    Moveset.END_HITBOXES()','    Moveset.WAIT(17)','    Moveset.END()','}','']
    return '\n'.join(lines).encode('ascii'),{'DOWN_TILT':[contact]}


def integration_source():
    lines=['// Owned crouch bodies retain native callbacks/events, ordinary flags0.',
        'include "./crouch_data.asm"']
    for slot in NATIVE_ACTIONS:
        event='RodmanCrouchData.down_tilt'if slot=='DOWN_TILT'else'-1'
        lines.append('Character.edit_action_parameters(RODMAN,0x%X,File.RODMAN_ANIM_%s,%s,0x0)'%(NATIVE_ACTIONS[slot],slot,event))
    return ('\n'.join(lines)+'\n').encode('ascii')


def native_parameter_contract(reference):
    """Actual captured own rows, plus explicit unexecuted new-body requirements."""
    rows={r['slot']:r for r in reference['rows']};result={}
    for slot,action in NATIVE_ACTIONS.items():
        old=rows[slot];take=TAKES[slot]
        if (old['action']!=action or tuple(old['native_callbacks'])!=CALLBACKS[slot] or old['flags']!=0
                or old['native_duration']!=take['duration'] or old['loop']!=take['loop']):
            raise ValueError('Actual native source29 parameter/callback/clock contract changed: '+slot)
        if slot=='DOWN_TILT' and not old['event_prefix_hex'].startswith('bc00000108000008bc000004'):
            raise ValueError('Actual original DownTilt non-contact contour words/clocks changed')
        result[slot]=dict(action=action,actual_original_row=old['actual_row'],native_word0=old['native_word0'],
            original_index=old['index'],original_staling_id=old['staling_id'],callbacks=old['native_callbacks'],
            duration=take['duration'],loop=take['loop'],flags=0,original_events=old['events'],
            event_policy='New own source10..14 hand events'if slot=='DOWN_TILT'else'Preserve original motion events (-1)',
            new_body_Action=take['action'],actual_new_body_execution_pending=True)
    return dict(rows=result,source_Actions=29,native_clips=20,physical_inputs=75,resources=23,
        native_callbacks_and_input_rows_never_replaced=True,
        retained_DownTilt_noncontact_contour_words={'0':'BC000001','8':'BC000004'},
        clocks=dict(CrouchWait=dict(requested_frame=0,post_constructor_init_player=False,
            DTilt_terminal='CROUCH_WAIT0'),CrouchEnd=dict(requested_frame=0,post_init_player_frame=1,
            source_terminal='IDLE0',do_not_force_post_clock_to_zero=True)),
        native_required_gates=['Actual own down-stick/held/released/A input and constructors; no row/selector overlays',
            'Actual26-pointer new body playback, descriptor-rest NULL handling, all actor/body and retained-prop visibility',
            'Full8/160loop/10/31 player/parser and true0/1 constructor/end clocks, Wait repeated/scrambled/large-frame paths',
            'All6 forward/up tilt states plus4 new crouch/DownTilt states from same20-clip export',
            'Source-fitted native point/Size/facing/hand window10..14, real hit/miss/sweep/victim/stale/stat/group-once',
            'Complete actual23 compiled Files/22 parameter bindings, all old63 behavior, heap/boot before qualification'],
        no_native_or_compiled_gate_pass_claimed=True)
