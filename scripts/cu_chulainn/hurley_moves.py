"""Original finite A tuning and native volumes fitted to actual V6 weapons.

Draft until actual source-fit/captured-ROM proof. The descriptor uses native
NONE1 ellipsoid semantics. All physical entries share group0, strong head first.
"""
import math
import struct

from scripts.cu_chulainn.hurley_data import STUDY

SOURCE = 'd986d54b2b086a4ff002bfa98cd390f89a913fcc9a35367c2d7eaebde05f1e49'


def f32(value):
    return struct.unpack('>f',struct.pack('>f',value))[0]


def upper_f32(value):
    bits = struct.unpack('>I',struct.pack('>f',value))[0]
    return struct.unpack('>f',struct.pack('>I',bits+1))[0]


def norm(point):
    return math.sqrt(sum(v*v for v in point))


def subtract(a,b):
    return [x-y for x,y in zip(a,b)]


def fitted_reflector(geometry):
    rows = geometry['actual60_active_source_head_rows']
    expected = [(slot,q/4) for slot,row in STUDY.items() if slot.startswith('HURLEY')
                for q in range(row['markers']['REFLECT_ON']*4,row['markers']['REFLECT_OFF']*4)]
    if (geometry['source_sha256'] != SOURCE or not geometry['all76_native_positions_colors_faces_exact']
            or [(r['slot'],r['tick']) for r in rows] != expected or len(rows) != 60
            or any(len(r['source_head_in_actual_native_hand_local']) != 16 for r in rows)):
        raise ValueError('Actual same-source sixteen-point head clouds at all60 active quarters required')
    points = [list(p) for p in geometry['head_native_points']]
    points += [p for row in rows for p in row['source_head_in_actual_native_hand_local']]
    low = [min(p[i] for p in points) for i in range(3)]
    high = [max(p[i] for p in points) for i in range(3)]
    center = [f32((a+b)/2) for a,b in zip(low,high)]
    half = [(b-a)/2+.5 for a,b in zip(low,high)]
    factor = max(norm([(x-c)/r for x,c,r in zip(p,center,half)]) for p in points)
    radii = [upper_f32(r*factor) for r in half]
    for _ in range(8):
        maximum = max(norm([(x-c)/r for x,c,r in zip(p,center,radii)]) for p in points)
        if maximum <= 1:
            break
        radii = [upper_f32(r) for r in radii]
    else:
        raise ValueError('Actual Float32 descriptor failed tight physical head containment')
    # First-pass ordinary-projectile resistance: twice this pass's12-damage
    # head sweet spot. Native overload/ShieldBreak behavior is not replaced.
    return dict(joint=16,kind=1,custom_id=0,center=center,radii=radii,damage_resist=24,
        native_head_vertices=16,source_active_quarters=60,source_fit_points=len(points),
        maximum_ellipsoid_normalized_radius=maximum,actor_Size_baked_into_descriptor=False,
        tuning='Reversible original finite bronze-hurley pass; resistance24=2x head damage12, not acquired game tuning')


def physical_spheres(head,shaft,size):
    if not head or len(shaft) < 2 or not math.isfinite(size) or not .25 <= size <= 4:
        raise ValueError('Actual packed head/shaft geometry and actor Size required')
    center = [round((min(p[i] for p in head)+max(p[i] for p in head))/2) for i in range(3)]
    result = [dict(joint=16,index=0,group=0,offset=center,
        radius=math.ceil(max(norm(subtract(p,center)) for p in head)*size)+3,damage=12,region='actual head')]
    a,b = max(((a,b) for a in shaft for b in shaft),key=lambda pair:norm(subtract(pair[1],pair[0])))
    axis = subtract(b,a)
    length = norm(axis)
    if length <= 1:
        raise ValueError('Actual shaft axis is degenerate')
    axis = [v/length for v in axis]
    project = lambda p:sum(v*d for v,d in zip(subtract(p,a),axis))
    low, high = min(map(project,shaft)),max(map(project,shaft))
    radial = max(norm([v-project(p)*d for v,d in zip(subtract(p,a),axis)]) for p in shaft)
    half_segment = (high-low)/6
    # Any point on a shaft triangle lies within its vertex axial/radial bounds.
    # Three equal capsule sections therefore cover surfaces, not only endcaps.
    for index in range(3):
        t = low+(index+.5)*(high-low)/3
        ideal = [x+t*d for x,d in zip(a,axis)]
        rounded = list(map(round,ideal))
        shift = norm(subtract(ideal,rounded))
        radius = math.ceil((math.hypot(half_segment,radial)+shift)*size)+3
        result.append(dict(joint=16,index=index+1,group=0,offset=rounded,radius=radius,damage=8,region='actual shaft/grip section'+str(index+1)))
    if any(not 0 < r['radius'] <= 255 or any(not -32768 <= v <= 32767 for v in r['offset']) for r in result):
        raise ValueError('Actual weapon volumes exceed unchanged packed native hitbox fields')
    return result


def move_data(geometry):
    reflector = fitted_reflector(geometry)
    size = geometry['default_actor_size']
    hurley = physical_spheres(geometry['head_native_points'],geometry['shaft_and_grip_native_points'],size)
    spear = physical_spheres(geometry['spear_head_native_points'],geometry['spear_shaft_native_points'],size)
    fit = dict(reflector=reflector,hurley=hurley,spear_up=spear,default_actor_Size_applied_once=size,
        physical_order='head12 first, three shaft8 entries; all group0; actual native nonstacking still requires captured proof')
    lines = ['// Original finite Cu A pass; actual V6 weapon geometry, not extracted game motion.',
             '// Native NONE1 reflector; original damage/KB/resistance are reversible first-pass tuning.',
             'scope CuHurleyData {','    constant SHOW(3)','    constant HIDE(27)',
             '    constant REFLECT_ON(9)','    constant REFLECT_OFF(14)',
             '    OS.align(4)','    head_reflector:','    dh 0,Reflect.reflect_type.NONE','    dw 16',
             '    float32 '+','.join(map(str,reflector['center'])),
             '    float32 '+','.join(map(str,reflector['radii'])),
             '    dw '+str(reflector['damage_resist'])]
    angles = {'HURLEY_HIGH':60,'HURLEY_MID':45,'HURLEY_LOW':30,'SPEAR_UP_TILT':85}
    for slot,row in STUDY.items():
        boxes = spear if slot == 'SPEAR_UP_TILT' else hurley
        on, off = row['markers']['HIT_ON'],row['markers']['HIT_OFF']
        lines += ['    '+slot.lower()+':','    Moveset.END_HITBOXES()','    Moveset.WAIT('+str(on)+')']
        for box in boxes:
            lines.append('    Moveset.HITBOX(%d,%d,0,%d,%d,%d,%d,1,1,%d,0,0,1,%d,0,%d,%d,0,2)'%
                (box['joint'],box['index'],*box['offset'],box['radius'],box['damage'],40 if slot=='SPEAR_UP_TILT' else 35,80 if slot=='SPEAR_UP_TILT' else 75,angles[slot]))
        lines += ['    Moveset.WAIT('+str(off-on)+')','    Moveset.END_HITBOXES()','    Moveset.END()']
    lines += ['}','']
    return '\n'.join(lines).encode('ascii'),fit


def integration_source():
    lines = ['// Original three-height bronze hurley and preserved-spear upward A pass.',
             'include "./hurley_data.asm"','include "./CuHurley.asm"']
    for slot,row in STUDY.items():
        for action in row['native_actions']:
            lines.append(f'Character.edit_action_parameters(CUCHULAINN, 0x{action:X}, File.CUCHULAINN_ANIM_{slot}, CuHurleyData.{slot.lower()}, 0x0)')
            if slot.startswith('HURLEY'):
                lines.append(f'Character.edit_action(CUCHULAINN, 0x{action:X}, -1, CuHurley.main_, -1, -1, -1)')
    lines += ['Character.table_patch_start(initial_script, Character.id.CUCHULAINN, 4)',
              'dw CuHurley.initial_script_','OS.patch_end()','']
    return '\n'.join(lines).encode('ascii')
