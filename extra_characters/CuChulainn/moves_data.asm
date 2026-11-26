// Generated from saved owned Cu Chulainn Actions and actual native prop geometry.
// Charge is a Smash adaptation; no historical reconstruction or game-rip motion claim.
scope CuMovesData {
    constant SPEAR_DURATION(38)
    constant SPEAR_RELEASE(12)
    constant LIFETIME(48)
    constant MOUNT_START_DURATION(20)
    constant MOUNT_RUN_DURATION(36)
    constant MOUNT_END_DURATION(24)
    constant MOUNT_WHIFF_DURATION(20)
    constant MOUNT_SHOW(6)
    constant MOUNT_HIDE(8)
    constant SWORD_DURATION(44)
    constant SWORD_LAUNCH(5)
    constant ROOT_STRUCT_OFFSET(2296)
    constant HAND_STRUCT_OFFSET(2344)
    constant PROBE_COUNT(3)
    constant PROBE_HEIGHT_COUNT(6)
    constant HAND_EMPTY_DISPLAY(149856)
    constant HAND_SWORD_DISPLAY(245896)
    constant HAND_LANCE_DISPLAY(245872)
    constant VEHICLE_DISPLAY_0(245920)
    constant VEHICLE_DISPLAY_1(245960)
    constant VEHICLE_DISPLAY_2(246000)
    spear_grip:
    float32 0.06578689813613892,-5.752527236938477,-1.7041568756103516
    spear_velocity:
    float32 58.0,0.0
    spear_attack_offset:
    float32 440,0,1
    spear_attack_radius:
    float32 51
    spear_map_bounds:
    float32 108,0,-103,538
    default_actor_scale:
    float32 1.0499999523162842
    launch_velocity:
    float32 15.0,80.0
    charge_speed:
    float32 52.0
    dismount_speed:
    float32 16.0
    fall_drift:
    float32 0.6
    landing_speed:
    float32 0.7
    vehicle_hurt_offset:
    float32 0.0,-240.5,188.0
    vehicle_hurt_size:
    float32 416.0,413.0,814.0
    probe_distances:
    float32 -121,288.0,697
    probe_heights:
    float32 5.75,85.15,164.55,243.95,323.35,402.75
    probe_floor_origin:
    float32 40.0
    probe_floor_limit:
    float32 80.0
    half_turn:
    float32 3.141592653589793
    OS.align(4)
    empty_moveset:
    dw 0
    charge_moveset:
    Moveset.END_HITBOXES()
    Moveset.HITBOX(16,0,0,-536,14,-90,62,1,1,16,0,0,1,55,0,75,35,0,2)
    Moveset.HITBOX(4,1,0,0,-327,149,313,1,1,8,0,0,1,35,0,55,35,0,2)
    Moveset.HITBOX(4,2,0,116,-271,349,368,1,1,8,0,0,1,35,0,55,35,0,2)
    Moveset.HITBOX(4,3,0,-117,-270,349,367,1,1,8,0,0,1,35,0,55,35,0,2)
    Moveset.WAIT(36)
    Moveset.END_HITBOXES()
    Moveset.END()
    sword_moveset:
    Moveset.END_HITBOXES()
    Moveset.WAIT(7)
    Moveset.HITBOX(16,0,0,-114,-4,-7,168,1,1,13,0,0,1,55,0,75,80,0,2)
    Moveset.WAIT(13)
    Moveset.END_HITBOXES()
    Moveset.END()
}
