"""Strict numerical scaffold for a future measured-source tilt audit.

No standalone audit/pass receipt. The future Blender audit must supply actual
evaluated source skin, native rounded vertices, exact measured Idle/CrouchWait
reference points, unchanged native descriptors and all integer/quarter rows.
"""
import math
import numpy as np
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.zangief.pose_coverage import local
from scripts.zangief.tilt_data import TILTS

def worlds(profile,values):
    out=[]
    for j in profile['joints']:
        m=np.asarray(local(values[j['index']]),float);out.append(m if j['parent']is None else out[j['parent']]@m)
    return out

def packed_worlds(profile,binary,tick):
    tracks=decode_tracks(binary,len(profile['joints']))
    return worlds(profile,[unpack_pose(tracks[i].sample(tick))for i in range(len(profile['joints']))])

def sample_plan():
    # Counts are derived from the own measured route clocks, not another
    # fighter's seven-motion or five-jab timing/loop assumptions.
    return {slot:[step/4 for step in range(row['duration']*4+1)]for slot,row in TILTS.items()}

def assert_row(source_skin,source_rigid,packed_points,source_reference,packed_reference,source_foot_ids,packed_foot_ids,size,fixed_link_error,carrier_error,quarter_angle):
    source_skin=np.asarray(source_skin,float);source_rigid=np.asarray(source_rigid,float);packed_points=np.asarray(packed_points,float)
    source_reference=np.asarray(source_reference,float);packed_reference=np.asarray(packed_reference,float)
    if not(source_skin.shape==source_rigid.shape==packed_points.shape==source_reference.shape==packed_reference.shape)or source_skin.ndim!=2 or source_skin.shape[1]!=3:raise ValueError('Actual same-topology source/native/reference points required')
    if not 0<size<10 or not all(np.isfinite(q).all()for q in(source_skin,source_rigid,packed_points,source_reference,packed_reference)):raise ValueError('Measured actual default actor Size and finite source/native clouds required')
    total=float(np.linalg.norm(source_skin-packed_points,axis=1).max())*size;motion=float(np.linalg.norm(source_rigid-packed_points,axis=1).max())*size;skin=float(np.linalg.norm(source_skin-source_rigid,axis=1).max())*size
    sfloor=float(source_skin[:,1].min()-source_reference[:,1].min())*size;nfloor=float(packed_points[:,1].min()-packed_reference[:,1].min())*size;soles={}
    for side in('L','R'):
        si,ni=source_foot_ids[side],packed_foot_ids[side]
        if not len(si)or not len(ni):raise ValueError('Actual whole-foot vertex clouds required')
        soles[side]=dict(source=float(source_skin[si,1].min()-source_reference[si,1].min())*size,packed=float(packed_points[ni,1].min()-packed_reference[ni,1].min())*size)
    if total>2 or motion>2 or skin>.003:raise ValueError('Strict TOTAL source/native default2 or rigid-source bound failed')
    if min(sfloor,nfloor,*(v[k]for v in soles.values()for k in('source','packed')))< -2 or max(abs(v[k])for v in soles.values()for k in('source','packed'))>2:raise ValueError('Actual selected whole-body/whole-boot floor limit failed')
    if fixed_link_error>.1251 or carrier_error>.25 or quarter_angle>=.5:raise ValueError('Unchanged fixed native links, root-carrier or finite quarter continuity failed')
    return dict(actual_source_native=total,motion_codec=motion,rigid_skin_error=skin,source_floor=sfloor,native_floor=nfloor,whole_soles=soles,fixed_links=fixed_link_error,carrier=carrier_error,quarter_angle=quarter_angle)

def assert_endpoint(source_points,packed_points,measured_source_reference,actual_native_reference,size):
    # DTilt must use the measured CrouchWait source AND actual native1D points;
    # an exact own-Idle endpoint would be the wrong native status contract.
    source=float(np.linalg.norm(np.asarray(source_points)-np.asarray(measured_source_reference),axis=1).max())*size
    native=float(np.linalg.norm(np.asarray(packed_points)-np.asarray(actual_native_reference),axis=1).max())*size
    if source>.003 or native>2:raise ValueError('Exact measured source/native status endpoint seam failed')
    return dict(exact_source_reference_seam=source,native_status_seam=native)

def assert_complete(rows,joins,source_seed,source_assets_sha256,old_actions,old_native):
    plan=sample_plan()
    if {(r['slot'],r['tick'])for r in rows}!={(slot,tick)for slot,ticks in plan.items()for tick in ticks}or len(rows)!=sum(map(len,plan.values())):raise ValueError('Every own five-tilt quarter must actually be audited once')
    if {(r['slot'],r['tick'])for r in joins}!={(slot,tick)for slot,row in TILTS.items()for tick in(0,row['duration'])}or len(joins)!=2*len(TILTS):raise ValueError('Both actual status joins for every new tilt required')
    if source_assets_sha256!=source_seed['asset_sha256']or old_actions!=source_seed['old_actions']or old_native!=source_seed['old_native']:raise ValueError('Measured acquired assets/all old Actions/nine source clips changed')
    # This helper deliberately does not create a pass receipt: actual source
    # skin/face/pixel mapping, known ordinary25 format, regional native hurt
    # exposure and physical contact fit must be proved by the full audit too.
    return dict(actual_quarter_rows=len(rows),actual_integer_rows=sum(row['duration']+1 for row in TILTS.values()),actual_joins=len(joins),old_Action_count=len(old_actions),expected_source_Action_count=len(old_actions)+len(TILTS),old_native_clips=len(old_native),source_face_skin_hurt_contact_audit_still_required=True)
