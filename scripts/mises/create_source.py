"""Author an original older suited Mises interpretation from a photo reference.

No photograph is mapped onto the face and no scan/game mesh is used. Source
authoring runs once; routine exports preserve the canonical editable scene.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import create_rig,runtime_world_matrices
from scripts.mises.geometry import Geometry
from scripts.mises.nose import nose_geometry

PACKAGE=ROOT/'extra_characters/Mises'
COLORS=[('Skin',(.65,.48,.36,1)),('DarkSuit',(.025,.032,.045,1)),
        ('Lapels',(.055,.065,.082,1)),('WhiteShirt',(.83,.84,.79,1)),
        ('DarkTieShoes',(.009,.012,.018,1)),('LightHair',(.55,.56,.52,1)),
        ('FaceLines',(.29,.19,.14,1)),('BookCover',(.20,.025,.035,1)),
        ('BookPages',(.70,.66,.52,1)),('Eye',(.032,.037,.04,1))]


def make_materials():
    materials=[]
    for name,color in COLORS:
        material=bpy.data.materials.new(name);material.use_nodes=True
        surface=material.node_tree.nodes['Principled BSDF']
        surface.inputs['Base Color'].default_value=color;surface.inputs['Roughness'].default_value=.9
        materials.append(material)
    return materials


def front_face(geometry,owner,points,material):
    """A flat original clothing panel facing the body's -Y front."""
    normal=(Vector(points[1])-Vector(points[0])).cross(Vector(points[2])-Vector(points[0]))
    triangles=[(0,i,i+1) for i in range(1,len(points)-1)]
    if normal.y>0:triangles=[(c,b,a) for a,b,c in triangles]
    geometry.add(owner,points,triangles,material)


def author(profile,rig):
    inverse=Matrix(profile['authoring_to_runtime']).to_4x4().inverted()
    positions={joint['name']:inverse@world.translation for joint,world in
               zip(profile['joints'],runtime_world_matrices(profile))}
    materials=make_materials();body=Geometry()
    pelvis,neck=positions['pelvis'],positions['neck']
    chest=(pelvis+neck)/2+Vector((0,.01,.012))
    body.ellipsoid('spine',chest,(.225,.135,.205),1)
    body.ellipsoid('pelvis',pelvis+Vector((0,.005,-.105)),(.18,.12,.15),1)
    body.box('pelvis',pelvis+Vector((0,.005,-.04)),(.191,.132,.105),1)
    body.limb('neck',positions['neck'],positions['head'],.066,.061,0)
    body.limb('neck',positions['neck']+Vector((0,0,-.008)),
              positions['neck']+Vector((0,0,.038)),.075,.072,3)
    # Original shirt, separate pointed collar, lapels and a dark tie.
    z=neck.z
    front_face(body,'spine',[(-.042,-.126,z-.245),(.042,-.126,z-.245),
                             (.081,-.126,z+.025),(-.081,-.126,z+.025)],3)
    for sign in (-1,1):
        front_face(body,'spine',[(sign*.137,-.14,z+.022),(sign*.174,-.14,z-.151),
                                 (0,-.14,z-.232)],2)
        front_face(body,'neck',[(sign*.075,-.151,z+.026),(sign*.007,-.151,z+.006),
                                (sign*.050,-.151,z-.054)],3)
    front_face(body,'spine',[(0,-.156,z-.195),(.025,-.156,z-.145),
                             (.016,-.156,z-.035),(-.016,-.156,z-.035),(-.025,-.156,z-.145)],4)
    body.box('spine',(0,-.160,z-.025),(.023,.010,.020),4)
    for dz in (-.205,-.265):body.ellipsoid('spine',Vector((.025,-.13,z+dz)),(.009,.009,.009),4,sides=6,rings=2)

    head=positions['head']+Vector((0,0,.105))
    body.ellipsoid('head',head,(.115,.105,.170),0,sides=10,rings=6)
    # Original side/back hair leaves the forehead receded rather than painting
    # the side-profile reference onto a front face.
    body.ellipsoid('head',head+Vector((0,.062,.112)),(.108,.069,.088),5,sides=10,rings=4)
    for sign in (-1,1):
        body.ellipsoid('head',head+Vector((sign*.100,.030,.074)),(.031,.073,.094),5,sides=8,rings=4)
        body.ellipsoid('head',head+Vector((sign*.112,.004,-.010)),(.024,.025,.043),0,sides=6,rings=2)
        body.box('head',head+Vector((sign*.042,-.100,.035)),(.022,.009,.006),9)
        body.box('head',head+Vector((sign*.043,-.094,.055)),(.028,.011,.007),5)
    nose_points,nose_faces=nose_geometry(head)
    body.add('head',nose_points,nose_faces,0)
    body.box('head',head+Vector((0,-.100,-.065)),(.035,.009,.005),6)
    body.ellipsoid('head',head+Vector((0,-.032,-.115)),(.074,.067,.043),0,sides=8,rings=2)

    for side in ('L','R'):
        p=lambda name:positions[name+'.'+side]
        body.limb('upper_arm.'+side,p('upper_arm'),p('forearm'),.084,.061,1)
        body.ellipsoid('upper_arm.'+side,p('upper_arm'),(.093,.093,.075),1)
        body.limb('forearm.'+side,p('forearm'),p('hand'),.062,.046,1)
        direction=(p('hand')-p('forearm')).normalized()
        body.limb('forearm.'+side,p('hand')-direction*.037,p('hand')+direction*.006,.049,.048,3)
        body.ellipsoid('hand.'+side,p('hand')+direction*.032,(.053,.049,.068),0)
        body.limb('thigh.'+side,p('thigh'),p('shin'),.083,.061,1)
        body.limb('shin.'+side,p('shin'),p('foot'),.062,.047,1)
        body.ellipsoid('foot.'+side,p('foot')+Vector((0,-.075,.005)),(.070,.14,.060),4)
    body_obj=body.save('MisesOriginalSuitedFigure',rig,materials,'original portrait-referenced suited figure')

    # A plain closed book is a reversible original identity choice, not an
    # artifact from the reference photograph or an implemented attack.
    book=Geometry();owner='hand.L';center=positions[owner]+Vector((.035,-.03,.030))
    book.box(owner,center,(.091,.021,.124),8)
    for sign in (-1,1):book.box(owner,center+Vector((0,sign*.028,0)),(.102,.008,.137),7)
    book.box(owner,center+Vector((-.096,0,0)),(.008,.028,.137),7)
    book_obj=book.save('MisesVisualBook',rig,materials,'original plain visual book; combat design pending')
    book_obj['visual_prop']='book';book_obj['owner_joint']='hand.L'
    return [body_obj,book_obj]


def idle(rig):
    rig.animation_data_create();action=bpy.data.actions.new('MISES_IDLE');action.use_fake_user=True
    rig.animation_data.action=action
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    for frame,height in ((0,0),(30,.004),(60,0)):
        rig.pose.bones['pelvis'].location=(0,0,height)
        rig.pose.bones['pelvis'].keyframe_insert('location',frame=frame)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,default=PACKAGE/'mises.blend')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.output.exists():raise FileExistsError('Preserve authored source; write a fresh candidate')
    provenance=json.loads((PACKAGE/'source-provenance.json').read_text())
    reference=ROOT/'artifacts/mises/source/memoir-favorite-portrait.gif'
    if reference.exists() and hashlib.sha256(reference.read_bytes()).hexdigest()!=provenance['reference']['sha256']:
        raise ValueError('Local historical portrait differs from the recorded reference')
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    profile=load_profile(PACKAGE/'profile.json');rig=create_rig(profile)
    meshes=author(profile,rig);idle(rig)
    scene=bpy.context.scene;scene.render.fps=60;scene.frame_end=60;scene.frame_set(0)
    scene['character']='Ludwig von Mises';scene['source_status']='original portrait-referenced suited figure'
    scene['custom_moves']='pending original design; native compatibility baseline'
    text=bpy.data.texts.new('Mises source provenance');text.write(json.dumps(provenance,indent=2))
    bpy.context.preferences.filepaths.save_version=0;args.output.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    print(json.dumps(dict(source=str(args.output),source_kind='original portrait-referenced suited figure',
        triangles=sum(len(obj.data.polygons) for obj in meshes),rig_joints=len(rig.data.bones),
        visual_props=['book'],custom_moves='pending')))


if __name__=='__main__':main()
