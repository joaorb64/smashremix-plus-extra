"""Held complete source55/old54/active50 derived-codec export contract."""
from pathlib import Path
from scripts.achilles import ground_word_policy_v2 as P
from scripts.achilles import ground_reach_data_v4 as D
INTERVAL=D.ROOT/'artifacts/achilles/ground-word-codec-v2/interval-v2/interval-study.json'
INTERVAL_SHA='7734618cbb98610febb7a9b645d1e7c041f5d0014daae18de706338439b42f94'
ROOT_REVIEW=D.ROOT/'artifacts/achilles/ground-word-codec-v2/interval-v2/root-second-word-interval-review-v2.json'
ROOT_REVIEW_SHA='d79ca17d174617655acfff915100470ff735cdc9563b9e10dbe372be588f0001'


def interval_guard():
    P.guard();D.need(isinstance(ROOT_REVIEW_SHA,str)and len(ROOT_REVIEW_SHA)==64,
        'Held until actual interval root review; named literal transition required')
    D.need(D.sha(INTERVAL)==INTERVAL_SHA and D.sha(ROOT_REVIEW)==ROOT_REVIEW_SHA,'Actual interval/root RAW proof mismatch')
    r=D.read(INTERVAL);review=D.read(ROOT_REVIEW)
    D.need(r['schema']=='achilles-source55-retained-word8-Run25-second-word-adjacent-interval-v2'and r['pass_interval_only']and
           (len(r['rows']),r['adjacent_quarters'],r['actual_all_points'])==(10,9,6695)and
           r['two_saved_source_reexports_RAW_equal']and r['source55_sha256']==P.SOURCE and
           r['source_reexport_policy']['exact_changes']==[dict(tick=8,joint=1,channel=2,
               source_scalar=0.0010301376460120082,old_word=1,new_word=0),dict(tick=25,joint=1,channel=2,
               source_scalar=-0.0008467977168038487,old_word=0,new_word=-1)]and
           r['retained_current_word8_Run_sha256']==P.CURRENT_RUN and
           r['actual_Run25_witness_sha256']==P.WITNESS and r['actual_Run25_root_review_sha256']==P.REVIEW and
           r['source_reexport_policy']['all_original858x9_source_floats_unchanged']and
           r['source_reexport_policy']['other7720_integer_scalars_exact']and
           r['source_reexport_policy']['current_word8_interval_and_every_other_quarter_channel_exact'],
           'Complete actual second interval/two exact source-word choices required')
    D.need(review['schema']=='achilles-root-source55-retained-word8-second-word-interval-review-v2'and
           review['actual_interval_sha256']==INTERVAL_SHA and review['candidate_Run_sha256']==r['candidate_Run_sha256']and
           review['source55_sha256']==P.SOURCE and review['original_author_sha256']==P.AUTHOR and
           review['ten_rows_9adjacent6695_points11_hurtboxes_verified']and review['two_saved_source_reexports_RAW_equal']and
           review['all73_helpers3625_inputs_and_archives_verified']and
           review['original858x9_source_floats_other7720_words_and_word8_interval_exact']and
           review['accepted_for_fresh_full_source55_protected54_export_and1319_only']and
           review['original_bounds_source_pose_bodydrive_scale_physics_current86_unchanged']and
           not review['full1319_visual_native_install_File_GPU_gameplay_accepted'],
           'Actual root second interval authorizes fresh full-source reexports and1319 only')
    return r


def ledger54(author):
    result=dict(author['protected52_unique_old_exports'])
    D.need(len(result)==52,'Exact actual old52 Action/export identities required')
    for slot in D.CHANGED:
        row=author['actions'][slot];name=row['action'];D.need(name not in result,'Unique V4 reach Action cannot replace an old export')
        result[name]=dict(slot=slot,**row)
    D.need(len(result)==54,'All original54 unique source Action packets required')
    return result


def require_export(folder,receipt_sha):
    interval=interval_guard();folder=Path(folder).resolve();path=folder/'derived-export.json'
    D.need(isinstance(receipt_sha,str)and len(receipt_sha)==64 and D.sha(path)==receipt_sha,'Explicit actual complete derived export receipt required')
    r=D.read(path);author=D.require_study(P.STUDY,P.AUTHOR)
    D.need(r['schema']=='achilles-source55-protected54-active50-derived-two-word-export-v3'and r['pass_all']and
           r['source55_sha256']==P.SOURCE and r['original_author_sha256']==P.AUTHOR and
           r['actual_interval_sha256']==INTERVAL_SHA and r['actual_interval_root_review_sha256']==ROOT_REVIEW_SHA and
           r['copied_source55_RAW_exact']and r['all55_Actions_assets_readback_exact']and
           r['original54_reexports_twice_RAW_exact']and r['derived_Run_reexports_twice_RAW_equal'],
           'Actual source55/readback/old54 and exact-source word derivation required')
    D.need(r['canonical86_RAW']==D.inventory()and r['all55_Actions']==author['all55_Actions']and
           r['original_assets_sha256']==author['original_assets_sha256']and
           set(r['protected54'])==set(ledger54(author))and len(r['active50'])==50 and
           set(r['active50'])=={p.stem for p in(P.STUDY/'animations').glob('*.bin')}and
           r['active50']['GROUND_RUN']['sha256']==interval['candidate_Run_sha256'],
           'Complete canonical86/source55/old54/active50 integrity required')
    files=r['files_RAW_sha256'];D.need(len(files)==108 and set(inventory(folder))==set(files)|{'derived-export.json'}and
        all(D.sha(folder/n)==h for n,h in files.items()),'Every complete physical export file must match, no subset projection')
    D.need(D.sha(folder/'achilles-ground-study.blend')==P.SOURCE and
           all((folder/n).read_bytes()==(D.PACKAGE/n).read_bytes()for n in('main.bin','character.bin','profile.json')),
           'Matched copied source/Main/model/profile changed')
    for slot,row in r['active50'].items():
        D.need(D.sha(folder/'animations'/(slot+'.bin'))==row['sha256'],'Actual active packet differs: '+slot)
        if slot!='GROUND_RUN':D.need((folder/'animations'/(slot+'.bin')).read_bytes()==(P.STUDY/'animations'/(slot+'.bin')).read_bytes(),
                                     'One of49 unchanged active packets changed')
    for name,row in r['protected54'].items():
        D.need(D.sha(folder/row['file'])==row['sha256']==ledger54(author)[name]['sha256'],'Original protected Action packet differs')
    return author,r


def require_audit(folder,receipt_sha,audit_path,audit_sha):
    author,r=require_export(folder,receipt_sha);q=D.read(audit_path)
    D.need(D.sha(audit_path)==audit_sha and q['schema']=='achilles-ground-two-word-source-packed-v3'and q['pass_all']and
           q['quarter_poses']==1319 and len(q['samples'])==1319 and len(q['joins'])==14 and
           q['actual_evaluated_vertices']==6695 and q['unchanged_hurt_descriptor_count']==11 and
           q['candidate_sha256']==P.SOURCE and q['author_sha256']==P.AUTHOR and
           q['derived_export_sha256']==receipt_sha,'Actual complete same-policy1319/14joins/6695/11 strict proof required')
    return author,r,q


def inventory(folder):
    folder=Path(folder)
    return{p.relative_to(folder).as_posix():D.sha(p)for p in sorted(folder.rglob("*"))if p.is_file()}
