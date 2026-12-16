"""Roll the complete short-wick bomb around its center in the X/Y match plane."""
import argparse
import json
import math
from pathlib import Path
import struct
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.bomberman import bomb_floor, bomb_wick

R14_BOMB = 'e30b5fecbfd1f2f587d357f05d36bdb4a3376b8db12b410bf469db74fac3355d'
FIRST_VERTEX = 0xe0
ANGLE = math.radians(20)
COS, SIN = math.cos(ANGLE), math.sin(ANGLE)
OLD_CENTERS = {56:0, 76:7, 82:9, 91:12}


def rolled(x,y,z):
    return (round(COS*x+SIN*y),round(-SIN*x+COS*y),z)


def stage(raw):
    """Return the R14 item and the complete bomb.tilt manifest entry."""
    if bomb_floor.sha(raw)!=bomb_wick.R12_BOMB:
        raise ValueError('R14 requires the exact R13 short-wick bomb')
    out=bytearray(raw)
    for at in range(FIRST_VERTEX,bomb_wick.END,16):
        x,y,z=struct.unpack_from('>3h',raw,at)
        if at>=bomb_wick.WICK:
            # Recenter each R13 ring around the shell's original north/south
            # axis first. The ember tip also lies on that radial centerline.
            x-=OLD_CENTERS[y]
            if y==91:
                z=0
        struct.pack_into('>3h',out,at,*rolled(x,y,z))
    new=bytes(out)
    if bomb_floor.sha(new)!=R14_BOMB:
        raise ValueError('The authored R14 bomb digest differs')
    wick=dict(stem_base_local=[0,56,0],stem_tip_local=[0,76,0],shaft_diameter=6,
              flame_base_local=[0,76,0],flame_belly_local=[0,82,0],flame_tip_local=[0,91,0],
              stem_axis_local=[0,1,0],equator_normal_local=[0,1,0],
              coordinate_space='Bomb shell, before the whole-prop roll',
              stem_base_after_roll=list(rolled(0,56,0)),stem_tip_after_roll=list(rolled(0,76,0)),
              flame_tip_after_roll=list(rolled(0,91,0)))
    support=dict(method='Intersect every packed shell triangle with the native collision plane after the emitted draw matrix',
                 shell_triangles=144, packed_shell_vertical_diameter=120, center_above_floor=70,
                 map_bounds=list(bomb_floor.BOUNDS), grounded_draw_scale=bomb_floor.GROUND_SCALE,
                 width_axis='ground tangent in XY', depth_axis='orthogonal ground tangent toward Z')
    return new, dict(source_bomb_sha256=bomb_wick.R12_BOMB,bomb_sha256=bomb_floor.sha(new),
                     signed_roll_degrees_about_positive_z=-20, rotation_center=[0,0,0],
                     source_vertex_count=522, source_shading='Unlit baked RGBA per vertex', wick=wick,support=support)


def prior(raw):
    """Reconstruct R13 for source-only controls, without an archived build."""
    if bomb_floor.sha(raw)!=R14_BOMB:
        raise ValueError('Expected R14 rolled bomb')
    out=bytearray(raw)
    for at in range(FIRST_VERTEX,bomb_wick.WICK,16):
        x,y,z=struct.unpack_from('>3h',raw,at)
        # R13's sphere uses even packed coordinates. The maximum error from
        # one integral rotation is less than a native unit along either axis.
        struct.pack_into('>3h',out,at,2*round((COS*x-SIN*y)/2),2*round((SIN*x+COS*y)/2),z)
    for idx,(pos,_) in enumerate(bomb_wick.corners(True)):
        struct.pack_into('>3h',out,bomb_wick.WICK+16*idx,*pos)
    old=bytes(out)
    if bomb_floor.sha(old)!=bomb_wick.R12_BOMB:
        raise ValueError('Inverse roll did not reconstruct R13')
    return old


def axes(raw,reference):
    """Measure the shell equator and wick direction from actual corresponding vertex records."""
    import numpy as np
    shell={}
    for at in range(FIRST_VERTEX,bomb_wick.WICK,16):
        shell[struct.unpack_from('>3h',reference,at)]=np.array(struct.unpack_from('>3h',raw,at),float)
    # The 12-sided model straddles the equator with matching y=+14/-14
    # rings. Its two side-on equator endpoints are the exact edge midpoints.
    equator=[(shell[x,-14,0]+shell[x,14,0])/2 for x in (-58,58)]
    south,north=shell[0,-60,0],shell[0,60,0]
    def center(original_y):
        ring={struct.unpack_from('>3h',raw,at) for at in range(bomb_wick.WICK,bomb_wick.WICK+36*16,16)
              if struct.unpack_from('>h',reference,at+2)[0]==original_y}
        return np.mean(list(ring),axis=0)
    root,end=center(56),center(76)
    stem=end-root
    equator_vector=equator[1]-equator[0]
    def angle_from_up(v):
        return math.degrees(math.atan2(v[0],v[1]))
    return dict(equator=[v.tolist() for v in equator],poles=[south.tolist(),north.tolist()],
                stem_ends=[root.tolist(),end.tolist()],shell_axis_degrees=angle_from_up(north-south),
                wick_axis_degrees=angle_from_up(stem),equator_degrees=math.degrees(math.atan2(equator_vector[1],equator_vector[0])),
                wick_normal_error_degrees=abs(math.degrees(math.asin(float(stem @ equator_vector)/
                                                  (np.linalg.norm(stem)*np.linalg.norm(equator_vector))))))


def release_forms(capture):
    """Execute ground/air release for both player facings with the compiled item factory."""
    from types import SimpleNamespace
    from scripts.bomberman.runtime import check_playtest_feedback_v1 as cb
    cb.B.CONFIG=SimpleNamespace(rom=capture/'ssb64asm_extra.z64',symbols=capture/'symbols.log',with_entry=False)
    cb.Feedback.setUpClass()
    case=cb.Feedback()
    rows=[]
    for mode in (0,1):
        for airborne in (False,True):
            for facing in (-1,1):
                state=(0xe3 if mode else 0xdf)+int(airborne)
                cpu=case.fixture(state,air=airborne,facing=facing)
                case.native_constructor_services(cpu)
                case.effects(cpu)
                cpu.r[5]=mode
                cpu.run(case.label('release_','BombermanBomb'),a0=cb.B.O,limit=100000)
                item=cpu.r[2]
                it=cpu.read(item+0x84)
                node=cpu.read(item+0x74)
                velocity=[cpu.float_at(it+0x2c+i*4) for i in range(3)]
                rotation=[cpu.float_at(node+0x30+i*4) for i in range(3)]
                draw=cpu.read(node+0x50)-cb.B.BOMB
                if (draw!=bomb_wick.END or rotation!=[0.,0.,0.] or
                        velocity!=([0.,-8.,0.] if mode else [26.*facing,44.,0.])):
                    raise ValueError('Unexpected released bomb mesh, orientation or velocity')
                rows.append(dict(ground_or_air='air' if airborne else 'ground',mode='drop' if mode else 'lob',
                                 facing=facing,velocity=velocity,draw_offset=draw,DObj_rotation=rotation))
    return rows


def preview(old,new,old_sample,new_sample,output):
    import numpy as np
    from PIL import Image, ImageDraw
    from scripts.bomberman.runtime.preview_hero_fireball_v2 import MF, background_renderer, geometry
    from scripts.skellington.probe_entry_placement import unpack_matrix
    draw_mesh=background_renderer(101)
    sheet=Image.new('RGB',(520,465),(55,59,64))
    ink=ImageDraw.Draw(sheet)
    bounds=np.array([-130.,-25.,-130.]),np.array([130.,235.,130.])
    for idx,(raw,state,label) in enumerate(((old,old_sample,'R13'),(new,new_sample,'R14'))):
        x0=idx*260
        ink.text((x0+9,7),label+'  Grounded bomb',fill='white')
        m=np.array(unpack_matrix(bytes.fromhex(state['native_matrix']))).reshape(4,4).T
        norm=np.array(state['normal'])
        def transform(xyz):
            world=np.array(xyz) @ m[:3,:3].T + m[:3,3] - state['floor']
            return np.column_stack((world[:,0]*norm[1]-world[:,1]*norm[0],world @ norm,world[:,2]))
        tris,_=geometry(raw,MF.chain(raw,0x40),bomb_wick.END)
        cooked=[]
        for points,*appearance in tris:
            # PV accepts glTF linear vertex colors and recovers native sRGB at raster time.
            normals,rgba=appearance[5]
            colors=rgba.copy()
            colors[:,:3]=np.where(rgba[:,:3]<=.04045,rgba[:,:3]/12.92,((rgba[:,:3]+.055)/1.055)**2.4)
            appearance[5]=normals,colors
            cooked.append((transform(points),*appearance))
        measured=axes(raw,old)
        for size,left,top,guides in ((250,5,25,False),(155,5,305,True),(58,184,340,False)):
            img=draw_mesh(cooked,0.,size,bounds)
            ground=round(235/260*(size-16)+8)
            pen=ImageDraw.Draw(img)
            pen.rectangle((0,ground,size,size),fill=(68,77,71))
            pen.line((0,ground,size,ground),fill=(180,199,165))
            if guides:
                def screen(xyz):
                    p=transform(xyz)
                    return [(round(8+(x+130)*(size-16)/260),round(8+(235-y)*(size-16)/260)) for x,y,_ in p]
                pen.line(screen(measured['equator']),fill=(87,204,245),width=2)
                pen.line(screen([[0,0,0],measured['poles'][1]]),fill=(153,221,136),width=2)
                pen.line(screen(measured['stem_ends']),fill=(255,213,86),width=2)
            sheet.paste(img,(x0+left,top))
        ink.text((x0+7,282),'Equator / pole / wick',fill='white')
        ink.text((x0+169,318),'25 px body',fill='white')
    sheet.save(output)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for arg in ('baseline','capture','output'):
        parser.add_argument('--'+arg,type=Path,required=True)
    a=parser.parse_args()
    old,old_sample,baseline=bomb_wick.capture(a.baseline,'R13')
    new,new_sample,candidate=bomb_wick.capture(a.capture,'R14')
    expected,meta=stage(old)
    if new!=expected or prior(new)!=old:
        raise ValueError('R14 compiled item differs from its authored whole-prop roll')
    measured=axes(new,old)
    if not (19<measured['shell_axis_degrees']<21 and measured['wick_normal_error_degrees']<1
            and abs(measured['equator_degrees']+20)<1):
        raise ValueError('The compiled shaft is not radial to the tilted equatorial band')
    forms=release_forms(a.capture)
    if not 60<new_sample['floor_section_width']<70 or not 63<new_sample['floor_section_depth']<72:
        raise ValueError('Compiled physical shell lacks its broad grounded footprint')
    from scripts.bomberman.runtime.preview_hero_fireball_v2 import MF,geometry
    from scripts.bomberman.verify_bomb_floor import footprint
    from scripts.skellington.probe_entry_placement import unpack_matrix
    import numpy as np
    def support(raw,sample,rolled):
        triangles,_=geometry(raw,MF.chain(raw,0x40),bomb_wick.END)
        matrix=np.array(unpack_matrix(bytes.fromhex(sample['native_matrix']))).reshape(4,4).T
        return footprint(triangles,matrix,sample,rolled=rolled)
    prior_support=support(old,old_sample,False)
    candidate_support=support(new,new_sample,True)
    if (not 0.85<candidate_support['floor_section_width']/prior_support['floor_section_width']<1.05
            or not .9<candidate_support['floor_section_depth']/prior_support['floor_section_depth']<1.05):
        raise ValueError('The R14 contact section is too small relative to the actual R13 control')
    blast_keys=('draw_offset','shape','damage_radius','effective_scale','visible_max_radius')
    blasts=[]
    for label,path in (('R13',a.baseline),('R14',a.capture)):
        receipt=json.loads((path.parent/'bomb-floor/floor.json').read_bytes())
        blast=receipt[label]['observations']['blast']
        blasts.append({k:blast[k] for k in blast_keys})
    if blasts[0]!=blasts[1] or blasts[1]['damage_radius']!=275 or blasts[1]['effective_scale']!=1.25:
        raise ValueError('The R14 native explosion rendering or damaging radius changed')
    a.output.mkdir(parents=True,exist_ok=False)
    img='tilt-profile.png'
    preview(old,new,old_sample,new_sample,a.output/img)
    result=dict(passed=True,baseline=baseline,candidate=candidate,authored=meta,
                baseline_axes=axes(old,old),candidate_axes=measured,release_forms=forms,preview=img,
                baseline_support=prior_support,candidate_support=candidate_support,
                matching_native_first_blast=blasts[1],all_6_packed_blast_phases_byte_identical=True,
                native_settled_support={k:new_sample[k] for k in ('floor','normal','lowest_triangle_distance',
                    'shell_surface_samples','samples_touching_or_below_floor','floor_intersection_points',
                    'floor_section_width','floor_section_depth')},
                limits='Native grounded plane and draw matrix; controlled ground/air release with GC node-allocation service simulated; CPU rendering.')
    (a.output/'tilt.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    main()
