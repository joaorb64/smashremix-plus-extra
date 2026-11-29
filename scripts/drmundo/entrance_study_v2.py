"""Source-only original arrival study; no package/binding/runtime writer."""
import hashlib,json
from pathlib import Path
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'Pipfile').is_file())
PACKAGE=ROOT/'extra_characters/DrMundo'
CURRENT=ROOT/'artifacts/drmundo/builds/20261128-203135-063461'
FREEZE=ROOT/'artifacts/drmundo/presentation-next-20261127/fresh142-freeze-v5/fresh142-readiness-v5.json'
SOURCE='cff058215f0431c0fed95fdcda064ca08d0d57e942867692bf7983c4678cabcf'
ACTUAL_CURRENT_BINDING_SHA256='f16c34b428312ac02c2d5ca5158741bdceaf21c7706fe4833237aa8b544f8929'
ACTUAL_CURRENT_BINDING_ROOT_REVIEW_SHA256='1479e3ea0588797282b307528f72c9fdba8dfb8384cae937cab672d2ade3dd71'
CURRENT_BINDING_HELPER='f1ebd62b24cb8380a66c559ae3adcc528112473fdba932adadbe62dfbd6aa4f1'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def inventory(p):return {n.relative_to(p).as_posix():sha(n)for n in sorted(Path(p).rglob('*'))if n.is_file()}
def baseline265():
    if sha(FREEZE)!='2ee55e7fc2c6591d7980a74ac9bad4c10dd9c65fcd9155a27ab5afa51bccfbf1' or sha(CURRENT/'menus-qualification.json')!='29832745d0cc7b73a39b117032f0b3623f6f97f6a4e183d801e692c1809f5048':raise ValueError('Immutable actual current142/265 authority required')
    qualified=read(CURRENT/'menus-qualification.json');raw=read(FREEZE)['complete_current_physical265_RAW']
    if len(raw)!=265 or inventory(PACKAGE)!=raw or inventory(CURRENT/'source-inputs')!=raw or not qualified['all_gates_passed'] or (qualified['unique_checks'],qualified['source_actions'],qualified['native_clips'])!=(142,59,58) or sha(PACKAGE/'drmundo.blend')!=SOURCE:raise ValueError('Exact qualified current265/source59/native58 required; no source fallback')
    return raw

def require_entry_inventory(path,root_review):
    if ACTUAL_CURRENT_BINDING_SHA256 is None or ACTUAL_CURRENT_BINDING_ROOT_REVIEW_SHA256 is None:raise ValueError('Actual current265 entry inventory/root review literal pins remain unset')
    actual=read(path);review=read(root_review)
    if sha(path)!=ACTUAL_CURRENT_BINDING_SHA256 or sha(root_review)!=ACTUAL_CURRENT_BINDING_ROOT_REVIEW_SHA256 or actual['schema']!='drmundo-own-qualified265-entry-binding-v2' or not actual['pass_all'] or actual['native_lifecycle_executed'] or actual['helper_sha256']!=CURRENT_BINDING_HELPER or actual['physical265_RAW']!=baseline265() or actual['new_entrance_authored'] or review['actual_entry_binding_sha256']!=ACTUAL_CURRENT_BINDING_SHA256 or not review['accepted_for_unbound_source_study_only'] or review['native_lifecycle_qualified']:raise ValueError('Actual inspected current265 binding receipt/root allow only unbound source study')
    rows=actual['original_rows']
    if [(r['action'],r['duration_ticks'],r['loop'])for r in rows]!=[(224,90,False),(225,90,False),(226,30,False),(227,30,False)]:raise ValueError('Actual current entry90/30 defaults differ; review a named source timing successor')
    return actual
