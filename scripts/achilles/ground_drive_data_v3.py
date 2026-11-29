"""Separate source53 ground branch; V2 remains an immutable comparison."""
from pathlib import Path
from scripts.achilles import ground_study_data_v2 as V2
from scripts.achilles.ground_study_data_v2 import (
    ROOT, PACKAGE, SOURCE, PROPS, MOTIONS, EXPECTED_QUARTERS,
    EXPECTED_INTEGER_LABELS, sha, digest, read, need, inventory,
    envelope, swing, require_mapping,
)

REFERENCE=ROOT/'artifacts/achilles/ground-study-source-v2'
REFERENCE_PINS={
 'authoring.json':'89462ca1fad92d3e29905e1e702ddbb20adcd81c7147c155d22c5ba89f6d1a1d',
 'achilles-ground-study.blend':'4f202d27c635873682d9a90a34f6caaf31d424bcd53327cc47413a96a920cfbe',
 'source-packed-audit.json':'570cdf945ee41f6babcfdc1bdf7ccabca6aab942a7b069518592882ebe9892a9',
 'encoded-v2/encoding.json':'5dc0656fd3a6cd14576deacd8426e12f8fad9fc7058e9882cc231cd0c2d0ac2d',
 'encoded-v2/worker-full-visual-review-v2.json':'2023d9e652c9b2d7980bd5de8200ef6e250e557dd1de5247abbbdb4a6d2cda5c',
 'encoded-v2/worker-review-note-v2.md':'7632ac84d5184f46b9707dd0b77081cf236a8d89d0b1ec280f1d67a6c7e1dda1',
}
CHANGED=('GROUND_DASH','GROUND_RUN')
ACTIONS={slot:'ACHILLES_'+slot+('_DRIVE_V3' if slot in CHANGED else '') for slot in MOTIONS}
# Same opposing foot trajectories, durations, source root and phase support as V2.
# The larger V2 stride is not increased. Only the two body-drive recipes change.
DRIVE={
 'GROUND_RUN':dict(pelvis_pitch=.10,spine_pitch=.12,neck_pitch=-.04),
 'GROUND_DASH':dict(pelvis_pitch=.14,spine_pitch=.14,neck_pitch=-.06),
}
BODY_POSE_CHOICE=(
 'V3 run/dash only: pelvis descriptor1/engine5 sagittal visual pitch and spine/'
 'neck/upper-arm drive aligned with V2 opposing-foot separation. All V2 pelvis '
 'translations/foot targets and all other five takes retained. Root0/engine4, '
 'TopN/TransN, FP movement, profile, geometry and physics unchanged.'
)


def drive_envelope(slot,tick):
    """Full drive by 1/6 cycle; both opposing-stride quarters share the plateau."""
    r=MOTIONS[slot]
    if tick<=0 or tick>=r['duration']:return 0.
    return min(1.,4.*envelope(slot,tick))


def reference_inventory():
    result=V2.reference_inventory()
    paths={REFERENCE/n for n in REFERENCE_PINS}
    for name,h in REFERENCE_PINS.items():need(sha(REFERENCE/name)==h,'Immutable V2 reference changed: '+name)
    a=read(REFERENCE/'authoring.json')
    packets={n:r['sha256'] for n,r in a['protected43_exports'].items()}
    packets.update({n:r['sha256'] for n,r in a['actions'].items()})
    actual={p.stem:p for p in (REFERENCE/'animations').glob('*.bin')}
    need(len(packets)==50 and set(actual)==set(packets),'Exact protected V2 packet50 inventory')
    for n,p in actual.items():need(sha(p)==packets[n],'Protected V2 packet changed: '+n);paths.add(p)
    e=read(REFERENCE/'encoded-v2/encoding.json')
    for row in e['boards']+e['movies']:
        p=Path(row.get('image',row.get('gif')));need(sha(p)==row['sha256'],'Immutable V2 board/movie changed');paths.add(p)
    for row in e['inputs']:
        p=Path(row['path']);need(sha(p)==row['sha256'],'Immutable V2 manifest changed');paths.add(p)
        for image in read(p)['records']:
            q=Path(image['image']);need(sha(q)==image.get('image_sha256',image.get('sha256')),'Immutable V2 RAW image changed');paths.add(q)
    result.update({str(p.resolve()):sha(p) for p in sorted(paths)})
    return result


def require_study(study,author_sha,audit_sha=None):
    study=Path(study).resolve()
    need(isinstance(author_sha,str) and len(author_sha)==64 and sha(study/'authoring.json')==author_sha,'Actual V3 author SHA required')
    a=read(study/'authoring.json')
    need(a['schema']=='achilles-unbound-ground-body-drive-source-v3' and a['pass_all'] and
         a['base_source_sha256']==SOURCE and a['input_V2_source_sha256']==REFERENCE_PINS['achilles-ground-study.blend'] and
         a['old44_Actions_exact'] and a['old51_V2_Actions_exact'] and a['protected43_packets_exact'] and
         a['protected50_V2_packets_exact'] and a['unchanged_five_active_packets_exact'] and a['saved_readback_verified'] and
         len(a['all53_Actions'])==53 and a['active_action_names']==ACTIONS and a['unbound_source_study'] and
         sha(study/'achilles-ground-study.blend')==a['candidate_sha256'] and a['rejected_reference_RAW']==reference_inventory(),
         'Actual saved source53 ground-only branch and V1/V2 protection required')
    need(inventory()==a['complete_package_RAW_before'],'Protected current86 changed')
    old_paths={p.stem:p for p in (study/'v2-protected-animations').glob('*.bin')}
    need(set(old_paths)==set(a['protected50_V2_exports']) and len(old_paths)==50,'Complete protected V2 packet50 copies required')
    for slot,p in old_paths.items():
        need(sha(p)==a['protected50_V2_exports'][slot]['sha256']==sha(REFERENCE/'animations'/(slot+'.bin')),
             'Protected V2 reexport copy changed: '+slot)
    active={p.stem:p for p in (study/'animations').glob('*.bin')}
    need(set(active)==set(old_paths) and len(active)==50,'Complete active packet50 set required')
    for slot,p in active.items():
        expected=(a['actions'][slot]['sha256'] if slot in MOTIONS else a['protected50_V2_exports'][slot]['sha256'])
        need(sha(p)==expected,'Active resource changed: '+slot)
        if slot not in CHANGED:need(p.read_bytes()==old_paths[slot].read_bytes(),'Unchanged active48 includes five V2 ground takes')
    if audit_sha is not None:
        need(isinstance(audit_sha,str) and len(audit_sha)==64 and sha(study/'source-packed-audit.json')==audit_sha,'Actual V3 strict SHA required')
        q=read(study/'source-packed-audit.json')
        need(q['schema']=='achilles-unbound-ground-body-drive-source-packed-v3' and q['pass_all'] and
             q['candidate_sha256']==a['candidate_sha256'] and q['author_sha256']==author_sha and
             q['quarter_poses']==EXPECTED_QUARTERS,'Actual full unchanged-bound1319 required')
    return a
