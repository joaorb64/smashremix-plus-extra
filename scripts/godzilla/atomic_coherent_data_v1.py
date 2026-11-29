"""Append-only original32 coherent rigid-owner breath posing choices."""
import importlib.util,json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
OLD_DATA=ROOT/'artifacts/godzilla/atomic-breath-canonical-final-preparation-v4/proposed/atomic_breath_data_v1.py'
spec=importlib.util.spec_from_file_location('godzilla_preserved_source2_data_for_coherent_source4',OLD_DATA)
OLD=importlib.util.module_from_spec(spec);spec.loader.exec_module(OLD)
C,PROPOSED_SIZE,DURATION=OLD.C,OLD.PROPOSED_SIZE,OLD.DURATION
anatomy,sha,need,read=OLD.anatomy,OLD.sha,OLD.need,OLD.read
PINS=dict(OLD.PINS)
PARENT=ROOT/'artifacts/godzilla/atomic-breath-source-v2/authoring.json'
PARENT_SHA='9483b1af582e0e4cfd6c15d3ec7b469cef8076dde356d7ab549ce0e46da0173d'
SCENE=ROOT/'artifacts/godzilla/atomic-breath-source-v2/godzilla-atomic-original32.blend'
PARENT_SCENE_SHA='b9e7b37bc4ee040de66a7d75984c6cdb64a865395170bdf60d86393b4fabc909'
NEGATIVE=ROOT/'artifacts/godzilla/atomic-breath-native28-transport-v1/native28-source-transport.json'
NEGATIVE_SHA='f6caee49f8f3e34acf3da8ab837e0fb5a426092ac1554e6da9b0ff82be2988ae'
NEGATIVE_ROOT=NEGATIVE.with_name('root-source32-native28-negative-review-v1.json')
NEGATIVE_ROOT_SHA='a8acc53c7abfc0009021ece329e07fc5e9ef27b191270e8bd8fcea07d846f9a8'
STUDY={'GROUND':'GODZILLA_ATOMIC_COHERENT_GROUND_SOURCE_72','AIR':'GODZILLA_ATOMIC_COHERENT_AIR_SOURCE_72'}
GROUPS={2:('Bip01_Spine','Bip01_Spine1','Bip01_Neck'),3:('Bip01_Neck1','Bip01_Head'),
        15:('Bip01_Tail','Bip01_Tail1'),16:('Bip01_Tail4','Bip01_Tail7','Bip01_Tail10')}
INTERNAL={n for names in GROUPS.values()for n in names[1:]}
ALLOWED={'Bip01_Spine','Bip01_Neck1','Bip01_Jaw','Bip01_L_UpperArm','Bip01_R_UpperArm',
         'Bip01_L_Forearm','Bip01_R_Forearm','Bip01_Tail'}
FUTURE_PINS=dict(author=None,source578=None,whole_owner_transport578=None,full_source_visual=None,
                 native28_codec=None,actual_native_File_or_player=None,firing=None,GPU=None)


def angles(slot,tick):
    previous=OLD.angles(slot,tick)
    # Authored pose revision: move the old trunk/tail drive to each actual
    # collapsed group's common root; combine neck+head pitch at Neck1.
    # Tail4 group's internal members remain bind-relative and unanimated.
    return {'Bip01_Spine':previous['Bip01_Spine1'],
            'Bip01_Neck1':previous['Bip01_Neck1']+previous['Bip01_Head'],
            'Bip01_Tail':previous['Bip01_Tail1'],
            **{n:previous[n]for n in ALLOWED if n not in{'Bip01_Spine','Bip01_Neck1','Bip01_Tail'}}}


def authority(ready):
    for table in('helper_sha256','actual_input_RAW_sha256'):
        need(all(sha(ROOT/k)==v for k,v in ready[table].items()),'Exact source/native reference helper and input closure')
    for k,row in ready['helper_archives'].items():need(sha(ROOT/row['path'])==row['sha256']==ready['helper_sha256'][k],'Exact archived helper')
    need(sha(PARENT)==PARENT_SHA and sha(SCENE)==PARENT_SCENE_SHA and sha(NEGATIVE)==NEGATIVE_SHA and
         sha(NEGATIVE_ROOT)==NEGATIVE_ROOT_SHA,'Actual source2/rigid-owner negative/root literals')
    parent,negative,review=map(read,(PARENT,NEGATIVE,NEGATIVE_ROOT))
    need(parent['pass_author_readback']and len(parent['new_Actions'])==2 and not parent['preserved_old_Actions']and
         negative['measurements_completed']and negative['source_rows']==578 and negative['failed_anchor_transport_rows']==459 and
         len(negative['rigorous_existing_rigid_owner_counterexamples'])==594 and
         review['accepted_for_append_only_coherent_group_root_source4_preparation_only']and
         review['original_source2_and_all156_native_packets_preserved']and
         review['actual_source4_author_native28_codec_or_firing_accepted']is None,
         'Existing source2 route is negative; append-only coherent source4 is preparation only')
    for owner,names in GROUPS.items():
        need(all(negative['actual_source_owner_collapse'][n]==owner for n in names),'Actual collapsed source group changed')
    return parent
