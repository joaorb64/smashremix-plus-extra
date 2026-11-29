"""Unbound quiet27 sequential resource contract; no entry binding authority."""
import importlib,math,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'artifacts/subzero/presentation-next-20261127'
OLD_DIR=BASE/'quiet-entry-carrier-preparation-v1/proposed'
sys.path.insert(0,str(OLD_DIR))
Q=importlib.import_module('quiet_entry_carrier_v1')
OLD=importlib.import_module('probe_quiet_entry_carrier_v1')
C,A,V=OLD.C,OLD.A,OLD.V
NATIVE=BASE/'native-quiet27-typed-v1/native-quiet-carrier.json'
NATIVE_SHA='fedbb7a45b552e1a1ce4bd0875cf9455b1d8a83e460410cb22174396346c83b1'
NATIVE_ROOT=NATIVE.with_name('root-native-quiet-carrier-review-v1.json')
NATIVE_ROOT_SHA='063882b65dc7f87e4b5c9e5a586e47c2bb1b6c736b07b7a8f0f944d45d258a24'
TRANSPORT_SHA='5e1e82ba7ce7db02cc18015d92fe617e05686ce7e3b07342cbb2d94341a7c808'
TRANSPORT_ROOT_SHA='56948d3f6ac7d81b66dcaebe61f0f199453aa3b37ee11fb9eb3eca32f5178171'
WAIT=0x8013E1C8
NULL=0xFF7FFFFF
HOLD_QUARTERS=16
TIMING_QUARTERS={'ENTRY_START':48,'ENTRY_END':24}
FULL_ROWS=1028
FULL_UPDATES=1024
CODE={
    (0x8013E1C8,0x8013E258):'ff6c6311f3686f44c7f871b1de43fbc7e911fc64b8877941ddf7ad42b7934d9b',
    (0x800EC238,0x800ECCA4):'f1c663e7826c1e2ad288218ffac1e80fed26baa85b1dfbdd4e9b95a0fe205272',
    (0x8000CCBC,0x8000CF6C):'05bf54e8a47a9d2c10b625888f6deb8577071c615a0ff8d6fd4824ba75310315'}


def frozen(ready):
    Q.frozen(ready)
    for path,row in ready['additional_input_archives'].items():
        Q.need(Q.sha(ROOT/row['path'])==row['sha256']==ready['actual_input_RAW_sha256'][path],
               'Actual additional scalar/transport inputs and archives must remain exact')


def authority(ready):
    Q.need(Q.sha(NATIVE)==NATIVE_SHA and Q.sha(NATIVE_ROOT)==NATIVE_ROOT_SHA and
           ready['actual_carrier_transport_sha256']==TRANSPORT_SHA and
           ready['actual_carrier_root_sha256']==TRANSPORT_ROOT_SHA,'Actual quiet27 four-case/transport authority only')
    native,review=Q.read(NATIVE),Q.read(NATIVE_ROOT)
    Q.need(native['completed']and native['pass_typed_trial']and
           (native['typed_cases'],native['typed_pose_observations'],native['role_observations'])==(4,8,208)and
           review['actual_native_receipt_sha256']==NATIVE_SHA and
           review['accepted_for_distinct_full_quiet_entry_lifecycle_preparation_only']and
           review['actual_full_visual_own_initializer_End_Wait_File_installed_GPU_positive']is None,
           'Short direct-resource evidence is not full playback or entry lifecycle acceptance')
    baseline,profile=Q.source_guard();transport=Q.actual_transport(ready)
    author=Q.read(Q.SOURCE/'authoring.json')
    for slot,(duration,actions)in Q.SLOTS.items():
        source=Q.SOURCE/'animations'/(slot+'.bin');row=transport['clips'][slot]
        tracks=Q.decode_tracks(source.read_bytes(),26);report=author['actions'][slot]['report']
        Q.need((report['duration_ticks'],report['samples'],report['loop'])==(duration,duration+1,False)and
               len(tracks)==26 and all(t.duration==duration and not t.loop for t in tracks.values())and
               row['original_duration']==duration and row['source_sha256']==Q.sha(source),
               'Actual source61 finite90/30 resources and immutable heavy26 must remain matched')
    return baseline,profile,transport


def expected_count(mode):
    if mode=='timing':return 148,144
    Q.need(mode=='full','Only bounded timing or held full resource modes')
    return FULL_ROWS,FULL_UPDATES


def full_budget(proof):
    """Root derives a bound only from the actual same-helper timing prefix."""
    updates=proof['ordinary_update_seconds'];cold=proof['cold_seconds'];wait=proof['direct_Wait_seconds']
    Q.need(len(updates)==144 and len(cold)==len(wait)==4 and all(type(v)in(int,float)and math.isfinite(v)and v>0 for v in updates+cold+wait),
           'Actual complete cold/update timings, no invented full-run estimate')
    Q.need(type(proof['seconds'])in(int,float)and math.isfinite(proof['seconds'])and
           proof['seconds']>=sum(updates)+sum(cold)+sum(wait),'Finite encompassing actual wall time required')
    overhead=max(0.,proof['seconds']-sum(updates)-sum(cold)-sum(wait))
    # Double observed worst update/cold work, scale measured observer overhead,
    # and double the four actual direct Wait reset controls.
    return math.ceil(2*sum(cold)+2*sum(wait)+2*max(updates)*FULL_UPDATES+2*overhead*(FULL_ROWS/148)+120)


def full_authority(ready,prefix,prefix_sha,review_path,review_sha,probe_path):
    Q.need(ready['actual_timing_prefix_sha256']==prefix_sha and ready['actual_timing_root_sha256']==review_sha and
           isinstance(prefix_sha,str)and len(prefix_sha)==64 and Q.sha(prefix)==prefix_sha and Q.sha(review_path)==review_sha,
           'Held: actual same-helper timing prefix and root review required')
    proof,review=Q.read(prefix),Q.read(review_path)
    Q.need(proof['schema']=='subzero-quiet27-sequential-resource-protocol-v1'and proof['completed']and
           proof['pass_timing_prefix_only']and not proof['full_resource_END_hold_Wait_pass']and
           proof['helper_sha256']==Q.sha(probe_path)and proof['contract_sha256']==Q.sha(__file__)and
           (proof['pose_rows'],proof['ordinary_updates'])==(148,144)and
           len(proof['cases'])==4 and all(row['direct_Wait_reset']['actual_status']==0xA and
               row['direct_Wait_reset']['actual_resource_load']['real_loader_tail_through_E78A8']for row in proof['cases'])and
           Q.sha(prefix.with_name('resource-poses.jsonl'))==proof['pose_archive_sha256']and
           review['schema']=='subzero-root-actual-quiet27-resource-timing-review-v1'and
           review['actual_timing_prefix_sha256']==prefix_sha and review['accepted_for_full_quiet27_resource_END_hold_and_direct_Wait_only']and
           review['entry_initializer_callback_lifecycle_binding_or_visual_acceptance']is None and
           ready['actual_full_timeout_seconds']==review['approved_full_timeout_seconds']==full_budget(proof),
           'Exact same-helper measured timing permits resource-only full run, never natural entry lifecycle')
    return proof
