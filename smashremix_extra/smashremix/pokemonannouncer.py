"""Preserve the native thrown-damage argument across Remix's announcer hook."""


def restore_native_throw_damage(source: str) -> str:
    """Patch only the pinned hook's replaced instruction; reject unknown code."""
    scope = '    scope throw_hit_announcement_: {'
    end_marker = '\n    // Thunder announcement'
    if source.count(scope) != 1:
        raise ValueError('Expected one Pokemon announcer throw hook')
    start = source.index(scope)
    end = source.find(end_marker, start)
    if end < 0:
        raise ValueError('Pokemon announcer throw hook boundary changed')
    body = source[start:end]
    # At native8014B1A8/ROM0xC5BE8 the replaced instruction is8FA60050.
    # Caller SP+0x10 is the throw angle; SP+0x50 is stale-adjusted damage.
    old = '        lw      a2, 0x0010(sp)          // original line 2'
    new = '        lw      a2, 0x0050(sp)          // original line 2: stale-adjusted throw damage'
    if body.count(new) == 1 and old not in body:
        return source
    if body.count(old) != 1 or new in body:
        raise ValueError('Pokemon announcer throw damage instruction changed')
    return source[:start] + body.replace(old, new, 1) + source[end:]
