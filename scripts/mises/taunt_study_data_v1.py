"""Unbound original lapel gesture, based on actual accepted prospective41."""
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
PACKAGE=ROOT/'extra_characters/Mises'
TEMPLATE=ROOT/'artifacts/mises/normal-exports/20261128-221038-243892/staged'
EXPORT=TEMPLATE.parent/'source-export.json'
EXPORT_SHA='a5f27c08f82765dbcd5507c10f39d5897282ad7cadf8116356e31ce882b384dd'
RECORD_SHA='9fdc31bebc9b1301aa6705c0730fba7dadd6ce318fa3b10d3644185b6a34e6f2'
SOURCE_SHA='b66a0414c8709150542c445c59379f83603b9de5f83e5d72e965843e029ac251'
SLOT='TAUNT_LAPEL_STUDY'
ACTION='MISES_TAUNT_LAPEL_STUDY'
DURATION=90
STUDY={SLOT:dict(action=ACTION,duration=DURATION)}
INTEGER_FRAMES=DURATION+1
ALLOWED={'upper_arm.R','forearm.R','hand.R'}
MARKERS={'STUDY_PREPARE':10,'STUDY_LAPEL':30,'STUDY_SMOOTH':50,'STUDY_RELEASE':62,'STUDY_RETURN':90}


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def need(ok,message):
    if not ok:raise ValueError(message)


def baseline():
    need(sha(EXPORT)==EXPORT_SHA and sha(TEMPLATE/'normal-source.json')==RECORD_SHA,
         'Actual accepted source41 regeneration/compact record required')
    proof=read(EXPORT);record=read(TEMPLATE/'normal-source.json')
    need(proof['pass_all']and proof['source_regenerated']and proof['geometry_support_body_book_pass']
        and proof['source25_sha256']==SOURCE_SHA and proof['normal_source_sha256']==RECORD_SHA
        and(proof['native_clips'],proof['registered_resources'],proof['actual_source_quarter_poses'])==(17,19,1267),
        'Actual source25/native17/1267 source scope required')
    raw=proof['files41_RAW'];current=record['original27_RAW']
    need(len(raw)==41 and all(sha(TEMPLATE/n)==h for n,h in raw.items())
        and sha(TEMPLATE/'mises.blend')==SOURCE_SHA,'Complete immutable regenerated41/source25 changed')
    need({p.relative_to(PACKAGE).as_posix():sha(p)for p in PACKAGE.rglob('*')if p.is_file()}==current
        and len(current)==27,'Preserve exact current canonical27; prospective41 is not installed')
    names=set(record['preserved24_actions'])|{'MISES_DTILT_CROUCH'}
    need(len(names)==25 and not any('TAUNT'in n.upper()for n in names),'Inspect actual25; do not duplicate an owned taunt')
    need(len(record['actual17_bindings'])==17,'All17 protected prospective native bindings required')
    return raw,current,record


def verify_author(folder,source_sha,author_sha):
    folder=Path(folder);r=read(folder/'authoring.json')
    need(sha(folder/'authoring.json')==author_sha and r['schema']=='mises-source-only-lapel-author-v1'
        and r['pass_all']and r['candidate_sha256']==source_sha==sha(r['candidate'])
        and(r['original_Actions'],r['total_Actions'])==(25,26)
        and r['unbound_source_only']and not r['installed'],'Actual saved source26 unbound taunt receipt required')
    raw,current,_=baseline()
    need(r['protected41_RAW']==raw and r['canonical27_RAW']==current,'Source41/canonical27 lineage changed')
    return r
