"""T. rex selected-take native33 mathematics; no native execution/adoption.

Original43/35-weight source and rejected139/old31 mapping stay references.
World scale includes own Size exactly once. Existing32-bit encoder/readers are
used unchanged; combined geometry error, never a channel tolerance, gates fit.
"""
from collections import Counter
import json
from pathlib import Path
import struct
import sys

import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import figatree as FT
import jointanim as JA
import matanim as MA
import model_files as MF
from scripts.godzilla.motion_samples import sample32
from scripts.trex.rotary_motion_v2 import *

AUTHOR='21abae94974d556adefba7e705d8adf4132b9b2b52d043e323838986d8f700f0'
CANDIDATE='e730a72d62fccc34aae3506f8f5533ec1ff25f405ca9b1af832e93ae82608e9f'
AUDIT='8c2c17f556cc9245e4e34bcf498e4464796e0851288b39b0d01863dc38a3d6de'
VISUAL='0037e9f44222c56af58196b9797158631ce81979a1a7c93dc287cb511834ec9e'
MERGES_SELECTED={'Bone_34':'Bone_32','Bone_35':'Bone_33','Bone_27':'Bone_19','Bone_29':'Bone_23'}
HIPS={'TrexNativeHipL':'Bone_6','TrexNativeHipR':'Bone_7'}
# WORLD100 is preferred. WORLD80 is an explicitly different reversible option.
VARIANTS={'WORLD100_SIZE025':(1.,.25),'WORLD100_SIZE0125':(1.,.125),'WORLD80_SIZE025':(.8,.25)}
BOUND=2.;CAP=0x3FFFC
FIT_VISUAL_POSITIVE=None
ACTUAL_NATIVE33_CPU_POSITIVE=None
MODEL_MATERIAL_CACHE_POSITIVE=None


def write(path,value):Path(path).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')


def prerequisites(source_dir,benchmark_dir,motion_dir,audit_dir,review_path):
    proof,bench,ledger=baseline(Path(source_dir),Path(benchmark_dir))
    author_path=Path(motion_dir)/'authoring.json';audit_path=Path(audit_dir)/'source-motion-audit.json'
    author,audit,review=map(read,(author_path,audit_path,review_path));validate_successor(author)
    need(sha(author_path)==AUTHOR and sha(author['candidate'])==author['candidate_sha256']==CANDIDATE and
        sha(audit_path)==AUDIT and audit['source_author_sha256']==AUTHOR and audit['measurements_completed'] and
        audit['source_physical_pass'] and audit['selected_rigid35_and31_within_native2'] and
        audit['actual_quarter_poses']==866 and sha(review_path)==VISUAL and
        review['accepted_for_selected_source_takes_and_native33_preparation'] and
        review['all14_complete_RAW_boards_personally_viewed'] and review['original139_negative_still_negative'],
        'Exact actual source3/866/full four-movie review required; these are not native33 acceptance')
    archive=Path(audit_dir)/'full-source35-proposed31-surfaces-and-muzzles.npz'
    matrices=Path(motion_dir)/'original-repaired-integer43-matrices.npz'
    need(sha(archive)==audit['surface_archive_sha256'] and sha(matrices)==author['integer43_matrix_archive_sha256'],
        'Actual immutable866 surfaces and97x43 integer matrix archive required')
    return proof,bench,ledger,author,audit,review,archive,matrices


def source_conversion(scale,minimum_z):
    return np.array([[scale,0,0,0],[0,0,scale,-scale*minimum_z],[0,-scale,0,0],[0,0,0,1]],float)


def along_x(frame,end):
    result=frame.copy();x=end[:3,3]-frame[:3,3];need(np.linalg.norm(x)>1e-8,'Degenerate actual source leg')
    x/=np.linalg.norm(x);y=frame[:3,1]-x*np.dot(x,frame[:3,1])
    if np.linalg.norm(y)<1e-6:y=frame[:3,2]-x*np.dot(x,frame[:3,2])
    y/=np.linalg.norm(y);result[:3,:3]=np.column_stack((x,y,np.cross(x,y)));return result


def plan_frames(source,conversion):
    """All31 retained roles, including both mounts/spins; two own hip duplicates."""
    retained=source.positive-set(MERGES_SELECTED)
    need(len(retained)==31 and {'TrexRotaryL_Mount','TrexRotaryR_Mount','TrexRotaryL_Spin','TrexRotaryR_Spin'}<=retained,
        'All source mount/spin roles must survive this separately named mapping')
    parents={}
    for name in retained:
        parent=source.rig.data.bones[name].parent
        while parent is not None and parent.name not in retained:parent=parent.parent
        parents[name]=parent.name if parent else None
    need([n for n,p in parents.items()if p is None]==['Bone_4'],'Own source pelvis must remain the single runtime root')
    for hip,child in HIPS.items():parents[hip]=parents[child];parents[child]=hip
    priority={b.name:i for i,b in enumerate(source.rig.data.bones)}
    priority.update({n:priority[c]-.5 for n,c in HIPS.items()})
    kids={}
    for n,p in parents.items():kids.setdefault(p,[]).append(n)
    order=[]
    def walk(n):
        order.append(n)
        for child in sorted(kids.get(n,[]),key=priority.get):walk(child)
    walk('Bone_4');need(len(set(order))==len(order)==33,'Actual source-derived native33 budget changed')
    rotation=conversion[:3,:3]/np.linalg.norm(conversion[:3,0]);worlds={}
    for name in order:
        actual=source.rig_world@source.rest[HIPS.get(name,name)]
        frame=np.eye(4);u,unused,v=np.linalg.svd(rotation@actual[:3,:3]);frame[:3,:3]=u@v
        need(np.linalg.det(frame[:3,:3])>0,'Source frame requires a reflected native basis')
        frame[:3,3]=(conversion@[*actual[:3,3],1])[:3];worlds[name]=frame
    for hip,thigh,knee,ankle in [('TrexNativeHipL','Bone_6','Bone_10','Bone_14'),('TrexNativeHipR','Bone_7','Bone_11','Bone_15')]:
        worlds[hip]=along_x(worlds[hip],worlds[knee]);worlds[thigh]=along_x(worlds[thigh],worlds[knee]);worlds[knee]=along_x(worlds[knee],worlds[ankle])
    rows=[]
    for i,name in enumerate(order):
        parent=parents[name];local=worlds[name] if parent is None else np.linalg.inv(worlds[parent])@worlds[name]
        values=JA.decompose(local);need(np.abs(JA.matrix(values)-local).max()<=2e-5,'Actual own frame has unsupported shear')
        rows.append(dict(index=i,name=name,engine_id=i+4,parent=None if parent is None else order.index(parent),
            source_role=HIPS.get(name,name),bind_world_native=worlds[name].tolist(),bind_local_values=values))
    for hip,thigh,knee,ankle in [('TrexNativeHipL','Bone_6','Bone_10','Bone_14'),('TrexNativeHipR','Bone_7','Bone_11','Bone_15')]:
        need(np.linalg.norm([rows[order.index(thigh)]['bind_local_values'][k]for k in ('tx','ty','tz')])<=2e-5,'Own zero-offset hip/thigh pivots must coincide')
        for name in (knee,ankle):
            v=rows[order.index(name)]['bind_local_values'];need(v['tx']>0 and np.hypot(v['ty'],v['tz'])<=2e-5,'Own knee/ankle must follow native positive-X leg contract')
    return rows


def selected_owners(ledger,rows):
    order={r['name']:r['index']for r in rows};owners=[];new=[]
    for r in ledger:
        merged=Counter()
        for name,w in r['original_weights']:merged[MERGES_SELECTED.get(name,name)]+=w
        owner=max(merged,key=lambda n:(merged[n],n));need(owner in order,'Weighted role lost from own33 plan')
        owners.append(order[owner]);new.append(dict(original_object=r['object'],original_vertex=r['vertex'],original_weights=r['original_weights'],
            original35_dominant=r['original_dominant_owner'],old_proposed31_owner=r['proposed_rigid_owner'],new_selected31_owner=owner,native33_index=order[owner]))
    need(set(owners)=={r['index']for r in rows if r['name']not in HIPS} and len(owners)==1388,'All31 weighted roles/1388 source vertices required')
    return np.asarray(owners,int),new


def pose_channels(source,rows,conversion,source_world):
    inverse=np.linalg.inv(conversion);bind=np.asarray([r['bind_world_native']for r in rows]);previous=[None]*33;result=[]
    for world in source_world:
        desired=[]
        for r,b in zip(rows,bind):
            role=r['source_role'];rest=source.rig_world@source.rest[role]
            deform=world[role]@np.linalg.inv(rest)
            target=conversion@deform@inverse@b
            if r['name']in HIPS:
                parent=source.rig.data.bones[role].parent.name;parent_rest=source.rig_world@source.rest[parent]
                pd=conversion@world[parent]@np.linalg.inv(parent_rest)@inverse
                target[:3,:3]=pd[:3,:3]@b[:3,:3]
            desired.append(target)
        values=[]
        for i,r in enumerate(rows):
            local=desired[i] if r['parent']is None else np.linalg.inv(desired[r['parent']])@desired[i]
            v=JA.decompose(local,previous[i]);need(np.abs(JA.matrix(v)-local).max()<=2e-5,'Selected own animation requires unsupported shear')
            previous[i]=v;values.append([v[k]for k in JA.EDITABLE])
        result.append(values)
    return np.asarray(result,float)


def fk(rows,values):
    world=[]
    for r,v in zip(rows,values):
        local=np.asarray(JA.matrix(dict(zip(JA.EDITABLE,map(float,np.asarray(v,np.float32))))),np.float32)
        world.append(local if r['parent']is None else world[r['parent']]@local)
    return np.asarray(world,np.float32)


def fk64(rows,values):
    world=[]
    for r,v in zip(rows,values):
        local=JA.matrix(dict(zip(JA.EDITABLE,map(float,v))))
        world.append(local if r['parent']is None else world[r['parent']]@local)
    return np.asarray(world,float)


def cloud(world,owners,local,size):
    return np.einsum('nij,nj->ni',world[owners],np.column_stack((local,np.ones(len(local)))))[:,:3]*size


def encode_clip(channels,rest,loop):
    """Independent quarter truth fits endpoint-preserving integer Hermite keys.

    Existing matanim.encode emits the actual32-bit RATE/SETVAL_RATE program.
    The existing independent reader validates every integer and quarter sample.
    """
    duration=(len(channels)-1)//4;data=bytearray(33*4);links={};counts=[]
    u=np.array([.25,.5,.75]);a=np.column_stack((u**3-2*u*u+u,u**3-u*u));basis0=2*u**3-3*u*u+1;basis1=-2*u**3+3*u*u
    for joint in range(33):
        tracks={}
        for k,name in enumerate(JA.EDITABLE):
            seq=channels[:,joint,k]
            tolerance=1e-6 if name in JA.ROT else 1e-5 if name.startswith('s') else .0001
            if np.max(np.abs(seq-rest[joint,k]))<=tolerance:continue
            if np.ptp(seq)<=tolerance:
                tracks[name]=[[0,float(np.float32(seq[0])),'CONSTANT',0.,0.]]
                continue
            keys=[[t,float(np.float32(seq[4*t])),'BEZIER',0.,0.]for t in range(duration+1)]
            for t in range(duration):
                residual=seq[4*t+1:4*t+4]-basis0*keys[t][1]-basis1*keys[t+1][1]
                slope=np.linalg.lstsq(a,residual,rcond=None)[0];keys[t][4]=float(np.float32(slope[0]));keys[t+1][3]=float(np.float32(slope[1]))
            tracks[name]=keys
        counts.append(len(tracks))
        if not tracks:continue
        raw,fix=MA.encode(tracks,duration,loop,0,names=JA.NAMES);start=len(data);data.extend(raw);data.extend(bytes(-len(data)%4));links[4*joint]=start
        links.update({start+f:start+t for f,t in fix})
    fields=sorted(links);need(fields and len(data)<=CAP,'Selected native32 packet exceeds unchanged File cap')
    for i,f in enumerate(fields):
        need(f%4==links[f]%4==0 and max(f,links[f])//4<65535,'Native32 pointer chain exceeds16-bit word range')
        struct.pack_into('>HH',data,f,fields[i+1]//4 if i+1<len(fields) else 65535,links[f]//4)
    return bytes(data),fields[0],dict(bytes=len(data),AObj_channels=sum(counts),per_joint_channels=counts,format_bits=32,frame_intervals=duration,loop=loop)


def decoded_clip(data,head,rest,quarters):
    array,ptrs=FT.pointer_array(data,head);need(len(array)==33,'Actual33 native parser entries required')
    out=np.repeat(rest[None,:,:],quarters,axis=0)
    for j,script in enumerate(array):
        if script is None:continue
        values,unused=sample32(data,ptrs,script,quarters,step=.25);integer,unused=MF.simulate_anim(data,ptrs,script,(quarters-1)//4+1)
        current=dict(zip(JA.EDITABLE,rest[j]))
        for q,row in enumerate(values):
            current.update({JA.NAMES[k]:v for k,v in row.items()if k!=3});out[q,j]=[current[k]for k in JA.EDITABLE]
            if q%4==0:need(row==integer[q//4],'Quarter reader/integer reader parity changed')
    return out


def spin_integral(channels,joint,axis):
    axis=np.asarray(axis,float);axis/=np.linalg.norm(axis);total=0.
    previous=None
    for values in channels[:,joint]:
        m=JA.matrix(dict(zip(JA.EDITABLE,values)))[:3,:3];m=m/np.linalg.norm(m,axis=0)
        if previous is not None:
            delta=previous.T@m;cosine=float(np.clip((np.trace(delta)-1)/2,-1,1));angle=float(np.arccos(cosine))
            v=np.array([delta[2,1]-delta[1,2],delta[0,2]-delta[2,0],delta[1,0]-delta[0,1]])
            total+=np.copysign(angle,float(v@axis))if angle>1e-10 else 0.
        previous=m
    return total
