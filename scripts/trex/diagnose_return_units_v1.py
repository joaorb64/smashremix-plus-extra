"""Trace original source-basis2e-5 units, without changing the failed guard.

Native local basis is transported to each original source-bone frame. Raw
native FK failures and primary ROM-LUT closure differences remain evidence.
No packet, source scene, acceptance record or native CPU state is modified.
"""
from pathlib import Path
import sys
import json
import hashlib
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.trex import native33_selected as S
from scripts.trex.diagnose_selected_scene_v1 import require,ROM,ROM_SHA
from scripts.dragonite.diagnose_native_bind_v1 import PrimaryLookup,local_matrix


def diagnose(candidate):
    proof,profile=require(candidate);rows=profile['joints']
    author_path=ROOT/'artifacts/trex/source-motion-v3/authoring.json'
    audit_path=ROOT/'artifacts/trex/source-motion-audit-v3/source-motion-audit.json'
    author,audit=S.read(author_path),S.read(audit_path)
    S.need(S.sha(author_path)==S.AUTHOR and S.sha(audit_path)==S.AUDIT and audit['source_physical_pass'] and
        audit['maximum']['return_basis']<=2e-5,'Original actual source43 local-basis return guard must remain passed and unchanged')
    source_rig=author['preserved_assets']['rigs']['TrexAuthoringRig43']
    S.need(np.array_equal(source_rig['world'],np.eye(4)),'Source-bone units require explicit measured rig world frame')
    inverse=np.linalg.inv(profile['candidate_authoring_to_model']);bind=np.asarray([r['bind_world_native']for r in rows])
    conversion=np.asarray(profile['candidate_authoring_to_model']);scale=profile['model_units_per_source_unit']
    transport=[];rest_local=[]
    for row in rows:
        source_rest=np.asarray(source_rig['bones'][row['source_role']]['matrix'])
        h=np.linalg.inv(source_rest)@inverse@bind[row['index']]
        transport.append((h,np.linalg.inv(h)))
        parent=row['parent'];rest_local.append(bind[row['index']]if parent is None else np.linalg.inv(bind[parent])@bind[row['index']])
    inverse_local=[np.linalg.inv(m)for m in rest_local]
    S.need(S.sha(ROM)==ROM_SHA,'Exact captured native LUT required');lookup=PrimaryLookup(ROM.read_bytes())
    def basis(values,use_lookup):
        result=[]
        for i,(value,(h,hi))in enumerate(zip(values,transport)):
            if use_lookup:local=local_matrix(np.asarray(value,np.float32),lookup)
            else:local=S.JA.matrix(dict(zip(S.JA.EDITABLE,map(float,np.asarray(value,np.float32)))))
            result.append(h@inverse_local[i]@local@hi)
        return np.asarray(result)
    result={}
    for slot,spec in S.SPECS.items():
        packet=proof['clips'][slot];path=candidate/'animations'/(slot+'.bin')
        S.need(S.sha(path)==packet['sha256'],'Actual failed packet changed')
        rest=np.asarray([[r['bind_local_values'][k]for k in S.JA.EDITABLE]for r in rows])
        decoded=S.decoded_clip(path.read_bytes(),packet['internal_head'],rest,spec['duration']*8+5)
        first=basis(decoded[0],False);first_lookup=basis(decoded[0],True)
        maxima=dict(local_source_translation=0.,dimensionless_rotation_scale=0.,primary_LUT_local_source_translation=0.,primary_LUT_dimensionless_rotation_scale=0.)
        worst={}
        checks=[spec['duration']*4]if spec['loop']else range(spec['return_tick']*4,len(decoded))
        for q in checks:
            plain=np.abs(basis(decoded[q],False)-first);lut=np.abs(basis(decoded[q],True)-first_lookup)
            for key,delta in [('local_source_translation',plain[:,:3,3]),('dimensionless_rotation_scale',plain[:,:3,:3]),
                ('primary_LUT_local_source_translation',lut[:,:3,3]),('primary_LUT_dimensionless_rotation_scale',lut[:,:3,:3])]:
                value=float(delta.max())
                if value>maxima[key]:
                    index=np.unravel_index(delta.argmax(),delta.shape);maxima[key]=value
                    worst[key]=dict(tick=q/4,joint=int(index[0]),name=rows[index[0]]['name'],component=list(map(int,index[1:])),value=value)
        result[slot]=dict(maximum=maxima,worst=worst,unchanged_source_meaning_threshold=2e-5,
            typed_continuous_Float32_return_within_original_source_units=max(maxima['local_source_translation'],maxima['dimensionless_rotation_scale'])<=2e-5,
            primary_ROM_LUT_return_within_same_source_units=max(maxima['primary_LUT_local_source_translation'],maxima['primary_LUT_dimensionless_rotation_scale'])<=2e-5,
            native_CPU_executed=False,raw_global_native_return_matrix_failure_preserved=proof['maximum']['return_matrix'])
    return dict(schema='trex-return-threshold-original-source-units-diagnosis-v1',native_CPU_executed=False,
        original_source_guard=dict(path='scripts/trex/audit_rotary_motion_v2.py',method='max abs(source.pose.bone.matrix_basis - first basis), all43 bones at endpoint/allquiet ticks',
            source_units='Local source-bone translations; dimensionless rotation/scale. Source rig world measured identity.',threshold=2e-5,
            actual_source866_proof_sha256=S.sha(audit_path),actual_source_return_basis=audit['maximum']['return_basis']),
        incorrect_new_observer=dict(path='scripts/trex/prepare_selected_native33.py',method='max abs(global native FK matrix - first FK matrix)',
            raw_native_model_translation_and_dimensionless_rotation_mixed=True,unit_space_transport_error=True,
            actual_model_units_per_source_unit=scale,raw_failure=proof['maximum']['return_matrix'],
            raw_native_one_ULP_in_source_units=proof['maximum']['return_matrix']/scale),
        proposed_typed_transport='Local native pose basis inv(local bind) @ local pose, conjugated by inv(original source-role bind) @ inv(authoring_to_model) @ native bind. Compare source translations and dimensionless rotation/scale separately at unchanged2e-5. Original source43 guard and independent world2 remain required.',
        own_native_basis_is_not_a_claim_of_original43_channel_identity=True,clips=result,
        changed_threshold_geometry_scale_mapping_packets_or_source=False,guard_replacement_adopted=False,
        actual_native33_and_saved_scene_qualified=False)
