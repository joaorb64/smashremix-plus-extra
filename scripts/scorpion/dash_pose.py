"""One original finite in-place elbow/palm, with native carrier kept external."""
import bpy
from mathutils import Matrix,Vector
from scripts.scorpion.pose import apply_pose
from scripts.scorpion.author_attacks import scalar


def pose(posing,tick):
    rig=posing.rig;weight=scalar(tick,[(0,0),(5,1),(13,1),(40,0)]);hit=scalar(tick,[(0,0),(5,0),(8,1),(13,1),(40,0)])
    apply_pose(rig,posing.idle)
    if weight<1e-10:return
    # Pelvis moves vertically only; actual inherited TransN Z is not baked
    # here. It remains the original independent40tick root script in native.
    pelvis=rig.pose.bones['pelvis'];pelvis.matrix=Matrix.Translation((0,0,-.025*weight))@pelvis.matrix;bpy.context.view_layer.update()
    spine=rig.pose.bones['spine'];origin=spine.head.copy();rotation=Matrix.Rotation(.08*hit,4,'X')@Matrix.Rotation(.07*hit,4,'Z')
    spine.matrix=Matrix.Translation(origin)@rotation@Matrix.Translation(-origin)@spine.matrix;spine.location=(0,0,0);bpy.context.view_layer.update()
    for side,sign in (('L',1),('R',-1)):
        gather=Vector((sign*.26,.045,1.34));strike=Vector((-.16,-.54,1.42))if side=='R'else Vector((.25,-.13,1.35))
        target=posing.hands[side].lerp(gather,weight).lerp(strike,hit);posing.limb(side,target)
    for side in 'LR':posing.limb(side,posing.feet[side],foot=True)
    bpy.context.view_layer.update()
