"""Two neutral-envelope refinements; original special mechanics stay exact."""
SPECIAL_AIR={
    'NSP_AIR':dict(action='SCORPION_NSP_AIR_CONTINUITY',duration=56,
        windup_end=7,recovery_begin=44,preserved_interval=(7,44),
        markers={'SPEAR_RELEASE':12,'SPEAR_RETRACT':28,'RECOVER_END':56},
        unchanged_events=[12,28],note='Preserve complete windback/cast/pull/retract interval; only neutral entry and final return differ.'),
    'DSP_AIR':dict(action='SCORPION_DSP_AIR_CONTINUITY',duration=48,
        windup_end=8,recovery_begin=36,preserved_interval=(8,36),
        markers={'FLAME_BEGIN':12,'FLAME_LAST':24,'FLAME_END':36},
        unchanged_events=[12,18,24,36],note='Preserve complete inhale/blow and last-puff lifetime; only neutral entry/final return differ.'),
}
