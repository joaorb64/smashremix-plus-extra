"""Original finite free-left-hand grab/shove/toss; right cleaver remains held."""
GRABS = {
    'GRAB': dict(duration=26, on=10, off=14),
    'GRAB_PULL': dict(duration=18),
    'THROW_F': dict(duration=44, release=20, damage=9, angle=50, kbg=65, bkb=40),
    'THROW_B': dict(duration=48, release=22, damage=10, angle=45, kbg=70, bkb=45),
}
LEFT_HAND_ENGINE = 10
PALM_LOCAL_NATIVE = (70, -16, -11)


def markers(slot):
    row = GRABS[slot]; result = dict(END=row['duration'])
    if 'on' in row:
        result.update(SEARCH_ON=row['on'], SEARCH_OFF=row['off'])
    if 'release' in row:
        result['RELEASE'] = row['release']
    if slot == 'GRAB_PULL':
        result['HELD_TERMINAL'] = row['duration']
    return result
