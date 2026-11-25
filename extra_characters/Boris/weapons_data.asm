// Generated from weapons.json and boris.blend. Do not edit.
scope BorisWeaponsData: {
    constant COUNT(10)
    constant RECORD_SIZE(0x50)
    constant GUN_DISPLAY(0x00)
    constant FLASH_DISPLAY(0x04)
    constant MUZZLE(0x08)
    constant PROJECTILE(0x14)
    constant SPEED(0x18)
    constant LIFETIME(0x1C)
    constant FLASH_DURATION(0x20)
    constant SHOT_SOUND(0x24)
    constant SHOT_VECTORS(0x28)
    constant SHOT_COUNT(0x40)
    constant LAUNCH_CALLBACK(0x44)
    constant ACTIONS(0x48)
    constant FIRING_DATA(0x4C)
    OS.align(16)
    weapons:
    // 0: rcp90
    dw 0x00024220, 0x00024AA8
    float32 -1.81654072, -153.547073, -39.4579926
    dw projectile_rcp90
    float32 240.0
    dw 18, 3, 0x04C2
    float32 0.997564077, -0.0697564706, 0.997564077, -0.0697564706, 0.997564077, -0.0697564706
    dw 3, 0
    dh 0x00E4, 0x00E5
    dw firing_rcp90
    // 1: klobb
    dw 0x0002A248, 0x0002AAD0
    float32 -47.3372498, -156.235565, -55.1113434
    dw projectile_klobb
    float32 175.0
    dw 18, 3, 0x04C2
    float32 0.927183867, -0.37460658, 0.970295727, 0.241921902, 0.98480773, -0.173648179
    dw 3, 0
    dh 0x00EF, 0x00F0
    dw firing_klobb
    // 2: pp7
    dw 0x0002B868, 0x0002C0F0
    float32 -36.5907593, -159.594543, -54.1821289
    dw projectile_pp7
    float32 220.0
    dw 18, 3, 0x04C2
    float32 0.997564077, -0.0697564706, 0.0, 0.0, 0.0, 0.0
    dw 1, 0
    dh 0x00F1, 0x00F2
    dw firing_pp7
    // 3: ar33
    dw 0x00030570, 0x00030710
    float32 -21.3211746, -157.30603, -50.7554855
    dw projectile_ar33
    float32 280.0
    dw 18, 3, 0x04C2
    float32 0.997564077, -0.0697564706, 0.995396197, -0.0958457515, 0.999048233, -0.0436193869
    dw 3, 0
    dh 0x00F3, 0x00F4
    dw firing_ar33
    // 4: kf7
    dw 0x000314E0, 0x00031680
    float32 -26.6706295, -165.725571, -54.2283249
    dw projectile_kf7
    float32 220.0
    dw 18, 3, 0x04C2
    float32 0.997564077, -0.0697564706, 0.990268052, -0.139173105, 1.0, 0.0
    dw 3, 0
    dh 0x00F5, 0x00F6
    dw firing_kf7
    // 5: sniper
    dw 0x000329F8, 0x00032B98
    float32 -23.319767, -200.354279, -63.9558144
    dw projectile_sniper
    float32 360.0
    dw 20, 2, 0x04C2
    float32 0.997564077, -0.0697564706, 0.0, 0.0, 0.0, 0.0
    dw 1, 0
    dh 0x00F7, 0x00F8
    dw firing_sniper
    // 6: moonraker
    dw 0x00034770, 0x00034910
    float32 -24.951807, -143.749924, -47.3641701
    dw projectile_moonraker
    float32 300.0
    dw 18, 2, 0x0007
    float32 0.997564077, -0.0697564706, 0.0, 0.0, 0.0, 0.0
    dw 1, 0
    dh 0x00F9, 0x00FA
    dw firing_moonraker
    // 7: rocket
    dw 0x00035A60, 0x00035C00
    float32 -26.8240604, -152.303009, -50.2519836
    dw projectile_rocket
    float32 70.0
    dw 60, 2, 0x0000
    float32 0.997564077, -0.0697564706, 0.0, 0.0, 0.0, 0.0
    dw 1, BorisProjectiles.rocket_launch_
    dh 0x00FB, 0x00FC
    dw firing_rocket
    // 8: golden_gun
    dw 0x00036730, 0x000368D0
    float32 -32.9229965, -135.777069, -46.4183464
    dw projectile_golden_gun
    float32 320.0
    dw 16, 2, 0x04C2
    float32 0.997564077, -0.0697564706, 0.0, 0.0, 0.0, 0.0
    dw 1, 0
    dh 0x00FD, 0x00FE
    dw firing_golden_gun
    // 9: throwing_knife
    dw 0x00038480, 0x00038480
    float32 22.6649628, -0.870577812, 3.81326294
    dw projectile_throwing_knife
    float32 110.0
    dw 30, 0, 0x0012
    float32 1.0, 0.0, 0.0, 0.0, 0.0, 0.0
    dw 1, BorisProjectiles.knife_launch_
    dh 0x00E8, 0x00E9
    dw 0
    OS.align(4)
    firing_rcp90:
    dw 26, 5
    dw 3, BorisNSP.show_gun_
    dw 6, BorisNSP.fire_
    dw 8, BorisNSP.fire_
    dw 10, BorisNSP.fire_
    dw 13, BorisNSP.hide_gun_
    OS.align(4)
    firing_klobb:
    dw 22, 5
    dw 2, BorisNSP.show_gun_
    dw 4, BorisNSP.fire_
    dw 8, BorisNSP.fire_
    dw 12, BorisNSP.fire_
    dw 15, BorisNSP.hide_gun_
    OS.align(4)
    firing_pp7:
    dw 18, 3
    dw 3, BorisNSP.show_gun_
    dw 6, BorisNSP.fire_
    dw 9, BorisNSP.hide_gun_
    OS.align(4)
    firing_ar33:
    dw 48, 5
    dw 5, BorisNSP.show_gun_
    dw 11, BorisNSP.fire_
    dw 18, BorisNSP.fire_
    dw 25, BorisNSP.fire_
    dw 28, BorisNSP.hide_gun_
    OS.align(4)
    firing_kf7:
    dw 36, 5
    dw 4, BorisNSP.show_gun_
    dw 8, BorisNSP.fire_
    dw 13, BorisNSP.fire_
    dw 18, BorisNSP.fire_
    dw 21, BorisNSP.hide_gun_
    OS.align(4)
    firing_sniper:
    dw 56, 3
    dw 9, BorisNSP.show_gun_
    dw 18, BorisNSP.fire_
    dw 20, BorisNSP.hide_gun_
    OS.align(4)
    firing_moonraker:
    dw 20, 3
    dw 2, BorisNSP.show_gun_
    dw 5, BorisNSP.fire_
    dw 7, BorisNSP.hide_gun_
    OS.align(4)
    firing_rocket:
    dw 68, 3
    dw 11, BorisNSP.show_gun_
    dw 22, BorisNSP.fire_
    dw 24, BorisNSP.hide_gun_
    OS.align(4)
    firing_golden_gun:
    dw 80, 3
    dw 13, BorisNSP.show_gun_
    dw 26, BorisNSP.fire_
    dw 28, BorisNSP.hide_gun_
    OS.align(16)
    projectile_rcp90:
    dw 0, 1, Character.BORIS_file_6_ptr
    dw 0x00000000, 0x1C000000
    dw BorisNSP.projectile_main_, BorisNSP.projectile_stage_
    dw BorisNSP.projectile_hit_, BorisNSP.projectile_hit_
    dw BorisNSP.projectile_hit_, BorisNSP.projectile_hit_
    dw 0x80168A14, 0, 0, 0, 0
    OS.align(16)
    projectile_klobb:
    dw 0, 1, Character.BORIS_file_6_ptr
    dw 0x00000040, 0x1C000000
    dw BorisNSP.projectile_main_, BorisNSP.projectile_stage_
    dw BorisNSP.projectile_hit_, BorisNSP.projectile_hit_
    dw BorisNSP.projectile_hit_, BorisNSP.projectile_hit_
    dw 0x80168A14, 0, 0, 0, 0
    OS.align(16)
    projectile_pp7:
    dw 0, 1, Character.BORIS_file_6_ptr
    dw 0x00000080, 0x1C000000
    dw BorisNSP.projectile_main_, BorisNSP.projectile_stage_
    dw BorisNSP.projectile_hit_, BorisNSP.projectile_hit_
    dw BorisNSP.projectile_hit_, BorisNSP.projectile_hit_
    dw 0x80168A14, 0, 0, 0, 0
    OS.align(16)
    projectile_ar33:
    dw 0, 1, Character.BORIS_file_6_ptr
    dw 0x000000C0, 0x1C000000
    dw BorisNSP.projectile_main_, BorisNSP.projectile_stage_
    dw BorisNSP.projectile_hit_, BorisNSP.projectile_hit_
    dw BorisNSP.projectile_hit_, BorisNSP.projectile_hit_
    dw 0x80168A14, 0, 0, 0, 0
    OS.align(16)
    projectile_kf7:
    dw 0, 1, Character.BORIS_file_6_ptr
    dw 0x00000100, 0x1C000000
    dw BorisNSP.projectile_main_, BorisNSP.projectile_stage_
    dw BorisNSP.projectile_hit_, BorisNSP.projectile_hit_
    dw BorisNSP.projectile_hit_, BorisNSP.projectile_hit_
    dw 0x80168A14, 0, 0, 0, 0
    OS.align(16)
    projectile_sniper:
    dw 0, 1, Character.BORIS_file_6_ptr
    dw 0x00000140, 0x1C000000
    dw BorisNSP.projectile_main_, BorisNSP.projectile_stage_
    dw BorisNSP.projectile_hit_, BorisNSP.projectile_hit_
    dw BorisNSP.projectile_hit_, BorisNSP.projectile_hit_
    dw 0x80168A14, 0, 0, 0, 0
    OS.align(16)
    projectile_moonraker:
    dw 0, 1, Character.BORIS_file_6_ptr
    dw 0x00000180, 0x1C000000
    dw BorisNSP.projectile_main_, BorisProjectiles.laser_stage_
    dw BorisProjectiles.laser_hit_, BorisProjectiles.laser_hit_
    dw BorisProjectiles.laser_hit_, BorisProjectiles.laser_hit_
    dw 0x80168A14, BorisNSP.projectile_hit_, 0, 0, 0
    OS.align(16)
    projectile_rocket:
    dw 0, 1, Character.BORIS_file_6_ptr
    dw 0x000001C0, 0x1C000000
    dw BorisProjectiles.rocket_main_, BorisProjectiles.rocket_stage_
    dw BorisProjectiles.rocket_detonate_, BorisProjectiles.rocket_detonate_
    dw BorisProjectiles.rocket_detonate_, BorisProjectiles.rocket_detonate_
    dw 0x80168A14, 0, 0, 0, 0
    OS.align(16)
    projectile_golden_gun:
    dw 0, 1, Character.BORIS_file_6_ptr
    dw 0x00000200, 0x1C000000
    dw BorisNSP.projectile_main_, BorisNSP.projectile_stage_
    dw BorisNSP.projectile_hit_, BorisNSP.projectile_hit_
    dw BorisNSP.projectile_hit_, BorisNSP.projectile_hit_
    dw 0x80168A14, 0, 0, 0, 0
    OS.align(16)
    projectile_throwing_knife:
    dw 0, 1, Character.BORIS_file_6_ptr
    dw 0x00000240, 0x1C000000
    dw BorisProjectiles.knife_main_, BorisNSP.projectile_stage_
    dw BorisNSP.projectile_hit_, BorisNSP.projectile_hit_
    dw BorisNSP.projectile_hit_, BorisNSP.projectile_hit_
    dw BorisProjectiles.knife_reflect_, 0, 0, 0, 0
}
