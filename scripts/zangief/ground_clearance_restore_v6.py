"""Character-local exact XYZ channel restore; original global apply stays frozen."""
import hashlib,json,math,struct
from pathlib import Path
import bpy
from scripts.zangief import ground_reach_data_v2 as D

WITNESS=D.ROOT/'artifacts/zangief/ground-clearance-guard-diagnosis-v1/witness-v1/guard-witness.json'
WITNESS_SHA='f1cf35194bd9a5dd5000281506d10fe1520f41e1c9aa2fe9755cdf92725bdd9f'
REVIEW=WITNESS.with_name('root-guard-restore-witness-review-v1.json')
REVIEW_SHA='3d1ecc6e20f6a5b9b667faf0f8efc33e84bb3418d4f26c71780e97bd48b144e1'
TARGET=('GROUND_WALK_MIDDLE',18)
NAMES=('root','pelvis','spine','shoulder.L','upper_arm.L','forearm.L','hand.L','neck','head','shoulder.R',
       'upper_arm.R','forearm.R','hand.R','item_light','accessory','hip.L','thigh.L','shin.L','ankle.L','foot.L',
       'hip.R','thigh.R','shin.R','ankle.R','foot.R','item_heavy')
MESSAGE='Original other-local/both-wholefoot source guard failed'
EVENTS=[]
LAST_RESTORE=None
RUNTIME_AUTHORITY=None


def words(values):return list(struct.unpack('>'+str(len(values))+'I',struct.pack('>'+str(len(values))+'f',*values)))
def matrix(value):return[[float(value[i][j])for j in range(4)]for i in range(4)]
def matrix_words(value):return words([float(value[i][j])for i in range(4)for j in range(4)])
def word_digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def causal_guard():
    D.need(D.sha(WITNESS)==WITNESS_SHA and D.sha(REVIEW)==REVIEW_SHA,'Actual old restore witness/root literals required')
    witness,review=D.read(WITNESS),D.read(REVIEW);first=witness['first_guard']
    D.need(witness['diagnostic_completed']and witness['original_negative_reproduced_at_same_first_slot_tick_trial']and
           witness['preserved_original30_Actions_assets_source30_saved_file_current43_and_protected23']and
           witness['actual_pose_bone_names']==list(NAMES)and
           (first['slot'],first['tick'],first['fraction'],first['up'],first['angle'],first['cost'])==(*TARGET,0.,0.,0.,0.)and
           first['other']==2**-24 and first['worst_other_local']['bone']=='spine'and
           first['worst_other_local']['worst']['component']==[0,0]and
           review['schema']=='zangief-root-first-guard-matrix-restore-witness-review-v1'and
           review['actual_witness_sha256']==WITNESS_SHA and review['change_first_appears_after_original_apply_before_pelvis_or_solver']and
           review['accepted_for_distinct_bit_exact_pose_restore_preparation_only']and
           review['actual_full1347_visual_native_GPU_positive']is None,
           'Measured matrix decomposition cause, not a changed solver or tolerance, required')
    return witness


def capture(rig):
    values={}
    for bone in rig.pose.bones:
        D.need(bone.rotation_mode=='XYZ','Only the actual own26 XYZ channel contract may be restored')
        location=list(bone.location);rotation=list(bone.rotation_euler);scale=list(bone.scale)
        D.need(all(math.isfinite(x)for x in location+rotation+scale+list(sum(matrix(bone.matrix_basis),[]))+list(sum(matrix(bone.matrix),[]))),
               'Finite complete source channels and matrices required')
        values[bone.name]=dict(location=location,rotation=rotation,scale=scale,rotation_mode=bone.rotation_mode,
            channel_words=words(location+rotation+scale),basis=matrix(bone.matrix_basis),world=matrix(bone.matrix),
            basis_words=matrix_words(bone.matrix_basis),world_words=matrix_words(bone.matrix))
    D.need(len(values)==26 and set(values)==set(NAMES),
           'Exact complete26 source names/cardinality required, no subset projection')
    return values


def compare(actual,expected):
    D.need(set(actual)==set(expected)and len(actual)==26,'Complete26 pose comparison required')
    rows={}
    for name,row in actual.items():
        before=expected[name];changes=[]
        for field in('channel_words','basis_words','world_words'):
            D.need(len(row[field])==len(before[field])==(9 if field=='channel_words'else 16),
                   'Exact complete scalar/matrix word cardinality required')
            for index,(old,new)in enumerate(zip(before[field],row[field])):
                if old!=new:changes.append(dict(field=field,index=index,component=None if field=='channel_words'else[index//4,index%4],
                    expected_word=hex(old),actual_word=hex(new)))
        rows[name]=dict(exact=not changes and row['rotation_mode']==before['rotation_mode'],differences=changes,
            basis_maximum=max(abs(row['basis'][i][j]-before['basis'][i][j])for i in range(4)for j in range(4)),
            world_maximum=max(abs(row['world'][i][j]-before['world'][i][j])for i in range(4)for j in range(4)))
    return dict(all26_exact=all(row['exact']for row in rows.values()),bones=rows)


def restore(rig,expected,label):
    global LAST_RESTORE
    D.need(len(expected)==26 and set(expected)==set(b.name for b in rig.pose.bones),'Exact own26 restore target required')
    rig.animation_data.action=None
    for bone in rig.pose.bones:
        row=expected[bone.name]
        D.need(row['rotation_mode']=='XYZ'and bone.rotation_mode=='XYZ','Never convert a source rotation mode')
        bone.location=row['location'];bone.rotation_euler=row['rotation'];bone.scale=row['scale']
    bpy.context.view_layer.update();actual=capture(rig);comparison=compare(actual,expected)
    LAST_RESTORE=dict(label=label,**comparison)
    D.need(comparison['all26_exact'],'Exact channel restore failed all26 basis/world word guard: '+str(LAST_RESTORE))
    event=dict(label=label,all26_channel_basis_world_words_exact=True,pose_word_sha256=word_digest(
        {n:{k:row[k]for k in('channel_words','basis_words','world_words')}for n,row in expected.items()}))
    EVENTS.append(event);return event


def require_runtime_proof():
    D.need(RUNTIME_AUTHORITY is not None,'Actual readonly exact-restore witness/root review required before full matched study')
    proof_path,proof_sha,root_path,root_sha=RUNTIME_AUTHORITY
    D.need(all(isinstance(x,str)and len(x)==64 for x in(proof_sha,root_sha))and
           D.sha(proof_path)==proof_sha and D.sha(root_path)==root_sha,'Literal actual runtime restore proof/root hashes required')
    proof,root=D.read(proof_path),D.read(root_path)
    D.need(proof['schema']=='zangief-source30-exact-channel-restore-runtime-control-v6'and proof['diagnostic_completed']and
           proof['old_original_compound_guard_rejected']and proof['source_original_matches_actual_old_witness_all26_words']and
           proof['baseline_restore_all26_exact']and proof['post_original_solver_other_equals_zero']and
           proof['chosen_restore_all26_exact']and proof['original30_Actions_assets_source30_current43_old7_and23_preserved']and
           proof['restore_helper_sha256']==D.sha(__file__)and proof['actual_old_witness_sha256']==WITNESS_SHA and
           proof['helper_sha256']==D.sha(D.ROOT/'scripts/zangief/probe_clearance_restore_v6.py')and
           root['schema']=='zangief-root-actual-exact-channel-restore-review-v6'and
           root['actual_restore_witness_sha256']==proof_sha and root['restore_helper_sha256']==D.sha(__file__)and
           root['all26_baseline_and_chosen_channel_basis_world_words_exact']and
           root['original_other0_foot2e_minus5_solver_caps_cost_and_full1347_bounds_unchanged']and
           root['accepted_for_same_helper_full1347_inmemory_study_only']and
           root['source35_author_visual_native_GPU_positive']is None,
           'Actual same-helper exact restore control permits only fresh full1347 unsaved matched study')
    return proof_sha,root_sha
