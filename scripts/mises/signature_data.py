"""Generate Mises-owned fictional move timing and actual held-book volume."""
import json
import math

SLOTS=('IDLE','NSP_GROUND','NSP_AIR','USP_GROUND','USP_AIR','FALL_SPECIAL','LANDING_SPECIAL')
IMPLEMENTED=('physical_book_strike','finite_book_hop')


def schedule(report,names):
    duration=report['duration_ticks'];start=report['source_start'];end=report['source_end'];markers=report['markers'];result={'DURATION':duration}
    if type(duration) is not int or duration<1 or end<=start:raise ValueError('Invalid Mises native timeline')
    for name in names:
        frame=markers.get(name)
        if not isinstance(frame,(int,float)) or not math.isfinite(frame):raise ValueError('Missing Mises marker '+name)
        tick=(frame-start)*duration/(end-start)
        if abs(tick-round(tick))>1e-6 or not 0<=tick<duration:raise ValueError('Mises marker not at a native tick')
        result[name]=round(tick)
    return result


def build(animation_reports,book):
    if set(animation_reports)!=set(SLOTS):raise ValueError('Incomplete Mises signature animation set')
    n=schedule(animation_reports['NSP_GROUND'],('HIT_1_ON','HIT_1_OFF'));u=schedule(animation_reports['USP_GROUND'],('LAUNCH',))
    if n!=schedule(animation_reports['NSP_AIR'],('HIT_1_ON','HIT_1_OFF')) or u!=schedule(animation_reports['USP_AIR'],('LAUNCH',)):
        raise ValueError('Ground/air Mises mechanics must share event timing')
    if not n['HIT_1_ON']<n['HIT_1_OFF'] or book['engine_joint']!=10:raise ValueError('Invalid book strike/owner')
    center=book['hitbox_center'];radius=book['hitbox_radius']
    if radius!=math.ceil(book['radius_local_before_default_size']*book['actual_default_size'])+2:raise ValueError('Book melee radius must bake actual default size exactly once')
    lines=['// Generated from saved Mises Actions and actual packed book geometry.','// Fictional original game design; no historical move/voice claim.','scope MisesMovesData {']
    for prefix,timing in (('NSP',n),('USP',u)):
        lines.extend(f'    constant {prefix}_{name}({value})' for name,value in timing.items())
    lines.extend(['    constant BOOK_JOINT(10)',f'    constant BOOK_RADIUS({radius})',f'    constant BOOK_X({center[0]})',f'    constant BOOK_Y({center[1]})',f'    constant BOOK_Z({center[2]})',
        '    constant BOOK_DAMAGE(6)','    constant LANDING_LAG_TICKS(18)','    align(4)','    launch_velocity:','    float32 8.0, 70.0',
        '    fall_drift:','    float32 0.65','    landing_speed:','    float32 1.0',
        '    align(4)','    empty_moveset:','    Moveset.END_HITBOXES()','    Moveset.END()',
        '    NSP_moveset:','    Moveset.END_HITBOXES()',f'    Moveset.WAIT({n["HIT_1_ON"]})','    Moveset.SFX(0x002B)',
        f'    Moveset.HITBOX(10, 0, 0, {center[0]}, {center[1]}, {center[2]}, {radius}, 1, 1, 6, 0, 0, 1, 25, 0, 70, 40, 0, 1)',
        f'    Moveset.WAIT({n["HIT_1_OFF"]-n["HIT_1_ON"]})','    Moveset.END_HITBOXES()','    Moveset.END()',
        '    USP_moveset:','    Moveset.END_HITBOXES()','    Moveset.END()','}'])
    contract=dict(schema='mises-original-signatures-v1',design_kind='fictional original game mechanics',historical_quotes_or_moves_claimed=False,
        implemented=list(IMPLEMENTED),pending=['down_special','A_attacks','grabs_throws','presentation_audio_refinement'],
        schedules=dict(NSP=n,USP=u),physical_book=book,neutral_damage=6,neutral_element='ordinary physical',projectile=False,
        book_always_held=True,up_damage=0,launch_velocity=dict(forward=8.,upward=70.),helpless_drift=.65,landing_ticks=18,
        actual_gameplay_acceptance=False)
    return ('\n'.join(lines)+'\n').encode(),contract
