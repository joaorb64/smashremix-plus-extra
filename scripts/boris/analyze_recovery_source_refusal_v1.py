"""Cached V2 source-curve/packet attribution; no Blender/CPU/new pose or packet."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import sys

import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.humanoid.animation import decode_tracks,unpack_pose
from scripts.boris.inspect_current_pose_joins_v1 import inventory,local

INPUT='dea2917aa42e46ff7642cf7f9ce258af53dd0a225de5fc72c68e59017f42e15f'


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def need(ok,message):
    if not ok:raise ValueError(message)


def rotation_angle(a,b):
    aa=a[:3,:3]/np.linalg.norm(a[:3,:3],axis=0)
    bb=b[:3,:3]/np.linalg.norm(b[:3,:3],axis=0)
    return math.acos(float(np.clip((np.trace(aa.T@bb)-1)/2,-1.,1.)))


def main():
    ap=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in('package','authoring','output'):ap.add_argument('--'+name,type=Path,required=True)
    a=ap.parse_args();a.package=a.package.resolve();a.output=a.output.resolve()
    need(not a.output.exists()and a.output.is_relative_to(ROOT/'artifacts/boris')and
         not a.output.is_relative_to(a.package),'Fresh ignored report required')
    need(sha(a.authoring)==INPUT,'Exact actual V2 refusal required')
    report=json.loads(a.authoring.read_bytes());before=inventory(a.package)
    need(report['passed']is False and report['source_saved']is False and report['package129_RAW']==before and
         report['complete129_unchanged']and report['consumed_source_helpers_unchanged'],
         'Untouched failed source study/current129 required')
    profile=json.loads((a.package/'profile.json').read_bytes());conversion=np.eye(4)
    conversion[:3,:3]=profile['authoring_to_runtime'];inverse=np.linalg.inv(conversion)
    bind=[]
    for j in profile['joints']:
        b=j['bind_local'];m=local((*b['rotation_radians'],*b['translation'],*b['scale']))
        bind.append(m if j['parent']is None else bind[j['parent']]@m)
    rest=[]
    for j,b in zip(profile['joints'],bind):
        authoring=inverse@b;m=np.eye(4);m[:3,3]=authoring[:3,3]
        m[:3,:3]=authoring[:3,:3]/np.linalg.norm(authoring[:3,:3],axis=0)
        if j['name'].startswith(('upper_arm.','forearm.','hand.','thigh.','shin.')):
            rz=np.eye(4);rz[:3,:3]=[[0,1,0],[-1,0,0],[0,0,1]];m=m@rz
        rest.append(m)
    def source_worlds(slot,tick):
        values={j['name']:dict(location=[0.,0.,0.],rotation_euler=[0.,0.,0.],scale=[1.,1.,1.])for j in profile['joints']}
        for curve in report['takes'][slot]['retained_through_off_curve_fields']:
            match=re.fullmatch(r'pose\.bones\["([^"]+)"\]\.(location|rotation_euler|scale)',curve['path'])
            need(match is not None,'Unsupported retained source channel')
            keys=curve['records'];left=max((k for k in keys if k[0][0]<=tick),key=lambda k:k[0][0])
            right=min((k for k in keys if k[0][0]>=tick),key=lambda k:k[0][0])
            need(left[3]=='LINEAR','Source curve is outside actual linear basis interpolation')
            u=0. if left[0][0]==right[0][0]else(tick-left[0][0])/(right[0][0]-left[0][0])
            values[match[1]][match[2]][curve['index']]=left[0][1]+u*(right[0][1]-left[0][1])
        bones=[];world=[]
        for j in profile['joints']:
            i=j['index'];v=values[j['name']];basis=local((*v['rotation_euler'],*v['location'],*v['scale']))
            parent=j['parent'];bone=rest[i]@basis if parent is None else bones[parent]@np.linalg.inv(rest[parent])@rest[i]@basis
            bones.append(bone);world.append(conversion@bone@np.linalg.inv(rest[i])@inverse@bind[i])
        return world
    results={}
    for slot,take in report['takes'].items():
        audit=take['audit'];off=report['recipes'][slot]['off'];ready=report['recipes'][slot]['ready']
        tracks=decode_tracks((a.package/'animations'/f'{slot}.bin').read_bytes(),26)
        prefix=[r for r in audit['rows']if r['tick']<=off]
        need(all(r['active_through_off_source_exact']and r['active_through_off_packet_exact']for r in prefix),
             'Prefix identity controls failed')
        controls=[]
        for row in prefix:
            source=source_worlds(slot,row['tick']);residuals={}
            for name,xyz in row['body_and_foot_origins_source_native'].items():
                index=next(j['index']for j in profile['joints']if j['name']==name)
                residuals[name]=float(np.max(np.abs(source[index][:3,3]-xyz)))
            controls.append(dict(tick=row['tick'],origin_component_residuals_native=residuals))
        worst=max(prefix,key=lambda r:r['maximum_mesh_error_native']);source=source_worlds(slot,worst['tick']);native=[];local_errors=[]
        for j in profile['joints']:
            i=j['index'];m=local(unpack_pose(tracks[i].sample(worst['tick'])))
            native.append(m if j['parent']is None else native[j['parent']]@m)
            source_local=source[i]if j['parent']is None else np.linalg.inv(source[j['parent']])@source[i]
            local_errors.append(dict(source_joint=i,name=j['name'],rotation_difference_radians=rotation_angle(source_local,m),
                local_translation_difference_native=float(np.linalg.norm(source_local[:3,3]-m[:3,3]))))
        lower=math.floor(worst['tick']);upper=lower+1
        endpoint_steps=[]
        for e in sorted(local_errors,key=lambda r:r['rotation_difference_radians'],reverse=True)[:6]:
            i=e['source_joint'];x=unpack_pose(tracks[i].sample(lower));y=unpack_pose(tracks[i].sample(upper))
            endpoint_steps.append(dict(name=e['name'],interval=[lower,upper],native_Euler_from=x[:3],native_Euler_to=y[:3],
                native_Euler_step=[b-a for a,b in zip(x[:3],y[:3])]))
        floor_source=audit['original_source_lower_region_minimum_native'];floor_decoded=audit['original_decoded_lower_region_minimum_native']
        changed=[r for r in audit['rows']if r['tick']>off]
        floor_fail=[r for r in changed if not r['predicates']['source_lower_region_floor']or not r['predicates']['decoded_lower_region_floor']]
        # Closed-form sampled support requirements only, never a pose-author lookup input.
        heights={i:0. for i in range(off,ready+1)};constraints=[]
        for row in audit['rows']:
            t=row['tick']
            if not off<=t<=ready:continue
            deficit=max(0.,min(0.,floor_source)-row['lower_leg_boot_region_minimum_source_native'],
                min(0.,floor_decoded)-row['lower_leg_boot_region_minimum_decoded_native'])
            if t==off or t==ready:
                need(deficit<=2e-5*333.3333333333333,'Fixed endpoint itself requires a new support policy')
                continue
            i=math.floor(t);fraction=t-i;free=[(k,w)for k,w in((i,1-fraction),(i+1,fraction))
                if w>0 and off<k<ready]
            need(free or deficit==0,'Unsupported fixed-end interval')
            for k,w in free:
                required=deficit if len(free)==2 else deficit/w
                heights[k]=max(heights[k],required)
            constraints.append(dict(tick=t,deficit_native=deficit,free_endpoint_weights=free))
        results[slot]=dict(quarter_count=audit['quarters'],prefix_identity=True,prefix_worst=worst,
            prefix_source_curve_vs_recorded_origin_controls=controls,
            maximum_origin_reconstruction_component_residual_native=max(v for r in controls for v in r['origin_component_residuals_native'].values()),
            prefix_dominant_local_rotation_disagreements=sorted(local_errors,key=lambda r:r['rotation_difference_radians'],reverse=True)[:8],
            prefix_worst_owner_world_rotation_difference_radians=rotation_angle(source[worst['worst']['joint']],native[worst['worst']['joint']]),
            actual_packet_endpoint_Euler_steps=endpoint_steps,
            integer_mesh_maximum_native=max(r['maximum_mesh_error_native']for r in audit['rows']if r['tick']%1==0),
            original_floor_source_native=floor_source,original_floor_decoded_native=floor_decoded,
            actual_new_floor_failure_rows=[{k:r[k]for k in('tick','lower_leg_boot_region_minimum_source_native','lower_leg_boot_region_minimum_decoded_native')}for r in floor_fail],
            maximum_new_source_floor_loss_native=max(0.,floor_source-min(r['lower_leg_boot_region_minimum_source_native']for r in changed)),
            maximum_new_decoded_floor_loss_native=max(0.,floor_decoded-min(r['lower_leg_boot_region_minimum_decoded_native']for r in changed)),
            closed_form_sampled_support_envelope=dict(constraints=constraints,endpoint_lift_native=heights,
                endpoint_lift_rounded_up_quarter_native={k:math.ceil(4*v)/4 for k,v in heights.items()},
                future_author_must_recompute_actual_geometry_not_consume_this_table=True))
    result=dict(schema='boris-direct-recovery-v2-cached-refusal-attribution-v1',analysis_completed=True,
        input_authoring_SHA256=INPUT,helper_SHA256=sha(Path(__file__)),source129_RAW=before,results=results,
        reconstruction='Retained exact source LINEAR basis curves + profile-defined rest construction; unkeyed channels use the documented sample/export identity reset. Binary64 reference, not a new native/source qualification.',
        primary_math=['scripts/humanoid/rig.py::expected_bone_matrices','scripts/humanoid/export_animation.py::export_action','scripts/humanoid/animation.py::Track.sample'],
        conclusions=['The unchanged prefix has identical source matrices and packet samples; its expanded all-corner/all-quarter3-unit predicate exposes inherited coordinate/interpolation divergence.',
            'Actual old melee validation uses integer active hand vertices <3 native units and integer .004rad/.1251 translation bounds; V2 integer full-mesh maxima are ~1.4.',
            'Separate real new recovery debt: direct local quaternion interpolation drops both source and decoded boot region below their original floor references. Do not weaken those floor guards.',
            'Source/native basis linear interpolation differs substantially between integer keys; selected part class and point coordinates are shared by both sides and integer fidelity is intact.'],
        proposed_one_recipe=['Keep all original80 Actions, canonical129, raised-palm starts, complete source/packet prefix through off, durations/events/hitboxes/physics exact.',
            'Retain fixed9->13/8->11 direct recovery integer goals. Compute one actual-mesh vertical pelvis support envelope with fixed0 lift at off/ready. Per native interval derive required lifts from source+decoded rounded boot minima; both free ends cover each deficit, or divide by the one free endpoint weight at a fixed boundary. No timing/pole grid.',
            'Round corrected internal native pelvis translation targets upward on the existing1/4-unit grid, checking both source and packed floor references. No reach/scale/stretch or runtime/FP adjustment. Re-evaluate every original floor predicate.',
            'Derive new-recovery fractional source keys from the actual unrounded native local-Euler LIN endpoint path through actual rest/bind and parent basis. Preserve integer poses/codes after this coordinate correction; refuse residual T/S/shear. Do not mirror the inherited bad startup or change the codec.',
            'Retain unchanged prefix quarter divergence explicitly as inherited diagnostic; re-run original integer active-hand checks at their real scope. New recovery quarters still need source/decoded full-surface fidelity and both floor guards plus complete front/right acting review before any source promotion.'],
        no_new_pose_packet_Blender_CPU_or_source_save=True,source_or_native_or_visual_or_public_accepted=False)
    need(inventory(a.package)==before and sha(a.authoring)==INPUT,'Read-only attribution inputs changed')
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('xb')as f:f.write((json.dumps(result,indent=2)+'\n').encode())
    print(json.dumps(dict(output=str(a.output),SHA256=sha(a.output),
        origin_residuals={s:r['maximum_origin_reconstruction_component_residual_native']for s,r in results.items()},
        support_key_envelope={s:r['closed_form_sampled_support_envelope']['endpoint_lift_rounded_up_quarter_native']for s,r in results.items()})))


if __name__=='__main__':main()
