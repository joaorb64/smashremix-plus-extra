"""Apply the supplied-reference design to a frozen, owned Cú scene.

Original authored topology and baked palette shading, not a downloaded model.
Run Blender through heavy_resource.py. Write an ignored candidate; never install
from this authoring script. All existing Actions, rig and functional props must
remain byte/structurally exact. Native exporter remains the acceptance gate.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.cu_chulainn.geometry import Geometry
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.blitz_humanoid.export_animation import export_action,_curves
from scripts.cu_chulainn.signature_data import SLOTS

PALETTE = {
    'skin': (.84, .60, .40), 'green': (.075, .29, .18),
    'gold': (.76, .53, .22), 'leather': (.24, .135, .085),
    'iron': (.44, .49, .51), 'hair': (.80, .56, .23),
    'blue': (.055, .29, .63), 'charcoal': (.115, .13, .14),
    'linen': (.56, .54, .47), 'eye': (.035, .045, .05),
    'white': (.85, .83, .73), 'lip': (.46, .245, .15),
    'leather_wrap': (.36, .215, .13),
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def action_curve_state(action):
    return repr([(curve.data_path,curve.array_index,
        [(tuple(k.co),tuple(k.handle_left),tuple(k.handle_right),k.interpolation) for k in curve.keyframe_points])
        for curve in _curves(action)])


def snapshot(obj):
    return dict(vertices=[list(v.co) for v in obj.data.vertices],
                faces=[(list(p.vertices), p.material_index) for p in obj.data.polygons],
                weights=[[(obj.vertex_groups[g.group].name, g.weight) for g in v.groups]
                         for v in obj.data.vertices],
                materials=[(m.name, list(m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value))
                           for m in obj.data.materials])


class Sculpt(Geometry):
    def __init__(self):
        super().__init__()
        self.materials = []
        self.indices = {}

    def mat(self, kind, shade=0):
        key = (kind, shade)
        if key not in self.indices:
            base = PALETTE[kind]
            factor = (0.69, .82, .94, 1.045, 1.13)[shade + 2]
            color = tuple(min(.98, c * factor) for c in base) + (1,)
            material = bpy.data.materials.new('CuDesign_' + kind + '_' + str(shade))
            material.use_nodes = True
            surface = material.node_tree.nodes['Principled BSDF']
            surface.inputs['Base Color'].default_value = color
            surface.inputs['Roughness'].default_value = .88
            material.diffuse_color = color
            self.indices[key] = len(self.materials)
            self.materials.append(material)
        return self.indices[key]

    def surface(self, owner, points, faces, kind, baked=True, bias=0):
        points = [Vector(p) for p in points]
        light = Vector((-.4, -.65, .65)).normalized()
        for face in faces:
            a, b, c = [points[i] for i in face]
            normal = (b-a).cross(c-a)
            if normal.length < 1e-10:
                continue
            normal.normalize()
            value = normal.dot(light)
            level = max(-2, min(2, round(value*2) + bias)) if baked else bias
            self.add(owner, [a, b, c], [(0, 1, 2)], self.mat(kind, level))

    def loft(self, owner, rows, kind, sides=12, cap=True):
        """Horizontal cross sections: center, width, depth, front sculpt."""
        points = []
        for center, width, depth, sculpt in rows:
            center = Vector(center)
            for i in range(sides):
                theta = 2*math.pi*i/sides
                x, y = math.cos(theta), math.sin(theta)
                # Broad paired pectoral/rib planes; no glued-on chest spheres.
                relief = sculpt * math.sin(math.pi*abs(x)) * max(0, -y)
                points.append(center + Vector((x*width, y*depth-relief, 0)))
        faces = []
        for row in range(len(rows)-1):
            for i in range(sides):
                a=row*sides+i; b=row*sides+(i+1)%sides
                faces.extend(((a,b,b+sides),(a,b+sides,a+sides)))
        if cap:
            points.extend((Vector(rows[0][0]), Vector(rows[-1][0])))
            for i in range(sides):
                faces.extend(((len(points)-2,(i+1)%sides,i),
                    (len(points)-1,(len(rows)-1)*sides+i,(len(rows)-1)*sides+(i+1)%sides)))
        self.surface(owner, points, faces, kind)

    def tube(self, owner, a, b, profile, kind, sides=10, flatten=1):
        a, b = Vector(a), Vector(b)
        rotation = (b-a).to_track_quat('Z', 'Y')
        points=[]
        for t, radius in profile:
            for i in range(sides):
                theta=2*math.pi*i/sides
                points.append(a.lerp(b,t) + rotation@Vector((radius*math.cos(theta),radius*math.sin(theta)*flatten,0)))
        faces=[]
        for row in range(len(profile)-1):
            for i in range(sides):
                n=(i+1)%sides; a0=row*sides+i; b0=row*sides+n
                faces.extend(((a0,b0,b0+sides),(a0,b0+sides,a0+sides)))
        points.extend((a.lerp(b,profile[0][0]),a.lerp(b,profile[-1][0])))
        for i in range(sides):
            n=(i+1)%sides
            faces.extend(((len(points)-2,n,i),(len(points)-1,(len(profile)-1)*sides+i,(len(profile)-1)*sides+n)))
        self.surface(owner,points,faces,kind)

    def ribbon(self, owner, centers, widths, kind, plane='front', bias=0, divisions=1, across=1):
        centers=[Vector(p) for p in centers]
        widths=[widths]*len(centers) if isinstance(widths,(float,int)) else widths
        if divisions>1:
            dense=[];dense_width=[]
            for i in range(len(centers)-1):
                for n in range(divisions):
                    t=n/divisions;dense.append(centers[i].lerp(centers[i+1],t));dense_width.append(widths[i]*(1-t)+widths[i+1]*t)
            centers=dense+[centers[-1]];widths=dense_width+[widths[-1]]
        points=[]
        for i,p in enumerate(centers):
            direction=centers[min(i+1,len(centers)-1)]-centers[max(0,i-1)]
            normal=Vector((0,-1,0)) if plane=='front' else Vector((0,0,1))
            perpendicular=direction.cross(normal).normalized()
            width=widths[i]
            points.extend(p+perpendicular*width*(n/across-.5) for n in range(across+1))
        faces=[]
        for i in range(len(centers)-1):
            for n in range(across):
                a=(across+1)*i+n;b=a+across+1;faces.extend(((a,b,b+1),(a,b+1,a+1)))
        self.surface(owner,points,faces,kind,baked=False,bias=bias)

    def medallion(self, owner, center, radius, kind='gold', sides=12):
        c=Vector(center); points=[c+Vector((0,-.009,0))]
        points.extend(c+Vector((radius*math.cos(2*math.pi*i/sides),0,radius*math.sin(2*math.pi*i/sides))) for i in range(sides))
        self.surface(owner,points,[(0,i+1,(i+1)%sides+1) for i in range(sides)],kind)

    def spiral(self, owner, center, radius, kind, turns=1.4, width=.009, phase=0, count=22):
        c=Vector(center);line=[]
        for i in range(count):
            t=i/(count-1);theta=phase+t*turns*2*math.pi;r=radius*(1-.87*t)
            line.append(c+Vector((math.cos(theta)*r,0,math.sin(theta)*r)))
        self.ribbon(owner,line,width,kind)

    def project_front(self, start, surface_end, offset=.006):
        """Conform an overlay to the actual earlier triangles in X/Z space."""
        surface=[]
        for face in self.faces[:surface_end]:
            a,b,c=[Vector(self.vertices[i]) for i in face]
            if (b-a).cross(c-a).y>=-1e-9:continue
            denominator=(b.z-c.z)*(a.x-c.x)+(c.x-b.x)*(a.z-c.z)
            if abs(denominator)>1e-12:surface.append((a,b,c,denominator))
        for i in range(start,len(self.vertices)):
            p=Vector(self.vertices[i]);hits=[]
            for a,b,c,denominator in surface:
                u=((b.z-c.z)*(p.x-c.x)+(c.x-b.x)*(p.z-c.z))/denominator
                v=((c.z-a.z)*(p.x-c.x)+(a.x-c.x)*(p.z-c.z))/denominator
                w=1-u-v
                if min(u,v,w)>=-1e-5:hits.append(a.y*u+b.y*v+c.y*w)
            if hits:p.y=min(hits)-offset;self.vertices[i]=tuple(p)


def torso(g,p):
    pelvis=p['pelvis']; x,y,z=pelvis
    g.loft('spine', [((x,y+.018,z-.10),.144,.10,0),
        ((x,y+.012,z+.005),.157,.112,.010),
        ((x,y+.028,z+.085),.203,.125,.010),
        ((x,y+.038,z+.165),.248,.143,.024),
        ((x,y+.058,z+.235),.245,.116,.008),
        ((x,y+.065,z+.292),.107,.073,0)], 'skin')
    # Pelvic skin is hidden beneath a shaped wrap, rather than a blocky waist.
    g.loft('pelvis', [((x,y+.025,z-.225),.171,.112,0),
        ((x,y+.01,z-.12),.185,.127,0),((x,y+.008,z-.015),.15,.106,0)],'skin')
    g.tube('neck',p['neck']-Vector((0,0,.012)),p['head']+Vector((0,0,.052)),[(0,.071),(.45,.057),(1,.064)],'skin',sides=10,flatten=.9)
    # Low-relief anatomical lines and a restrained central sternum plane.
    skin_end=len(g.faces);g.skin_front_end=skin_end;overlay_start=len(g.vertices)
    g.ribbon('spine',[(0,-.107,z+.22),(0,-.115,z+.14),(0,-.11,z+.08)], [.007,.005,.003],'skin',bias=-2)
    for sign in (-1,1):
        g.ribbon('spine',[(sign*.17,-.107,z+.135),(sign*.10,-.123,z+.115),(sign*.025,-.117,z+.13)],.007,'skin',bias=-2)
        for dz,width in ((.065,.063),(.015,.054)):
            g.ribbon('spine',[(sign*.015,-.112,z+dz),(sign*width,-.113,z+dz-.012)],.005,'skin',bias=-1)
    # Paint lies on the front contour; its polygon ribbon is rigid with torso.
    g.spiral('spine',(-.112,-.135,z+.187),.073,'blue',width=.014,turns=1.3,count=26,phase=.2)
    g.ribbon('spine',[(-.248,-.029,z+.22),(-.216,-.086,z+.247),(-.16,-.11,z+.265)],.025,'blue')
    g.project_front(overlay_start,skin_end)


def costume(g,p):
    z=p['pelvis'].z
    # Diagonal sash follows the actual torso depth from left shoulder to hip.
    sash_start=len(g.vertices)
    sash=[(.19,-.035,z+.29),(.145,-.102,z+.215),(.05,-.132,z+.105),(-.055,-.125,z+.025),(-.125,-.116,z-.042)]
    g.ribbon('spine',sash,[.115,.110,.105,.10,.085],'green',divisions=4,across=4)
    g.project_front(sash_start,g.skin_front_end,offset=.008)
    trim_start=len(g.vertices)
    for sign in (-1,1):
        g.ribbon('spine',[(x+sign*.034,y-.003,a-sign*.022) for x,y,a in sash],.008,'gold',divisions=4)
    g.project_front(trim_start,g.skin_front_end,offset=.012)
    knot_start=len(g.vertices)
    for i in range(6):
        t=(i+.5)/6;a=Vector(sash[0]).lerp(Vector(sash[-1]),t)
        a.y=-.142 if .2<t<.85 else a.y-.009
        g.ribbon('spine',[a+Vector((-.012,-.002,-.016)),a+Vector((.014,-.002,0)),a+Vector((-.005,-.002,.018))],.004,'gold')
    g.project_front(knot_start,g.skin_front_end,offset=.016)
    brooch_start=len(g.vertices);g.medallion('spine',(.179,-.092,z+.235),.044)
    g.project_front(brooch_start,g.skin_front_end,offset=.020)
    knot_start=len(g.vertices);g.spiral('spine',(.179,-.105,z+.235),.027,'leather',width=.004,count=16)
    g.project_front(knot_start,g.skin_front_end,offset=.024)
    # Layered skirt is a continuous radial garment with an irregular hem.
    rows=[]
    for level,width,depth in ((0,.176,.129),(-.13,.204,.152),(-.285,.232,.165)):
        rows.append(((0,.012,z+level),width,depth,0))
    start=len(g.vertices);g.loft('pelvis',rows,'linen',sides=12)
    # Green overlapping curved panels, edge trims and fold shadows.
    for side in (-1,1):
        points=[(side*.017,-.137,z-.025),(side*.183,-.102,z-.045),
            (side*.226,-.112,z-.27),(side*.095,-.17,z-.315),
            (side*.055,-.161,z-.20),(side*.12,-.172,z-.13)]
        g.surface('pelvis',points,[(0,1,5),(1,2,5),(2,3,5),(3,4,5),(4,0,5)],'green')
        g.ribbon('pelvis',[Vector(points[i])+Vector((0,-.005,0)) for i in (0,4,3,2)],.009,'gold')
        g.ribbon('pelvis',[(side*.108,-.177,z-.09),(side*.14,-.179,z-.19),(side*.137,-.172,z-.26)],[.010,.016,.003],'green',bias=-2)
    # Belt uses a fitted ring; metal studs and central knot buckle read at scale.
    g.loft('pelvis',[((0,0,z-.056),.185,.144,0),((0,0,z+.004),.176,.139,0)],'leather')
    g.medallion('pelvis',(0,-.155,z-.025),.038)
    g.spiral('pelvis',(0,-.169,z-.025),.024,'leather',width=.004,count=15)
    for x in (-.13,-.075,.075,.13):g.medallion('pelvis',(x,-.15,z-.025),.008,sides=6)
    # Small shaped back drape stays above thighs, bound to the chest.
    points=[(.09,.117,z+.29),(.27,.12,z+.24),(.29,.16,z+.05),(.22,.20,z-.12),(.05,.17,z-.07),(.14,.17,z+.14)]
    g.surface('spine',points,[(0,5,1),(1,5,2),(2,5,3),(3,5,4),(4,5,0)],'charcoal')
    # Shoulder cap follows shoulder crown; asymmetry is intentionally limited.
    a=p['upper_arm.L'];g.loft('upper_arm.L',[(a+Vector((.014,0,-.052)),.116,.115,0),
        (a+Vector((.005,0,-.008)),.129,.123,0),(a+Vector((-.005,0,.040)),.107,.105,0),
        (a+Vector((-.025,0,.073)),.044,.059,0)],'gold',sides=10)
    g.ribbon('upper_arm.L',[(a.x-.095,a.y-.07,a.z-.027),(a.x,a.y-.125,a.z-.035),(a.x+.112,a.y-.065,a.z-.03)],.012,'gold',bias=2)
    g.spiral('upper_arm.L',(a.x,a.y-.124,a.z+.002),.037,'leather',width=.005,count=16)


def limbs(g,p):
    for side in ('L','R'):
        a,e,w,k,f=(p[n+'.'+side] for n in ('upper_arm','forearm','hand','shin','foot'))
        # Anatomical silhouettes have distinct deltoid, bicep, elbow and wrist.
        g.tube('upper_arm.'+side,a,e,[(-.09,.052),(.09,.103),(.25,.111),(.47,.099),(.70,.085),(1.04,.063)],'skin',flatten=.90)
        g.tube('forearm.'+side,e,w,[(-.045,.066),(.17,.079),(.42,.068),(.88,.047),(1.07,.047)],'skin',flatten=.92)
        v=(w-e).normalized()
        g.tube('forearm.'+side,e,w,[(.39,.070),(.68,.062),(.91,.057)],'leather',sides=8)
        for t in (.43,.66,.89):
            g.tube('forearm.'+side,e,w,[(t-.025,.074-(t-.43)*.031),(t+.025,.074-(t-.43)*.031)],'gold' if t==.43 else 'leather_wrap',sides=8)
        # Tapered palm and a separate tucked thumb, with two knuckle seams.
        g.tube('hand.'+side,w,w+v*.115,[(-.12,.047),(.32,.055),(.88,.046),(1,.029)],'skin',sides=8,flatten=.65)
        sign=1 if side=='L' else -1
        thumb=w+Vector((-sign*.047,-.012,-.033))
        g.tube('hand.'+side,thumb,thumb+Vector((0,-.012,-.065)),[(0,.026),(1,.019)],'skin',sides=6)
        thigh=p['thigh.'+side]
        g.tube('thigh.'+side,thigh,k,[(0,.104),(.24,.116),(.63,.098),(.9,.074),(1.05,.069)],'skin',sides=10,flatten=.93)
        g.tube('shin.'+side,k,f,[(-.04,.073),(.25,.083),(.62,.068),(1,.052)],'leather',sides=8)
        # Greaves are actual shaped plates with a raised medial ridge.
        axis=f-k
        pts=[]
        for t,width,front in ((-.035,.020,-.078),(.08,.079,-.091),(.23,.084,-.094),(.66,.060,-.077),(.83,.022,-.063)):
            c=k+axis*t
            pts.extend((c+Vector((-width,front+.018,0)),c+Vector((0,front-.020,0)),c+Vector((width,front+.018,0))))
        faces=[]
        for row in range(4):
            a0=row*3
            faces.extend(((a0,a0+3,a0+4),(a0,a0+4,a0+1),(a0+1,a0+4,a0+5),(a0+1,a0+5,a0+2)))
        g.surface('shin.'+side,pts,faces,'iron')
        g.ribbon('shin.'+side,[Vector(pts[i])+Vector((0,-.005,0)) for i in (1,4,7,10,13)], [.006,.013,.014,.010,.005],'gold')
        for edge in (0,2):
            g.ribbon('shin.'+side,[Vector(pts[i+edge])+Vector((0,-.004,0)) for i in (0,3,6,9,12)],.008,'iron',bias=2)
        for t in (.07,.77,.91):
            c=k.lerp(f,t);g.tube('shin.'+side,c-Vector((0,0,.012)),c+Vector((0,0,.012)),[(0,.083 if t<.2 else .060),(1,.083 if t<.2 else .060)],'iron' if t<.8 else 'leather',sides=8)
        # Sole plane matches the original feet, keeping mounted deck contact.
        center=f+Vector((0,-.065,0));g.loft('foot.'+side,[
            (center+Vector((0,0,-.055)),.074,.13,0),
            (center+Vector((0,-.003,-.035)),.080,.135,0),
            (center+Vector((0,0,.018)),.073,.12,0),
            (center+Vector((0,.055,.075)),.053,.065,0)],'leather',sides=8)
        for dz in (.025,.062):
            g.ribbon('foot.'+side,[f+Vector((-.055,-.022,dz)),f+Vector((0,-.037,dz-.007)),f+Vector((.055,-.022,dz))],.011,'leather_wrap')


def face_and_hair(g,p):
    head=p['head']+Vector((0,0,.105));x,y,z=head
    # Jaw, cheekbones, temples and cranium are one authored head surface.
    g.loft('head',[(head+Vector((0,-.002,-.142)),.045,.055,0),
        (head+Vector((0,-.006,-.112)),.079,.071,0),
        (head+Vector((0,-.008,-.060)),.098,.087,0),
        (head+Vector((0,0,-.006)),.111,.099,0),
        (head+Vector((0,.004,.043)),.105,.098,0),
        (head+Vector((0,.009,.09)),.097,.085,0),
        (head+Vector((0,.012,.135)),.063,.055,0),
        (head+Vector((0,.014,.147)),.018,.02,0)],'skin',sides=12)
    for sign in (-1,1):
        # Compact ears, brow planes, ivory eye triangles and dark blue pupils.
        c=head+Vector((sign*.108,.008,-.025))
        g.loft('head',[(c+Vector((0,0,-.028)),.015,.012,0),(c,.024,.018,0),(c+Vector((0,0,.033)),.015,.014,0)],'skin',sides=6)
        eyex=sign*.044;eyez=z+.015
        eye=[(eyex-sign*.029,y-.093,eyez+.009),(eyex+sign*.028,y-.089,eyez+.004),(eyex+sign*.020,y-.099,eyez-.007),(eyex-sign*.022,y-.101,eyez-.008)]
        g.surface('head',eye,[(0,2,1),(0,3,2)],'eye',baked=False)
        g.ribbon('head',[(eyex-sign*.020,y-.104,eyez),(eyex+sign*.017,y-.102,eyez-.002)],.009,'white')
        g.ribbon('head',[(eyex,y-.108,eyez+.005),(eyex,y-.108,eyez-.008)],.009,'eye')
        g.ribbon('head',[(sign*.018,y-.105,z+.043),(sign*.05,y-.098,z+.052),(sign*.084,y-.081,z+.043)],[.010,.012,.005],'leather')
        # Cheek highlight and cheek-to-jaw plane.
        g.surface('head',[(sign*.062,y-.091,z-.015),(sign*.094,y-.064,z-.022),(sign*.070,y-.079,z-.065)],[(0,1,2)],'skin',baked=False,bias=1)
    # Sculpted bridge and nostril planes avoid a long pointed placeholder nose.
    nose=[(x-.015,y-.095,z+.028),(x+.015,y-.095,z+.028),(x-.019,y-.104,z-.039),(x+.019,y-.104,z-.039),(x,y-.125,z-.027),(x,y-.116,z+.009)]
    g.surface('head',nose,[(0,5,1),(0,2,4),(0,4,5),(1,5,4),(1,4,3),(2,3,4)],'skin')
    g.ribbon('head',[(x-.029,y-.098,z-.075),(x,y-.109,z-.078),(x+.029,y-.098,z-.075)], [.004,.006,.004],'lip')
    g.ribbon('head',[(x-.021,y-.099,z-.086),(x,y-.105,z-.088),(x+.020,y-.099,z-.086)],.005,'skin',bias=1)
    # Cobalt brow stripe is large enough to remain legible in native stock art.
    g.ribbon('head',[(-.099,y-.051,z+.068),(-.066,y-.086,z+.078),(0,y-.099,z+.073),(.068,y-.086,z+.078),(.10,y-.05,z+.067)],.025,'blue')
    g.ribbon('head',[(-.080,y-.083,z+.065),(-.090,y-.080,z+.020),(-.079,y-.091,z-.023)],[.017,.018,.010],'blue')
    # Hair shell and layered swept locks; each lock is a shaped tapered wedge.
    g.loft('head',[(head+Vector((0,.025,.065)),.111,.101,0),
        (head+Vector((0,.031,.112)),.113,.095,0),
        (head+Vector((0,.031,.145)),.081,.067,0),
        (head+Vector((0,.032,.157)),.025,.025,0)],'hair',sides=12)
    def lock(base,mid,tip,width,depth):
        base,mid,tip=Vector(base),Vector(mid),Vector(tip)
        tangent=(tip-base).normalized();right=tangent.cross(Vector((0,0,1))).normalized();up=right.cross(tangent).normalized()
        pts=[base-right*width,base+up*depth,base+right*width,base-up*depth*.55,
             mid-right*width*.7,mid+up*depth*.8,mid+right*width*.7,mid-up*depth*.4,tip]
        faces=[]
        for i in range(4):faces.extend(((i,(i+1)%4,(i+1)%4+4),(i,(i+1)%4+4,i+4),(i+4,(i+1)%4+4,8)))
        g.surface('head',pts,faces,'hair')
    for i in range(5):
        xx=-.078+i*.038
        lock(head+Vector((xx,-.068,.092+(.010 if i==2 else 0))),
             head+Vector((xx+.025,.02,.155-(i%2)*.01)),
             head+Vector((xx+.065,.18,.115-i*.008)),.031,.029)
    for sign in (-1,1):
        for i in range(3):
            lock(head+Vector((sign*.087,.012,.092-i*.04)),
                 head+Vector((sign*.115,.09,.072-i*.041)),
                 head+Vector((sign*.105,.205,.045-i*.06)),.029,.024)
        lock(head+Vector((sign*.09,-.006,.01)),head+Vector((sign*.110,.043,-.018)),head+Vector((sign*.102,.08,-.061)),.017,.018)
    lock(head+Vector((0,.092,.035)),head+Vector((0,.14,-.09)),head+Vector((-.018,.19,-.18)),.032,.027)


def shield_details(rig):
    obj=bpy.data.objects['CuChulainnVisualShield'];geo=Sculpt()
    # Retain every original shield vertex/face, weights and functional silhouette.
    center=sum((v.co for v in obj.data.vertices),Vector())/len(obj.data.vertices)
    # Existing authored center is offset from the left elbow, with front -Y.
    p=rig.data.bones['forearm.L'].head_local+Vector((.045,-.14,-.085))
    for i, original in enumerate(list(obj.data.materials)):
        mat=original.copy();obj.data.materials[i]=mat
        if original.name=='Bronze':mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(*PALETTE['gold'],1)
        if original.name=='GreenCloth':mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(*PALETTE['green'],1)
    for i in range(3):
        theta=i*2*math.pi/3
        c=p+Vector((.082*math.cos(theta),-.058,.082*math.sin(theta)))
        geo.spiral('forearm.L',c,.070,'gold',turns=1.25,width=.011,phase=theta,count=19)
    for i in range(8):
        theta=i*math.pi/4
        geo.medallion('forearm.L',p+Vector((.23*math.cos(theta),-.035,.23*math.sin(theta))),.010,sides=6)
    detail=geo.save('CuShieldDesignOverlay',rig,geo.materials,'original Celtic ornament from supplied-reference design')
    # Merge overlay into the required original object for strict scoped export.
    bpy.ops.object.select_all(action='DESELECT');obj.select_set(True);detail.select_set(True);bpy.context.view_layer.objects.active=obj;bpy.ops.object.join()
    return obj


def clean_native_details(obj,profile):
    """Remove only authored faces with zero area after integer packing.

    This edits the saved authoring topology, never changes the strict exporter.
    Thin ornamental inner turns can fall below one native integer unit.
    """
    conversion=Matrix(profile['authoring_to_runtime']).to_4x4()
    inverse={j['name']:w.inverted() for j,w in zip(profile['joints'],runtime_world_matrices(profile))}
    bad=[]
    for face in obj.data.polygons:
        owner=obj.vertex_groups[obj.data.vertices[face.vertices[0]].groups[0].group].name
        points=[Vector(tuple(round(v) for v in inverse[owner]@conversion@obj.data.vertices[i].co)) for i in face.vertices]
        if (points[1]-points[0]).cross(points[2]-points[0]).length_squared==0:bad.append(face.index)
    if len(bad)>.05*len(obj.data.polygons):raise ValueError('Excessive subpixel authored detail: '+obj.name)
    if bad:
        bm=bmesh.new();bm.from_mesh(obj.data);bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm,geom=[bm.faces[i] for i in bad],context='FACES_ONLY');bm.to_mesh(obj.data);bm.free();obj.data.update()
    return dict(object=obj.name,removed_zero_native_area_faces=len(bad),source_face_indices=bad,
        retained_triangles=len(obj.data.polygons),exporter_guard_unchanged=True)


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use shared heavy lease')
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--evidence-dir',type=Path,required=True)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);source=Path(bpy.data.filepath).resolve()
    if args.output.exists() or source==args.output.resolve():raise ValueError('Fresh candidate required')
    args.evidence_dir.mkdir(parents=True,exist_ok=True)
    scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];profile=load_profile(ROOT/'extra_characters/CuChulainn/profile.json')
    actions={name:sha(export_action(profile,rig,bpy.data.actions[name],loop=name.endswith(('IDLE','FALL_SPECIAL')))[0])
        for name in ['CUCHULAINN_IDLE',*['CUCHULAINN_'+s for s in SLOTS]] if name in bpy.data.actions}
    markers={name:[(m.name,m.frame) for m in bpy.data.actions[name].pose_markers] for name in actions}
    other={o.name:snapshot(o) for o in scene.objects if o.type=='MESH' and o.name not in ('CuChulainnOriginalWarrior','CuChulainnVisualShield')}
    bones={b.name:[list(row) for row in b.matrix_local] for b in rig.data.bones}
    # Other armatures and source prop Actions are untouched; retain their
    # datablock identities in addition to exact actor binary checks.
    prop_actions={a.name:action_curve_state(a)
        for a in bpy.data.actions if not a.name.startswith('CUCHULAINN_')}
    rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    scene.frame_set(0)
    inverse=Matrix(profile['authoring_to_runtime']).to_4x4().inverted()
    positions={j['name']:inverse@w.translation for j,w in zip(profile['joints'],runtime_world_matrices(profile))}
    original=bpy.data.objects['CuChulainnOriginalWarrior'];old_triangles=len(original.data.polygons)
    bpy.data.objects.remove(original,do_unlink=True)
    g=Sculpt();torso(g,positions);costume(g,positions);limbs(g,positions);face_and_hair(g,positions)
    body=g.save('CuChulainnOriginalWarrior',rig,g.materials,'original authored supplied-reference redesign, November26 2026')
    body['visual_design']='blond cobalt-painted emerald-bronze Irish warrior; original topology, not a game rip'
    # Shared old source materials intentionally remain exact for functional props.
    shield=shield_details(rig)
    packed_cleanup=[clean_native_details(obj,profile) for obj in (body,shield)]
    if bones!={b.name:[list(row) for row in b.matrix_local] for b in rig.data.bones}:raise ValueError('Visual pass changed rig')
    for name,state in other.items():
        if snapshot(bpy.data.objects[name])!=state:raise ValueError('Visual pass changed functional prop: '+name)
    for name,digest in actions.items():
        if sha(export_action(profile,rig,bpy.data.actions[name],loop=name.endswith(('IDLE','FALL_SPECIAL')))[0])!=digest:
            raise ValueError('Visual pass changed Action bytes: '+name)
        if markers[name]!=[(m.name,m.frame) for m in bpy.data.actions[name].pose_markers]:
            raise ValueError('Visual pass changed Action markers: '+name)
    if prop_actions!={a.name:action_curve_state(a)
        for a in bpy.data.actions if not a.name.startswith('CUCHULAINN_')}:
        raise ValueError('Visual pass changed retained prop-source Actions')
    report=dict(source=str(source),source_sha256=sha(source.read_bytes()),old_body_triangles=old_triangles,
        new_body_triangles=len(body.data.polygons),shield_triangles=len(bpy.data.objects['CuChulainnVisualShield'].data.polygons),
        rig_exact=True,functional_props_exact=list(other),action_sha256=actions,action_markers=markers,
        functional_prop_sha256={name:sha(json.dumps(state,sort_keys=True).encode()) for name,state in other.items()},
        rest_rig_sha256=sha(json.dumps(bones,sort_keys=True).encode()),
        profile_sha256=sha((ROOT/'extra_characters/CuChulainn/profile.json').read_bytes()),
        authored_subpixel_cleanup=packed_cleanup,
        retained_prop_action_sha256={name:sha(value.encode()) for name,value in prop_actions.items()},
        design='design-sheet.png from supplied photos; generated concept, original authored mesh',
        preview_pending=True,installed=False)
    scene['cu_visual_redesign']=json.dumps(report)
    # Intentionally record the NEW base, while the previous base remains in the
    # report. Export must compare against this scene-derived exact hash.
    if 'cu_original_model_sha256' in scene:
        report['prior_base_model_sha256']=scene['cu_original_model_sha256']
        from scripts.cu_chulainn.export_signatures import owned_triangles
        from scripts.blitz_humanoid.model import build_model
        from scripts.blitz_humanoid.profile import read_donor
        _,native_main,native_model=read_donor(ROOT/'smashremix/roms/original.z64')
        _,base,stats=build_model(profile,native_main,native_model,owned_triangles(profile,rig,
            ('CuChulainnOriginalWarrior','CuChulainnVisualSpear','CuChulainnVisualShield')))
        scene['cu_original_model_sha256']=sha(base)
        report.update(redesigned_base_model_sha256=sha(base),base_model_bytes=len(base),base_triangles=stats['triangles'])
    scene['cu_visual_redesign']=json.dumps(report)
    rig.animation_data.action=bpy.data.actions['CUCHULAINN_IDLE']
    if rig.animation_data.action.slots:rig.animation_data.action_slot=rig.animation_data.action.slots[0]
    for obj in scene.objects:
        if obj.get('cu_native_prop'):obj.hide_render=True
    scene.frame_set(0);scene.frame_start=0;scene.frame_end=60
    bpy.context.preferences.filepaths.save_version=0;args.output.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    if sha(source.read_bytes())!=report['source_sha256']:raise ValueError('Input scene changed')
    report['output']=str(args.output.resolve());report['output_sha256']=sha(args.output.read_bytes())
    (args.evidence_dir/'authoring.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report))


if __name__=='__main__':main()
