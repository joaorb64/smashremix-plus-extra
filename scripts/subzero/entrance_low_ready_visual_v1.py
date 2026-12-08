"""Fresh source62/strict482 contact context; no source61 acceptance transfer."""
from pathlib import Path
from scripts.subzero import entrance_low_ready_contract_v1 as D
from scripts.subzero import run_articulated_public_contract_v1 as P
from scripts.blitz_humanoid.animation import decode_tracks
C=P.C
ROOT=Path(__file__).resolve().parents[2]
ENTRY,CONTACTS=D.ENTRY,D.CONTACTS
SOURCE_SHA='5de13cafcf01de519e7171176ab9063377c18c250a1a5b6093031d44cac85adb'
AUTHOR_SHA='899bca8bf0291785994e6cb73008a5b456e1142b40f25f9ac15dcc2968ca8009'
AUDIT_SHA='eeee06f1b77a488f83da1b5a9d7561f93e0f65945d6a67243961ea5b6d4d18d5'
AUTHOR_HELPER='12e2676fb5d73e58682dfde904c87288bdc1c5bbc5c4b4a05138fdeb59ac93f8'
POSE_HELPER='680299cd77d8c3abe3b6de195ad6955cb9d1f3c911d9812cce322e6b7b1afbf1'
CONTRACT_HELPER='f51c18f15cc9199a272814a2841c4fc90e116581557686656f0056c349abf56d'
AUDIT_HELPER='212afacdd0e7b1c0b156e95e8c715eb67088f8f9f67b932aefcb6b8b0f56a93e'
HELPERS={'scripts/subzero/author_entrance_low_ready_source62_v1.py':AUTHOR_HELPER,
 'scripts/subzero/entrance_low_ready_pose_v1.py':POSE_HELPER,
 'scripts/subzero/entrance_low_ready_contract_v1.py':CONTRACT_HELPER,
 'scripts/subzero/audit_entrance_low_ready_source62_v1.py':AUDIT_HELPER}


def verify(package,study,audit_path):
    package,study,audit_path=(Path(p).resolve()for p in(package,study,audit_path))
    view=D.baseline_guard(package)
    if audit_path != (study/'audit-v1/source-native-entrance-audit.json').resolve():
        raise ValueError('Only the fresh source62 audit path is a preview subject')
    ap,source=C.safe(study,'authoring.json'),C.safe(study,D.CANDIDATE_NAME)
    audit_path=C.safe(study,'audit-v1/source-native-entrance-audit.json')
    for name,h in HELPERS.items():
        if C.sha(ROOT/name)!=h:raise ValueError('Frozen source62 producer/auditor changed: '+name)
    author,audit=C.read(ap),C.read(audit_path)
    SOURCE,AUTHOR,AUDIT=C.sha(source),C.sha(ap),C.sha(audit_path)
    if SOURCE!=SOURCE_SHA or AUTHOR!=AUTHOR_SHA or AUDIT!=AUDIT_SHA:
        raise ValueError('Only the actual saved source62 author is this contact subject')
    if (author['schema']!='subzero-current97-low-ready-source62-author-v1'
        or Path(author['candidate']).resolve()!=source or author['candidate_sha256']!=SOURCE
        or author['baseline97_files']!=view['RAW'] or author['baseline_source_sha256']!=D.SOURCE
        or author['source_Actions']!=62 or author['source_integer_poses']!=122
        or author['entry_resource_count']!=2 or author['saved_readback_passed'] is not True
        or author['all60_old_source_Actions_current59_native_reexports_and97_RAW_exact'] is not True
        or author['author_helper_sha256']!=AUTHOR_HELPER or author['pose_helper_sha256']!=POSE_HELPER
        or author['contract_helper_sha256']!=CONTRACT_HELPER or set(author['actions'])!=set(ENTRY)
        or author['complete_visual_HOLD_sha256']!=D.FULL_REVIEW_SHA
        or author['prior_source61_negative_reference_RAW']!=D.OLD_PINS):
        raise ValueError('Fresh current60+two source62 saved author required')
    if (audit['schema']!='subzero-current97-low-ready-source62-strict482-v1'
        or audit['pass_all'] is not True or audit['candidate_sha256']!=SOURCE
        or audit['authoring_sha256']!=AUTHOR or audit['source_Actions']!=62
        or audit['quarter_pose_count']!=482 or audit['hurtbox_rows']!=5302
        or len(audit['quarter_samples'])!=482 or len(audit['hurtbox_coverage'])!=5302
        or len(audit['pose_joins'])!=50 or len(audit['source_lifecycle_joins'])!=3
        or audit['violations'] or audit['maxima']['motion']>2 or audit['maxima']['evaluated']>2
        or audit['original60_actions_current59_native_reexports_and97_files_exact'] is not True
        or audit['protected_historical_unbound_RUN_native_exact'] is not True
        or audit['current_public97_manifest_sha256']!=view['RAW']['export-manifest.json']
        or audit['complete_previous_visual_HOLD_sha256']!=D.FULL_REVIEW_SHA
        or audit['model_sha256']!=view['RAW']['character.bin']
        or audit['profile_sha256']!=view['RAW']['profile.json']
        or audit['source_saved'] is not False or audit['live_gameplay_verified'] is not False):
        raise ValueError('Actual fresh source62 strict482/5302/holds/joins pass required')
    expected={(slot,q/4)for slot,row in ENTRY.items()for q in range(row['duration']*4+1)}
    if {(r['slot'],r['tick'])for r in audit['quarter_samples']}!=expected:
        raise ValueError('Fresh source62 full quarter domain required')
    paths=[Path(__file__),Path(D.__file__),Path(P.__file__),Path(C.__file__),ap,source,audit_path,D.FULL_REVIEW,
           *[ROOT/name for name in HELPERS],*[C.safe(D.OLD_STUDY,name)for name in D.OLD_PINS]]
    packets={}
    for slot,spec in ENTRY.items():
        path=C.safe(study,'animations/'+slot+'.bin');binary=path.read_bytes();tracks=decode_tracks(binary,26)
        if (author['actions'][slot]['action']!=spec['action'] or C.digest(binary)!=author['actions'][slot]['sha256']
            or len(tracks)!=26 or {(t.duration,t.loop)for t in tracks.values()}!={(spec['duration'],False)}):
            raise ValueError('Newsource62 finite90/30 unbound packet identity differs')
        packets[slot]=C.digest(binary);paths.append(path)
    summary=dict(schema='subzero-current97-low-ready-source62-visual-context-v1',
        current_public97_manifest_sha256=view['RAW']['export-manifest.json'],
        protected_current_RUN_sha256=C.NEW_RUN,protected_current_source60_sha256=D.SOURCE,
        visual_source62_sha256=SOURCE,source_author_sha256=AUTHOR,fresh_strict482_sha256=AUDIT,
        source_actions=62,protected_original_actions=60,integer_resource_poses=122,
        contact_poses=20,unbound_entry_packets=packets,prior_source61_is_negative_only=True,
        prior_source61_visual_HOLD_sha256=D.FULL_REVIEW_SHA,
        subject='Current source60+two NEW low-ready takes; current RUN97 unchanged',
        native_entry_Gameplay_File_binding_install_RSP_GPU_accepted=False)
    return dict(package=package,study=study,audit_path=audit_path,source=source,view=view,
        author=author,audit=audit,model_manifest=view['manifest'],
        readset_RAW={str(p):C.sha(p)for p in paths},summary=summary)


def unchanged(context):
    if (D.baseline_guard(context['package'])['RAW']!=context['view']['RAW']
        or any(C.sha(Path(p))!=h for p,h in context['readset_RAW'].items())):
        raise ValueError('Preview changed a current97/newsource62/priornegative input')
    return True


def output_guard(output,context,extra_read_roots=()):
    output=D.output_guard(output,context['package'])
    roots=[context['study'],*[Path(p).resolve()for p in extra_read_roots]]
    if any(output.is_relative_to(p)or p.is_relative_to(output)for p in roots):
        raise ValueError('Fresh preview output must be disjoint from all read roots')
    return output
