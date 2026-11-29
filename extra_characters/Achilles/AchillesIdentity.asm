// Original quiet guard/salute. Preserve inherited native callbacks and flags0.
scope AchillesIdentity {
    OS.align(4)
    quiet:; dw 0 // Native END only: no FGM, effect, hitbox or reflector command.
}
Character.edit_action_parameters(ACHILLES, Action.Idle, File.ACHILLES_ANIM_IDLE, AchillesIdentity.quiet, 0)
Character.edit_action_parameters(ACHILLES, Action.Taunt, File.ACHILLES_ANIM_TAUNT, AchillesIdentity.quiet, 0)
