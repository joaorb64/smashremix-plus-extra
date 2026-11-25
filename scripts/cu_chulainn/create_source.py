"""One-time original Irish-warrior scene with visual spear/shield, not a rip.

The appearance is a reversible interpretation of the user's mythological
fighter. Neither a SMITE asset nor a Fate/anime adaptation is used. The
weapons are visible native-rig attachments, not implemented combat mechanics.
"""
import argparse
import json
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Vector

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.rig import create_rig,runtime_world_matrices
from scripts.cu_chulainn.geometry import Geometry

PACKAGE=ROOT/'extra_characters/CuChulainn'
COLORS=[('Skin',(.66,.42,.28,1)),('GreenCloth',(.035,.22,.10,1)),
        ('Leather',(.12,.065,.025,1)),('Bronze',(.58,.34,.095,1)),
        ('CopperHair',(.36,.075,.025,1)),('Iron',(.56,.61,.62,1)),
        ('DarkEyes',(.012,.023,.035,1)),('Wood',(.23,.10,.035,1))]


def make_materials():
    materials=[]
    for name,color in COLORS:
        material=bpy.data.materials.new(name);material.use_nodes=True
        surface=material.node_tree.nodes['Principled BSDF']
        surface.inputs['Base Color'].default_value=color;surface.inputs['Roughness'].default_value=.9
        materials.append(material)
    return materials


def author(profile,rig):
    inverse=Matrix(profile['authoring_to_runtime']).to_4x4().inverted()
    positions={joint['name']:inverse@world.translation for joint,world in
               zip(profile['joints'],runtime_world_matrices(profile))}
    materials=make_materials();body=Geometry()
    pelvis,neck=positions['pelvis'],positions['neck']
    chest=(pelvis+neck)/2+Vector((0,.01,.015))
    body.ellipsoid('spine',chest,(.235,.14,.235),1)
    body.ellipsoid('pelvis',pelvis+Vector((0,0,-.105)),(.19,.125,.17),1)
    # Simple cloth skirt panels, leather belt, and a bronze buckle.
    for side in (-1,1):
        body.box('pelvis',pelvis+Vector((side*.08,-.12,-.225)),(.075,.021,.115),1)
        body.box('pelvis',pelvis+Vector((side*.08,.12,-.225)),(.075,.021,.115),1)
    body.box('pelvis',pelvis+Vector((0,-.002,-.062)),(.202,.142,.035),2)
    body.box('pelvis',pelvis+Vector((0,-.148,-.062)),(.035,.011,.032),3)
    body.limb('neck',positions['neck'],positions['head'],.069,.065,0)
    body.box('neck',positions['neck']+Vector((0,-.06,.022)),(.07,.018,.018),3)
    head=positions['head']+Vector((0,0,.105))
    body.ellipsoid('head',head,(.116,.105,.161),0)
    # Copper hair with a short tied tail is an original appearance choice.
    body.ellipsoid('head',head+Vector((0,.018,.088)),(.124,.107,.097),4)
    body.limb('head',head+Vector((0,.103,.075)),head+Vector((0,.17,-.19)),.052,.022,4)
    body.box('head',head+Vector((0,.144,-.06)),(.035,.026,.014),2)
    for side in (-1,1):
        body.ellipsoid('head',head+Vector((side*.115,-.005,.005)),(.025,.025,.04),0,sides=6,rings=2)
        body.box('head',head+Vector((side*.042,-.100,.030)),(.024,.011,.010),6)
        body.box('head',head+Vector((side*.043,-.096,.052)),(.029,.012,.010),4)
    nose=head+Vector((0,-.106,.003))
    body.add('head',[nose+Vector((-.014,0,.031)),nose+Vector((.014,0,.031)),
                    nose+Vector((.014,0,-.012)),nose+Vector((-.014,0,-.012)),
                    nose+Vector((0,-.032,-.001))],[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],0)
    body.box('head',head+Vector((0,-.100,-.055)),(.032,.009,.006),2)
    for side in ('L','R'):
        p=lambda name:positions[name+'.'+side]
        body.limb('upper_arm.'+side,p('upper_arm'),p('forearm'),.087,.065,0)
        body.ellipsoid('upper_arm.'+side,p('upper_arm'),(.105,.105,.105),0)
        body.limb('forearm.'+side,p('forearm'),p('hand'),.065,.047,0)
        direction=(p('hand')-p('forearm')).normalized()
        body.limb('forearm.'+side,p('hand')-direction*.16,p('hand')-direction*.035,.066,.055,2)
        body.limb('forearm.'+side,p('hand')-direction*.165,p('hand')-direction*.145,.071,.069,3)
        body.ellipsoid('hand.'+side,p('hand')+direction*.025,(.058,.052,.068),0)
        body.limb('thigh.'+side,p('thigh'),p('shin'),.093,.070,0)
        body.limb('shin.'+side,p('shin'),p('foot'),.072,.052,0)
        body.limb('shin.'+side,p('shin')+Vector((0,-.018,-.12)),
                  p('foot')+Vector((0,-.018,.06)),.076,.058,2)
        body.ellipsoid('foot.'+side,p('foot')+Vector((0,-.065,.005)),(.074,.13,.060),2)
    body.ellipsoid('upper_arm.R',positions['upper_arm.R']+Vector((0,-.015,.025)),(.119,.119,.075),3)
    body_obj=body.save('CuChulainnOriginalWarrior',rig,materials,'original Irish-warrior approximation')

    spear=Geometry();grip=positions['hand.R']+Vector((0,-.018,0));owner='hand.R'
    spear.limb(owner,grip+Vector((0,0,-.72)),grip+Vector((0,0,1.18)),.014,.014,7,sides=6)
    spear.limb(owner,grip+Vector((0,0,1.10)),grip+Vector((0,0,1.18)),.024,.019,3,sides=6)
    spear.limb(owner,grip+Vector((0,0,-.75)),grip+Vector((0,0,-.69)),.020,.020,5,sides=6)
    blade=grip+Vector((0,0,1.24))
    spear.add(owner,[blade+Vector((0,0,.15)),blade+Vector((.056,0,0)),
                     blade+Vector((0,0,-.12)),blade+Vector((-.056,0,0)),
                     blade+Vector((0,-.018,0)),blade+Vector((0,.018,0))],
              [(0,1,4),(1,2,4),(2,3,4),(3,0,4),(1,0,5),(2,1,5),(3,2,5),(0,3,5)],5)
    spear_obj=spear.save('CuChulainnVisualSpear',rig,materials,'original visual spear; custom attacks pending')
    spear_obj['visual_prop']='spear';spear_obj['owner_joint']='hand.R'

    shield=Geometry();owner='forearm.L'
    center=positions['forearm.L']+Vector((.045,-.14,-.085))
    shield.disc(owner,center,.248,.035,3)
    shield.disc(owner,center+Vector((0,-.032,0)),.213,.028,1)
    shield.ellipsoid(owner,center+Vector((0,-.075,0)),(.059,.038,.059),3,sides=8,rings=2)
    shield_obj=shield.save('CuChulainnVisualShield',rig,materials,'original visual shield; sweep/reflection pending')
    shield_obj['visual_prop']='shield';shield_obj['owner_joint']='forearm.L'
    return [body_obj,spear_obj,shield_obj]


def idle(rig):
    rig.animation_data_create();action=bpy.data.actions.new('CUCHULAINN_IDLE');action.use_fake_user=True
    rig.animation_data.action=action
    for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
    for frame,height in ((0,0),(30,.006),(60,0)):
        rig.pose.bones['pelvis'].location=(0,0,height)
        rig.pose.bones['pelvis'].keyframe_insert('location',frame=frame)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,default=PACKAGE/'cu_chulainn.blend')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    if args.output.exists():raise FileExistsError('Preserve authored source; write a fresh candidate')
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
    profile=load_profile(PACKAGE/'profile.json');rig=create_rig(profile)
    meshes=author(profile,rig);idle(rig)
    scene=bpy.context.scene;scene.render.fps=60;scene.frame_end=60;scene.frame_set(0)
    scene['character']='Cu Chulainn';scene['source_status']='original Irish-warrior interpretation'
    scene['pending_mechanics']='Gae Bulg and other weapon attacks; Down B mounted chariot'
    provenance=json.loads((PACKAGE/'source-provenance.json').read_text())
    text=bpy.data.texts.new('Cu Chulainn source provenance');text.write(json.dumps(provenance,indent=2))
    bpy.context.preferences.filepaths.save_version=0;args.output.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
    print(json.dumps(dict(source=str(args.output),source_kind='original Irish-warrior approximation',
        triangles=sum(len(obj.data.polygons) for obj in meshes),rig_joints=len(rig.data.bones),
        visual_props=['spear','shield'],signature_spear_chariot='pending')))


if __name__=='__main__':main()
