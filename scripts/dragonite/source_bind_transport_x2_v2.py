"""Actual Blender source bind versus distinct engine-profile bind transport.

No source pose is replaced. Native targets are a separately archived hypothesis
until new packets and the actual ordinary native player pass their own gates.
"""
from pathlib import Path
import json
import numpy as np
from scripts.dragonite import motion_x2_support_v3 as X
from scripts.dragonite import native_model_data_v1 as D

ROOT=Path(__file__).resolve().parents[2]
WITNESS=ROOT/'artifacts/dragonite/source-bind-witness-v1/source-bind-witness.json'
WITNESS_SHA256='caa36b9b196b5dae78d2c993730f7747d50243ab0b2ae65df88ee430f21c11de'
FAILED_SOURCE578=ROOT/'artifacts/dragonite/motion-x2-source578-v2/source578.json'
FAILED_SOURCE578_SHA256='9518d697e48635e69f73bbd097ebbdac182b8aff0cb4301ae2223044ef51070e'
ACTUAL_CORRECTED_SOURCE578_SHA256='08f672d6759e4815d48b96db758cc2ecad81a91184d23ab84ceea3949fbaff07'
ACTUAL_MATCHED_BIND_EXPORT_SHA256=None
ACTUAL_NATIVE9_POSITIVE=None
ACTUAL_NATIVE_FULL578_POSITIVE=None


def require_witness(study):
    author,fit=X.require_author(study);w=D.read(WITNESS)
    D.need(D.sha(WITNESS)==WITNESS_SHA256 and w['completed'] and not w['source_modified'] and
        not w['source578_or_native_qualified'] and w['actual_author_sha256']==D.sha(Path(study)/'authoring.json') and
        w['failed578_sha256']==FAILED_SOURCE578_SHA256==D.sha(FAILED_SOURCE578) and
        w['all785_weights_match_profile_owner'] and len(w['all578_actual_source_bind_rigid_rows'])==578 and
        all(r['frames_bit_exact'] and r['source_cloud_bit_exact']for r in w['fresh_source_witness']) and
        w['maximum_actual_source_bind_rigid_world']<=.003,
        'Exact actual785/7fresh/578 source-bind witness required; it is not a native or fresh full source pass')
    path=FAILED_SOURCE578.parent/'actual-source578-clouds.npz'
    D.need(D.sha(path)==w['failed_clouds_sha256'],'Preserved actual failed578 archive changed')
    return author,fit,w


def measured_source_bind(rig,fit,witness):
    conversion=np.asarray(fit['authoring_to_runtime']);axis=conversion[:3,:3]/fit['uniform_native_units_per_source_unit'];bind=[]
    for row in fit['joints']:
        source=np.asarray(rig.matrix_world@rig.data.bones[row['name']].matrix_local)
        native=np.eye(4);native[:3,:3]=axis@source[:3,:3];native[:3,3]=(conversion@np.r_[source[:3,3],1])[:3];bind.append(native)
    bind=np.asarray(bind)
    D.need(bind.shape==(32,4,4) and np.array_equal(bind,np.asarray(witness['actual_saved_Blender_bind_native'])),
        'Actual saved source bind changed; no profile-bind or synthesized rest fallback')
    return bind


def native_targets(source_world,source_bind,fit):
    source_world=np.asarray(source_world,np.float64);source_bind=np.asarray(source_bind,np.float64)
    engine_bind=np.asarray([r['bind_world_native']for r in fit['joints']],np.float64)
    D.need(source_world.shape==source_bind.shape==engine_bind.shape==(32,4,4) and
        np.isfinite(source_world).all() and np.isfinite(source_bind).all() and np.isfinite(engine_bind).all(),
        'All actual32 complete finite source/bind/profile matrices required')
    return source_world@np.linalg.inv(source_bind)@engine_bind


def require_samples(path,study):
    D.need(ACTUAL_CORRECTED_SOURCE578_SHA256 is not None and D.sha(path)==ACTUAL_CORRECTED_SOURCE578_SHA256,
        'Literal actual corrected fresh-source578 positive required; failed578/witness is insufficient')
    author,fit,w=require_witness(study);p=D.read(path)
    D.need(p['schema']=='dragonite-x2-actual-source-bind-evaluated-source578-v2' and p['pass_all'] and
        p['actual_quarters']==578 and p['actual_source_sha256']==author['candidate_sha256'] and
        p['actual_author_sha256']==D.sha(Path(study)/'authoring.json') and p['actual_source_bind_witness_sha256']==WITNESS_SHA256 and
        p['helper_sha256']==D.sha(ROOT/'scripts/dragonite/sample_source_motion_x2_v4.py') and
        p['native_target_formula']=='actual_source_world @ inverse(actual_Blender_source_bind) @ native_profile_bind' and
        p['native_targets_separately_archived_not_substituted_for_source'] and
        p['all_fresh_source578_positions_normals_and_frames_bit_exact_failed_reference'] and
        p['maximum_errors']['rigid']<=.003 and p['minimum_body_floor_world']>=-2. and not p['violations'] and
        len(p['loops'])==2 and all(r['error_world']<=2. for r in p['loops']) and not p['native_executed'],
        'Actual unchanged-source578/rigidity/feet/floor/loops must pass separately')
    expected=[(slot,q/4)for slot,c in X.CLIPS.items()for q in range(4*c['duration']+1)]
    D.need([(r['slot'],r['tick'])for r in p['rows']]==expected,'Every source578 identity/order required')
    archive=Path(path).parent/'actual-source578-clouds.npz'
    D.need(D.sha(archive)==p['source_clouds_sha256'],'Actual corrected source cloud archive changed')
    with np.load(archive,allow_pickle=False)as z:data={k:z[k]for k in z.files}
    for name,shape in(('source_native',(578,785,3)),('source_frames',(578,32,4,4)),('native_target_frames',(578,32,4,4)),
        ('source_actual_bind',(32,4,4)),('source_native_normals',(578,4662,3))):
        D.need(data[name].shape==shape and data[name].dtype==np.float64 and np.isfinite(data[name]).all(),
            'Actual Float64 source/archive bind target data missing: '+name)
    D.need(np.array_equal(data['source_actual_bind'],np.asarray(w['actual_saved_Blender_bind_native'])),
        'Source bind archive differs from actual witness')
    # The literal producer receipt and complete archive SHA protect the exact
    # saved target bytes. Do not demand bit-identical inverse roundtrips across
    # Blender/venv NumPy builds as a substitute for the separate native gates.
    return author,fit,p,data
