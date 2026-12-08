"""Bounded unbound source55 lunge/IK study; no package or native export."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
import traceback

ROOT = Path(__file__).absolute().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'scripts/ssb64_model')]
site = ROOT / '.venv/Lib/site-packages'
if str(site) not in sys.path:
    sys.path.append(str(site))
import bpy
from mathutils import Matrix, Vector
from scripts.bomberman import author_grabs_v8 as A
from scripts.bomberman import inspect_grab_source_reach_v1 as I
from scripts.bomberman import hurt_audio_contract_v2 as V2
from scripts.bomberman.prepare import REFERENCE
from blend_gamespace import _GameSpace

PLAN_SHA = '6e7093f7196e372257609fde57cfccde16f8b59c49bf7d1837c3231a3d1659d5'
PRIVATE_SHA = '1e3b5ba4ef2c11846a50ed029603e6423fa554efabca232748a54d96503c8a1a'
HELPERS = ('scripts/bomberman/study_grab_lower_reach_v6.py',
           'scripts/bomberman/study_grab_lunge_ik_v5.py',
           'scripts/bomberman/study_grab_lunge_ik_v4.py',
           'scripts/bomberman/author_grabs_v8.py', 'scripts/bomberman/author.py',
           'scripts/bomberman/inspect_grab_source_reach_v1.py',
           'scripts/bomberman/hurt_audio_contract_v1.py', 'scripts/bomberman/hurt_audio_contract_v2.py',
           'scripts/bomberman/prepare.py', 'scripts/ssb64_model/blend_gamespace.py')
EPS = 2e-5
RETAIN_MATERIALS = ('BomberJetGreen', 'BomberJetShell')
ASSET_WITNESS_SHA = 'd43da3478df46360a2655513b742a423321f7c7c1fd2187eaa81d2835f5230f3'
ORIGINAL_ASSET_SHA = '1af11add8d39c68608dc20883a553ed0b31facf23617026e5fce9caff3ead8aa'
FEASIBILITY_SHA = 'f03f761baf7a0c021fc4b0ef7eccd192642efd26db44df6e198593d7a2fa2098'
HOLD_REVIEW_SHA = '6c33861cc29cc415960a939dab85c23c4019510a4d3507806293072eedcd7462'


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def need(ok, message):
    if not ok:
        raise ValueError(message)


def path(path, missing=False):
    path = Path(path)
    return V2.chain(path if path.is_absolute() else Path.cwd() / path, missing=missing)


def material_users():
    owners = bpy.data.user_map()
    return {m.name: dict(users=int(m.users), fake_user=bool(m.use_fake_user),
                        owners=sorted((o.bl_rna.identifier, o.name_full)
                                      for o in owners.get(m, set())))
            for m in sorted(bpy.data.materials, key=lambda m: m.name)}


def smooth(t):
    t = max(0., min(1., t))
    return t*t*(3-2*t)


def matrix_error(a, b):
    return max(abs(a[r][c]-b[r][c]) for r in range(4) for c in range(4))


def body_pose(gs, profile):
    local, global_ = I.current_game_pose(gs)
    body = {}
    for j in profile['joints']:
        i, parent = j['index'], j['parent']
        m = local[f'joint_{i:02d}']
        body[i] = m.copy() if parent is None else body[parent] @ m
    return local, global_, body


def pole_of(h, k, end):
    direction = end-h
    need(direction.length > 1e-6, 'Degenerate reference limb')
    direction.normalize()
    pole = (k-h)-direction*((k-h).dot(direction))
    need(pole.length > 1e-6, 'Actual reference pole is degenerate')
    return pole.normalized()


def knee_point(h, goal, l1, l2, pole):
    import numpy as np
    h, goal, pole = (np.asarray(v,dtype=np.float64) for v in (h,goal,pole))
    v=goal-h;d=float(np.linalg.norm(v))
    need(abs(l1-l2)+1e-6 < d < l1+l2-1e-6, 'Unreachable two-link trial target')
    direction=v/d;x=(l1*l1-l2*l2+d*d)/(2*d);height2=l1*l1-x*x
    need(height2>0, 'No real two-link knee circle')
    side=pole-direction*float(np.dot(pole,direction));n=float(np.linalg.norm(side))
    need(n>1e-6, 'Reference pole parallel to trial target')
    return h+direction*x+side/n*math.sqrt(height2)


def align(rotation, vector, target):
    import numpy as np
    rotation=np.asarray(rotation,dtype=np.float64)
    old=rotation@np.asarray(vector,dtype=np.float64);target=np.asarray(target,dtype=np.float64)
    a,b=float(np.linalg.norm(old)),float(np.linalg.norm(target))
    need(a>1e-6 and b>1e-6,'Degenerate alignment')
    old/=a;target/=b
    q=np.r_[1.+float(np.dot(old,target)),np.cross(old,target)]
    n=float(np.linalg.norm(q))
    need(n>1e-12,'Antiparallel minimum-rotation alignment needs an explicit source axis')
    w,x,y,z=q/n
    r=np.array(((1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)),
                (2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)),
                (2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y))))
    return r@rotation


def direct_physical_matrices(gs, rig, basis):
    import numpy as np
    result = {}
    a, ai = np.array(gs.A, dtype=np.float64), np.array(gs.Ai, dtype=np.float64)
    for i in range(25):
        if i in (1, 24):
            continue
        name = f'joint_{i:02d}'
        bone = rig.data.bones[name]
        parent = bone.parent
        need(parent is not None and parent.name in gs.corr
             and bone.inherit_scale == 'FULL' and bone.use_local_location
             and bone.use_inherit_rotation and not bone.use_relative_parent,
             'Unsupported direct physical-local rest/basis semantics: ' + name)
        rest = np.linalg.inv(np.array(parent.matrix_local, dtype=np.float64)) @ np.array(bone.matrix_local, dtype=np.float64)
        m = ai @ np.array(gs.corr[parent.name], dtype=np.float64) @ rest @ np.array(basis[name], dtype=np.float64) @ np.linalg.inv(np.array(gs.corr[name], dtype=np.float64)) @ a
        result[name] = m
    return result


def direct_physical_translations(gs,rig,basis):
    return {name:[float(v) for v in matrix[:3,3]]
            for name,matrix in direct_physical_matrices(gs,rig,basis).items()}


def worst_matrix(before, after, translation_only=False):
    components = [(r,3) for r in range(3)] if translation_only else [(r,c) for r in range(4) for c in range(4)]
    error, name, r, c = max((abs(after[n][r][c]-before[n][r][c]), n, r, c)
                            for n in before for r,c in components)
    return dict(error=float(error), joint=name, component=[r,c],
                before=float(before[name][r][c]), after=float(after[name][r][c]),
                before_matrix=[list(v) for v in before[name]], after_matrix=[list(v) for v in after[name]])


def numeric_guard_details(base, local, body, rig, gs):
    before = direct_physical_translations(gs,rig,base['basis'])
    after = direct_physical_translations(gs,rig,{b.name:b.matrix_basis for b in rig.pose.bones})
    error, name, axis = max((abs(after[n][i]-before[n][i]),n,i) for n in before for i in range(3))
    locations = []
    for n in before:
        old, new = base['channels'][n][0], rig.pose.bones[n].location
        ow = [struct.pack('>f',float(v)).hex() for v in old]
        nw = [struct.pack('>f',float(v)).hex() for v in new]
        if ow != nw: locations.append(dict(bone=n,before=list(old),after=list(new),before_words=ow,after_words=nw))
    scale_error, scale_name, scale_axis = max((abs(b.scale[i]-base['channels'][b.name][1][i]),b.name,i)
                                              for b in rig.pose.bones for i in range(3))
    length_rows=[]
    for aa,bb in ((10,11),(11,12),(15,16),(16,18),(20,21),(21,23)):
        old=(base['body'][bb].translation-base['body'][aa].translation).length
        new=(body[bb].translation-body[aa].translation).length
        length_rows.append(dict(segment=[aa,bb],error=abs(new-old),before=old,after=new,
                                before_heads=[list(base['body'][i].translation) for i in (aa,bb)],
                                after_heads=[list(body[i].translation) for i in (aa,bb)]))
    physical=[n for n in before]
    source_before=direct_physical_matrices(gs,rig,base['basis'])
    source_after=direct_physical_matrices(gs,rig,{b.name:b.matrix_basis for b in rig.pose.bones})
    import numpy as np
    fixed_rows=[]
    for chain in ((10,11),(11,12),(15,16),(16,17,18),(20,21),(21,22,23)):
        matrices=[];lengths=[]
        for data in (source_before,source_after):
            m=np.eye(4)
            for index in chain[1:]:m=m@data[f'joint_{index:02d}']
            matrices.append(m);lengths.append(float(np.linalg.norm(m[:3,3])))
        fixed_rows.append(dict(chain=list(chain),error=abs(lengths[1]-lengths[0]),
            before=lengths[0],after=lengths[1],before_vector=matrices[0][:3,3].tolist(),
            after_vector=matrices[1][:3,3].tolist(),
            before_matrix=matrices[0].tolist(),after_matrix=matrices[1].tolist()))
    scale_mismatches=[]
    for bone in rig.pose.bones:
        old=[struct.pack('>f',float(v)).hex() for v in base['channels'][bone.name][1]]
        new=[struct.pack('>f',float(v)).hex() for v in bone.scale]
        if old!=new:scale_mismatches.append(dict(bone=bone.name,before_words=old,after_words=new))
    old_scale=base['channels'][scale_name][1][scale_axis]
    new_scale=rig.pose.bones[scale_name].scale[scale_axis]
    return dict(
        physical_translation=dict(error=error,bone=name,component=axis,before=before[name],after=after[name],
            before_basis=[list(v) for v in base['basis'][name]],
            after_basis=[list(v) for v in rig.pose.bones[name].matrix_basis],
            basis_location_words_exact=not locations,basis_location_mismatches=locations),
        exporter_inverse_world_F32_translation=worst_matrix(
            {n:base['local'][n] for n in physical},{n:local[n] for n in physical},translation_only=True),
        feet=worst_matrix({str(i):base['body'][i] for i in (18,23)},{str(i):body[i] for i in (18,23)}),
        root_common=worst_matrix({n:base['local'][n] for n in ('joint_00','TransN','XRotN','YRotN')},
                                 {n:local[n] for n in ('joint_00','TransN','XRotN','YRotN')}),
        posed_world_head_length=max(length_rows,key=lambda row:row['error']),
        physical_fixed_chain=max(fixed_rows,key=lambda row:row['error']),
        physical_fixed_chain_rows=fixed_rows,
        basis_scale_words_exact=not scale_mismatches,basis_scale_mismatches=scale_mismatches,
        source_basis_scale=dict(error=scale_error,bone=scale_name,component=scale_axis,before=old_scale,after=new_scale,
            before_word=struct.pack('>f',float(old_scale)).hex(),after_word=struct.pack('>f',float(new_scale)).hex()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source-package', 'plan', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD') == '1', 'Existing sole root lease required')
    source, plan_path, out = path(args.source_package), path(args.plan), path(args.output, True)
    need(not out.exists() and out.is_relative_to(ROOT/'artifacts/bomberman'), 'Fresh own study output required')
    need(not(out == source or out.is_relative_to(source) or source.is_relative_to(out)), 'Source/output overlap')
    before = V2.snapshot(source, 276)
    plan_raw = plan_path.read_bytes()
    need(sha(plan_raw) == PLAN_SHA, 'Exact bounded acting-study plan required')
    plan = json.loads(plan_raw)
    feasibility_path = path(ROOT/'artifacts/bomberman/lower-grab-reach-feasibility-20261208-v1/feasibility.json')
    feasibility_raw = feasibility_path.read_bytes()
    need(sha(feasibility_raw)==FEASIBILITY_SHA,'Exact actual lower/forward source feasibility required')
    feasibility = json.loads(feasibility_raw)
    need(feasibility['passed']is True and feasibility['source_recipe_selected']is False
         and feasibility['inputs']['author']['sha256']=='12b1bf6df98668e211da8ad5280f504f93f1774f628b9272d52a71ef58b8eb7d',
         'Held body/foot reference is not a new acting pass')
    selected = next(r for r in feasibility['candidates']if r['name']=='A_full_below')
    need(selected['front']['intersecting_projected_triangles']==0
         and selected['side']['intersecting_projected_triangles']==0
         and selected['shoulder_to_target']<selected['fixed_chain_reach'],
         'Exact selected source-silhouette candidate is not feasible')
    hold_path = path(ROOT/'artifacts/bomberman/grab-lunge-source-critical-review-20261208-v1/review.json')
    hold_raw = hold_path.read_bytes()
    need(sha(hold_raw)==HOLD_REVIEW_SHA and json.loads(hold_raw)['decision']=='HOLD',
         'Original high-glove acting HOLD must remain explicit')
    # The immutable old plan remains the body/foot/timing recipe only.
    for spec in plan['variants']:
        spec['slot']=spec['slot'].replace('LUNGE_STUDY_V1','LOWER_REACH_STUDY_V1')
        spec['action']='BOMBERMAN_'+spec['slot']
    need(sha(before['grab_envelope_source/profile.json']) == PRIVATE_SHA, 'Wrong private source provenance')
    build_path = path(source.parent/'build.json')
    build_raw = build_path.read_bytes()
    build = json.loads(build_raw)
    need(build['passed'] is True and build['source_inputs_sha256'] == {n:sha(b) for n,b in before.items()},
         'Full actual276 source ledger differs')
    need(sha(before['bomberman.blend']) == plan['source_scene_sha256'], 'Actual source scene differs')
    profile = json.loads(before['profile.json'])
    owned = json.loads(before['animation_sources.json'])['owned']
    need(len(owned) == 53 and len(profile['joints']) == 25, 'Actual53/25 source required')
    helpers = {n:sha(path(ROOT/n).read_bytes()) for n in HELPERS}
    dependencies = {str(path(v['path'])):v['sha256'] for v in plan['inputs'].values()}
    need(all(sha(Path(n).read_bytes()) == h for n,h in dependencies.items()), 'Frozen plan dependency differs')
    witness_path = path(ROOT/'artifacts/bomberman/grab-lunge-assets-witness-20261208-v1/asset-readback-witness.json')
    witness_raw = witness_path.read_bytes()
    need(sha(witness_raw) == ASSET_WITNESS_SHA, 'Exact two-orphan material readback witness required')
    witness = json.loads(witness_raw)
    need(witness['passed'] is True and witness['source55_qualified'] is False
         and witness['original_scene_sha256'] == sha(before['bomberman.blend'])
         and witness['comparisons']['original_vs_saved_matched_Idle0']['categories'] == {'materials':17},
         'Readback witness does not describe this original source subject')
    out.mkdir(parents=True, exist_ok=False)
    report = dict(schema='bomberman-source55-lower-visible-reach-study-v6', passed=False,
        source_saved=False, installed=False, native_or_packed_or_visual_qualified=False,
        source_scene_sha256=plan['source_scene_sha256'], plan_sha256=PLAN_SHA,
        helpers=helpers, source276_RAW={n:sha(b) for n,b in before.items()},
        source_R110_file_is_not_a_gameplay_selection=True, current_collision_and_cosmetic_radius_unchanged=30,
        future_gameplay_envelope_selected=False, no_frozen_DK_proxy_goal_for_acting=True,
        lower_source_feasibility_sha256=FEASIBILITY_SHA,prior_high_glove_HOLD_sha256=HOLD_REVIEW_SHA,
        original53_is_the_actual_input=True,heldV5_is_only_unchanged_body_foot_reference=True,
        selected_silhouette_candidate=selected,derived_variants=plan['variants'],integer_rows=[],quarter_rows=[],
        physical_translation_guard='direct-rest-basis-F64 physical translations/fixed chains; exact basis-location and scale words; world inverse/norm diagnostics retained',
        fixed_chain_and_channel_restore_witness_sha256='f67d07da36e9e70b4c8e6ec2fe5d07e066d282743ff8f4d0f0903610e3bcf194',
        guard_correction_witness_sha256='175b1e168cb99ee8dbedc8fa1aec7facafe5b2a047deae2776c8c56a55ed7799',
        numerical_foot_refinement_failure_sha256='6f1939cff8ea1e39b17b89aea484b0cd907beb611e88bf124431e1309a9d1dc1',
        solver_geometry='Float64 two-link/minimum rotation; F32 only at Blender property assignment',
        asset_retention_witness_sha256=ASSET_WITNESS_SHA,
        retained_legacy_materials=list(RETAIN_MATERIALS),
        material_retention_is_only_declared_fake_user_metadata=True)
    rig = gs = None
    old_records = old_assets = original_state = None
    try:
        bpy.ops.wm.open_mainfile(filepath=str(source/'bomberman.blend'), load_ui=False)
        rig = bpy.data.objects['fighter']
        gs = _GameSpace.make(REFERENCE)
        need(gs is not None and gs.arm == rig and len(bpy.data.actions) == 53, 'Actual saved53 rig required')
        need(not any(not c.mute for b in rig.pose.bones for c in b.constraints), 'Unmuted source constraints')
        need(all(b.rotation_mode == 'QUATERNION' for b in rig.pose.bones), 'Original quaternion bone modes required')
        original_state = (rig.animation_data.action.name, getattr(rig.animation_data, 'action_slot', None),
                          bpy.context.scene.frame_current, bpy.context.scene.frame_subframe)
        old_records = {a.name:A.digest(A.record(a)) for a in bpy.data.actions}
        old_assets = A.digest(I.asset_records(rig))
        need(old_assets == ORIGINAL_ASSET_SHA, 'Exact original full asset record differs from witness')
        old_material_users = material_users()
        need(len(old_material_users) == 12 and set(RETAIN_MATERIALS) <= old_material_users.keys(),
             'Original twelve materials required')
        need(all(old_material_users[n] == dict(users=0, fake_user=False, owners=[]) for n in RETAIN_MATERIALS),
             'Legacy retention is permitted only for the two exact zero-user, unreferenced materials')
        report['original_material_users'] = old_material_users
        c0 = bpy.data.collections['Costume 0']
        meshes = [o for o in c0.all_objects if o.type == 'MESH']
        root_weighted = []
        for obj in meshes:
            for vertex in obj.data.vertices:
                if any(obj.vertex_groups[g.group].name in ('joint_00', 'joint_01') and g.weight > 0
                       for g in vertex.groups):
                    root_weighted.append(obj.name); break
        report['rendered_root0_or_pelvis1_weighted_objects'] = root_weighted
        need(not root_weighted, 'Pelvis shift requires explicit treatment of directly root/pelvis-owned mesh')
        gloves = [o for o in c0.objects if o.type == 'MESH' and o.get('bomberman_sprite')
                  and any(g.name == 'joint_12' for g in o.vertex_groups)]
        need(len(gloves) == 1, 'Actual original right-glove quad required')
        glove = gloves[0]
        solids = [o for o in c0.objects if o.type == 'MESH' and o.get('bomberman_source_object')
                  and not o.get('bomberman_sprite')]
        feet = [o for o in solids if any(g.name in ('joint_18','joint_23') for g in o.vertex_groups)]
        need(len(feet)==2,'Actual two source shoe objects required')

        def sole_points():
            result={}
            for obj in feet:
                evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=evaluated.to_mesh()
                try:result[obj.name]=[gs.Ai@evaluated.matrix_world@v.co for v in mesh.vertices]
                finally:evaluated.to_mesh_clear()
            return result

        def sample(action_name, t):
            gs.use(bpy.data.actions[action_name])
            integer = math.floor(t)
            bpy.context.scene.frame_set(integer, subframe=t-integer)
            bpy.context.view_layer.update()
            local, global_, body = body_pose(gs, profile)
            basis = {b.name:b.matrix_basis.copy() for b in rig.pose.bones}
            channels = {b.name:(b.location.copy(), b.scale.copy(), b.rotation_quaternion.copy())
                        for b in rig.pose.bones}
            return dict(local=local, global_=global_, body=body, basis=basis, channels=channels)

        def glove_center():
            evaluated = glove.evaluated_get(bpy.context.evaluated_depsgraph_get())
            mesh = evaluated.to_mesh()
            try:
                return sum((evaluated.matrix_world@v.co for v in mesh.vertices), Vector())/len(mesh.vertices)
            finally:
                evaluated.to_mesh_clear()

        def restore_channels(channels):
            rig.animation_data.action = None
            for b in rig.pose.bones:
                location,scale,quaternion=channels[b.name]
                b.location=location
                b.rotation_quaternion=quaternion
                b.scale=scale
            bpy.context.view_layer.update()

        def set_body(index, desired, baseline, common, allow_location=False):
            b = rig.pose.bones[f'joint_{index:02d}']
            b.matrix = gs.A @ (common @ desired) @ gs.Ai @ gs.corr[b.name]
            if not allow_location:
                b.location = baseline['channels'][b.name][0]
            b.scale = baseline['channels'][b.name][1]
            bpy.context.view_layer.update()

        def solve_chain_once(hip, elbow, end, goal, baseline, common, pole, end_orientation=None, point=None):
            import numpy as np
            _, _, body = body_pose(gs, profile)
            h = body[hip].translation.copy()
            b = baseline['body']
            old_end = b[end]@point if point is not None else b[end].translation
            h64=np.asarray(h,dtype=np.float64);g64=np.asarray(goal,dtype=np.float64)
            va=np.linalg.solve(np.asarray(b[hip].to_3x3(),dtype=np.float64),
                               np.asarray(b[elbow].translation,dtype=np.float64)-np.asarray(b[hip].translation,dtype=np.float64))
            vb=np.linalg.solve(np.asarray(b[elbow].to_3x3(),dtype=np.float64),
                               np.asarray(old_end,dtype=np.float64)-np.asarray(b[elbow].translation,dtype=np.float64))
            l1,l2=float(np.linalg.norm(va)),float(np.linalg.norm(vb))
            report['active_IK_inputs'] = dict(hip=hip,elbow=elbow,end=end,head=list(h),goal=list(goal),
                first_length=l1,second_length=l2,distance=float(np.linalg.norm(g64-h64)),pole=list(pole))
            k = knee_point(h64,g64,l1,l2,pole)
            desired = body[hip].copy()
            desired3 = align(desired.to_3x3(),va,k-h64)
            for r in range(3):
                for c in range(3): desired[r][c] = desired3[r][c]
            set_body(hip, desired, baseline, common)
            _, _, body = body_pose(gs, profile)
            desired = body[elbow].copy()
            desired3 = align(desired.to_3x3(),vb,g64-np.asarray(body[elbow].translation,dtype=np.float64))
            for r in range(3):
                for c in range(3): desired[r][c] = desired3[r][c]
            set_body(elbow, desired, baseline, common)
            if end_orientation is not None:
                set_body(end, end_orientation, baseline, common)

        def solve_chain(hip,elbow,end,goal,baseline,common,pole,end_orientation=None,point=None):
            import numpy as np
            solve_chain_once(hip,elbow,end,goal,baseline,common,pole,end_orientation,point)
            if end_orientation is None:
                return
            target=np.asarray(goal,dtype=np.float64);aim=target.copy()
            names=[f'joint_{i:02d}' for i in (hip,elbow,end)]
            initial={name:rig.pose.bones[name].rotation_quaternion.copy() for name in names}
            best=None;attempts=[]
            for iteration in range(4):
                _,_,body=body_pose(gs,profile)
                actual=body[end]
                error=matrix_error(actual,end_orientation)
                rotations={name:rig.pose.bones[name].rotation_quaternion.copy() for name in names}
                max_angle=0.
                for name in names:
                    a=np.asarray(initial[name],dtype=np.float64);b=np.asarray(rotations[name],dtype=np.float64)
                    a/=np.linalg.norm(a);b/=np.linalg.norm(b)
                    if np.dot(a,b)<0:b=-b
                    angle=4*math.asin(min(1.,float(np.linalg.norm(a-b))/2))
                    max_angle=max(max_angle,angle)
                attempts.append(dict(iteration=iteration,declared_goal=target.tolist(),internal_aim=aim.tolist(),
                    actual_foot_matrix=[list(v) for v in actual],matrix_error=error,
                    max_rotation_correction_radians=max_angle,
                    rotation_quaternions={name:list(q) for name,q in rotations.items()}))
                need(max_angle<=1e-4,'Foot numerical angular refinement exceeded its declared domain')
                if best is None or error<best[0]:best=(error,rotations)
                if error<=EPS/2 or iteration==3:
                    break
                residual=target-np.asarray(actual.translation,dtype=np.float64)
                need(float(np.linalg.norm(residual))<=.001,'Foot residual is not a tiny numerical IK error')
                aim+=residual
                need(float(np.linalg.norm(aim-target))<=.001,'Foot internal aim correction exceeded numerical domain')
                solve_chain_once(hip,elbow,end,aim,baseline,common,pole,end_orientation,point)
            for name,q in best[1].items():rig.pose.bones[name].rotation_quaternion=q
            bpy.context.view_layer.update()
            _,_,body=body_pose(gs,profile)
            report.setdefault('foot_angular_refinements',[]).append(dict(
                context=dict(report.get('active_construction',{})),chain=[hip,elbow,end],
                attempts=attempts,best_actual_error=best[0],
                restored_best_actual_error=matrix_error(body[end],end_orientation),
                internal_margin=EPS/2,outer_acceptance_bound=EPS,
                no_location_scale_root_or_foot_translation_counter=True))

        arm_ref = sample(owned['GRAB_NATIVE_V1']['action'], 8)
        visual_point = Vector(selected['source_visual_centroid_local'])
        actual_ref_visual = gs.Ai@glove_center()
        ref_centre = arm_ref['body'][12]@visual_point
        report['actual_visual_glove_goal_reference']=dict(local_point=list(visual_point),
            planned_model=list(ref_centre),actual_evaluated_model=list(actual_ref_visual),
            numeric_residual=(ref_centre-actual_ref_visual).length,
            collision_local_point_3_2_1_unchanged=True)
        arm_pole = pole_of(arm_ref['body'][10].translation, arm_ref['body'][11].translation, ref_centre)
        leg_ref = sample(owned['CROUCH_DOWN']['action'], float(owned['CROUCH_DOWN']['ticks']))
        leg_poles = {(h,k,f):pole_of(leg_ref['body'][h].translation, leg_ref['body'][k].translation,
                                   leg_ref['body'][f].translation) for h,k,f in ((15,16,18),(20,21,23))}
        report['reference_poles'] = dict(arm_action=owned['GRAB_NATIVE_V1']['action'], arm_tick=8,
            arm=list(arm_pole), leg_action=owned['CROUCH_DOWN']['action'], leg_tick=owned['CROUCH_DOWN']['ticks'],
            legs={str(k):list(v) for k,v in leg_poles.items()})
        peak_goal = Vector(selected['model_visual_glove_centroid_target'])
        recipe = next(r for r in plan['rows'] if r['name'] == 'C-lunge-study')
        variants, peak_basis, peak_channels, baseline_rows = {}, None, None, {}
        for spec in plan['variants']:
            slot, duration = spec['slot'], spec['duration']
            need(spec['action'] not in bpy.data.actions, 'Append-only candidate Action names required')
            poses = []
            for tick in range(duration+1):
                report['active_construction'] = dict(slot=slot, tick=tick)
                base = sample(owned[spec['parent']]['action'], tick)
                baseline_rows[(slot,tick)] = base
                old_glove = glove_center()
                if spec['parent'] == 'GRAB_NATIVE_V1':
                    weight = smooth(tick/8) if tick < 8 else 1. if tick <= 11 else 1-smooth((tick-11)/17)
                else:
                    weight = 1-smooth(tick/12)
                restore_channels(base['channels'])
                if spec['parent'] == 'GRAB_PULL_NATIVE_V1' and tick == 0:
                    need(peak_basis is not None, 'New Grab8 must precede Pull0')
                    restore_channels(peak_channels)
                elif weight > 0:
                    forward = recipe['visual_pelvis1_forward']*weight
                    lower = 0.
                    for h,k,f in ((15,16,18),(20,21,23)):
                        H,K,F = (base['body'][i].translation for i in (h,k,f))
                        length = (K-H).length+(F-K).length
                        reach = length*(1-recipe['leg_reach_reserve_fraction']*weight)
                        horizontal = (H.x-F.x)**2+(H.z+forward-F.z)**2
                        need(reach*reach > horizontal, 'Pelvis trial exceeds own leg reach')
                        lower = max(lower, H.y-F.y-math.sqrt(reach*reach-horizontal), 0.)
                    shift = Vector((0,-lower,forward))
                    common = base['global_']['joint_00']@base['body'][0].inverted()
                    desired = base['body'][1].copy(); desired.translation += shift
                    set_body(1, desired, base, common, allow_location=True)
                    yaw = Matrix.Rotation(math.radians(recipe['torso_model_yaw_delta_degrees'])*weight, 3, 'Y')
                    desired = base['body'][2].copy(); desired.translation += shift
                    rot = yaw@desired.to_3x3()
                    for r in range(3):
                        for c in range(3): desired[r][c] = rot[r][c]
                    set_body(2, desired, base, common)
                    for h,k,f in ((15,16,18),(20,21,23)):
                        solve_chain(h,k,f,base['body'][f].translation,base,common,leg_poles[(h,k,f)],
                                    end_orientation=base['body'][f])
                    _, _, current = body_pose(gs, profile)
                    old_centre = base['body'][12]@visual_point
                    goal = old_centre.lerp(peak_goal,weight)
                    transformed_pole = current[2].to_3x3()@arm_ref['body'][2].to_3x3().inverted()@arm_pole
                    solve_chain(10,11,12,goal,base,common,transformed_pole,point=visual_point)
                    new_glove = glove_center()
                    heavy = rig.pose.bones['joint_24']
                    desired_heavy = heavy.matrix.copy()
                    anchor = weight if spec['parent']=='GRAB_NATIVE_V1' else 1.
                    desired_heavy.translation += anchor*(new_glove-old_glove)
                    heavy.matrix = desired_heavy
                    heavy.rotation_quaternion = base['channels']['joint_24'][2]
                    heavy.scale = base['channels']['joint_24'][1]
                    bpy.context.view_layer.update()
                local, global_, body = body_pose(gs, profile)
                foot_error = max(matrix_error(body[i],base['body'][i]) for i in (18,23))
                root_error = max(matrix_error(local[n],base['local'][n]) for n in ('joint_00','TransN','XRotN','YRotN'))
                translation_error = max(abs(local[f'joint_{i:02d}'][r][3]-base['local'][f'joint_{i:02d}'][r][3])
                                        for i in range(25) if i not in (1,24) for r in range(3))
                links = [(10,11),(11,12),(15,16),(16,18),(20,21),(21,23)]
                lengths = {f'{a}-{b}':(body[b].translation-body[a].translation).length for a,b in links}
                length_error = max(abs(v-(base['body'][int(k.split('-')[1])].translation-
                                         base['body'][int(k.split('-')[0])].translation).length)
                                   for k,v in lengths.items())
                scale_error=max(abs(b.scale[i]-base['channels'][b.name][1][i])
                                for b in rig.pose.bones for i in range(3))
                exporter_translation_error=translation_error
                details=numeric_guard_details(base,local,body,rig,gs)
                translation_error=details['physical_translation']['error']
                posed_world_length_error=length_error
                length_error=details['physical_fixed_chain']['error']
                report['integer_rows'].append(dict(slot=slot,tick=tick,weight=weight,guard_details=details,
                    exporter_inverse_world_F32_translation_error=exporter_translation_error,
                    foot_matrix_error=foot_error,root_common_local_error=root_error,
                    physical_local_translation_error=translation_error,posed_world_head_lengths=lengths,
                    physical_fixed_chain_lengths={str(row['chain']):[row['before'],row['after']]
                                                  for row in details['physical_fixed_chain_rows']},
                    physical_length_error=length_error,posed_world_head_length_error=posed_world_length_error,
                    source_basis_scale_error=scale_error,
                    source_basis_scale_F32_words={b.name:[struct.pack('>f',float(v)).hex() for v in b.scale]
                                                  for b in rig.pose.bones},
                    hand_point_model=list(body[12]@Vector((3,2,1))),
                    heavy_origin_model=list(body[24].translation)))
                need(details['physical_translation']['basis_location_words_exact'],
                     'Physical basis-location words changed outside pelvis1/heavy24')
                need(details['basis_scale_words_exact'],'Source basis-scale words changed')
                need(max(foot_error,root_error,translation_error,length_error,scale_error) <= EPS,
                     'Integer feet/root/physical-link source guard exceeded2e-5')
                basis = {b.name:b.matrix_basis.copy() for b in rig.pose.bones}
                channels = {b.name:(b.location.copy(),b.scale.copy(),b.rotation_quaternion.copy()) for b in rig.pose.bones}
                if spec['parent']=='GRAB_NATIVE_V1' and tick==8:
                    peak_basis=basis;peak_channels=channels
                if spec['parent']=='GRAB_NATIVE_V1' and tick==11:
                    need(max(matrix_error(basis[n],peak_basis[n]) for n in basis)<=EPS,'Grab8/11 join differs')
                poses.append(channels)
            action = bpy.data.actions.new(spec['action']); action.use_fake_user=True
            for key in bpy.data.actions[owned[spec['parent']]['action']].keys():
                action[key] = bpy.data.actions[owned[spec['parent']]['action']][key]
            action['bomberman_native_slot']=slot
            action['bomberman_unbound_lunge_study']=True
            gs.use(action)
            for tick,channels in enumerate(poses):
                bpy.context.scene.frame_set(tick)
                for b in rig.pose.bones:
                    location,scale,quaternion=channels[b.name]
                    b.location=location
                    b.rotation_quaternion=quaternion
                    b.scale=scale
                    for prop in ('location','rotation_quaternion','scale'):
                        b.keyframe_insert(prop,frame=tick,group=b.name)
            for curve in A.curves(action):
                for key in curve.keyframe_points:key.interpolation='LINEAR'
            for marker in bpy.data.actions[owned[spec['parent']]['action']].pose_markers:
                action.pose_markers.new(marker.name).frame=marker.frame
            variants[slot]=dict(action=action.name,record_sha256=A.digest(A.record(action)),duration=duration)
        need(len(bpy.data.actions)==55,'Actual old53 plus two appended variants required')
        # Quarter interpolation is observed, not corrected with extra translations or keys.
        for spec in plan['variants']:
            slot=spec['slot']
            for quarter in range(spec['duration']*4+1):
                tick=quarter/4
                base=sample(owned[spec['parent']]['action'],tick)
                baseline_soles=sole_points()
                candidate=sample(spec['action'],tick)
                candidate_soles=sole_points()
                need(set(candidate_soles)==set(baseline_soles),'Sole ownership changed')
                need(all(len(candidate_soles[n])==len(baseline_soles[n]) for n in candidate_soles),'Sole topology changed')
                worst_sole=max(((v-u).length,n,i) for n,pts in candidate_soles.items()
                               for i,(v,u) in enumerate(zip(pts,baseline_soles[n])))
                sole_witness=dict(error=worst_sole[0],object=worst_sole[1],vertex=worst_sole[2],
                    before=list(baseline_soles[worst_sole[1]][worst_sole[2]]),
                    after=list(candidate_soles[worst_sole[1]][worst_sole[2]]))
                sole_error=max((v-u).length for name,points in candidate_soles.items()
                               for v,u in zip(points,baseline_soles[name]))
                body=candidate['body']
                foot_error=max(matrix_error(body[i],base['body'][i]) for i in (18,23))
                floor=float('inf');floor_witness=None
                deps=bpy.context.evaluated_depsgraph_get()
                for obj in solids:
                    evaluated=obj.evaluated_get(deps);mesh=evaluated.to_mesh()
                    try:
                        for index,vertex in enumerate(mesh.vertices):
                            point=gs.Ai@evaluated.matrix_world@vertex.co
                            if point.y<floor:
                                floor=point.y;floor_witness=dict(object=obj.name,vertex=index,point=list(point),source_vertex=list(vertex.co))
                    finally:evaluated.to_mesh_clear()
                report['quarter_rows'].append(dict(slot=slot,tick=tick,
                    whole_foot_matrix_interpolation_error=foot_error,
                    actual_source_shoe_vertex_drift=sole_error,source_solid_min_y=floor,
                    sole_drift_witness=sole_witness,source_floor_witness=floor_witness))
                need(floor >= -2. and sole_error <= 2.,'Quarter floor/sole source trial exceeds2 units')
        joins=[]
        report['all25_joins']=joins
        for left,right in (((plan['variants'][0]['action'],0),(owned['GRAB_NATIVE_V1']['action'],0)),
                           ((plan['variants'][0]['action'],28),(owned['GRAB_NATIVE_V1']['action'],28)),
                           ((plan['variants'][1]['action'],12),(owned['GRAB_PULL_NATIVE_V1']['action'],12)),
                           ((plan['variants'][0]['action'],8),(plan['variants'][0]['action'],11)),
                           ((plan['variants'][0]['action'],8),(plan['variants'][1]['action'],0))):
            aa=sample(*left)['body'];bb=sample(*right)['body']
            error=max(matrix_error(aa[i],bb[i]) for i in range(25))
            detail=worst_matrix({str(i):aa[i] for i in range(25)},{str(i):bb[i] for i in range(25)})
            joins.append(dict(left=left,right=right,all25_matrix_error=error,worst=detail))
            need(error<=EPS,'All25 endpoint/Pull join differs')
        gs.use(bpy.data.actions[original_state[0]])
        bpy.context.scene.frame_set(original_state[2],subframe=original_state[3])
        bpy.context.view_layer.update()
        need(old_records=={n:A.digest(A.record(bpy.data.actions[n])) for n in old_records},'Original53 Action changed')
        need(A.digest(I.asset_records(rig))==old_assets,'Source assets/rig changed')
        need(material_users() == old_material_users, 'Material ownership or persistence flags changed during study')
        for name in RETAIN_MATERIALS:
            bpy.data.materials[name].use_fake_user = True
        expected_material_users = {name: dict(row) for name,row in old_material_users.items()}
        for name in RETAIN_MATERIALS:
            expected_material_users[name] = dict(users=1, fake_user=True, owners=[])
        need(material_users() == expected_material_users, 'Only two exact fake-user retention flags may change')
        need(A.digest(I.asset_records(rig)) == old_assets, 'Full asset record changed while retaining orphan materials')
        report['saved_material_users_expected'] = expected_material_users
        candidate=out/'bomberman-grab-lower-reach-source55.blend'
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(candidate),relative_remap=False)
        candidate_sha=sha(candidate.read_bytes())
        bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False)
        rig=bpy.data.objects['fighter'];gs=_GameSpace.make(REFERENCE)
        need(len(bpy.data.actions)==55 and all(A.digest(A.record(bpy.data.actions[n]))==h for n,h in old_records.items()),
             'Saved55 original53 records changed')
        need(all(A.digest(A.record(bpy.data.actions[v['action']]))==v['record_sha256'] for v in variants.values()),
             'Saved candidate Action readback differs')
        need(A.digest(I.asset_records(rig))==old_assets,'Saved55 assets readback differs')
        readback_material_users = material_users()
        report['saved_material_users_readback'] = readback_material_users
        need(readback_material_users == expected_material_users,
             'Saved material ownership or explicit retention flags differ')
        report.update(passed=True,source_saved=True,candidate=str(candidate),candidate_sha256=candidate_sha,
            source_Actions=55,original53_Action_sha256=old_records,assets_sha256=old_assets,
            variants=variants,all25_joins=joins,native_wordscale_readback_pending=True,
            full_source_packed_bound2_and_native_R30_and_front_side_visual_pending=True)
    except BaseException:
        report['exception']=traceback.format_exc()
        raise
    finally:
        primary=sys.exc_info()[1];checks={};errors=[]
        for name,fn in (
            ('source276_RAW_exact',lambda:V2.snapshot(source,276)==before),
            ('plan_RAW_exact',lambda:plan_path.read_bytes()==plan_raw),
            ('asset_retention_witness_RAW_exact',lambda:witness_path.read_bytes()==witness_raw),
            ('lower_source_feasibility_RAW_exact',lambda:feasibility_path.read_bytes()==feasibility_raw),
            ('prior_high_glove_HOLD_RAW_exact',lambda:hold_path.read_bytes()==hold_raw),
            ('build_receipt_RAW_exact',lambda:build_path.read_bytes()==build_raw),
            ('declared_helpers_RAW_exact',lambda:helpers=={n:sha(path(ROOT/n).read_bytes())for n in HELPERS}),
            ('plan_dependencies_RAW_exact',lambda:all(sha(Path(n).read_bytes())==h for n,h in dependencies.items()))):
            try:checks[name]=fn()
            except Exception as error:errors.append(name+': '+repr(error))
        report['final_protection']=dict(checks=checks,errors=errors)
        if primary is not None or errors or not all(checks.values()):report['passed']=False
        try:
            path(out)
            with(out/'source-lunge-study.json').open('x',encoding='utf-8')as f:
                json.dump(report,f,indent=2,allow_nan=False);f.write('\n')
        except Exception:
            if primary is None:raise
            print('Source lunge study receipt unavailable',file=sys.stderr)
        if primary is None and not report['passed']:raise ValueError('Source study input protection failed')
    print(json.dumps(dict(passed=True,candidate_sha256=report['candidate_sha256'],source_Actions=55)),flush=True)


if __name__=='__main__':main()
