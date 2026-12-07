"""First-pass input bindings and compact punch/kick events, from owned Actions."""
from pathlib import Path
import math
import struct
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]

BINDINGS={'IDLE':['Idle','ReviveWait'], 'WALK':['Walk1','Walk2','Walk3'],
 'RUN':['Run'],'DASH':['Dash'],'BRAKE':['RunBrake'],'TURN':['Turn'],'RUN_TURN':['TurnRun'],
 'JUMP_SQUAT':['JumpSquat','ShieldJumpSquat'],'JUMP':['JumpF','JumpB'],
 'JUMP_AERIAL':['JumpAerialF','JumpAerialB'],'FALL':['Fall','FallAerial'],
 'LAND':['LandingLight','LandingHeavy'],'CROUCH_DOWN':['Crouch'],
 'CROUCH':['CrouchIdle'],'CROUCH_UP':['CrouchEnd'],'FALL_SPECIAL':['FallSpecial'],
 'LAND_SPECIAL':['LandingSpecial'],'TAUNT':['Taunt'],'ENTRY':['Entry'],
 'JAB1':['Jab1'],'JAB2':['Jab2'],'JAB3':['MARIO.Jab3'],
 'DASH_ATTACK':['DashAttack'],'FTILT':['FTiltHigh','FTiltMidHigh','FTilt','FTiltMidLow','FTiltLow'],
 'UTILT':['UTilt'],'DTILT':['DTilt'],'FSMASH':['FSmashHigh','FSmashMidHigh','FSmash','FSmashMidLow','FSmashLow'],
 'USMASH':['USmash'],'DSMASH':['DSmash'],'NAIR':['AttackAirN'],'FAIR':['AttackAirF'],
 'BAIR':['AttackAirB'],'UAIR':['AttackAirU'],'DAIR':['AttackAirD'],
 'DIZZY':['Stun','DeadU','ScreenKO'], 'HURT':['DamageHigh1','DamageHigh2','DamageHigh3','DamageMid1','DamageMid2','DamageMid3',
 'DamageLow1','DamageLow2','DamageLow3','DamageAir1','DamageAir2','DamageAir3','DamageElec1','DamageElec2']}

# on/off, native descriptor contact, damage, angle, bkb, growth
ATTACKS={'JAB1':(5,8,12,3,70,12,40),'JAB2':(7,10,6,4,60,16,55),
 'JAB3':(9,13,12,5,45,25,80),'FTILT':(8,12,12,7,35,24,85),
 'UTILT':(9,14,12,8,85,28,90),'DTILT':(8,12,18,6,65,22,75),
 'DASH_ATTACK':(10,14,18,9,45,30,85),'FSMASH':(14,19,12,14,40,30,100),
 'USMASH':(13,18,12,13,85,30,95),'DSMASH':(14,19,23,11,35,28,95),
 'NAIR':(9,14,18,8,45,25,85),'FAIR':(12,17,18,10,45,25,90),
 'BAIR':(10,15,23,10,40,30,90),'UAIR':(10,15,18,8,85,25,90),
 'DAIR':(13,18,18,11,270,20,85)}


def generate(stage,compat,profile,owned_metadata=None,grab_geometry=None):
    import motions as MO
    from scripts.bomberman.runtime.build_bomb import create
    lines=['// Generated from the saved Bomberman scene and explicit move timings.',
           'scope BombermanMoves {','quiet:','Moveset.END_HITBOXES()','dw 0xAC000000','Moveset.END()',
           'throw:','Moveset.END_HITBOXES()','Moveset.WAIT(8)','Moveset.SET_FLAG(0)','Moveset.END()',
           'drop:','Moveset.END_HITBOXES()','Moveset.WAIT(9)','Moveset.SET_FLAG(0)','Moveset.END()',
           'turn:','dw 0xBC000003','Moveset.WAIT(6)','dw 0x58000001','Moveset.END()',
           'run_turn:','Moveset.WAIT(12)','dw 0x58000001','dw 0x5C000001','Moveset.END()',
           'jet:','Moveset.END_HITBOXES()','dw 0xA0300001','Moveset.WAIT(8)',
           'Moveset.SET_FLAG(0)','dw 0xA0300002','Moveset.WAIT(27)','dw 0xA0300001',
           'Moveset.WAIT(17)','dw 0xA0300000','Moveset.END()',
           'hurt:','Moveset.END_HITBOXES()','dw 0xAC000003','Moveset.WAIT(18)','dw 0xAC000000','Moveset.END()',
           'dizzy:','Moveset.END_HITBOXES()','spirals:']
    for eye in (7,4,5,6):lines.extend((f'dw 0xAC0000{eye:02X}','Moveset.WAIT(4)'))
    lines.extend(('Moveset.GO_TO(spirals)',''))
    for slot,(on,off,joint,damage,angle,bkb,growth) in ATTACKS.items():
        lines.extend((slot+':','Moveset.END_HITBOXES()'))
        if slot.startswith('JAB'):lines.append('dw 0x58000000')
        if slot.endswith('AIR'):lines.append('dw 0x58000001 // native aerial landing flag')
        lines.extend((f'Moveset.WAIT({on})','Moveset.SFX(0x002B)',
          f'Moveset.HITBOX({joint+4},0,0,0,0,0,35,1,1,{damage},0,0,1,{bkb},0,{growth},{angle},{1 if joint in (18,23) else 0},1)',
          f'Moveset.WAIT({off-on})','Moveset.END_HITBOXES()'))
        if slot in ('JAB1','JAB2'):lines.append('dw 0x58000001')
        if slot=='DSMASH':lines.extend(('Moveset.WAIT(4)',
          'Moveset.HITBOX(22,0,0,0,0,0,35,1,1,11,0,0,1,28,0,95,35,1,1)',
          'Moveset.WAIT(5)','Moveset.END_HITBOXES()'))
        lines.append('Moveset.END()')
    lines.append('}')
    (stage/'moves_data.asm').write_text('\n'.join(lines)+'\n')
    out=['// Own Hero mesh, native Mario compatibility, original restrained Actions.',
         'scope Bomberman {','include "./BombermanSprites.asm"',
         'include "./BombermanSpecial.asm"','include "./BombermanEntrance.asm"','include "./moves_data.asm"']
    # Inherited status-specific motions have their translations fitted to the
    # new skeleton. Later own bindings replace ordinary acting and combat.
    for kind,ref,stem,flags in compat:
        macro='edit_menu_action_parameters'if kind=='menu'else'edit_action_parameters'
        ref=ref if kind=='menu'else ref
        out.append(f'Character.{macro}(BOMBERMAN,{ref},File.BOMBERMAN_ANIM_{stem},-1,0x{flags:08X})')
    names,_=MO.action_names()
    for slot,actions in BINDINGS.items():
        events=f'BombermanMoves.{slot}'if slot in ATTACKS else 'BombermanMoves.hurt'if slot=='HURT'else 'BombermanMoves.dizzy'if slot=='DIZZY'else 'BombermanMoves.turn'if slot=='TURN'else 'BombermanMoves.run_turn'if slot=='RUN_TURN'else 'BombermanMoves.quiet'
        for action in actions:
            if f'Action.{action}'not in names:raise ValueError('Unknown native action: '+action)
            out.append(f'Character.edit_action_parameters(BOMBERMAN,Action.{action},File.BOMBERMAN_ANIM_{slot},{events},0x1)')
    for index,slot in enumerate(['IDLE','VICTORY','VICTORY','VICTORY','VICTORY','VICTORY','RUN','TAUNT',
                               'JUMP','FALL','VICTORY','LOSE','IDLE','IDLE','IDLE']):
        out.append(f'Character.edit_menu_action_parameters(BOMBERMAN,{index},File.BOMBERMAN_ANIM_{slot},BombermanMoves.quiet,0x1)')
    out.extend(('Character.add_new_action_params(BOMBERMAN,KICK_GROUND,-1,File.BOMBERMAN_ANIM_KICK_GROUND,BombermanMoves.drop,0x1)',
                'Character.add_new_action(BOMBERMAN,KICK_GROUND,-1,ActionParams.KICK_GROUND,0x12,BombermanKickGround.main_,0,BombermanKickGround.physics_,BombermanKickGround.collision_)'))
    for code in (0xDD,0xDE):
        out.append(f'Character.edit_action_parameters(BOMBERMAN,0x{code:X},File.BOMBERMAN_ANIM_ENTRY,BombermanEntrance.moveset,0x1)')
        out.append(f'Character.edit_action(BOMBERMAN,0x{code:X},0,BombermanEntrance.main_,0,BombermanEntrance.physics_,BombermanEntrance.collision_)')
    out.extend(('Character.table_patch_start(entry_script,Character.id.BOMBERMAN,4)','dw BombermanEntrance.begin_','OS.patch_end()',
                'Character.table_patch_start(entry_action,Character.id.BOMBERMAN,8)','dw 0xDD,0xDE','OS.patch_end()'))
    # Dedicated actions replace all six native special callbacks and dispatch.
    for code,slot,scope,events in [(0xDF,'NSP_GROUND','ThrowGround','throw'),(0xE0,'NSP_AIR','ThrowAir','throw'),
       (0xE1,'USP_GROUND','JetGround','jet'),(0xE2,'USP_AIR','JetAir','jet'),
       (0xE3,'DSP_GROUND','DropGround','drop'),(0xE4,'DSP_AIR','DropAir','drop')]:
        out.append(f'Character.edit_action_parameters(BOMBERMAN,0x{code:X},File.BOMBERMAN_ANIM_{slot},BombermanMoves.{events},0x1)')
        out.append(f'Character.edit_action(BOMBERMAN,0x{code:X},-1,Bomberman{scope}.main_,0,Bomberman{scope}.physics_,Bomberman{scope}.collision_)')
    for table,scope in [('ground_nsp','ThrowGround'),('air_nsp','ThrowAir'),('ground_usp','JetGround'),('air_usp','JetAir'),('ground_dsp','DropGround'),('air_dsp','DropAir')]:
        out.extend((f'Character.table_patch_start({table},Character.id.BOMBERMAN,4)',f'dw Bomberman{scope}.initial_','OS.patch_end()'))
    out.extend(('scope actor_initial_: {','addiu sp,sp,-0x20','sw ra,0x14(sp)','sw v1,0x18(sp)',
                'jal BombermanSprites.ensure_','or a0,s0,r0','lw v1,0x18(sp)',
                'lw ra,0x14(sp)','addiu sp,sp,0x20','j 0x800D7DCC','nop','}',
                'scope action_changed_: {','lw a0,4(a0)','j BombermanSprites.ensure_','nop','}',
                'Character.table_patch_start(initial_script,Character.id.BOMBERMAN,4)','dw actor_initial_','OS.patch_end()',
                'Character.table_patch_start(on_action_changed,Character.id.BOMBERMAN,4)','dw action_changed_','OS.patch_end()',
                '}'))
    if owned_metadata is not None:
        from scripts.bomberman.source_contract_v2 import validate_clips
        if validate_clips(owned_metadata) == 'grabs53':
            from scripts.bomberman.grab_data import BOUND_ACTIONS, FLAGS, moveset
            if grab_geometry is None:
                raise ValueError('Actual saved-source glove geometry required')
            out.insert(6, 'include "./grabs_data.asm"')
            out[-1:-1] = [f'Character.edit_action_parameters(BOMBERMAN,0x{action:X},File.BOMBERMAN_ANIM_{slot},BombermanGrabsData.{slot.lower()},0x{FLAGS:08X})'
                          for slot, action in BOUND_ACTIONS.items()]
            (stage/'grabs_data.asm').write_bytes(moveset(grab_geometry))
    (stage/'main.asm').write_text('\n'.join(out)+'\n')
