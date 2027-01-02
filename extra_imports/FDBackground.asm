// FDBackground.asm
if !{defined __FD_BACKGROUND__} {
define __FD_BACKGROUND__()
print "included FDBackground.asm\n"

include "../src/OS.asm"

// @ Description
// Final Destination's background effects (comets, colour shifts, intensifying layers) outside of 1P, on all of
// its variants. The hazard mode's movement setting turns them off.

scope FDBackground {

    // @ Description
    // Hazard type of the stages that have the effects, so that the stage select shows that movement applies to them
    macro set_movement(stage) {
        pushvar origin, base
        origin  Stages.stage_hazard_table_origin + Stages.id.{stage}
        db      Hazards.type.MOVEMENT
        pullvar base, origin
    }
    set_movement(FINAL_DESTINATION)
    set_movement(FINAL_DESTINATION_DL)
    set_movement(FINAL_DESTINATION_TENT)

    // @ Description
    // Runs the wallpaper engine where the game would run singleplayer's, whose code isn't loaded in other modes.
    // Replaces the patch of FD.asm, which skips it.
    scope fix_: {
        OS.patch_start(0x00080484 , 0x80104C84)
//      jal     0x80192764                  // original line 1
        j       fix_
        nop
        _fix_return:
        OS.patch_end()

        addiu   sp, sp,-0x0010              // allocate stack space
        sw      t0, 0x0004(sp)              // ~
        sw      t1, 0x0008(sp)              // save registers

        li      t0, Global.current_screen   // ~
        lbu     t0, 0x0000(t0)              // t0 = current_screen
        lli     t1, 0x0001                  // t1 = singleplayer fight screen
        beq     t0, t1, _singleplayer       // if (current_screen == singleplayer)
        nop

        // everything but singleplayer: only base Final Destination (0x10) loads the original
        // "Last" map (with the background-effect display lists), so only it runs the ported engine.
        // The DL/TENT clones use trimmed files without that data, so they keep skipping the init.
        _else:
        li      t0, Global.match_info
        lw      t0, 0x0000(t0)              // t0 = match info
        lbu     t0, 0x0001(t0)              // t0 = current stage ID
        lli     t1, Stages.id.FINAL_DESTINATION
        beq     t0, t1, _vs_fd              // if VS base FD, run the ported wallpaper engine
        nop

        _skip:
        lw      t0, 0x0004(sp)              // ~
        lw      t1, 0x0008(sp)              // restore registers
        addiu   sp, sp, 0x0010              // deallocate stack space
        j       _fix_return                 // execution return (skip jal)
        nop

        _vs_fd:
        lw      t0, 0x0004(sp)              // ~
        lw      t1, 0x0008(sp)              // restore registers
        addiu   sp, sp, 0x0010              // deallocate stack space
        jal     init_vs_wallpaper           // VS path: stand up the FD background engine
        nop
        j       _fix_return
        nop


        // this block executes for everything but singleplayer FD
        _singleplayer:
        lw      t0, 0x0004(sp)              // ~
        lw      t1, 0x0008(sp)              // restore registers
        addiu   sp, sp, 0x0010              // deallocate stack space
        jal     0x80192764                  // original line 1
        nop
        j       _fix_return
        nop

    }


    // @ Description
    // grWallpaperMakeDecideKind dispatches the stage wallpaper by gkind; only base FD (nGRKindLast)
    // calls the boss-wallpaper init. The DL/TENT variants use a Sector Z wallpaper kind, so they
    // never reach that branch. This hooks the function entry and, for the FD variant stage IDs,
    // calls init_vs_wallpaper (which loads the FD ground file) so the comets run on them too. Base
    // FD is excluded here - it still inits through its own nGRKindLast branch (the fix_ patch).
    scope variant_wallpaper_: {
        OS.patch_start(0x000803DC, 0x80104BDC)
        j       variant_wallpaper_
        nop
        _variant_return:
        OS.patch_end()

        addiu   sp, sp,-0x0018
        sw      ra, 0x0014(sp)
        sw      t0, 0x0010(sp)

        li      t0, Global.match_info
        lw      t0, 0x0000(t0)
        lbu     t0, 0x0001(t0)              // t0 = current stage ID
        lli     at, Stages.id.FINAL_DESTINATION_DL
        beq     t0, at, _variant_init
        lli     at, Stages.id.FINAL_DESTINATION_TENT
        beq     t0, at, _variant_init
        nop
        b       _variant_done
        nop

        _variant_init:
        jal     init_vs_wallpaper           // load FD file + stand up the comet engine
        nop

        _variant_done:
        lw      ra, 0x0014(sp)
        lw      t0, 0x0010(sp)
        addiu   sp, sp, 0x0018
        lui     t6, 0x800A                  // original line 1 (0x80104BDC)
        lbu     t6, 0x4AD0(t6)              // original line 2 (0x80104BE0)
        j       _variant_return             // resume at 0x80104BE4
        nop
    }


    // @ Description
    // Faithful port of the OVL65 sc1pgameboss "wallpaper" engine (Final Destination space
    // background: comets, colour shifts, intensifying layers). OVL65 is not resident in VS, so the
    // machine code was lifted verbatim from the ROM and page-relocated into the Remix region; only
    // the three Master-Hand-health reads were repointed at FD_progress (see update_progress).
    // Provides: sc1pgameboss_base, sc1PGameBossInitWallpaper, sSC1PGameBossMain, FD_progress.
    include "FDBackground/engine.asm"


    // @ Description
    // VS entry point. Runs the ported init and clears the progress accumulator for the new match.
    // The intensity stand-in (update_progress) is invoked inline by the engine's per-frame procs.
    // Base FD loads the "Last" map itself, so its gr_desc[1] supplies file_head (the engine's normal
    // path). The DL/TENT variants load trimmed files WITHOUT the comet data, so for them we DMA the
    // real FD ground file into a fresh heap buffer and point file_head at that loaded base instead -
    // the "pointer to the stage-file pointer" indirection: vanilla FD = gr_desc[1], variant = loaded.
    // Guarded by the stage Movement toggle: with Movement OFF the background stays static.
    scope init_vs_wallpaper: {
        li      t0, Toggles.entry_hazard_mode
        lw      t0, 0x0004(t0)              // t0 = hazard_mode (bit 1 set = movement off)
        andi    t0, t0, 0x0002
        bnez    t0, _movement_off           // movement disabled -> leave background static
        nop

        addiu   sp, sp,-0x0020
        sw      ra, 0x001C(sp)
        sw      s0, 0x0018(sp)
        sw      s1, 0x0014(sp)

        addu    s1, r0, r0                  // s1 = file_head override (0 = use gr_desc[1], i.e. base FD)

        li      t0, Global.match_info
        lw      t0, 0x0000(t0)
        lbu     t0, 0x0001(t0)              // t0 = current stage ID
        lli     at, Stages.id.FINAL_DESTINATION
        beq     t0, at, _do_init            // base FD -> no extra file load
        nop

        // ---- variant: load the real FD ("Last") ground file so its comet data is resident ----
        // Use Remix's proven loader (array-based lbRelocLoadFilesExtern); it allocates, decompresses
        // and relocates, and writes the loaded base into our storage slot.
        li      t1, 0x8012C5A0              // &dMPCollisionGroundFileInfos[0x10] (Final Destination)
        lw      a0, 0x0000(t1)              // a0 = FD ground file id
        li      a1, variant_file_head       // a1 = output slot for the loaded base
        jal     Render.load_file_           // loads file id a0, stores base at *a1
        nop
        li      at, variant_file_head
        lw      t0, 0x0000(at)              // t0 = loaded base of file 0x10A (small ground file)

        // file 0x10A is only ~176 bytes - the comet display lists live in a SEPARATE file that its
        // gr_desc[1].dobjdesc points into. So file_head = ground->gr_desc[1].dobjdesc - 0x4d48
        // (&llGRLastMapFileHead), exactly the engine's own init formula but off the file we loaded.
        // Validate the load base before dereferencing it, then the resulting file_head.
        lui     at, 0x8000
        sltu    t1, t0, at                  // load base < 0x80000000 ?
        bnez    t1, _skip_comets            // bad load -> no comets (don't crash)
        nop
        lw      s1, 0x0010(t0)              // s1 = gr_desc[1].dobjdesc (relocated into the comet file)
        addiu   s1, s1,-0x4D48              // s1 = comet data file base = file_head
        lui     at, 0x8000
        sltu    t1, s1, at                  // file_head < 0x80000000 ?
        bnez    t1, _skip_comets
        lui     at, 0x8080
        sltu    t1, s1, at                  // file_head < 0x80800000 ?
        beqz    t1, _skip_comets            // not RDRAM -> no comets
        nop

        _do_init:
        jal     sc1PGameBossInitWallpaper   // ported: GObj + camera + state (sets file_head from gr_desc[1])
        nop

        beqz    s1, _no_override            // base FD -> keep gr_desc[1] file_head
        nop
        li      at, sSC1PGameBossMain
        sw      s1, 0x000C(at)              // sSC1PGameBossMain.file_head = loaded base (+0xC in struct)

        _no_override:
        li      at, FD_progress
        sw      r0, 0x0000(at)              // reset intensity for the new match

        _skip_comets:
        lw      ra, 0x001C(sp)
        lw      s0, 0x0018(sp)
        lw      s1, 0x0014(sp)
        addiu   sp, sp, 0x0020
        _movement_off:
        jr      ra
        nop

        variant_file_head:
        dw      0                           // RAM slot: base of the FD ground file loaded for variants
    }


    // @ Description
    // Computes the VS stand-in for Master Hand's remaining health and stores it (monotonically) in
    // FD_progress, read by the three patched engine sites in place of players[boss].stock_damage_all.
    // Each mode produces a "completion" 0..1000 (permille); a shared concave curve then maps it to
    // the engine's 0..300 scale, keeping the calm shooting-stars for the first ~70% and compressing
    // purple (>90) -> swirl (>180) -> super-spin (>270) into the last ~30% (super-spin lands ~96%).
    //  - Stamina  : completion = damage / TOTAL_HP        (super-spin near <10% HP).
    //  - Stock FFA: completion = (lost + dmg/200) / started, worst player (fewest stocks, ties->dmg).
    //  - Stock team: same but per-TEAM (combined teammate stocks vs setting*teamsize), worst team.
    //  - Time / timed-* : completion = elapsed / total, max'd with the mode's own completion.
    // So the super-spin only hits the final stock at high damage / the last seconds. Never rewinds.
    scope update_progress: {
        // gobj in a0 (unused). Pure leaf (no jal) -> only caller-saved regs touched, no ra save.
        // Called inline from the engine's per-frame procs (mid-match), so the battle-state pointer
        // is valid here. Computes the intensity stand-in for whichever VS mode is active.
        //
        // DESIGN (2026-06-18 tester rework): the three calm tiers (stars 0 / purple >=90 / swirl >=180)
        // are STOCK-DISCRETE and evenly spaced; the super-spin (>=270) is DECOUPLED - a one-shot "this
        // is it" moment that fires ONLY on the per-mode last-stand condition, never a threshold the ramp
        // drifts into. The tier ramp is CAPPED at 240 (< 270) so ordinary play reaches swirl but never
        // the super zone; only the explicit _super branch sets 300.
        //   stock  : super when the worst player is on their FINAL stock (stock_count==0) AND > 120%
        //   stamina: super when the lowest-HP player drops under 30 HP remaining (Master-Hand-style)
        //   time   : super in the last 15 seconds
        lui     t0, 0x800A
        lw      t0, 0x50E8(t0)              // t0 = gSCManagerBattleState (pointer)

        lui     t9, 0x800A
        lbu     t9, 0x4D0B(t9)              // Stamina.VS_MODE byte (0x800A4D0B)
        addiu   at, r0, 0x0005              // Stamina.STAMINA_MODE
        beq     t9, at, _stamina            // stamina mode -> HP-based metric
        nop

        lbu     t1, 0x0003(t0)              // t1 = game_rules bitmask (TIME=0x1, STOCK=0x2, BONUS/1PGAME ...)
        andi    t1, t1, 0b0010              // t1 = 0 if not STOCK mode
        bnez    t1, _stock                  // if STOCK mode, use stock metric
        nop

        // ---- TIME-only mode: no stock/HP metric, time alone drives it (blended below) ----
        addu    t7, r0, r0                  // t7 = 0; _blend_time supplies the time ramp
        b       _blend_time
        nop

        // ---- STAMINA: tiers ramp linearly with damage; super-spin only under 30 HP remaining ----
        // remaining HP = TOTAL_HP - damage. The lowest-HP (highest-damage) player drives it; all share
        // the global TOTAL_HP pool. tiers: progress = dmg * 240 / TOTAL_HP (stars / purple@90 / swirl@180
        // evenly spaced over the HP bar). super-spin fires the instant remaining HP < 30, like Master Hand.
        _stamina:
        li      t1, Stamina.TOTAL_HP        // initial HP address (Remix label)
        lw      t1, 0x0000(t1)              // t1 = total/initial HP
        blez    t1, _zero_mode              // guard HP <= 0
        nop
        addu    t2, t0, r0                  // t2 = player ptr
        addiu   t3, r0, 0x0004              // t3 = slots to scan
        addu    t4, r0, r0                  // t4 = max damage (nearest death)
        _stam_loop:
        lbu     t5, 0x0022(t2)              // pkind
        addiu   at, r0, 0x0002
        beq     t5, at, _stam_next          // inactive slot
        nop
        lw      t6, 0x006C(t2)              // stock_damage_all (HP lost this life)
        slt     at, t4, t6                  // dmg > max ?
        beqz    at, _stam_next
        nop
        addu    t4, t6, r0                  // max damage = dmg
        _stam_next:
        addiu   t2, t2, 0x0074
        addiu   t3, t3,-0x0001
        bnez    t3, _stam_loop
        nop
        addiu   t5, t1, -0x001E             // TOTAL_HP - 30
        slt     at, t5, t4                  // (TOTAL_HP-30) < dmg  ->  remaining HP < 30 ?
        bnez    at, _super                  // super-spin "this is it": under 30 HP
        nop
        addiu   at, r0, 0x00F0              // 240
        multu   t4, at
        mflo    t5
        divu    t5, t1
        mflo    t7                          // progress = dmg * 240 / TOTAL_HP (0..240 over the HP bar)
        b       _blend_time
        nop
        _zero_mode:
        addu    t7, r0, r0
        b       _blend_time
        nop

        // ---- STOCK ----
        // Stock-count-ADAPTIVE thresholds (2026-06-18 v4 tester spec). "stocks remaining" R = stock_count+1
        // (stock_count 0 = last stock, -1 = eliminated). The stocks field (+0x07) is 0-based, so perceived
        // stock count = stocks + 1; bracketed as 5+ (t8>=4) / 3-4 (t8 in 2..3) / 2 (t8==1) / 1 (t8==0).
        // Each bracket maps its own conditions to a discrete tier (stars 0 / purple 120 / swirl 210 /
        // crazy 300). _apply then slew-limits toward the tier so escalations are smooth, never a snap.
        _stock:
        lbu     t8, 0x0007(t0)              // t8 = stocks (0-based: 0 => 1 stock ... 4 => 5 stocks)
        lbu     t9, 0x0002(t0)              // is_team_battle (0 = free-for-all)
        bnez    t9, _stock_team
        nop

        // ---- FFA "all but one" rule: count active players meeting each tier; a tier fires when at
        // least N-1 of the N active players meet it. So in a 3+ FFA one depleted player can't escalate
        // the background alone - all but one (the leader) must be there. N=2 reduces to N-1=1, i.e. the
        // old single-worst-player behaviour. Eliminated players (stock_count -1) count as meeting every
        // tier (maximally depleted). The tier predicates nest (crazy => swirl => purple), so a player's
        // highest tier increments that counter AND every lower one via fall-through, keeping the counts
        // ordered (crazy <= swirl <= purple). Per-player tiers by bracket (stocks t8, 0-based):
        //   5+  : purple sc<=2 (3 remaining) / swirl sc==0 (last) / crazy last & >120%
        //   3-4 : purple sc<=1 (2 remaining) / swirl last         / crazy last & >120%
        //   2   : purple dmg>60              / swirl last         / crazy last & >120%
        //   1   : purple dmg>60              / swirl dmg>100      / crazy dmg>120
        addu    t1, t0, r0                  // t1 = player ptr
        addiu   t2, r0, 0x0004              // t2 = slots to scan
        addu    t3, r0, r0                  // t3 = purple count
        addu    t4, r0, r0                  // t4 = swirl  count
        addu    t5, r0, r0                  // t5 = crazy  count
        addu    t7, r0, r0                  // t7 = N (active players)
        _ffa_scan:
        lbu     at, 0x0022(t1)              // pkind
        sltiu   at, at, 0x0002              // active (HMN=0 / CPU=1) ?
        beqz    at, _ffa_sn                 // inactive slot
        nop
        addiu   t7, t7, 0x0001              // N++
        lb      t6, 0x002B(t1)              // stock_count (signed)
        bltz    t6, _inc_c                  // eliminated (-1) -> meets every tier
        nop
        lw      t9, 0x006C(t1)              // stock_damage_all
        beqz    t8, _ffa_d                  // 1 stock -> damage-only thresholds
        nop
        // perceived >= 2: swirl/crazy require the last stock (stock_count == 0)
        bnez    t6, _ffa_p                  // not last stock -> only purple possible
        nop
        slti    at, t9, 0x0079              // damage < 121 ?
        beqz    at, _inc_c                  // last stock & > 120% -> crazy
        nop
        b       _inc_s                      // last stock -> swirl
        nop
        _ffa_p:
        // stock_count >= 1, perceived >= 2: purple threshold by bracket
        addiu   at, r0, 0x0001
        beq     t8, at, _ffa_p_d60          // 2 stocks: purple when damage > 60%
        nop
        slti    at, t8, 0x0004              // 3-4 stocks (t8 in 2..3) ?
        bnez    at, _ffa_p_sc1              //   -> purple when stock_count <= 1
        nop
        slti    at, t6, 0x0003              // 5+ stocks: purple when stock_count <= 2
        bnez    at, _inc_p
        nop
        b       _ffa_sn                     // no tier (stars)
        nop
        _ffa_p_sc1:
        slti    at, t6, 0x0002              // stock_count <= 1 ?
        bnez    at, _inc_p
        nop
        b       _ffa_sn
        nop
        _ffa_p_d60:
        slti    at, t9, 0x003D              // damage < 61 ?
        beqz    at, _inc_p                  // > 60% -> purple
        nop
        b       _ffa_sn
        nop
        _ffa_d:
        // 1 stock: crazy > 120%, swirl > 100%, purple > 60%
        slti    at, t9, 0x0079
        beqz    at, _inc_c                  // > 120%
        nop
        slti    at, t9, 0x0065
        beqz    at, _inc_s                  // > 100%
        nop
        slti    at, t9, 0x003D
        beqz    at, _inc_p                  // > 60%
        nop
        b       _ffa_sn
        nop
        _inc_c:
        addiu   t5, t5, 0x0001              // crazy++  (a crazy player is also a swirl and a purple)
        _inc_s:
        addiu   t4, t4, 0x0001              // swirl++  (a swirl player is also a purple)
        _inc_p:
        addiu   t3, t3, 0x0001              // purple++
        _ffa_sn:
        addiu   t1, t1, 0x0074
        addiu   t2, t2,-0x0001
        bnez    t2, _ffa_scan
        nop
        // fire the highest tier whose count >= its threshold. swirl/crazy need T = N-1 (all but one,
        // clamped >= 1); purple needs T-1 = N-2 in a 4-player FFA (all but two) since with 4 players
        // waiting on 3 makes the first transition too slow - other tiers unchanged.
        blez    t7, _stars                  // no active players (guard)
        nop
        addiu   t9, t7,-0x0001              // T = N - 1
        bgtz    t9, _t_ok                   // N >= 2 -> T >= 1
        nop
        addiu   t9, r0, 0x0001              // clamp T >= 1
        _t_ok:
        addu    t2, t9, r0                  // Tpurple = T
        slti    at, t7, 0x0004              // N < 4 ?
        bnez    at, _ffa_decide
        nop
        addiu   t2, t9,-0x0001              // 4 players: Tpurple = N - 2 (all but two)
        _ffa_decide:
        slt     at, t5, t9                  // crazy count < T ?
        beqz    at, _super                  //   no -> crazy
        nop
        slt     at, t4, t9                  // swirl count < T ?
        beqz    at, _swirl
        nop
        slt     at, t3, t2                  // purple count < Tpurple ?
        beqz    at, _purple
        nop
        b       _stars
        nop

        // ---- TEAM: each team computes its own tier (0 stars / 1 purple / 2 swirl / 3 crazy) and the
        // HIGHEST tier across teams drives. A 1-member team uses the per-player (FFA-style) conditions
        // on that player's remaining stocks - the TR thresholds assume 2+ members and would otherwise
        // fire instantly for a solo team (e.g. 3v1 at 4 stocks: solo TR starts at 4 = "purple TR<=4").
        // Multi-member teams keep the TR (total stocks remaining, living members) thresholds:
        //   5+  : purple TR<=6 / swirl TR<=2 / crazy TR<=1 & >120%
        //   3-4 : purple TR<=4 / swirl TR<=2 / crazy TR<=1 & >120%
        //   2   : purple TR<=2 / swirl TR<=1 / crazy TR<=1 & >120%
        //   1   : purple >60%  / swirl TR<=1 / crazy TR<=1 & >120%
        _stock_team:
        addu    t3, r0, r0                  // t3 = best (highest) tier across teams
        addu    t2, r0, r0                  // t2 = team id (0..3)
        _team_outer:
        addu    t5, r0, r0                  // t5 = TR (sum of living members' stocks remaining)
        addu    t6, r0, r0                  // t6 = team max damage (living)
        addu    t9, r0, r0                  // t9 = member count (active slots on this team)
        addu    t4, r0, r0                  // t4 = last member's stock_count (solo team -> its player's)
        addu    t1, t0, r0                  // t1 = player ptr
        addiu   t7, r0, 0x0004              // t7 = slots to scan
        _team_inner:
        lbu     at, 0x0022(t1)              // pkind
        sltiu   at, at, 0x0002              // active (HMN/CPU) ?
        beqz    at, _team_inext
        nop
        lbu     at, 0x0024(t1)              // team
        bne     at, t2, _team_inext         // not this team
        nop
        addiu   t9, t9, 0x0001              // count this member
        lb      at, 0x002B(t1)              // stock_count
        addu    t4, at, r0                  // remember it (only read when the team has 1 member)
        bltz    at, _team_inext             // eliminated -> 0 stocks remaining, no live damage
        nop
        addiu   at, at, 0x0001              // R = stock_count + 1 (this member's stocks remaining)
        addu    t5, t5, at                  // TR += R
        lw      at, 0x006C(t1)              // damage
        subu    at, at, t6                  // dmg - team max
        blez    at, _team_inext             // not a new max
        nop
        addu    t6, t6, at                  // team max damage = dmg
        _team_inext:
        addiu   t1, t1, 0x0074
        addiu   t7, t7,-0x0001
        bnez    t7, _team_inner
        nop
        blez    t9, _team_onext             // empty team id -> ignore
        nop
        // ---- this team's tier -> t1 (t5=TR, t6=max dmg, t4=solo sc, t9=members, t8=stocks) ----
        addiu   at, r0, 0x0001
        beq     t9, at, _solo               // 1-member team -> per-player conditions
        nop
        // multi-member team: TR thresholds. swirl/crazy: TR <= 1 (all brackets)
        slti    at, t5, 0x0002              // TR <= 1 ?
        beqz    at, _multi_np
        nop
        slti    at, t6, 0x0079              // damage < 121 ?
        beqz    at, _tier3                  // team's last stock & > 120% -> crazy
        nop
        b       _tier2                      // team's last stock -> swirl
        nop
        _multi_np:
        // TR >= 2: purple threshold by bracket
        beqz    t8, _multi_d60              // 1 stock: purple when damage > 60%
        nop
        addiu   at, r0, 0x0001
        beq     t8, at, _multi_tr2          // 2 stocks: purple when TR <= 2
        nop
        slti    at, t8, 0x0004              // 3-4 stocks ?
        bnez    at, _multi_swp              //   -> swirl TR<=2 / purple TR<=4
        nop
        slti    at, t5, 0x0003              // 5+ stocks: swirl when TR <= 2
        bnez    at, _tier2
        nop
        slti    at, t5, 0x0007              // 5+ stocks: purple when TR <= 6
        bnez    at, _tier1
        nop
        b       _tier0
        nop
        _multi_swp:
        slti    at, t5, 0x0003              // TR <= 2 -> swirl
        bnez    at, _tier2
        nop
        slti    at, t5, 0x0005              // TR <= 4 -> purple
        bnez    at, _tier1
        nop
        b       _tier0
        nop
        _multi_tr2:
        slti    at, t5, 0x0003              // TR <= 2 ?
        bnez    at, _tier1
        nop
        b       _tier0
        nop
        _multi_d60:
        slti    at, t6, 0x003D              // damage < 61 ?
        beqz    at, _tier1                  // > 60% -> purple
        nop
        b       _tier0
        nop
        // ---- solo team: same conditions as an FFA player (t4 = stock_count, t6 = damage) ----
        _solo:
        bltz    t4, _tier3                  // wiped solo team (match over) -> treat as crazy
        nop
        beqz    t8, _solo_d                 // 1 stock -> damage-only thresholds
        nop
        bnez    t4, _solo_np                // not on last stock -> only purple possible
        nop
        slti    at, t6, 0x0079              // damage < 121 ?
        beqz    at, _tier3                  // last stock & > 120% -> crazy
        nop
        b       _tier2                      // last stock -> swirl
        nop
        _solo_np:
        // stock_count >= 1: purple threshold by bracket
        addiu   at, r0, 0x0001
        beq     t8, at, _solo_d60           // 2 stocks: purple when damage > 60%
        nop
        slti    at, t8, 0x0004              // 3-4 stocks ?
        bnez    at, _solo_sc1               //   -> purple when stock_count <= 1
        nop
        slti    at, t4, 0x0003              // 5+ stocks: purple when stock_count <= 2
        bnez    at, _tier1
        nop
        b       _tier0
        nop
        _solo_sc1:
        slti    at, t4, 0x0002              // stock_count <= 1 ?
        bnez    at, _tier1
        nop
        b       _tier0
        nop
        _solo_d60:
        slti    at, t6, 0x003D              // damage < 61 ?
        beqz    at, _tier1                  // > 60% -> purple
        nop
        b       _tier0
        nop
        _solo_d:
        // 1 stock: crazy > 120%, swirl > 100%, purple > 60%
        slti    at, t6, 0x0079
        beqz    at, _tier3
        nop
        slti    at, t6, 0x0065
        beqz    at, _tier2
        nop
        slti    at, t6, 0x003D
        beqz    at, _tier1
        nop
        b       _tier0
        nop
        _tier3:
        addiu   t1, r0, 0x0003
        b       _tier_done
        nop
        _tier2:
        addiu   t1, r0, 0x0002
        b       _tier_done
        nop
        _tier1:
        addiu   t1, r0, 0x0001
        b       _tier_done
        nop
        _tier0:
        addu    t1, r0, r0
        _tier_done:
        slt     at, t3, t1                  // best < this team's tier ?
        beqz    at, _team_onext
        nop
        addu    t3, t1, r0                  // best = this team's tier
        _team_onext:
        addiu   t2, t2, 0x0001
        slti    at, t2, 0x0004              // teams 0..3
        bnez    at, _team_outer
        nop
        // dispatch the highest team tier
        addiu   at, r0, 0x0003
        beq     t3, at, _super
        nop
        addiu   at, r0, 0x0002
        beq     t3, at, _swirl
        nop
        addiu   at, r0, 0x0001
        beq     t3, at, _purple
        nop
        b       _stars
        nop

        // ---- shared discrete tier targets (slew-limited toward these in _apply) ----
        _purple:
        addiu   t7, r0, 0x0078              // 120  (above the 90 purple threshold, below 180)
        b       _blend_time
        nop
        _swirl:
        addiu   t7, r0, 0x00D2              // 210  (above the 180 swirl threshold, below 270)
        b       _blend_time
        nop
        _stars:
        addu    t7, r0, r0                  // 0    (calm shooting stars)

        // ---- blend the clock: the larger of (mode tier progress, time progress) wins for finite timers,
        // so timed matches keep advancing even when stocks/HP/damage stall. The time super (last 15s)
        // overrides everything. No timer (infinite/none) -> pass straight through with the mode progress.
        _blend_time:
        lbu     t1, 0x0006(t0)              // time_limit (MINUTES)
        beqz    t1, _apply                  // 0 = no timer
        nop
        sltiu   at, t1, 100                 // < INFINITE (100) ?
        beqz    at, _apply                  // >= 100 -> infinite, no timer
        nop
        addiu   at, r0, 3600
        multu   t1, at
        mflo    t2                          // total frames = minutes * 3600
        blez    t2, _apply
        nop
        lw      t3, 0x0018(t0)              // time_passed (frames)
        addiu   at, r0, 900                 // 15s * 60
        subu    at, t2, at                  // total - 15s
        slt     t5, at, t3                  // (total - 15s) < elapsed -> in the last 15s ?
        bnez    t5, _super                  // super-spin "this is it": final 15 seconds
        nop
        addiu   at, r0, 0x00F0              // 240
        multu   t3, at
        mflo    t5
        divu    t5, t2
        mflo    t5                          // time progress = elapsed * 240 / total
        slt     at, t7, t5                  // mode progress < time progress ?
        beqz    at, _apply
        nop
        addu    t7, t5, r0                  // keep the larger
        b       _apply
        nop

        _super:
        addiu   t7, r0, 0x012C              // 300 -> the >=270 super-spin "this is it" tier

        // ---- monotonic + slew-rate-limited store ----
        // FD_progress only rises, and by at most 2 units per frame. A sudden target jump (stock loss,
        // big damage hit, super trigger) thus can't cross two wallpaper thresholds (90 apart) back-to-
        // back - it takes ~45 frames per tier, which spaces the transitions out (a built-in cooldown).
        _apply:
        li      at, FD_progress
        lw      t8, 0x0000(at)              // t8 = current intensity
        slt     t9, t8, t7                  // current < target ?
        beqz    t9, _ret                    // target <= current -> never rewind
        nop
        addiu   t8, t8, 0x0002              // step toward target at <= 2/frame
        slt     t9, t7, t8                  // target < stepped ?
        beqz    t9, _store                  // no overshoot
        nop
        addu    t8, t7, r0                  // clamp to target (don't overshoot)
        _store:
        sw      t8, 0x0000(at)              // commit (at still = &FD_progress)

        _ret:
        jr      ra
        nop
    }
}

} // __FD_BACKGROUND__
