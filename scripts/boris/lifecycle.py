"""Boris grab/throw and presentation contracts, exported from saved Actions."""
import math
import struct

SLOTS = {'GRAB':False, 'GRAB_PULL':False,
         'THROW_F':False, 'THROW_B':False, 'ENTRY':False, 'SELECTED':False,
         'VICTORY_1':False, 'VICTORY_2':False, 'VICTORY_3':False, 'CLAP':True}
GRABS = ('GRAB','GRAB_PULL','GRAB_WAIT','THROW_F','THROW_B')
THROWS = {'THROW_F':dict(damage=9,angle=32,kbg=70,bkb=45,direction=2),
          'THROW_B':dict(damage=11,angle=45,kbg=80,bkb=55,direction=1)}


def schedule(slot, markers, report):
    expected = {'GRAB':('CATCH_ON','CATCH_OFF'), 'THROW_F':('RELEASE',),
                'THROW_B':('RELEASE',)}.get(slot, ())
    found = {}
    for name, frame in markers:
        if name not in expected:
            continue
        if name in found or not math.isfinite(frame) or int(frame) != frame:
            raise ValueError(f'{slot}: duplicate or fractional {name}')
        found[name] = int(frame)
    duration = report['duration_ticks']
    if set(found) != set(expected) or any(not 0 < f < duration for f in found.values()):
        raise ValueError(f'{slot}: missing or out-of-range event markers')
    if slot == 'GRAB' and found['CATCH_ON'] >= found['CATCH_OFF']:
        raise ValueError('Grab must close after it opens')
    return dict(found, DURATION=duration)


def build_data(rig, bindings, reports, profile):
    import bpy
    from mathutils import Matrix
    from scripts.boris.create_melee_actions import sample
    lines = ['// Generated from saved Boris Actions; do not hand-edit.', 'scope BorisLifecycleData {']
    result = {}
    rest=profile['joints'][25]['bind_local']['translation']
    lines += ['    align(4)', '    CARRY_REST:',
              '    float32 '+', '.join(f'{value:.10f}' for value in rest)]
    for slot in SLOTS:
        action = bpy.data.actions[bindings[slot]['action']]
        s = schedule(slot, [(m.name,m.frame) for m in action.pose_markers], reports[slot])
        result[slot] = dict(schedule=s)
        for name,value in s.items():
            lines.append(f'    constant {slot}_{name}({value})')
    for slot,tune in THROWS.items():
        lines += ['    align(4)', f'    {slot}_hit:',
                  f"    dw 0x34, {tune['damage']}, {tune['angle']}, {tune['kbg']}, 0, {tune['bkb']}, 0",
                  '    dw -1, 3, 361, 100, 0, 0, 0', f'    {slot}_moveset:',
                  f'    Moveset.THROW_DATA({slot}_hit)', '    Moveset.SLOPE_CONTOUR(3)',
                  f"    Moveset.WAIT({result[slot]['schedule']['RELEASE']})",
                  '    Moveset.SFX(0x002B)', f"    dw 0x5C000000 | {tune['direction']}",
                  '    Moveset.END()']
        result[slot]['tuning'] = tune
    s = result['GRAB']['schedule']
    lines += ['    GRAB_moveset:', '    Moveset.THROW_DATA(THROW_F_hit)',
              '    Moveset.SLOPE_CONTOUR(3)', f"    Moveset.WAIT({s['CATCH_ON']})",
              '    Moveset.HITBOX(16, 0, 0, 0, 0, 0, 160, 1, 1, 0, 0, 0, 1, 0, 0, 0, 361, 0, 0)',
              f"    Moveset.WAIT({s['CATCH_OFF']-s['CATCH_ON']})", '    Moveset.END_HITBOXES()',
              '    Moveset.END()',
              '    empty_moveset:', '    Moveset.END()']
    conversion = Matrix(profile['authoring_to_runtime'])
    # Native CatchWait has no motion descriptor: it holds the last Pull pose.
    # Give that held state a constant carry sample, without changing its native
    # throw-input handling or installing an invalid shared-action descriptor.
    result['GRAB_WAIT']=dict(schedule=dict(DURATION=1))
    lines.append('    constant GRAB_WAIT_DURATION(1)')
    # The existing, immutable item_heavy bone remains untouched in the source.
    # Runtime samples place its DObj at the authored midpoint of both wrists,
    # immediately before native capture physics reads its matrix.
    for slot in GRABS:
        action = bpy.data.actions[bindings['GRAB_PULL' if slot=='GRAB_WAIT' else slot]['action']]
        points = []
        for frame in range(result[slot]['schedule']['DURATION']+1):
            sample(rig,action,action.frame_range[1] if slot=='GRAB_WAIT' else frame)
            point = conversion @ ((rig.pose.bones['hand.L'].head + rig.pose.bones['hand.R'].head)*.5)
            points.append(tuple(point))
        lines += ['    align(4)', f'    {slot}_anchor:']
        for point in points:
            lines.append('    float32 '+', '.join(f'{v:.8f}' for v in point))
        result[slot]['anchor'] = points
    lines += ['    align(4)', '    ANCHORS:']
    for slot in GRABS:
        lines += [f'    dw {slot}_anchor, {slot}_DURATION']
    lines += ['}', '']
    return '\n'.join(lines).encode('ascii'),result


def install_stock(profile, main, model, indices, palette):
    """Replace the native CI4 sprite via its validated pointer graph."""
    from scripts.humanoid.profile import target
    if len(indices) != 128 or len(palette) != 32:
        raise ValueError('Stock sprite requires 16x16 CI4 and sixteen RGBA16 colors')
    m,c = bytearray(main),bytearray(model)
    sprites = target(m,profile['engine']['attribute_offset']+0x340)
    footer,pals = target(m,sprites),target(m,sprites+4)
    bitmap = target(c,footer+0x34)
    if c[footer+0x30:footer+0x34] != bytes.fromhex('02000000'):
        raise ValueError('Native stock sprite is not CI4')
    c.extend(bytes(-len(c)%8)); texture=len(c);c.extend(indices)
    struct.pack_into('>HH',c,footer+4,16,16)
    struct.pack_into('>HH',c,footer+0x2C,16,16)
    struct.pack_into('>HH',c,bitmap,16,16)
    struct.pack_into('>H',c,bitmap+0xC,16)
    struct.pack_into('>H',c,bitmap+0xA,texture//4)
    offsets=[]
    for costume in range(6):
        address=target(m,pals+costume*4); offsets.append(address)
        c[address:address+32]=palette
    return bytes(c),dict(width=16,height=16,texture=texture,bytes=128,palettes=offsets,
                         footer=footer,bitmap=bitmap)


def stock_pixels(image):
    """Convert Blender's non-color PNG pixels to native CI4, including row swaps."""
    if tuple(image.size) != (16,16):
        raise ValueError('Boris stock_icon.png must be exactly 16x16')
    values=list(image.pixels)
    rgba=[tuple(round(255*values[((15-y)*16+x)*4+c]) for c in range(4))
          for y in range(16) for x in range(16)]
    colors=sorted(set(pixel if pixel[3]>=128 else (0,0,0,0) for pixel in rgba))
    if len(colors)>16:
        raise ValueError('Boris stock icon must use at most sixteen exact RGBA colors')
    indices=[colors.index(pixel if pixel[3]>=128 else (0,0,0,0)) for pixel in rgba]
    data=bytearray((indices[i]<<4)|indices[i+1] for i in range(0,256,2))
    for row in range(1,16,2):
        start=row*8;data[start:start+8]=data[start+4:start+8]+data[start:start+4]
    palette=b''.join(struct.pack('>H',((r>>3)<<11)|((g>>3)<<6)|((b>>3)<<1)|(a>=128))
                     for r,g,b,a in colors)
    return bytes(data),palette.ljust(32,b'\0')
