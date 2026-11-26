"""Generate new owned special events while preserving original spear data."""
import json

SLOTS=('USP_GROUND','USP_AIR','DSP_GROUND','DSP_AIR','FALL_SPECIAL','LANDING_SPECIAL')
ALL_SLOTS=('NSP_GROUND','NSP_AIR',*SLOTS)


def build(reports,punch,mouth,flame):
    expected={'USP_GROUND':(44,{'VANISH':12,'REAPPEAR':24,'PUNCH_ON':28,'PUNCH_OFF':32}),
        'USP_AIR':(44,{'VANISH':12,'REAPPEAR':24,'PUNCH_ON':28,'PUNCH_OFF':32}),
        'DSP_GROUND':(48,{'FLAME_BEGIN':12,'FLAME_LAST':24,'FLAME_END':36}),
        'DSP_AIR':(48,{'FLAME_BEGIN':12,'FLAME_LAST':24,'FLAME_END':36}),
        'FALL_SPECIAL':(40,{}),'LANDING_SPECIAL':(20,{})}
    if any((reports[n]['duration_ticks'],reports[n]['markers'])!=value for n,value in expected.items()):raise ValueError('Actual saved marker/tick contract changed')
    if punch['engine_joint']!=16 or mouth['engine_joint']!=12 or flame['emission_frames']!=[12,18,24] or flame['lifetime']!=12:raise ValueError('Native source attachment/schedule changed')
    center=[int(v) for v in punch['local_center']];radius=punch['radius']
    lines=['// Generated from saved original Scorpion Actions / real source geometry.','scope ScorpionSpecialData {',
        '    constant USP_DURATION(44)','    constant USP_VANISH(12)','    constant USP_REAPPEAR(24)',
        '    constant DSP_DURATION(48)','    constant FLAME_LIFETIME(12)','    constant HEAD_STRUCT_OFFSET(0x918)',
        '    OS.align(4)','    teleport_speed:; float32 96.0','    fall_drift:; float32 0.65','    landing_speed:; float32 1.0',
        '    flame_speed:; float32 24.0','    flame_emissions:; float32 12.0,18.0,24.0','    flame_end:; float32 36.0',
        '    muzzle:; float32 '+','.join(format(v,'.9g') for v in mouth['local_native']),
        '    empty_moveset:','    Moveset.END_HITBOXES()','    Moveset.END()',
        '    USP_moveset:','    Moveset.END_HITBOXES()','    Moveset.WAIT(28)','    Moveset.SFX(0x002B)',
        f'    Moveset.HITBOX(16,0,0,{center[0]},{center[1]},{center[2]},{radius},1,1,8,0,0,1,25,0,75,45,0,1)',
        '    Moveset.WAIT(4)','    Moveset.END_HITBOXES()','    Moveset.END()','}']
    contract=dict(schema='scorpion-matched-specials-v1',adaptation='Original Smash acting/tuning using named MK4 moves; no imported game animation',
        implemented=['spear_rope','teleport_punch_recovery','finite_flame_breath'],live_gameplay_verified=False,
        teleport=dict(duration=44,transport_begin=12,reappear=24,punch_active=[28,32],speed_native=96,
            maximum_default_transport_native=1152,default_direction='up',stick_deadzone=11,stage_collision='native swept fighter map pass every update; wall/ceiling stops transport',
            raw_position_warp=False,helpless_drift=.65,landing_ticks=20,punch_damage=8,punch=punch),
        flame=flame,mouth=mouth,pending=['A_attacks','grabs_throws','taunt_presentation','manual_gameplay_balance'])
    return ('\n'.join(lines)+'\n').encode(),contract


def main_source(existing):
    if 'include "./ScorpionSpecial.asm"' in existing:return existing.encode()
    anchor='include "./ScorpionSpear.asm"'
    if existing.count(anchor)!=1:raise ValueError('Spear include anchor changed')
    result=existing.replace(anchor,anchor+'\ninclude "./specials_data.asm"\ninclude "./flame_data.asm"\ninclude "./ScorpionSpecial.asm"\ninclude "./ScorpionFlame.asm"')
    if result.count('dw ScorpionSpear.initial_script_')!=1:raise ValueError('Existing initialization anchor changed')
    result=result.replace('dw ScorpionSpear.initial_script_','dw ScorpionSpecial.initial_script_')
    marker='// Preserve a neutral generic name placeholder and mute the inherited crowd chant.'
    if result.count(marker)!=1:raise ValueError('Existing main integration anchor changed')
    extra=[]
    for slot,action in (('USP_GROUND',0xEB),('USP_AIR',0xEE),('DSP_GROUND',0xE6),('DSP_AIR',0xE7)):
        family='usp' if slot.startswith('USP') else 'dsp';moves='USP_moveset' if family=='usp' else 'empty_moveset'
        extra +=[f'Character.edit_action_parameters(SCORPION,0x{action:X},File.SCORPION_ANIM_{slot},ScorpionSpecialData.{moves},0x1)',
                 f'Character.edit_action(SCORPION,0x{action:X},0x12,ScorpionSpecial.{family}_main_,0,ScorpionSpecial.physics_,ScorpionSpecial.{family}_collision_)']
    for family in ('usp','dsp'):
        for side in ('ground','air'):
            extra +=[f'Character.table_patch_start({side}_{family},Character.id.SCORPION,0x4)',f'dw ScorpionSpecial.initial_{family}_{side}_','OS.patch_end()']
    for slot,action in (('FALL_SPECIAL',0x3A),('LANDING_SPECIAL',0x3B)):
        extra.append(f'Character.edit_action_parameters(SCORPION,0x{action:X},File.SCORPION_ANIM_{slot},ScorpionSpecialData.empty_moveset,0x1)')
    return result.replace(marker,'\n'.join(extra)+'\n'+marker).encode()
