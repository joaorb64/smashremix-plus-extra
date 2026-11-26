"""Second visual study: natural anatomy, soft waist cloth and leather boots.

Replaces only the authored human body from the installed first visual scene.
Rig, all actor/source-prop Actions and every separate prop remain exact.
Native corner colors are authored, saved and exported as real RGBA bytes.
"""
import argparse
from collections import defaultdict
import json
import math
import os
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.cu_chulainn.refine_visuals import Sculpt,PALETTE,sha,snapshot,action_curve_state,clean_native_details
from scripts.cu_chulainn.native_shading import ATTRIBUTE,build_model
from scripts.cu_chulainn.export_signatures import owned_triangles
from scripts.blitz_humanoid.profile import load_profile,read_donor
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.blitz_humanoid.export_animation import export_action
from scripts.cu_chulainn.signature_data import SLOTS

PALETTE.update(skin=(.78,.555,.37),linen=(.54,.52,.465),leather=(.255,.145,.085),
    leather_wrap=(.34,.215,.13),hair=(.75,.535,.235),iris=(.22,.37,.36),lip=(.49,.29,.20))


class Rounded(Sculpt):
    def surface(self,owner,points,faces,kind,baked=True,bias=0):
        # Broad five-band face colors are deliberately absent. The saved
        # corner attribute below supplies continuous native vertex shading.
        for face in faces:
            a,b,c=[Vector(points[i]) for i in face]
            if (b-a).cross(c-a).length_squared<1e-18:continue
            self.add(owner,[a,b,c],[(0,1,2)],self.mat(kind,bias if not baked else 0))

    def contour(self,owner,a,b,rows,kind,sides=10,bow=.0,cap=True):
        a,b=Vector(a),Vector(b);axis=(b-a).normalized();front=Vector((0,-1,0))
        right=front.cross(axis).normalized();front=axis.cross(right).normalized()
        points=[]
        for t,width,depth in rows:
            center=a.lerp(b,t)+front*bow*math.sin(math.pi*max(0,min(1,t)))
            for i in range(sides):
                theta=2*math.pi*i/sides
                fold=1+.038*math.sin(5*theta+.4*t)*math.sin(math.pi*max(0,min(1,t))) if kind=='linen' else 1
                points.append(center+right*(width*math.cos(theta)*fold)+front*(depth*math.sin(theta)*fold))
        faces=[]
        for row in range(len(rows)-1):
            for i in range(sides):
                j=(i+1)%sides;k=row*sides
                faces.extend(((k+i,k+j,k+j+sides),(k+i,k+j+sides,k+i+sides)))
        if cap:
            points.extend((a.lerp(b,rows[0][0]),a.lerp(b,rows[-1][0])))
            for i in range(sides):
                j=(i+1)%sides
                faces.extend(((len(points)-2,j,i),(len(points)-1,(len(rows)-1)*sides+i,(len(rows)-1)*sides+j)))
        self.surface(owner,points,faces,kind)


def body_core(g,p):
    z=p['pelvis'].z
    g.loft('spine',[((0,.018,z-.095),.145,.104,0),((0,.020,z-.015),.153,.108,.004),
        ((0,.025,z+.060),.182,.119,.008),((0,.032,z+.130),.218,.132,.016),
        ((0,.041,z+.184),.240,.133,.017),((0,.058,z+.235),.252,.112,.009),
        ((0,.063,z+.268),.247,.097,.004),((0,.067,z+.285),.147,.078,0),
        ((0,.070,z+.299),.070,.060,0)],'skin',sides=12)
    g.contour('neck',p['neck']-Vector((0,0,.02)),p['head']+Vector((0,0,.035)),
        [(0,.065,.061),(.4,.054,.054),(1,.059,.058)],'skin',sides=10)
    g.skin_front_end=len(g.faces);start=len(g.vertices)
    g.spiral('spine',(-.105,-.135,z+.185),.067,'blue',width=.012,turns=1.3,count=24,phase=.2)
    g.ribbon('spine',[(-.227,-.025,z+.229),(-.201,-.083,z+.247),(-.155,-.103,z+.258)],.020,'blue')
    g.project_front(start,g.skin_front_end,offset=.005)
    # A soft trouser yoke replaces the naked pelvic capsule and rigid miniskirt.
    g.loft('pelvis',[((0,.025,z-.235),.169,.111,0),((0,.014,z-.13),.183,.126,0),
        ((0,.012,z-.040),.163,.114,0)],'linen',sides=12)


def clothing(g,p):
    z=p['pelvis'].z
    sash=[(.175,-.025,z+.275),(.137,-.101,z+.205),(.045,-.13,z+.10),(-.052,-.12,z+.022),(-.121,-.108,z-.047)]
    start=len(g.vertices);g.ribbon('spine',sash,[.087,.091,.087,.081,.070],'green',divisions=4,across=4)
    g.project_front(start,g.skin_front_end,.010)
    start=len(g.vertices)
    for sign in (-1,1):g.ribbon('spine',[(x+sign*.027,y-.002,a-sign*.018) for x,y,a in sash],.005,'gold',divisions=4)
    g.project_front(start,g.skin_front_end,.014)
    start=len(g.vertices);g.medallion('spine',(.148,-.10,z+.213),.029)
    g.project_front(start,g.skin_front_end,.017)
    start=len(g.vertices);g.spiral('spine',(.148,-.108,z+.213),.017,'leather',width=.0038,count=13)
    g.project_front(start,g.skin_front_end,.022)
    # One continuous curved waist wrap, swept down over the left hip. No pair
    # of flat square apron panels, stiff gold hems, or flared uniform skirt.
    sides=24;points=[]
    for row in range(3):
        for i in range(sides):
            theta=2*math.pi*i/sides;fold=math.sin(5*theta+.6)
            width=(.171,.187,.196)[row]+(.0,.004,.009)[row]*fold
            depth=(.122,.136,.145)[row]+(.0,.003,.007)[row]*fold
            hem=-.105-.17*max(0,math.cos(theta))-.035*max(0,-math.sin(theta))*max(0,math.cos(theta))
            height=(-.054,-.112,hem)[row]
            points.append(Vector((width*math.cos(theta),.012+depth*math.sin(theta),z+height)))
    faces=[]
    for row in range(2):
        for i in range(sides):
            a=row*sides+i;b=row*sides+(i+1)%sides;faces.extend(((a,a+sides,b+sides),(a,b+sides,b)))
    g.surface('pelvis',points,faces,'green')
    # A narrower brown belt and modest buckle keep the waist from reading as
    # a soldier's cylindrical waist drum.
    g.loft('pelvis',[((0,.012,z-.050),.179,.131,0),((0,.012,z-.015),.174,.128,0)],'leather',sides=16)
    g.medallion('pelvis',(-.018,-.127,z-.032),.025)
    g.spiral('pelvis',(-.018,-.139,z-.032),.015,'leather',width=.0038,count=12)
    # The sash brooch carries the bronze accent; the hard shoulder cap is
    # removed so the anatomical shoulder/clavicle owns the silhouette.
    points=[(.095,.116,z+.263),(.24,.12,z+.225),(.251,.16,z+.055),(.18,.17,z-.04),(.075,.144,z-.006),(.15,.155,z+.14)]
    g.surface('spine',points,[(0,5,1),(1,5,2),(2,5,3),(3,5,4),(4,5,0)],'charcoal')


def arms_and_legs(g,p):
    for side,sign in (('L',1),('R',-1)):
        a,e,w,k,f=(p[n+'.'+side] for n in ('upper_arm','forearm','hand','shin','foot'))
        g.contour('upper_arm.'+side,a,e,[(-.11,.032,.034),(-.01,.061,.060),(.16,.080,.077),
            (.36,.074,.073),(.58,.067,.068),(.81,.051,.057),(1.045,.048,.050)],'skin',bow=.008)
        g.contour('forearm.'+side,e,w,[(-.06,.048,.050),(.11,.055,.057),(.29,.057,.060),
            (.54,.049,.052),(.80,.038,.042),(1.045,.035,.036)],'skin',bow=.007,cap=False)
        g.contour('forearm.'+side,e,w,[(.54,.055,.058),(.70,.048,.054),(.92,.042,.045)],'leather',sides=10,bow=.007,cap=False)
        for t in (.62,.84):g.contour('forearm.'+side,e,w,[(t-.018,.053-(t-.62)*.035,.059-(t-.62)*.035),
            (t+.018,.053-(t-.62)*.035,.059-(t-.62)*.035)],'leather_wrap',sides=10,bow=.007,cap=False)
        direction=(w-e).normalized()
        g.contour('hand.'+side,w,w+direction*.090,[(-.13,.037,.029),(.20,.044,.029),
            (.62,.044,.032),(.91,.035,.028),(1.04,.021,.019)],'skin',sides=8)
        thumb=w+Vector((-sign*.035,-.009,-.020))
        g.contour('hand.'+side,thumb,thumb+Vector((-sign*.006,-.012,-.054)),[(0,.018,.018),(.45,.021,.02),(1,.013,.014)],'skin',sides=6)
        thigh=p['thigh.'+side]
        g.contour('thigh.'+side,thigh,k,[(-.06,.097,.093),(.19,.121,.114),
            (.51,.112,.109),(.78,.094,.091),(1.04,.077,.074)],'linen',sides=12,bow=.005)
        g.ellipsoid('shin.'+side,k+Vector((0,-.003,-.005)),(.069,.067,.071),g.mat('linen'),sides=10,rings=4)
        g.contour('shin.'+side,k,f,[(.19,.062,.062),(.30,.070,.068),(.40,.070,.068)],'skin',sides=10,cap=False)
        g.contour('shin.'+side,k,f,[(-.06,.078,.075),(.10,.076,.074),(.235,.071,.070)],'linen',sides=12)
        # Mid-calf leather shaft, ankle folds and a rolled cuff. The tall iron
        # plates are removed completely; these are visibly boots in profile.
        g.contour('shin.'+side,k,f,[(.35,.075,.073),(.41,.077,.074),(.48,.069,.067),
            (.65,.062,.060),(.80,.055,.054),(.90,.057,.056),(1.02,.048,.052)],'leather',sides=12,cap=False)
        g.contour('shin.'+side,k,f,[(.335,.076,.074),(.355,.080,.078),(.40,.080,.078),(.425,.073,.071)],'leather_wrap',sides=12,cap=False)
        for t in (.91,):g.contour('shin.'+side,k,f,[(t-.02,.060 if t<.8 else .057,.059 if t<.8 else .057),
            (t+.02,.060 if t<.8 else .057,.059 if t<.8 else .057)],'leather_wrap',sides=12,cap=False)
        center=f+Vector((0,-.063,0))
        g.loft('foot.'+side,[(center+Vector((0,-.003,-.055)),.069,.127,0),
            (center+Vector((0,-.003,-.040)),.074,.132,0),
            (center+Vector((0,-.014,-.008)),.071,.125,0),
            (center+Vector((0,.006,.038)),.060,.104,0),
            (center+Vector((0,.057,.090)),.048,.060,0)],'leather',sides=12)


def head(g,p):
    h=p['head']+Vector((0,0,.100));x,y,z=h
    g.loft('head',[(h+Vector((0,.002,-.132)),.035,.045,0),
        (h+Vector((0,-.005,-.112)),.061,.062,0),(h+Vector((0,-.006,-.077)),.078,.079,0),
        (h+Vector((0,-.002,-.031)),.093,.088,0),(h+Vector((0,.002,.014)),.101,.094,0),
        (h+Vector((0,.008,.062)),.099,.091,0),(h+Vector((0,.015,.108)),.084,.075,0),
        (h+Vector((0,.021,.137)),.053,.049,0),(h+Vector((0,.022,.149)),.020,.02,0)],'skin',sides=14)
    skin_end=len(g.faces)
    for sign in (-1,1):
        c=h+Vector((sign*.099,.013,-.028))
        g.loft('head',[(c+Vector((0,0,-.025)),.012,.011,0),(c,.020,.016,0),
            (c+Vector((0,0,.028)),.013,.011,0)],'skin',sides=8)
        ex=sign*.038;ez=z+.014;start=len(g.vertices)
        eye=[(ex-sign*.022,y-.102,ez),(ex-sign*.010,y-.102,ez+.007),
            (ex+sign*.010,y-.102,ez+.006),(ex+sign*.022,y-.102,ez-.002),
            (ex+sign*.009,y-.102,ez-.008),(ex-sign*.010,y-.102,ez-.007)]
        g.surface('head',eye,[(0,1,5),(1,2,5),(2,4,5),(2,3,4)],'white',baked=False)
        g.project_front(start,skin_end,.005)
        start=len(g.vertices);g.ribbon('head',[(ex,y-.11,ez+.006),(ex,y-.11,ez-.007)],.008,'iris')
        g.project_front(start,skin_end,.008)
        start=len(g.vertices);g.ribbon('head',[(ex,y-.11,ez+.005),(ex,y-.11,ez-.007)],.005,'eye')
        g.project_front(start,skin_end,.010)
        start=len(g.vertices);g.ribbon('head',[(ex-sign*.022,y-.10,ez+.001),(ex-sign*.010,y-.10,ez+.008),
            (ex+sign*.012,y-.10,ez+.007),(ex+sign*.022,y-.10,ez-.001)],.0038,'leather')
        g.ribbon('head',[(sign*.018,y-.10,z+.041),(sign*.047,y-.095,z+.048),(sign*.077,y-.076,z+.040)],[.006,.009,.003],'leather')
        g.project_front(start,skin_end,.008)
    nose=[(x-.012,y-.092,z+.024),(x+.012,y-.092,z+.024),(x-.016,y-.097,z-.033),
        (x+.016,y-.097,z-.033),(x,y-.119,z-.022),(x,y-.110,z+.005)]
    g.surface('head',nose,[(0,5,1),(0,2,4),(0,4,5),(1,5,4),(1,4,3),(2,3,4)],'skin')
    start=len(g.vertices);g.ribbon('head',[(-.026,y-.10,z-.063),(0,y-.108,z-.065),(.025,y-.099,z-.063)], [.0035,.0045,.003],'lip')
    g.project_front(start,skin_end,.005)
    start=len(g.vertices);g.ribbon('head',[(-.090,y-.05,z+.064),(-.061,y-.08,z+.073),(0,y-.095,z+.068),
        (.063,y-.08,z+.073),(.092,y-.05,z+.064)],.018,'blue',divisions=2)
    g.ribbon('head',[(-.078,y-.08,z+.062),(-.085,y-.079,z+.018),(-.072,y-.085,z-.019)],[.014,.014,.008],'blue')
    g.project_front(start,skin_end,.006)
    g.loft('head',[(h+Vector((0,.028,.057)),.102,.102,0),(h+Vector((0,.030,.108)),.108,.115,0),
        (h+Vector((0,.035,.140)),.082,.090,0),(h+Vector((0,.030,.162)),.037,.055,0),
        (h+Vector((0,.035,.170)),.010,.020,0)],'hair',sides=16)
    def lock(base,mid,tip,width,depth):
        centers=[Vector(base),Vector(mid),Vector(tip)];points=[];sides=6
        tangent=(centers[-1]-centers[0]).normalized();up=Vector((1,0,0)).cross(tangent).normalized();right=tangent.cross(up).normalized()
        for center,w,d in zip(centers,(width,width*.8,.004),(depth,depth*.9,.004)):
            for i in range(sides):
                theta=2*math.pi*i/sides;points.append(center+right*(w*math.cos(theta))+up*(d*math.sin(theta)))
        faces=[]
        for row in range(2):
            for i in range(sides):
                a=row*sides+i;b=row*sides+(i+1)%sides;faces.extend(((a,b,b+sides),(a,b+sides,a+sides)))
        points.extend((centers[0],centers[-1]))
        for i in range(sides):faces.extend(((18,(i+1)%sides,i),(19,12+i,12+(i+1)%sides)))
        g.surface('head',points,faces,'hair')
    for xx,width,height,shift in ((-.058,.055,.163,.040),(.036,.048,.144,.020)):
        lock(h+Vector((xx,-.067,.090)),h+Vector((xx+shift,.020,height)),
            h+Vector((xx+.047,.185,.100)),width,.024)
    for sign in (-1,1):
        for i in range(2):lock(h+Vector((sign*.087,.018,.065-i*.048)),h+Vector((sign*.105,.095,.035-i*.05)),
            h+Vector((sign*.095,.185,-.025-i*.065)),.026,.022)
    lock(h+Vector((0,.09,.028)),h+Vector((0,.14,-.075)),h+Vector((-.014,.185,-.142)),.028,.021)


def corner_shading(obj,profile):
    mesh=obj.data;attribute=mesh.color_attributes.new(name=ATTRIBUTE,type='FLOAT_COLOR',domain='CORNER')
    # Shared positional/material normals make the same native packed vertex
    # receive exactly one color, while material borders stay crisp.
    normals=defaultdict(Vector);light=Vector((-.35,-.65,.68)).normalized()
    conversion=Matrix(profile['authoring_to_runtime']).to_4x4()
    inverse={j['name']:world.inverted() for j,world in zip(profile['joints'],runtime_world_matrices(profile))}
    def key(vertex,material):
        owner=obj.vertex_groups[vertex.groups[0].group].name
        point=tuple(round(v) for v in inverse[owner]@conversion@vertex.co)
        color=mesh.materials[material].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value
        return (owner,point,tuple(round(v*255) for v in color))
    for face in mesh.polygons:
        a,b,c=[mesh.vertices[i].co for i in face.vertices];normal=(b-a).cross(c-a)
        owner=obj.vertex_groups[mesh.vertices[face.vertices[0]].groups[0].group].name
        if owner.startswith(('upper_arm.','forearm.','hand.')):
            axis=bpy.data.objects['HumanoidRig'].data.bones[owner].matrix_local.to_3x3()@Vector((0,1,0))
            if abs(normal.normalized().dot(axis.normalized()))>.97:continue
        for i in face.vertices:normals[key(mesh.vertices[i],face.material_index)]+=normal
    for face in mesh.polygons:
        material=mesh.materials[face.material_index];base=material.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value
        flat=any('_'+kind+'_' in material.name for kind in ('blue','white','eye','iris','lip'))
        for loop_index in face.loop_indices:
            vertex=mesh.vertices[mesh.loops[loop_index].vertex_index];normal=normals[key(vertex,face.material_index)].normalized()
            intensity=1 if flat else .87+.20*max(-.7,normal.dot(light))
            # A restrained hue lift on skin highlights avoids carved flat bands.
            color=tuple(round(min(.99,max(0,v*intensity))*255)/255 for v in base[:3])+(1,)
            attribute.data[loop_index].color=color
    for material in mesh.materials:
        nodes=material.node_tree.nodes;node=nodes.new('ShaderNodeVertexColor');node.layer_name=ATTRIBUTE
        material.node_tree.links.new(node.outputs['Color'],nodes['Principled BSDF'].inputs['Base Color'])
    obj['cu_native_vertex_colors']=True
    return dict(attribute=ATTRIBUTE,corners=len(attribute.data),native_interpolated=True,added_studio_lighting=False)


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use shared lease')
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);ap.add_argument('--evidence-dir',type=Path,required=True)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);source=Path(bpy.data.filepath).resolve()
    if args.output.exists() or args.output.resolve()==source:raise ValueError('Fresh ignored candidate required')
    scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];profile=load_profile(ROOT/'extra_characters/CuChulainn/profile.json')
    previous=json.loads(scene['cu_visual_redesign']);source_sha=sha(source.read_bytes())
    other={o.name:snapshot(o) for o in scene.objects if o.type=='MESH' and o.name!='CuChulainnOriginalWarrior'}
    rig.animation_data.action=None
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    scene.frame_set(0)
    inverse=Matrix(profile['authoring_to_runtime']).to_4x4().inverted()
    positions={j['name']:inverse@w.translation for j,w in zip(profile['joints'],runtime_world_matrices(profile))}
    bpy.data.objects.remove(bpy.data.objects['CuChulainnOriginalWarrior'],do_unlink=True)
    g=Rounded();body_core(g,positions);clothing(g,positions);arms_and_legs(g,positions);head(g,positions)
    body=g.save('CuChulainnOriginalWarrior',rig,g.materials,'original authored anatomy/cloth/boot refinement from user feedback')
    cleanup=clean_native_details(body,profile);shade=corner_shading(body,profile)
    for name,state in other.items():
        if snapshot(bpy.data.objects[name])!=state:raise ValueError('Anatomy pass changed separate prop: '+name)
    record=dict(previous);record.update(revision=2,revision_source_sha256=source_sha,
        revision_feedback='nutcracker silhouette, weird arms, stiff skirt, blockiness, boots like shin guards',
        changed='rounded anatomy/head/hands; loose grey trousers and asymmetrical green wrap; mid-calf leather boots; native interpolated colors',
        previous_visual_base_sha256=previous['redesigned_base_model_sha256'],
        new_body_triangles=len(body.data.polygons),authored_subpixel_cleanup=[cleanup],native_shading=shade,
        functional_prop_sha256={name:sha(json.dumps(state,sort_keys=True).encode()) for name,state in other.items()},
        functional_props_exact=list(other),preview_pending=True,installed=False)
    _,donor_main,donor_model=read_donor(ROOT/'smashremix/roms/original.z64')
    _,base,stats=build_model(profile,donor_main,donor_model,owned_triangles(profile,rig,
        ('CuChulainnOriginalWarrior','CuChulainnVisualSpear','CuChulainnVisualShield')))
    record.update(redesigned_base_model_sha256=sha(base),base_model_bytes=len(base),base_triangles=stats['triangles'])
    scene['cu_original_model_sha256']=sha(base);scene['cu_visual_redesign']=json.dumps(record)
    from scripts.cu_chulainn.validate_visual_revision import validate
    validate(profile,rig,base)
    rig.animation_data.action=bpy.data.actions['CUCHULAINN_IDLE'];rig.animation_data.action_slot=rig.animation_data.action.slots[0]
    scene.frame_set(0);bpy.context.preferences.filepaths.save_version=0
    args.output.parent.mkdir(parents=True,exist_ok=True);args.evidence_dir.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    if sha(source.read_bytes())!=source_sha:raise ValueError('Source was changed')
    record.update(output=str(args.output.resolve()),output_sha256=sha(args.output.read_bytes()))
    (args.evidence_dir/'authoring.json').write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps(dict(output=record['output'],body_triangles=record['new_body_triangles'],base_bytes=record['base_model_bytes'],
        native_corner_colors=shade,source_unchanged=True,props_actions_rig_exact=True)))


if __name__=='__main__':main()
