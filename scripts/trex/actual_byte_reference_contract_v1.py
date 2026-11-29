"""Actual independent byte-Float32 bank authority for a fresh nine-row probe."""
from pathlib import Path
import hashlib,json
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'artifacts/trex'
PREFIX=BASE/'private-byte-f32-native-scalar-prefix-v1'
BANK=BASE/'private-byte-f32-reference-bank-v1'
PREFIX_SHA='d2c85eb809526681d230e18de413eafd2e9713e6e7232eed395413a8fca98119'
PREFIX_ROOT_SHA='0b6b28045e80aac41f701f2b43771314f364cc37dbcb119c0a698a5f8cdab0fa'
BANK_SHA='a476ba83f0982cb6f27f2ed5fa5aff097ebe2e02af68d01d06aaf3a2e6a2ca44'
BANK_ARRAYS_SHA='e3388d0cd8b6547d8530b988fbb795f750e3c4a5a72b22912b4cb34cd6fb8849'
BANK_ROOT_SHA='6e494f3f46f31be40aadb044cf02038b112082d8304021920943ac75baec286e'
READER_SHA='8c0d3f133a5297caddf2960b0e72161a3ac9cd6d4860089143eeac85eb7d9109'
PROBE_SHA='3a4ce9867fe9c9fa8e66d9d62e3fb173cd9842c1f7c62681bde2f776f5b1ad4a'
NEGATIVE=BASE/'original-clock-native-prefix-v1/native-prefix.json'
NEGATIVE_SHA='c2de301f7c7824e6bb3ec00b933ab9d35a67fc94be3ebf12563a24708b83ad79'
NEGATIVE_ROOT_SHA='acedd84f0ac1b118a08b58fb7efa18d7b23c580820fcc0b941021411184866b2'


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def need(ok,message):
    if not ok:raise ValueError(message)


def closed_reference():
    need(sha(PREFIX/'byte-scalar-result.json')==PREFIX_SHA and sha(PREFIX/'root-scalar-prefix-review-v1.json')==PREFIX_ROOT_SHA and
         sha(BANK/'byte-scalar-result.json')==BANK_SHA and sha(BANK/'root-byte-reference-review-v1.json')==BANK_ROOT_SHA and
         sha(BANK/'byte-scalar-arrays.npz')==BANK_ARRAYS_SHA and
         sha(ROOT/'scripts/trex/byte_scalar_f32_v1.py')==READER_SHA and sha(ROOT/'scripts/trex/probe_byte_scalar_f32_v1.py')==PROBE_SHA,
         'Actual independent byte bank/scalar-prefix roots and unchanged producers required')
    p,pr,b,br=map(read,(PREFIX/'byte-scalar-result.json',PREFIX/'root-scalar-prefix-review-v1.json',BANK/'byte-scalar-result.json',BANK/'root-byte-reference-review-v1.json'))
    need(p['completed']and p['pass_scalar_prefix_only']and(p['selected_rows'],p['intermediate_rows'],p['ordinary_updates'])==(28,316,312)and
         p['all_scalar_Float32_words_exact']and p['all_byte_AObj_state_and_cursor_clock_words_exact']and
         p['actual_new_LINEAR_kind2_and_native_opcodes_executed']and p['maximum_scalar_error']==p['actual_point_queries']==0 and
         pr['actual_scalar_prefix_sha256']==PREFIX_SHA and pr['STEP_CUBIC_and_LINEAR_checked']and
         pr['actual_native_LINEAR_MUL_ADD_each']==7947 and pr['native_geometry_or_full866_native_budget_positive']is None and
         sha(PREFIX/'byte-scalar-arrays.npz')==p['arrays_sha256'],
         'Actual bounded native STEP/CUBIC/LINEAR proof only; native output values are never reference inputs')
    need(b['schema']=='trex-private-byte-Float32-reference-bank-v1'and b['completed']and b['reference_only_completed']and
         (b['first_bank_quarters'],b['second_Idle_quarters'],b['finite_plus_hold_quarters'])==(866,961,401)and
         b['reader_sha256']==READER_SHA and b['probe_sha256']==PROBE_SHA and b['arrays_sha256']==BANK_ARRAYS_SHA and
         not b['actual_native_full_cycles_END_or_finite_hold_accepted']and
         br['schema']=='trex-root-actual-private-byte-reference-bank-review-v1'and br['actual_reference_sha256']==BANK_SHA and
         br['actual_arrays_sha256']==BANK_ARRAYS_SHA and br['accepted_for_distinct_same_geometry_nine_row_native_prefix_preparation_only']and
         br['all866_first_samples_per_role_complete']and br['old_new_angular_scale_words_exact']and
         br['Idle961_samples_two_periods_bit_exact']and br['finite401_reference_END_hold_checked']and
         not br['actual_native_full_cycles_END_or_return_or_geometry_or_File_GPU_qualified']and
         br['FIVE_source2e_minus5_return_unaccepted']and br['full_native_budget']is None,
         'Fresh all866 byte reference permits only the distinct same-geometry nine-row preparation')
    need(all(sha(BANK/name)==value for name,value in b['reference_state_archives_sha256'].items()),'Complete byte reference state archive hashes required')
    need(sha(NEGATIVE)==NEGATIVE_SHA and sha(NEGATIVE.with_name('root-original-peer-prefix-negative-review-v1.json'))==NEGATIVE_ROOT_SHA,
         'Old original-double prefix and negative root remain immutable')
    negative=read(NEGATIVE)
    need(not negative['completed']and not negative['pass_prefix_only']and len(negative['rows'])==3 and negative['actual_point_queries']==8700,
         'Never relabel or union old negative geometry rows')
    # Only the independently generated raw-byte bank is loaded numerically.
    # The native prefix arrays above are hashed for provenance, never read.
    with np.load(BANK/'byte-scalar-arrays.npz',allow_pickle=False)as z:arrays={k:z[k].copy()for k in z.files}
    for role in('original','candidate'):
        for slot,count in(('IDLE',481),('FIVE_GUN',385)):
            v=arrays[role+'_'+slot+'_first']
            need(v.shape==(count,33,9)and v.dtype==np.float32 and np.isfinite(v).all(),'Complete finite independently decoded first866 samples')
    return arrays
