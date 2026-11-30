// ExampleItem (extra item)
//
// Built by the appender into `scope Item { scope ExampleItem { ... } }`, after the
// generated FILES / FGM / NAME scopes, and registered as a standard item (Item
// Switch, spawn rates, Training mode). (_ExampleItem is the template
// for new items: the build skips it, copy it with scripts/new_from_template.py, see
// extra_items_guide.md.)
//
// Behaviour (a plain throwing item, change it all):
// - Falls when it spawns, lands (no bounce) and can be picked up.
// - Thrown (or dropped) it hits with the ITAttributes hitbox (config.yaml
//   attributes:), spinning, until it lands.
// - Hitting a fighter or a shield head-on: bounces back with its hitbox off. Grazing
//   a shield's edge (can_hop): deflects off it. Reflected: flies back, owned by the
//   reflector.
// - After MAX_HITS hits it breaks (sparkle, gone).
//
// Engine routines: ssb-decomp-re (US addresses). Remix's src/items/ and the other
// extra items are working examples of anything more involved.

// ============================================================================
// Item interface (Item.add_item)
// ============================================================================
constant SPAWN_ITEM(spawn_)
constant SHOW_GFX_WHEN_SPAWNED(OS.TRUE)     // spawn sparkle
constant PICKUP_ITEM_MAIN(0)                // only used by edible items (type 5)
constant PICKUP_ITEM_INIT(hold_)
constant DROP_ITEM(drop_)
constant THROW_ITEM(throw_)
constant PLAYER_COLLISION(0)

// ============================================================================
// Tuning
// ============================================================================
constant MAX_HITS(3)                        // hits before it breaks
constant GRAVITY(0x3FB33333)                // 1.4 (float bits)
constant TVEL(0x42A00000)                   // 80.0 terminal velocity

// 1: the model is a flat sprite that always faces the camera (the Maxim Tomato's
// billboard matrix on its joint). 0 for a 3D model.
constant BILLBOARD(1)
constant MATRIX_BILLBOARD(0x2E)

// ITStruct item_vars: 0x350-0x35F are free for the item
constant HITS(0x0350)                       // halfword

// Engine routines (ssb-decomp-re, US)
constant itManagerMakeItem(0x8016E174)
constant itMainSetStatus(0x80172EC8)
constant itMainSetGroundAllowPickup(0x80172E74)
constant itMainApplyGravityClampTVel(0x80172558)
constant itMainCommonProcHop(0x801733E4)
constant itMainCommonProcReflector(0x80173434)
constant itMapCheckLanding(0x80173C68)
constant itMapCheckLRWallProcNoFloor(0x801735A0)
constant itMapSetAir(0x80173F78)
constant itVisualsUpdateSpin(0x801713F4)
constant ifCommonItemArrowMakeInterface(0x80111EC0)
constant gcAddXObjForDObjFixed(0x80008CC0)
constant efManagerSparkleWhiteScaleMakeEffect(0x8010066C)

// ============================================================================
// Item description (ITDesc = the state it spawns in: falling)
// ============================================================================
OS.align(4)
item_info_array:
constant ITEM_INFO_ARRAY_ORIGIN(origin())
dw 0                                        // 0x00 - item id (Item.add_item fills it)
dw FILES.EXAMPLE_ITEM_HITBOX.ptr              // 0x04 - &(ITAttributes file address)
dw 0                                        // 0x08 - ITAttributes offset in that file
dw 0x1C000000                               // 0x0C - TraRotRpyRSca
dw 0                                        // 0x10 - hitbox off
dw fall_update_                             // 0x14 - proc update
dw fall_map_                                // 0x18 - proc map
dw 0, 0, 0, 0, 0, 0                         // 0x1C - 0x30 - hit / shield / hop / setoff / reflector / damage

// ============================================================================
// States (itMainSetStatus index): update, map, hit, shield, hop, setoff, reflector,
// damage. Procs get a0 = item GObj and return v0 = TRUE to destroy the item.
// ============================================================================
item_state_table:
// 0 - on the ground
dw 0, wait_map_, 0, 0, 0, 0, 0, 0
// 1 - falling
dw fall_update_, fall_map_, 0, 0, 0, 0, 0, 0
// 2 - held
dw 0, 0, 0, 0, 0, 0, 0, 0
// 3 - thrown
dw thrown_update_, fall_map_, bounce_, bounce_, itMainCommonProcHop, bounce_, reflect_, 0
// 4 - dropped
dw thrown_update_, fall_map_, bounce_, bounce_, itMainCommonProcHop, bounce_, reflect_, 0

// Rebound after a hit: vel x = -vel x * x_scale, vel y = vel_y
rebound_x_scale:;   float32 0.25
rebound_vel_y:;     float32 30.0

// ============================================================================
// Spawn: a0 = parent GObj, a1 = position, a2 = velocity, a3 = flags -> v0 = item GObj
// ============================================================================
scope spawn_: {
    addiu   sp, sp, -0x0028
    sw      ra, 0x0020(sp)
    sw      a3, 0x0010(sp)                  // flags (5th argument)
    or      t0, a1, r0                      // t0 = position
    or      a3, a2, r0                      // a3 = velocity
    or      a2, t0, r0                      // a2 = position
    li      a1, item_info_array
    jal     itManagerMakeItem
    nop
    beqz    v0, _end
    sw      v0, 0x001C(sp)

    if BILLBOARD {
    lw      a0, 0x0074(v0)                  // root DObj = the sprite's joint
    lw      t0, 0x001C(a0)                  // keep its translate (as itTomatoMakeItem)
    sw      t0, 0x0010(sp)
    lw      t0, 0x0020(a0)
    sw      t0, 0x0014(sp)
    lw      t0, 0x0024(a0)
    sw      t0, 0x0018(sp)
    lli     a1, MATRIX_BILLBOARD
    jal     gcAddXObjForDObjFixed
    or      a2, r0, r0
    lw      v0, 0x001C(sp)
    lw      a0, 0x0074(v0)
    lw      t0, 0x0010(sp)
    sw      t0, 0x001C(a0)
    lw      t0, 0x0014(sp)
    sw      t0, 0x0020(a0)
    lw      t0, 0x0018(sp)
    sw      t0, 0x0024(a0)
    }

    lw      a0, 0x0084(v0)                  // a0 = ITStruct
    sh      r0, HITS(a0)
    lbu     t0, 0x02D3(a0)
    ori     t0, t0, 0x0004                  // is_unused_item_bool (as vanilla items do)
    jal     ifCommonItemArrowMakeInterface  // red pickup arrow
    sb      t0, 0x02D3(a0)
    lw      t0, 0x001C(sp)
    lw      t0, 0x0084(t0)
    sw      v0, 0x0348(t0)                  // ip->arrow_gobj

    lw      v0, 0x001C(sp)
    _end:
    lw      ra, 0x0020(sp)
    jr      ra
    addiu   sp, sp, 0x0028
}

// ============================================================================
// State changes
// ============================================================================

// Landed: can be picked up. a0 = item GObj
scope wait_set_status_: {
    addiu   sp, sp, -0x0020
    sw      ra, 0x0014(sp)
    sw      a0, 0x0018(sp)
    lw      t0, 0x0074(a0)                  // upright
    sw      r0, 0x0038(t0)
    lw      t0, 0x0084(a0)
    jal     itMainSetGroundAllowPickup
    sw      r0, 0x010C(t0)                  // hitbox off
    lw      a0, 0x0018(sp)
    li      a1, item_state_table
    jal     itMainSetStatus
    lli     a2, 0
    lw      ra, 0x0014(sp)
    jr      ra
    addiu   sp, sp, 0x0020
}

// No floor anymore (or bounced off something): falls. a0 = item GObj
scope fall_set_status_: {
    addiu   sp, sp, -0x0020
    sw      ra, 0x0014(sp)
    sw      a0, 0x0018(sp)
    lw      a0, 0x0084(a0)
    lbu     t1, 0x02CE(a0)
    andi    t1, t1, 0x007F                  // is_allow_pickup = FALSE
    jal     itMapSetAir
    sb      t1, 0x02CE(a0)
    lw      a0, 0x0018(sp)
    li      a1, item_state_table
    jal     itMainSetStatus
    lli     a2, 1
    lw      ra, 0x0014(sp)
    jr      ra
    addiu   sp, sp, 0x0020
}

// Picked up (PICKUP_ITEM_INIT). a0 = item GObj
scope hold_: {
    addiu   sp, sp, -0x0020
    sw      ra, 0x0014(sp)
    lw      t0, 0x0074(a0)                  // upright
    sw      r0, 0x0038(t0)
    li      a1, item_state_table
    jal     itMainSetStatus
    lli     a2, 2
    lw      ra, 0x0014(sp)
    jr      ra
    addiu   sp, sp, 0x0020
}

// Thrown (THROW_ITEM): the engine has set its velocity and turned the hitbox on.
// a0 = item GObj
scope throw_: {
    addiu   sp, sp, -0x0020
    sw      ra, 0x0014(sp)
    li      a1, item_state_table
    jal     itMainSetStatus
    lli     a2, 3
    lw      ra, 0x0014(sp)
    jr      ra
    addiu   sp, sp, 0x0020
}

// Dropped (DROP_ITEM: Z in the air, ledge grab, getting hit...). a0 = item GObj
scope drop_: {
    addiu   sp, sp, -0x0020
    sw      ra, 0x0014(sp)
    li      a1, item_state_table
    jal     itMainSetStatus
    lli     a2, 4
    lw      ra, 0x0014(sp)
    jr      ra
    addiu   sp, sp, 0x0020
}

// ============================================================================
// Per-state procs (a0 = item GObj -> v0 = TRUE to destroy the item)
// ============================================================================

scope wait_map_: {
    addiu   sp, sp, -0x0018
    sw      ra, 0x0014(sp)
    li      a1, fall_set_status_            // walked off / floor gone: fall
    jal     itMapCheckLRWallProcNoFloor
    nop
    or      v0, r0, r0
    lw      ra, 0x0014(sp)
    jr      ra
    addiu   sp, sp, 0x0018
}

scope fall_update_: {
    addiu   sp, sp, -0x0018
    sw      ra, 0x0014(sp)
    lw      a0, 0x0084(a0)
    li      a1, GRAVITY
    jal     itMainApplyGravityClampTVel
    lui     a2, TVEL >> 16                  // (never `li` in a delay slot)
    or      v0, r0, r0
    lw      ra, 0x0014(sp)
    jr      ra
    addiu   sp, sp, 0x0018
}

// Thrown / dropped: gravity + spin
scope thrown_update_: {
    addiu   sp, sp, -0x0020
    sw      ra, 0x0014(sp)
    jal     fall_update_
    sw      a0, 0x0018(sp)
    jal     itVisualsUpdateSpin
    lw      a0, 0x0018(sp)
    or      v0, r0, r0
    lw      ra, 0x0014(sp)
    jr      ra
    addiu   sp, sp, 0x0020
}

// Lands (no bounce) on the first floor touched
scope fall_map_: {
    addiu   sp, sp, -0x0018
    sw      ra, 0x0014(sp)
    or      a1, r0, r0                      // walls / ceiling: no rebound
    or      a2, r0, r0                      // floor: no rebound
    li      a3, wait_set_status_
    jal     itMapCheckLanding
    nop
    or      v0, r0, r0
    lw      ra, 0x0014(sp)
    jr      ra
    addiu   sp, sp, 0x0018
}

// Hit a fighter / a shield / clanked with an attack: bounces back, hitbox off;
// breaks on its MAX_HITS-th hit.
scope bounce_: {
    addiu   sp, sp, -0x0020
    sw      ra, 0x0014(sp)
    sw      a0, 0x0018(sp)
    lw      t0, 0x0084(a0)                  // ITStruct
    sw      r0, 0x010C(t0)                  // hitbox off
    lhu     t1, HITS(t0)
    addiu   t1, t1, 1
    sh      t1, HITS(t0)
    sltiu   at, t1, MAX_HITS
    bnez    at, _bounce
    nop
    lw      a0, 0x0074(a0)                  // broken: sparkle, destroy
    addiu   a0, a0, 0x001C                  // position
    jal     efManagerSparkleWhiteScaleMakeEffect
    lui     a1, 0x3F80                      // scale 1.0
    b       _end
    lli     v0, OS.TRUE

    _bounce:
    li      t1, rebound_x_scale
    lwc1    f0, 0x002C(t0)                  // vel x = -vel x * x_scale
    lwc1    f2, 0x0000(t1)
    mul.s   f0, f0, f2
    neg.s   f0, f0
    swc1    f0, 0x002C(t0)
    li      t1, rebound_vel_y
    lw      t1, 0x0000(t1)
    sw      t1, 0x0030(t0)                  // vel y
    jal     fall_set_status_
    sw      r0, 0x0034(t0)                  // vel z
    or      v0, r0, r0

    _end:
    lw      ra, 0x0014(sp)
    jr      ra
    addiu   sp, sp, 0x0020
}

// Reflected: the engine already made the reflector its owner
scope reflect_: {
    j       itMainCommonProcReflector
    nop
}
