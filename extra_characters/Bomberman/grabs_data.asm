// Uninstalled original Hero common catch/toss defaults; actual native proof required.
scope BombermanGrabsData {
grab_native_v1:
Moveset.END_HITBOXES()
dw 0xAC000000 // neutral own eyes
Moveset.THROW_DATA(abort_descriptor)
Moveset.WAIT(8)
Moveset.HITBOX(16,0,0,3,2,1,65,1,1,0,0,0,0,0,0,100,281,0,1)
Moveset.WAIT(3)
Moveset.END_HITBOXES()
Moveset.END()
grab_pull_native_v1:
Moveset.END_HITBOXES()
dw 0xAC000000 // neutral own eyes
Moveset.THROW_DATA(abort_descriptor)
Moveset.END()
throw_f_native_v1:
Moveset.END_HITBOXES()
dw 0xAC000000 // neutral own eyes
Moveset.THROW_DATA(throw_f_descriptor)
Moveset.WAIT(14)
dw 0x5C000001 // native flag2 release, not facing flag1
Moveset.END()
throw_b_native_v1:
Moveset.END_HITBOXES()
dw 0xAC000000 // neutral own eyes
Moveset.THROW_DATA(throw_b_descriptor)
Moveset.WAIT(17)
dw 0x5C000002 // native flag2 release, not facing flag1
Moveset.END()
abort_descriptor:
dw -1,0,361,0,0,20,0
dw -1,0,361,0,0,20,0
throw_f_descriptor:
dw 0x34,7,45,105,0,65,0
dw -1,0,361,0,0,20,0 // native interrupted release: no damage
throw_b_descriptor:
dw 0x34,8,45,110,0,70,0
dw -1,0,361,0,0,20,0 // native interrupted release: no damage
}
