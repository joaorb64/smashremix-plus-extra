"""Original source-derived Idle/grounded Walk defaults; no donor motion.

Neutral matrices/limb lengths are Dragonite's measured native32 fit. Source
27 reference, all24 owners and the native helper5/14/27 contract stay separate.
"""
import math
import numpy as np

CLIPS={'IDLE':dict(action='DRAGONITE_IDLE_V1',duration=96,loop=True),
       'WALK':dict(action='DRAGONITE_WALK_V1',duration=48,loop=True)}
HELPER_CARRIER_IDS={5,14,27}
DEFAULT_SIZE=2.5
STRIDE=24.
LIFT=8.


def rotation(axis,angle):
    axis=np.asarray(axis,float);axis/=np.linalg.norm(axis)
    x,y,z=axis;c,s=math.cos(angle),math.sin(angle);v=1-c
    return np.asarray([[x*x*v+c,x*y*v-z*s,x*z*v+y*s],
                       [y*x*v+z*s,y*y*v+c,y*z*v-x*s],
                       [z*x*v-y*s,z*y*v+x*s,z*z*v+c]])


def align(reference,direction):
    """Aim the actual own positive-X leg frame, retaining its source roll."""
    source=reference[:3,0]/np.linalg.norm(reference[:3,0]);target=np.asarray(direction,float);target/=np.linalg.norm(target)
    cross=np.cross(source,target);norm=np.linalg.norm(cross);dot=float(np.clip(source@target,-1.,1.))
    if norm<1e-10:
        if dot<0:raise ValueError('Own leg would require an unsupported180-degree reversal')
        return reference[:3,:3].copy()
    return rotation(cross/norm,math.atan2(norm,dot))@reference[:3,:3]


def matrix(values):
    x,y,z=values['rx'],values['ry'],values['rz'];cx,cy,cz=math.cos(x),math.cos(y),math.cos(z);ix,iy,iz=math.sin(x),math.sin(y),math.sin(z)
    out=np.eye(4);out[:3,:3]=np.asarray([[cz*cy,cz*iy*ix-iz*cx,cz*iy*cx+iz*ix],
                                     [iz*cy,iz*iy*ix+cz*cx,iz*iy*cx-cz*ix],[-iy,cy*ix,cy*cx]])@np.diag([values[k]for k in('sx','sy','sz')])
    out[:3,3]=[values[k]for k in('tx','ty','tz')];return out


def traversal(fit,flags=0):
    """Use the existing native setup/hidden traversal;32 is not pointer count."""
    import shieldpose as SP
    rows=fit['joints'];depth=[]
    for row in rows:depth.append(0 if row['parent']is None else depth[row['parent']]+1)
    attrs=fit['native_joint_attributes']
    data=dict(setup=[[r['engine_id'],depth[r['index']]]for r in rows if(attrs['setup'][r['index']//32]>>(31-r['index']%32))&1],
              hidden=[[r[0],r[1],r[3]]for r in attrs['hidden']])
    kids=SP.tree_from_data(data,flags);order=SP.walk(kids,kids[0][0])
    if flags==0 and len(order)!=30:raise ValueError('Actual own native32 ordinary traversal must contain30 entries')
    return [g-4 for g in order]


def foot_path(slot,tick,side):
    if slot=='IDLE':return dict(forward=0.,lift=0.,stance=True,phase=0.)
    phase=(tick/CLIPS[slot]['duration']+(0. if side=='L'else .5))%1.
    if phase<.5:return dict(forward=STRIDE/2-2*STRIDE*phase,lift=0.,stance=True,phase=phase)
    u=2*phase-1;smooth=u*u*u*(10+u*(-15+6*u))
    return dict(forward=-STRIDE/2+STRIDE*smooth,lift=LIFT*math.sin(math.pi*u)**2,stance=False,phase=phase)


def desired(fit,slot,tick):
    """Own native-world target matrices; all rotations use Dragonite pivots."""
    duration=CLIPS[slot]['duration'];t=2*math.pi*(tick%duration)/duration
    original=[np.asarray(r['bind_world_native'],float)for r in fit['joints']]
    local=[matrix(r['bind_local_values'])for r in fit['joints']];world=[]
    owners=fit['source_owner_to_runtime'];angle={}
    angle[owners['BustN']]=((1,0,0),.012*math.sin(t))
    for side,sign in(('L',1),('R',-1)):
        # Relax the supplied outstretched neutral arms around their own pivots.
        # Source finger geometry remains open; these are not closed fists.
        angle[owners[side+'ShoulderJ']]=((0,0,1),-sign*(.68+.025*math.sin(t+(0 if side=='L'else math.pi))))
        angle[owners[side+'ArmJ']]=((0,1,0),-sign*(.18+.018*math.sin(t)))
        angle[owners[side+'FeelerA1']]=((0,0,1),sign*.022*math.sin(t+.4))
        angle[owners[side+'FeelerC1']]=((1,0,0),sign*.012*math.sin(t-.3))
    angle[owners['Tail1']]=((0,1,0),.018*math.sin(t-.4))
    angle[owners['Tail2']]=((0,1,0),.024*math.sin(t-.8))
    for row in fit['joints']:
        index,parent=row['index'],row['parent'];w=local[index].copy()if parent is None else world[parent]@local[index]
        if index==owners['RotN'] and slot=='WALK':w[0,3]+=.8*math.sin(2*t)
        if index in angle:
            axis,value=angle[index];w[:3,:3]=rotation(axis,value)@w[:3,:3]
        world.append(w)
    for side in('L','R'):
        hip,knee,ankle,toe=[owners[side+name]for name in('LegJ','KneeJ','FootJ','ToeN')]
        H=world[hip][:3,3].copy();K=original[knee][:3,3];A=original[ankle][:3,3]
        path=foot_path(slot,tick,side);target=A+np.asarray([0.,path['lift'],path['forward']])
        L1=np.linalg.norm(K-original[hip][:3,3]);L2=np.linalg.norm(A-K);delta=target-H;distance=np.linalg.norm(delta)
        if not abs(L1-L2)+1e-5<distance<L1+L2-1e-5:raise ValueError('Own ground gait exceeds measured rigid two-link reach')
        along=delta/distance;axial=(L1*L1-L2*L2+distance*distance)/(2*distance)
        bend=K-H-along*np.dot(K-H,along);bend/=np.linalg.norm(bend)
        target_knee=H+axial*along+math.sqrt(max(0.,L1*L1-axial*axial))*bend
        world[hip][:3,:3]=align(original[hip],target_knee-H)
        world[knee]=np.eye(4);world[knee][:3,:3]=align(original[knee],target-target_knee);world[knee][:3,3]=target_knee
        world[ankle]=original[ankle].copy();world[ankle][:3,3]=target
        world[toe]=world[ankle]@local[toe]
    helpers=[r['index']for r in fit['joints']if r['original_carrier_index']in HELPER_CARRIER_IDS]
    for index in helpers:
        row=fit['joints'][index];parent=row['parent'];world[index]=local[index].copy()if parent is None else world[parent]@local[index]
    return world
