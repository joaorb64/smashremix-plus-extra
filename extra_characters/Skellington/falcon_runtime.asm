// Falcon's inherited action tables do not extend CaptainShared's ID checks.
// The unrecognized punch path selects Kirby joint 30: Skellington has no such
// joint, producing the observed NULL dereference at 0x800EDF40 (VA 0x00000004).
// Package additions bind the native effects to this fighter's loaded slots.

// Fail the build if an upstream fallback anchor stops accepting an addition.
// CaptainShared is included before character packages in the pinned build.
// Direct symbol references reject missing hooks; each hook must be word aligned.
if (CaptainShared.get_kick_anim_struct_.skellington_select_kick & 3) != 0 {
    error "Skellington Falcon kick resource hook is not aligned"
}
if (CaptainShared.get_punch_anim_struct_.skellington_select_punch & 3) != 0 {
    error "Skellington Falcon punch resource hook is not aligned"
}
if (CaptainShared.get_entry_anim_struct_.skellington_select_entry & 3) != 0 {
    error "Skellington Falcon entry resource hook is not aligned"
}
if (CaptainShared.get_entry_file_ptr_.skellington_select_entry_file & 3) != 0 {
    error "Skellington Falcon entry file hook is not aligned"
}
if (CaptainShared.get_punch_bone_.skellington_select_punch_joint & 3) != 0 {
    error "Skellington Falcon punch joint hook is not aligned"
}

scope SkellingtonFalcon {
    // These are native Falcon descriptors, preserving the established Remix
    // size routines. File heads explicitly bind Skellington's loaded slots
    // instead of Captain aliases.
    // Config supplies native Special2 (0x15E) in slot 7 and Special3 (0x14D)
    // in slot 8; Character owns loading/unloading these per-character slots.
    OS.align(4)
    kick_anim_struct:
    dw  0x060F0000
    dw  Character.SKELLINGTON_file_7_ptr
    OS.copy_segment(0xA9ACC, 0x08)
    dw  Size.falcon.kick.update_routine_
    OS.copy_segment(0xA9AD8, 0x14)

    punch_anim_struct:
    dw  0x020F0000
    dw  Character.SKELLINGTON_file_8_ptr
    dw  0x501C0000
    OS.copy_segment(0xA9AF8, 0x08)
    dw  Size.falcon.punch.render_routine_
    OS.copy_segment(0xA9B04, 0x10)

    entry_anim_struct:
    dw  0x060A0000
    dw  Character.SKELLINGTON_file_7_ptr
    OS.copy_segment(0xA9EAC, 0x20)
}

