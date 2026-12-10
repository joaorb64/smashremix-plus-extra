"""Select actual saved Actions from active Blitz animation bindings."""


def resolve_actions(bindings, actions, slots):
    """Return (slot, actual Action) pairs; never fall back to a legacy name."""
    melee=slots.upper()=='MELEE'
    names=list(bindings) if melee else [s.strip() for s in slots.split(',')]
    result=[]
    for slot in names:
        if slot not in bindings:
            raise ValueError('No active Blitz animation binding: '+slot)
        name=bindings[slot]['action'];action=actions.get(name)
        if action is None or action.name!=name:
            raise ValueError('Missing actively bound saved Blitz Action: '+slot+' -> '+name)
        if melee and (slot.startswith(('USP_','DSP_')) or
                      not any(m.name=='HIT_1_ON' for m in action.pose_markers)):
            continue
        result.append((slot,action))
    if not result:
        raise ValueError('No actively bound Blitz Actions selected')
    return result
