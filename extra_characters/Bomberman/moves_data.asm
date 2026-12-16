// Generated from the saved Bomberman scene and explicit move timings.
scope BombermanMoves {
quiet:
Moveset.END_HITBOXES()
dw 0xAC000000
Moveset.END()
throw:
Moveset.END_HITBOXES()
Moveset.WAIT(8)
Moveset.SET_FLAG(0)
Moveset.END()
drop:
Moveset.END_HITBOXES()
Moveset.WAIT(9)
Moveset.SET_FLAG(0)
Moveset.END()
turn:
dw 0xBC000003
Moveset.WAIT(6)
dw 0x58000001
Moveset.END()
run_turn:
Moveset.WAIT(12)
dw 0x58000001
dw 0x5C000001
Moveset.END()
jet:
Moveset.END_HITBOXES()
dw 0xA0300001
Moveset.WAIT(8)
Moveset.SET_FLAG(0)
dw 0xA0300002
Moveset.WAIT(27)
dw 0xA0300001
Moveset.WAIT(17)
dw 0xA0300000
Moveset.END()
hurt:
Moveset.END_HITBOXES()
dw 0xAC000003
Moveset.WAIT(18)
dw 0xAC000000
Moveset.END()
dizzy:
Moveset.END_HITBOXES()
spirals:
dw 0xAC000007
Moveset.WAIT(4)
dw 0xAC000004
Moveset.WAIT(4)
dw 0xAC000005
Moveset.WAIT(4)
dw 0xAC000006
Moveset.WAIT(4)
Moveset.GO_TO(spirals)

JAB1:
Moveset.END_HITBOXES()
dw 0x58000000
Moveset.WAIT(5)
Moveset.SFX(0x002B)
Moveset.HITBOX(16,0,0,0,0,0,65,1,1,3,0,0,1,12,0,40,70,0,1)
Moveset.WAIT(3)
Moveset.END_HITBOXES()
dw 0x58000001
Moveset.END()
JAB2:
Moveset.END_HITBOXES()
dw 0x58000000
Moveset.WAIT(7)
Moveset.SFX(0x002B)
Moveset.HITBOX(10,0,0,0,0,0,65,1,1,4,0,0,1,16,0,55,60,0,1)
Moveset.WAIT(3)
Moveset.END_HITBOXES()
dw 0x58000001
Moveset.END()
JAB3:
Moveset.END_HITBOXES()
dw 0x58000000
Moveset.WAIT(9)
Moveset.SFX(0x002B)
Moveset.HITBOX(16,0,0,0,0,0,65,1,1,5,0,0,1,25,0,80,45,0,1)
Moveset.WAIT(4)
Moveset.END_HITBOXES()
Moveset.END()
FTILT:
Moveset.END_HITBOXES()
Moveset.WAIT(8)
Moveset.SFX(0x002B)
Moveset.HITBOX(16,0,0,0,0,0,65,1,1,7,0,0,1,24,0,85,35,0,1)
Moveset.WAIT(4)
Moveset.END_HITBOXES()
Moveset.END()
UTILT:
Moveset.END_HITBOXES()
Moveset.WAIT(9)
Moveset.SFX(0x002B)
Moveset.HITBOX(16,0,0,0,0,0,35,1,1,8,0,0,1,28,0,90,85,0,1)
Moveset.WAIT(5)
Moveset.END_HITBOXES()
Moveset.END()
DTILT:
Moveset.END_HITBOXES()
Moveset.WAIT(8)
Moveset.SFX(0x002B)
Moveset.HITBOX(22,0,0,0,0,0,35,1,1,6,0,0,1,22,0,75,65,1,1)
Moveset.WAIT(4)
Moveset.END_HITBOXES()
Moveset.END()
DASH_ATTACK:
Moveset.END_HITBOXES()
Moveset.WAIT(10)
Moveset.SFX(0x002B)
Moveset.HITBOX(22,0,0,20,0,-8,40,1,1,9,0,0,1,30,0,85,45,1,1)
Moveset.WAIT(4)
Moveset.END_HITBOXES()
Moveset.END()
FSMASH:
Moveset.END_HITBOXES()
dw 0xAC00000A
Moveset.WAIT(14)
Moveset.SFX(0x002B)
Moveset.HITBOX(16,0,0,0,0,0,52,1,1,14,0,0,1,30,0,100,40,0,1)
Moveset.WAIT(5)
Moveset.END_HITBOXES()
dw 0xAC000000
Moveset.END()
USMASH:
Moveset.END_HITBOXES()
dw 0xAC00000A
Moveset.WAIT(13)
Moveset.SFX(0x002B)
Moveset.HITBOX(12,0,0,0,37,10,55,1,1,13,0,0,1,30,0,95,85,0,1)
Moveset.WAIT(5)
Moveset.END_HITBOXES()
dw 0xAC000000
Moveset.END()
DSMASH:
Moveset.END_HITBOXES()
dw 0xAC00000A
Moveset.WAIT(14)
Moveset.SFX(0x002B)
Moveset.HITBOX(27,0,0,20,0,8,36,1,1,11,0,0,1,28,0,95,35,1,1)
Moveset.WAIT(5)
Moveset.END_HITBOXES()
Moveset.WAIT(4)
Moveset.HITBOX(27,0,0,20,0,8,36,1,1,11,0,0,1,28,0,95,35,1,1)
Moveset.WAIT(5)
Moveset.END_HITBOXES()
dw 0xAC000000
Moveset.END()
NAIR:
Moveset.END_HITBOXES()
dw 0x58000001 // native aerial landing flag
Moveset.WAIT(9)
Moveset.SFX(0x002B)
Moveset.HITBOX(22,0,0,22,0,0,35,1,1,8,0,0,1,25,0,85,45,1,1)
Moveset.WAIT(5)
Moveset.END_HITBOXES()
Moveset.END()
FAIR:
Moveset.END_HITBOXES()
dw 0x58000001 // native aerial landing flag
Moveset.WAIT(12)
Moveset.SFX(0x002B)
Moveset.HITBOX(16,0,0,3,0,1,35,1,1,10,0,0,1,25,0,90,45,0,1)
Moveset.WAIT(5)
Moveset.END_HITBOXES()
Moveset.END()
BAIR:
Moveset.END_HITBOXES()
dw 0x58000001 // native aerial landing flag
Moveset.WAIT(10)
Moveset.SFX(0x002B)
Moveset.HITBOX(27,0,0,-15,0,0,35,1,1,10,0,0,1,30,0,90,40,1,1)
Moveset.WAIT(5)
Moveset.END_HITBOXES()
Moveset.END()
UAIR:
Moveset.END_HITBOXES()
dw 0x58000001 // native aerial landing flag
Moveset.WAIT(10)
Moveset.SFX(0x002B)
Moveset.HITBOX(10,0,0,3,0,-1,35,1,1,8,0,0,1,25,0,90,85,0,1)
Moveset.WAIT(5)
Moveset.END_HITBOXES()
Moveset.END()
DAIR:
Moveset.END_HITBOXES()
dw 0x58000001 // native aerial landing flag
Moveset.WAIT(13)
Moveset.SFX(0x002B)
Moveset.HITBOX(22,0,0,24,0,0,35,1,1,11,0,0,1,20,0,85,270,1,1)
Moveset.WAIT(5)
Moveset.END_HITBOXES()
Moveset.END()
stage_clear:
Moveset.END_HITBOXES()
dw 0xAC000000
Moveset.WAIT(6)
dw 0xAC000009 // curved happy eyes from the stage-clear pose
Moveset.WAIT(91)
dw 0xAC000000
Moveset.END()
}
