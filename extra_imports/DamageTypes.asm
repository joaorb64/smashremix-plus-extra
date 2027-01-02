// DamageTypes.asm
if !{defined __DAMAGE_TYPES__} {
define __DAMAGE_TYPES__()
print "included DamageTypes.asm\n"

// @ Description
// Custom damage types for characters, items and stages.
// Hitbox commands and projectile/item files only have 4 bits for the type. An active hitbox has 32, so custom
// types (ids 0x10 and up) are written over the 4-bit one after the hitbox was created.
// There is an example at the end of this file.
//
// Declare a type at the top of main.asm, outside of any scope. New types behave like a normal hit.
//   add(NAME)                      next free id
//   add_fixed(NAME, id)            chosen id (0x50-0x8F), for moveset .bin files
//
// Properties, all optional:
//   set_spark(NAME, spark)         see SPARK, or a routine: a0 = position (x, y, z), a1 = damage,
//                                  a2 = attacker's port, a3 = victim struct (0 for items)
//   set_color(NAME, id, mode)      color flash of the victim, see COLOR
//   set_color_scripts(NAME, table) 4 color scripts, from weak to strong hits, see ICE_COLORS
//   set_screen_flash(NAME, flash)  for very strong hits, see FLASH
//   set_hitlag(NAME, multiplier)   upper half of a float. A multiplier of the hitbox or projectile wins
//   set_flags(NAME, flags)         see FLAG
//   set_status(NAME, routine)      runs instead of the knockback. a0 = victim object, a1 = victim struct.
//                                  Returns v0 = 1, or 0 to launch the victim normally
//   set_on_hit(NAME, routine)      runs after a damaging hit. a0 = victim object, a1 = victim struct
//   Throws don't use set_status and set_on_hit.
//
// Use a type:
//   Hitbox: E00Y00ZZ after the hitbox command (Y = hitbox, ZZ = type), E01000ZZ for all four,
//           or HITBOX(hitbox, NAME) and ALL_HITBOXES(NAME) in .asm files
//   set_projectile(projectile id, NAME), set_item(item id, NAME)
//   Or write DamageTypes.id.NAME to 0x010C of a projectile struct or 0x011C of an item struct
scope DamageTypes {
    constant FIRST_ID(0x10)                 // everything below is handled by the original game and Remix
    constant FIRST_FIXED_ID(0x50)           // 0x10-0x4F are given out by add, 0x50-0x8F are for add_fixed
    constant MAX_TYPES(0x80)
    constant LAST_ID(FIRST_ID + MAX_TYPES - 1)

    // Last id that has an entry in Remix's own tables (src/Damage.asm)
    constant LAST_REMIX_ID(Damage.id.FLASHBANG)

    // Hit sparks
    scope SPARK {
        constant NORMAL(0)
        constant SLASH(1)                   // fighter hitboxes only, normal for projectiles and items (as in the original)
        constant FIRE(0x800FE2F4)
        constant ELECTRIC(0x800FE4EC)
        constant COIN(0x80100ACC)
        constant SHADOW(shadow_spark_)
    }

    // How set_color's id is used
    scope COLOR {
        constant SINGLE(0)                  // one color routine
        constant LEVELS(1)                  // id + 0-3 depending on how strong the hit is
        constant SKELETON(2)                // electric's skeleton (id is ignored)
        constant SCRIPTS(3)                 // set by set_color_scripts
        // original ids
        constant ID_NORMAL(0x05)
        constant ID_FIRE(0x0C)              // LEVELS
        // the original ice ids (0x20-0x23) are almost empty, use ICE_COLORS instead
    }

    // Screen flash of very strong hits
    scope FLASH {
        constant NONE(0)
        constant NORMAL(0x52)
        constant FIRE(0x53)
        constant ELECTRIC(0x54)
        constant ICE(0x55)
    }

    scope FLAG {
        constant ELECTRIC_ANIM(0x01)        // electric damage animation
        constant ELECTRIC_SHAKE(0x02)       // electric shaking during hitlag
        constant IGNORE_ARMOR(0x04)         // like sleep: set_status also runs without knockback, and breaks grabs
    }

    constant NO_HITLAG(0xFFFF)

    // @ Description
    // One record per custom type
    constant RECORD_SHIFT(5)
    constant RECORD_SIZE(1 << RECORD_SHIFT)
    constant SPARK_OFFSET(0x00)             // word
    constant STATUS_OFFSET(0x04)            // word
    constant ON_HIT_OFFSET(0x08)            // word
    constant COLOR_ID_OFFSET(0x0C)          // half
    constant HITLAG_OFFSET(0x0E)            // half
    constant COLOR_MODE_OFFSET(0x10)        // byte
    constant FLASH_OFFSET(0x11)             // byte
    constant FLAGS_OFFSET(0x12)             // byte
    constant SCRIPTS_OFFSET(0x14)           // word

    OS.align(16)
    records:
    constant RECORDS_ORIGIN(origin())
    while pc() < (records + (MAX_TYPES * RECORD_SIZE)) {
        dw SPARK.NORMAL, 0, 0
        dh COLOR.ID_NORMAL, NO_HITLAG
        db COLOR.SINGLE, FLASH.NORMAL, 0, 0
        dw ICE_COLORS                       // only used with COLOR.SCRIPTS
        dw 0, 0
    }

    // @ Description
    // Custom type of each projectile / item id, 0 = the one in its file
    constant MAX_OBJECT_IDS(0x100)
    projectile_types:
    constant PROJECTILE_TYPES_ORIGIN(origin())
    fill MAX_OBJECT_IDS * 2
    item_types:
    constant ITEM_TYPES_ORIGIN(origin())
    fill MAX_OBJECT_IDS * 2
    OS.align(4)

    // MACROS

    global variable next_id(FIRST_ID)

    // used_{id} = 1 once a type has the id
    evaluate i(FIRST_ID)
    while {i} <= LAST_ID {
        global variable used_{i}(0)
        evaluate i({i} + 1)
    }

    macro add(name) {
        if DamageTypes.next_id >= DamageTypes.FIRST_FIXED_ID {
            error "DamageTypes.add: too many damage types"
        }
        DamageTypes.declare({name}, DamageTypes.next_id)
        DamageTypes.next_id = DamageTypes.next_id + 1
    }

    macro add_fixed(name, id) {
        if ({id} < DamageTypes.FIRST_FIXED_ID) || ({id} > DamageTypes.LAST_ID) {
            error "DamageTypes.add_fixed: the id of {name} has to be 0x50-0x8F"
        }
        DamageTypes.declare({name}, {id})
    }

    macro declare(name, variable type_id) {
        evaluate n(type_id)
        if DamageTypes.used_{n} == 1 {
            error "DamageTypes: the id of {name} is already used by another damage type"
        }
        DamageTypes.used_{n} = 1
        constant DamageTypes.id.{name}(type_id)     // stops the build if the name is taken
        print "Added Custom Damage Type: {name} - ID is 0x" ; OS.print_hex(type_id) ; print "\n"
    }

    macro seek_record(name, offset) {
        origin DamageTypes.RECORDS_ORIGIN + ((DamageTypes.id.{name} - DamageTypes.FIRST_ID) * DamageTypes.RECORD_SIZE) + {offset}
    }

    macro set_spark(name, spark) {
        pushvar origin, base
        DamageTypes.seek_record({name}, DamageTypes.SPARK_OFFSET)
        dw {spark}
        pullvar base, origin
    }

    macro set_status(name, routine) {
        pushvar origin, base
        DamageTypes.seek_record({name}, DamageTypes.STATUS_OFFSET)
        dw {routine}
        pullvar base, origin
    }

    macro set_on_hit(name, routine) {
        pushvar origin, base
        DamageTypes.seek_record({name}, DamageTypes.ON_HIT_OFFSET)
        dw {routine}
        pullvar base, origin
    }

    macro set_color(name, color_id, mode) {
        pushvar origin, base
        DamageTypes.seek_record({name}, DamageTypes.COLOR_ID_OFFSET)
        dh {color_id}
        DamageTypes.seek_record({name}, DamageTypes.COLOR_MODE_OFFSET)
        db {mode}
        pullvar base, origin
    }

    // scripts = address of a table with 4 color scripts, from the weakest to the strongest hits
    macro set_color_scripts(name, scripts) {
        pushvar origin, base
        DamageTypes.seek_record({name}, DamageTypes.SCRIPTS_OFFSET)
        dw {scripts}
        DamageTypes.seek_record({name}, DamageTypes.COLOR_MODE_OFFSET)
        db DamageTypes.COLOR.SCRIPTS
        pullvar base, origin
    }

    macro set_screen_flash(name, flash) {
        pushvar origin, base
        DamageTypes.seek_record({name}, DamageTypes.FLASH_OFFSET)
        db {flash}
        pullvar base, origin
    }

    macro set_hitlag(name, multiplier) {
        pushvar origin, base
        DamageTypes.seek_record({name}, DamageTypes.HITLAG_OFFSET)
        dh {multiplier}
        pullvar base, origin
    }

    macro set_flags(name, flags) {
        pushvar origin, base
        DamageTypes.seek_record({name}, DamageTypes.FLAGS_OFFSET)
        db {flags}
        pullvar base, origin
    }

    macro set_projectile(projectile_id, name) {
        if {projectile_id} >= DamageTypes.MAX_OBJECT_IDS {
            error "DamageTypes.set_projectile: projectile id too high"
        }
        pushvar origin, base
        origin DamageTypes.PROJECTILE_TYPES_ORIGIN + (({projectile_id}) * 2)
        dh DamageTypes.id.{name}
        pullvar base, origin
    }

    macro set_item(item_id, name) {
        if {item_id} >= DamageTypes.MAX_OBJECT_IDS {
            error "DamageTypes.set_item: item id too high"
        }
        pushvar origin, base
        origin DamageTypes.ITEM_TYPES_ORIGIN + (({item_id}) * 2)
        dh DamageTypes.id.{name}
        pullvar base, origin
    }

    // Moveset commands
    macro HITBOX(hitbox_id, name) {
        dw 0xE0000000 | (({hitbox_id}) << 16) | DamageTypes.id.{name}
    }

    macro ALL_HITBOXES(name) {
        dw 0xE0100000 | DamageTypes.id.{name}
    }

    // @ Description
    // Creates a hit spark routine that shows a GFX id with the motion of the fire spark, like Remix's shadow hits
    macro create_gfx_spark(label, gfx_id) {
        {label}:
        li      t6, GFX.current_gfx_id
        lli     at, {gfx_id}
        j       0x800FE2F4                  // efManagerDamageFireMakeEffect(a0, a1)
        sw      at, 0x0000(t6)
    }

    create_gfx_spark(shadow_spark_, 0x006C)

    // @ Description
    // Color scripts for ice hits: a flickering light blue with sparkles that fades out
    macro create_ice_script(label, loops, fade) {
        {label}:
        GFXRoutine.OVERLAY(0xFFFFFFD0); GFXRoutine.WAIT(1)
        GFXRoutine.BEGIN_LOOP({loops})
        GFXRoutine.CREATE_GFX(-1, 0x1F, 0, 0, 0, 0, 0, 0)   // white sparkle on a random part of the body
        GFXRoutine.OVERLAY(0x50B4FFC0); GFXRoutine.WAIT(2)
        GFXRoutine.OVERLAY(0xC8F0FFC0); GFXRoutine.WAIT(2)
        GFXRoutine.END_LOOP()
        GFXRoutine.OVERLAY(0x3C96FFB0)
        GFXRoutine.OVERLAY_SHIFT(0x3C96FF00, {fade}); GFXRoutine.WAIT({fade})
        GFXRoutine.CLEAR_OVERLAY()
        GFXRoutine.END()
    }

    OS.align(4)
    create_ice_script(ice_script_1, 2, 12)
    create_ice_script(ice_script_2, 4, 16)
    create_ice_script(ice_script_3, 7, 20)
    create_ice_script(ice_script_4, 10, 24)
    ICE_COLORS:
    dw ice_script_1, ice_script_2, ice_script_3, ice_script_4

    // @ Description
    // record = record of a custom type. Branches to not_custom for any other id. Uses at.
    macro get_record(type, record, not_custom) {
        addiu   {record}, {type}, -DamageTypes.FIRST_ID
        sltiu   at, {record}, DamageTypes.MAX_TYPES
        beqz    at, {not_custom}
        sll     {record}, {record}, DamageTypes.RECORD_SHIFT
        li      at, DamageTypes.records
        addu    {record}, {record}, at
    }

    // MOVESET COMMAND

    // @ Description
    // Overwrites the damage type of an active hitbox
    // E0XYZZZZ
    // X = if not 0, Y is ignored and the type is set for all hitboxes
    // Y = hitbox id (0-3)
    // ZZZZ = damage type
    scope set_hitbox_type_: {
        constant ELEMENT(Command.HITBOX_STRUCT_BASE + 0x10)
        // s2 = player struct
        // v0 = command
        lhu     t0, 0x0002(v0)              // t0 = damage type
        lbu     t1, 0x0001(v0)              // t1 = XY
        srl     t2, t1, 0x0004              // t2 = X
        bnez    t2, _all
        andi    t1, t1, 0x0003              // t1 = hitbox id
        lli     t2, Command.HITBOX_STRUCT_SIZE
        multu   t1, t2
        mflo    t1
        addu    t1, t1, s2
        b       _end
        sw      t0, ELEMENT(t1)

        _all:
        sw      t0, ELEMENT + Command.HITBOX_STRUCT_SIZE * 0(s2)
        sw      t0, ELEMENT + Command.HITBOX_STRUCT_SIZE * 1(s2)
        sw      t0, ELEMENT + Command.HITBOX_STRUCT_SIZE * 2(s2)
        sw      t0, ELEMENT + Command.HITBOX_STRUCT_SIZE * 3(s2)

        _end:
        jr      ra
        lli     t8, 0x0004                  // command length
    }

    // Register it as 0xE0, in both command tables
    pushvar origin, base
    origin origin() + (Command.command_table - pc()) + ((0xE0 - 0xD0) * 4)
    dw set_hitbox_type_
    pullvar base, origin
    pushvar origin, base
    origin origin() + (Command.command_table_2 - pc()) + ((0xE0 - 0xD0) * 4)
    dw set_hitbox_type_
    pullvar base, origin

    // PROJECTILES AND ITEMS

    // @ Description
    // Sets a projectile's custom type when it's created (in wpManagerMakeWeapon)
    scope projectile_created_: {
        OS.patch_start(0xE0344, 0x80165904)
        j       projectile_created_
        lw      t5, 0x000C(s0)              // t5 = projectile id
        _return:
        OS.patch_end()

        // s0 = projectile struct
        // t6 = damage type from the projectile's file
        sltiu   at, t5, MAX_OBJECT_IDS
        beqz    at, _end
        sll     t5, t5, 0x0001
        li      at, projectile_types
        addu    at, at, t5
        lhu     at, 0x0000(at)              // at = custom type
        bnezl   at, _end
        or      t6, at, r0

        _end:
        sw      t6, 0x010C(s0)              // original line 1: save damage type
        j       _return
        lh      t5, 0x0010(v1)              // original line 2
    }

    // @ Description
    // Sets an item's custom type when it's created (in itManagerMakeItem)
    scope item_created_: {
        OS.patch_start(0xE8E5C, 0x8016E41C)
        j       item_created_
        lw      t7, 0x000C(s0)              // t7 = item id
        _return:
        OS.patch_end()

        // s0 = item struct
        // t4 = damage type from the item's file
        sltiu   at, t7, MAX_OBJECT_IDS
        beqz    at, _end
        sll     t7, t7, 0x0001
        li      at, item_types
        addu    at, at, t7
        lhu     at, 0x0000(at)              // at = custom type
        bnezl   at, _end
        or      t4, at, r0

        _end:
        sw      t4, 0x011C(s0)              // original line 1: save damage type
        j       _return
        lw      t7, 0x0010(v1)              // original line 2
    }

    // HIT SPARKS

    // @ Description
    // Calls the record's spark routine, or jumps to slash / normal
    // record - register with the record, position, damage - registers, port - where the attacker's port is
    macro make_spark(record, damage, port_offset, port_struct, victim, slash, normal, done) {
        lw      t7, DamageTypes.SPARK_OFFSET({record}) // t7 = spark
        beqz    t7, {normal}
        lli     at, DamageTypes.SPARK.SLASH
        beq     t7, at, {slash}
        nop
        or      a1, {damage}, r0
        lbu     a2, {port_offset}({port_struct})
        jalr    t7
        or      a3, {victim}, r0
        j       {done}
        nop
    }

    // @ Description
    // Fighter hits fighter. Replaces Remix's hook, which has no check for ids over 0xF
    scope fighter_hit_spark_: {
        OS.patch_start(0x5F7C4, 0x800E3FC4)
        j       fighter_hit_spark_
        nop
        OS.patch_end()

        // v1 = damage type, a0 = position, s0 = hitbox, s1 = attacker, s2 = hit log, s5 = victim
        get_record(v1, t6, _not_custom)
        lw      t8, 0x000C(s0)              // t8 = damage
        make_spark(t6, t8, 0x0014, s2, s5, _slash, _normal, 0x800E40D8)

        _slash:
        j       Damage.create_slash_gfx_
        nop

        _not_custom:
        sltiu   at, v1, LAST_REMIX_ID + 1
        beqz    at, _normal                 // unknown types are normal
        sll     at, v1, 0x0002
        li      t6, Damage.on_hit_gfx.table
        addu    t6, t6, at
        lw      t6, 0x0000(t6)
        jr      t6
        nop

        _normal:
        j       Damage.create_normal_gfx_
        nop
    }

    // @ Description
    // Projectile hits fighter
    scope projectile_hit_spark_: {
        OS.patch_start(0x5F960, 0x800E4160)
        j       projectile_hit_spark_
        lw      v1, 0x000C(s1)              // original line 1: v1 = damage type
        _return:
        OS.patch_end()

        // s0 = damage, s2 = hit log, s3 = position, s5 = victim
        get_record(v1, t6, _original)
        or      a0, s3, r0
        make_spark(t6, s0, 0x0014, s2, s5, _normal, _normal, 0x800E41FC)

        _normal:
        j       0x800E41C0                  // original normal spark
        lui     at, 0x4334

        _original:
        j       _return
        lli     at, 0x0002                  // original line 2
    }

    // @ Description
    // Item hits fighter
    scope item_hit_spark_: {
        OS.patch_start(0x5FA84, 0x800E4284)
        j       item_hit_spark_
        lw      v1, 0x0010(s1)              // original line 1: v1 = damage type
        _return:
        OS.patch_end()

        // s0 = damage, s2 = hit log, s3 = position, s5 = victim
        get_record(v1, t6, _original)
        or      a0, s3, r0
        make_spark(t6, s0, 0x0014, s2, s5, _normal, _normal, 0x800E4320)

        _normal:
        j       0x800E42E4                  // original normal spark
        lui     at, 0x4334

        _original:
        j       _return
        lli     at, 0x0002                  // original line 2
    }

    // @ Description
    // Fighter hits item
    scope fighter_hit_item_spark_: {
        OS.patch_start(0xEA6D0, 0x8016FC90)
        j       fighter_hit_item_spark_
        lw      v0, 0x0010(s1)              // original line 1: v0 = damage type
        _return:
        OS.patch_end()

        // s0 = position, s1 = hitbox, s2 = attacker
        get_record(v0, t6, _original)
        or      a0, s0, r0
        lw      t8, 0x000C(s1)              // t8 = damage
        make_spark(t6, t8, 0x000D, s2, r0, _slash, _normal, 0x8016FD28)

        _slash:
        j       0x8016FCFC                  // original slash spark
        or      a0, s2, r0

        _normal:
        j       0x8016FD1C                  // original normal spark
        or      a3, r0, r0

        _original:
        j       _return
        lli     at, 0x0001                  // original line 2
    }

    // @ Description
    // Item hits item
    scope item_hit_item_spark_: {
        OS.patch_start(0xEAC80, 0x80170240)
        j       item_hit_item_spark_
        lw      a1, 0x0064(sp)              // original line 2: a1 = damage
        _return:
        OS.patch_end()

        // s0 = position, s1 = attacking item, t7 = its hitbox
        lw      t9, 0x0010(t7)              // t9 = damage type
        get_record(t9, t6, _original)
        or      a0, s0, r0
        make_spark(t6, a1, 0x0015, s1, r0, _normal, _normal, 0x801702A8)

        _normal:
        j       0x8017029C                  // original normal spark
        lw      a2, 0x0064(sp)

        _original:
        j       _return
        lli     at, 0x0001                  // original line 1
    }

    // @ Description
    // Projectile hits item
    scope projectile_hit_item_spark_: {
        OS.patch_start(0xEAF78, 0x80170538)
        j       projectile_hit_item_spark_
        lw      a2, 0x0064(sp)              // original line 2: a2 = damage
        _return:
        OS.patch_end()

        // s0 = position, s1 = projectile, t6 = its hitbox
        lw      t9, 0x000C(t6)              // t9 = damage type
        get_record(t9, t8, _original)
        or      a0, s0, r0
        make_spark(t8, a2, 0x0011, s1, r0, _normal, _normal, 0x801705A4)

        _normal:
        j       0x8017059C                  // original normal spark
        or      a3, r0, r0

        _original:
        j       _return
        lli     at, 0x0001                  // original line 1
    }

    // FLASHES

    // @ Description
    // Color flash of the victim (ftCommonDamageCheckElementSetColAnim). Replaces Remix's hook, whose table
    // has no entries for 0xD-0xF
    // a0 = victim object, a1 = damage type, a2 = damage level (0-3)
    // returns v0 = 1 if the color routine was set
    scope color_flash_: {
        OS.patch_start(0xBB60C, 0x80140BCC)
        j       color_flash_
        nop
        OS.patch_end()

        addiu   sp, sp, -0x0018             // the original routine's stack, its end cleans it up
        sw      ra, 0x0014(sp)
        or      a3, a2, r0                  // a3 = damage level
        or      a2, r0, r0                  // a2 = 0
        get_record(a1, t6, _not_custom)

        lbu     t7, COLOR_MODE_OFFSET(t6)
        lli     at, COLOR.SKELETON
        beq     t7, at, _skeleton
        lli     at, COLOR.SCRIPTS
        beq     t7, at, _scripts
        lhu     a1, COLOR_ID_OFFSET(t6)
        lli     at, COLOR.LEVELS
        beql    t7, at, _set
        addu    a1, a1, a3                  // add damage level
        _set:
        j       0x80140C30                  // set color routine a1 and return
        nop

        _skeleton:
        j       0x80140C10                  // original electric
        nop

        // start the normal color routine, then swap its script
        _scripts:
        lw      t7, SCRIPTS_OFFSET(t6)      // t7 = table of scripts
        sll     at, a3, 0x0002
        addu    t7, t7, at
        lw      t7, 0x0000(t7)              // t7 = script for this damage level
        sw      a0, 0x0018(sp)              // (this routine's own argument space)
        sw      t7, 0x001C(sp)
        jal     0x800E9814                  // ftParamCheckSetFighterColAnimID(a0, a1, a2)
        lli     a1, COLOR.ID_NORMAL
        beqz    v0, _scripts_end            // skip if something more important is active
        lw      a0, 0x0018(sp)
        lw      t0, 0x0084(a0)              // t0 = victim struct
        lw      t7, 0x001C(sp)
        sw      t7, 0x0A28(t0)              // replace the script
        _scripts_end:
        j       0x80140C38                  // return v0
        nop

        _not_custom:
        sltiu   at, a1, LAST_REMIX_ID + 1
        beqz    at, _normal                 // unknown types are normal
        sll     at, a1, 0x0002
        li      t6, Damage.on_hit_routine.table
        addu    t6, t6, at
        lw      t6, 0x0000(t6)
        jr      t6
        lli     a1, COLOR.ID_NORMAL

        _normal:
        j       0x80140C30
        lli     a1, COLOR.ID_NORMAL
    }

    // @ Description
    // Screen flash (ftCommonDamageCheckMakeScreenFlash)
    // f12 = knockback, a1 = damage type
    scope screen_flash_: {
        OS.patch_start(0xBB690, 0x80140C50)
        j       screen_flash_
        addiu   sp, sp, -0x0018             // original line 1
        _return:
        OS.patch_end()

        get_record(a1, t6, _original)
        sw      ra, 0x0014(sp)
        lbu     a0, FLASH_OFFSET(t6)        // a0 = flash
        beqz    a0, _end
        lui     at, 0x4320                  // 160.0
        mtc1    at, f4
        nop
        c.lt.s  f4, f12                     // only if knockback > 160
        nop
        bc1f    _end
        nop
        jal     0x80115BF0                  // ifScreenFlashSetColAnimID(a0, 0)
        or      a1, r0, r0
        _end:
        lw      ra, 0x0014(sp)
        jr      ra
        addiu   sp, sp, 0x0018

        _original:
        j       _return
        lli     at, 0x0001                  // original line 2
    }

    // WHAT HAPPENS TO THE VICTIM

    // @ Description
    // Status change of a hit (in ftCommonDamageGotoDamageStatus). Replaces Remix's hook and continues to it
    scope status_: {
        OS.patch_start(0xBBFCC, 0x8014158C)
        j       status_
        nop
        OS.patch_end()

        constant _handled(0x8014159C)
        constant _launch(0x801415A8)

        // a0 = victim object, v0 = victim struct, v1 = damage type, at = Damage.id.SLEEP
        get_record(v1, t6, _original)
        lw      t7, STATUS_OFFSET(t6)       // t7 = status routine
        beqz    t7, _launch_normally
        sw      a0, 0x0038(sp)              // save a0 (the routine's own argument space)
        jalr    t7
        or      a1, v0, r0                  // a1 = victim struct
        bnez    v0, _done
        lw      a0, 0x0038(sp)
        lw      v0, 0x0084(a0)              // v0 = victim struct
        lw      v1, 0x07F8(v0)              // v1 = damage type

        _launch_normally:
        j       _launch
        lw      t9, 0x07F4(v0)              // original line: t9 = angle

        _done:
        j       _handled
        nop

        _original:
        j       Damage.stun_damage_action_
        lli     at, Damage.id.SLEEP         // expected by Remix's hook
    }

    // @ Description
    // Choice of the electric damage animation (in ftCommonDamageInitDamageVars). Replaces Remix's hook
    scope electric_animation_: {
        OS.patch_start(0xBBD28, 0x801412E8)
        j       electric_animation_
        nop
        OS.patch_end()

        constant _electric(0x801412F0)
        constant _not_electric(0x80141330)

        // t0 = damage type, at = Damage.id.ELECTRIC
        beq     t0, at, _use_electric
        nop
        get_record(t0, t6, _use_normal)
        lbu     t7, FLAGS_OFFSET(t6)
        andi    t7, t7, FLAG.ELECTRIC_ANIM
        beqz    t7, _use_normal
        nop

        _use_electric:
        j       _electric
        nop

        _use_normal:
        j       _not_electric
        lw      t4, 0x00A0(sp)              // original line
    }

    // @ Description
    // type = Damage.id.SLEEP if it's a custom type with IGNORE_ARMOR. Uses t6, t7 and at.
    macro sleep_if_ignores_armor(type) {
        DamageTypes.get_record({type}, t6, _end)
        lbu     t7, DamageTypes.FLAGS_OFFSET(t6)
        andi    t7, t7, DamageTypes.FLAG.IGNORE_ARMOR
        bnezl   t7, _end
        lli     {type}, Damage.id.SLEEP
        _end:
    }

    // @ Description
    // Hits while grabbing someone (ftCommonDamageCheckCatchResist): sleep always breaks the grab
    scope break_grab_: {
        OS.patch_start(0xBB778, 0x80140D38)
        j       break_grab_
        lw      t8, 0x07F8(a0)              // original line 1, t8 = damage type
        _return:
        OS.patch_end()

        sleep_if_ignores_armor(t8)
        or      t6, t8, r0                  // t6 = damage type, as in the original
        j       _return
        lli     at, Damage.id.SLEEP         // original line 2
    }

    // @ Description
    // Hits without knockback (in ftCommonDamageUpdateMain): only sleep changes the status then
    scope ignore_armor_: {
        OS.patch_start(0xBC468, 0x80141A28)
        j       ignore_armor_
        nop
        _return:
        OS.patch_end()

        // t5 = damage type
        sleep_if_ignores_armor(t5)
        lli     at, Damage.id.SLEEP         // original line 1
        beq     t5, at, _sleep              // original line 2
        nop
        j       _return
        nop
        _sleep:
        j       0x80141A9C
        nop
    }

    // @ Description
    // End of ftMainProcessHitCollisionStatsMain, after the hitlag multipliers were set: applies the type's, unless
    // the hitbox or projectile has its own (moveset command 0xDD, Projectile.set_projectile_hitlag_multiplier)
    scope hitlag_: {
        OS.patch_start(0x6003C, 0x800E483C)
        j       hitlag_
        lw      ra, 0x005C(sp)              // original line 1
        _return:
        OS.patch_end()

        // s1 = attacker struct if a fighter hit, s2 = hit log, s5 = victim struct
        lw      t8, 0x07F8(s5)              // t8 = damage type
        get_record(t8, t6, _end)
        lhu     t7, HITLAG_OFFSET(t6)       // t7 = multiplier
        lli     at, NO_HITLAG
        beq     t7, at, _end
        sll     t7, t7, 0x0010
        lui     t9, 0x3F80                  // t9 = 1.0
        lw      at, 0x07A4(s5)
        beql    at, t9, _attacker           // only if it's still at 1.0
        sw      t7, 0x07A4(s5)
        _attacker:
        lw      at, 0x0000(s2)              // at = what hit
        lli     t6, 0x0001                  // fighter
        bne     at, t6, _end
        nop                                 // (s1 is only a player struct if a fighter hit)
        lw      at, 0x07A4(s1)
        beql    at, t9, _end
        sw      t7, 0x07A4(s1)

        _end:
        j       _return
        ldc1    f20, 0x0030(sp)             // original line 2
    }

    // @ Description
    // Once per damaging hit (in ftMainProcParams), before the shaking during hitlag is set up:
    // runs the type's on hit routine and chooses the electric shaking
    scope damage_processed_: {
        OS.patch_start(0x61C38, 0x800E6438)
        j       damage_processed_
        lw      t8, 0x07F8(s0)              // original line 1: t8 = damage type
        _return:
        OS.patch_end()

        // s0 = victim struct, 0xA0(sp) = victim object
        get_record(t8, t6, _end)
        lbu     t7, FLAGS_OFFSET(t6)
        andi    t7, t7, FLAG.ELECTRIC_SHAKE
        bnezl   t7, _on_hit
        lli     t8, Damage.id.ELECTRIC
        _on_hit:
        lw      t9, ON_HIT_OFFSET(t6)       // t9 = on hit routine
        beqz    t9, _end
        lw      a0, 0x00A0(sp)              // a0 = victim object
        addiu   sp, sp, -0x0018
        sw      t8, 0x0010(sp)
        jalr    t9
        or      a1, s0, r0                  // a1 = victim struct
        lw      t8, 0x0010(sp)
        addiu   sp, sp, 0x0018

        _end:
        j       _return
        lli     at, 0x0002                  // original line 2
    }
}
}

// EXAMPLE
// Grounded victims fall over and take 3% extra, airborne ones are launched.
// Uncomment it and add E0000050 after a command that creates hitbox 0.
//
// DamageTypes.add_fixed(EXAMPLE_TRIP, 0x50)
//
// scope ExampleTrip {
//     DamageTypes.set_spark(EXAMPLE_TRIP, DamageTypes.SPARK.FIRE)
//     DamageTypes.set_color_scripts(EXAMPLE_TRIP, DamageTypes.ICE_COLORS)
//     DamageTypes.set_hitlag(EXAMPLE_TRIP, 0x3FC0)    // 1.5x
//     DamageTypes.set_status(EXAMPLE_TRIP, trip_)
//     DamageTypes.set_on_hit(EXAMPLE_TRIP, extra_damage_)
//
//     // a0 = victim object, a1 = victim struct
//     // returns v0 = 1 if the victim tripped, 0 to launch them normally
//     scope trip_: {
//         lw      t0, 0x014C(a1)              // t0 = kinetic state (0 = grounded)
//         bnez    t0, _end
//         lli     v0, 0x0000                  // v0 = 0: launch normally
//         addiu   sp, sp, -0x0018
//         sw      ra, 0x0014(sp)
//         sw      r0, 0x0048(a1)              // no x velocity
//         jal     0x80144498                  // ftCommonDownBounceSetStatus(a0)
//         sw      r0, 0x0060(a1)              // no ground x velocity
//         lw      ra, 0x0014(sp)
//         addiu   sp, sp, 0x0018
//         lli     v0, 0x0001                  // v0 = 1: done
//         _end:
//         jr      ra
//         nop
//     }
//
//     // a0 = victim object, a1 = victim struct
//     scope extra_damage_: {
//         addiu   sp, sp, -0x0018
//         sw      ra, 0x0014(sp)
//         or      a0, a1, r0                  // a0 = victim struct
//         jal     0x800EA248                  // ftParamUpdateDamage(a0, a1)
//         lli     a1, 3                       // a1 = damage
//         lw      ra, 0x0014(sp)
//         jr      ra
//         addiu   sp, sp, 0x0018
//     }
// }
