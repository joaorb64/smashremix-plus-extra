"""Held source33 authority: actual groupV4 author/Wait only, remaining proofs held."""
from pathlib import Path
from scripts.mises import taunt_study_data_v1 as BASE

ROOT=BASE.ROOT
ORDER=('TAUNT_LAPEL_STUDY','MENU_SELECTED_STUDY','MENU_WAIT_STUDY','MENU_WIN1_STUDY',
       'MENU_WIN2_STUDY','MENU_LOSE_STUDY','ENTRY_START_STUDY','ENTRY_END_STUDY')
SPECS={
 'TAUNT_LAPEL_STUDY':dict(family='taunt',action='MISES_TAUNT_LAPEL_STUDY',duration=90,loop=False),
 'MENU_SELECTED_STUDY':dict(family='selected',action='MISES_MENU_SELECTED_STUDY',duration=120,loop=False),
 'MENU_WAIT_STUDY':dict(family='group',action='MISES_MENU_WAIT_STUDY',duration=275,loop=True),
 'MENU_WIN1_STUDY':dict(family='group',action='MISES_MENU_WIN1_STUDY',duration=120,loop=False),
 'MENU_WIN2_STUDY':dict(family='group',action='MISES_MENU_WIN2_STUDY',duration=120,loop=False),
 'MENU_LOSE_STUDY':dict(family='group',action='MISES_MENU_LOSE_STUDY',duration=36,loop=True),
 'ENTRY_START_STUDY':dict(family='entry',action='MISES_ENTRY_START_STUDY',duration=90,loop=False),
 'ENTRY_END_STUDY':dict(family='entry',action='MISES_ENTRY_END_STUDY',duration=30,loop=False),
}
BRANCHES={
 'taunt':dict(folder='artifacts/mises/taunt-source-20261129/source-v1',
   author='a38dd05b55e85eca26d0a63923498bc61f5b6bb6e393494acf818b770748e9a1',
   source='2e4257f6a47cadf47353a440c0d3e2905ece1e0872872c7ee1f0951ad607bf08',count=26,
   strict={'TAUNT_LAPEL_STUDY':('audit-v1/source-packed-taunt.json','a05b47fbc5906270a28eb0c0dcb6e7676ae3961a7c8c436616e6a41ce8b50431')},
   visual='full-visual-review-v1/root-full-visual-review.json',
   visual_sha='e97ac35a0767637d0d49ed977c854c21733fcc4e16ae7e9a4ad0cfca42e4aed1',
   visual_facts=dict(schema='mises-root-complete-taunt-source-packed-visual-review-v1',
     source_sha256='2e4257f6a47cadf47353a440c0d3e2905ece1e0872872c7ee1f0951ad607bf08',
     author_sha256='a38dd05b55e85eca26d0a63923498bc61f5b6bb6e393494acf818b770748e9a1',
     strict361_sha256='a05b47fbc5906270a28eb0c0dcb6e7676ae3961a7c8c436616e6a41ce8b50431',
     root_personally_viewed_all8_complete_RAW_and_actual_decoded_boards=True,
     actual_RAW_frames=364,actual_GIF_count=4,actual_board_count=8)),
 'selected':dict(folder='artifacts/mises/menu-source-20261129/selected-held-v3',
   author='0ee787ad90d7e8d9535b1381a45fe1d1f1c5a9c2010693996644536b4fe70bf8',
   source='950cafbd576d5573bffad4fb834444fd15161ec831e93e72575e2b8e70f41f7f',count=26,
   strict={'MENU_SELECTED_STUDY':('audit-v2/source-packed-menu.json','721bb699fe2609bc440152db67c881225a19c36175bc6c223e913e4a28f12f7b')},
   visual='full-visual-review-v1/root-full-visual-review.json',
   visual_sha='d16f720b4eb16a1e83ae478e129478b56728b82963486c79708a9f0af0d2ceaf',
   visual_facts=dict(schema='mises-root-complete-selected-menu-source-packed-visual-review-v1',
     actual_source_sha256='950cafbd576d5573bffad4fb834444fd15161ec831e93e72575e2b8e70f41f7f',
     actual_author_sha256='0ee787ad90d7e8d9535b1381a45fe1d1f1c5a9c2010693996644536b4fe70bf8',
     actual_full481_sha256='721bb699fe2609bc440152db67c881225a19c36175bc6c223e913e4a28f12f7b',
     root_personally_reviewed_all8_RAW_and_actual_decoded_boards=True,RAW_frame_count=484,GIF_count=4,board_count=8)),
 # Actual V4 author/Wait pins do not establish other strict or full visual proofs.
 'group':dict(folder='artifacts/mises/menu-source-20261129/group-static-numeric-v4',
   author='c6a4525bee56321554b1559ba0a4ce0b736bb15a1f380c27285fa34875573c46',
   source='781df5815ddc03622d251ef3fe354bb9d133af73c39eabb9c0c7867409c890a1',count=29,
   strict=dict(MENU_WAIT_STUDY=('MENU_WAIT_STUDY/audit-v1/source-packed-menu.json',
      'ce041d50de3ae6445dafbea79fa5d1df60add060a8d800339c56b662a7226b5c'),
      MENU_WIN1_STUDY=(None,None),MENU_WIN2_STUDY=(None,None),MENU_LOSE_STUDY=(None,None)),
   visual=None,visual_sha=None,visual_facts=None),
 'entry':dict(folder='artifacts/mises/entry-source-20261129/source-hold-v2',
   author='211c3210e67ddc125a318471a8093abeeeff8b1c18c34cf5f1ae505140b85138',
   source='20bf77dac80dd7420c7fb10dd4943ab3af9f9356a5519bc488049fd744556664',count=27,
   strict={'ENTRY_START_STUDY':('ENTRY_START_STUDY/audit-v2/source-packed-entry.json','f76fd0f5f986eb4cc28293b0854aa294867dbac174a08ddb0c4cf853758295de'),
           'ENTRY_END_STUDY':('ENTRY_END_STUDY/audit-v2/source-packed-entry.json','418ad3e4bc0f68c2e4c64339a50100708386213342c8755cf921f91823b251e7')},
   visual=None,visual_sha=None,visual_facts=None),
}
GROUP_WAIT_ROOT=ROOT/'artifacts/mises/menu-source-20261129/group-static-numeric-v4-control/root-Wait1101-review-v4.json'
GROUP_WAIT_ROOT_SHA='ede2afa2ddd6ca918ffde9314bfa9dd1973a9df8da2f1528d525404ca9034482'
DONOR=ROOT/'artifacts/mises/normal-exports/20261128-221038-243892/donor'
PINS=dict(merged_source33=None,matched_packets25=None,full3532_identity=None,
          merged_visual=None,native_transport=None,install=None,repeat=None,public=None)


def require_all():
    BASE.need(len(SPECS)==8 and sum(4*r['duration']+1 for r in SPECS.values())==3532 and
              sum(r['duration']+1 for r in SPECS.values())*4==3556,'Exact eight-Action source study counts required')
    missing=[]
    for family,b in BRANCHES.items():
        for field in('author','source','visual','visual_sha','visual_facts'):
            if b[field]is None:missing.append(family+'.'+field)
        for slot,(path,h)in b['strict'].items():
            if path is None or h is None:missing.append(family+'.strict.'+slot)
    BASE.need(not missing,'Held until actual individual source/strict/full-visual literal transition: '+', '.join(missing))
    from scripts.mises import selected_hold_data_v2 as SD,entry_hold_data_v2 as ED,menu_group_hold_data_v4 as GD
    BASE.need(BASE.sha(GROUP_WAIT_ROOT)==GROUP_WAIT_ROOT_SHA,'Exact actual V4 Wait1101 root bytes required')
    wait_root=BASE.read(GROUP_WAIT_ROOT);group=BRANCHES['group']
    BASE.need(wait_root['schema']=='root-mises-menu-group-Wait1101-review-v4'and
              wait_root['actual_author_sha256']==group['author']and wait_root['actual_source_sha256']==group['source']and
              wait_root['actual_strict_sha256']==group['strict']['MENU_WAIT_STUDY'][1]and
              wait_root['all1101_rows_complete']and wait_root['joins']==2 and
              wait_root['all25_Actions_and17_packets_preserved']and
              wait_root['accepted_for_remaining_three_full_strict_audits_and_complete_visual_preparation_only']and
              not wait_root['full2208_visual_menu_constructor_native_install_GPU_qualified'],
              'Actual Wait root only permits remaining individual strict and full visual preparation')
    validators=dict(taunt=BASE.verify_author,selected=SD.verify_author,group=GD.verify_author,entry=ED.verify_author)
    raw,current,record=BASE.baseline();result={}
    for family,b in BRANCHES.items():
        folder=ROOT/b['folder'];author=validators[family](folder,b['source'],b['author'])
        if family=='group':
            # V4 verifies both measured static joints for EACH take through GD,
            # preserving the original four CUBIC joints/other20 static streams.
            BASE.need(author['schema']=='mises-source-only-four-menu-author-v1'and
                      author['saved_readback_passed']and
                      author['helper_sha256']==BASE.sha(ROOT/'scripts/mises/author_menu_group_hold_v4.py'),
                      'Exact V4 two-static numerical author/save-readback schema and producer required')
        else:BASE.need(author['saved_readback_passed'],'Actual branch saved/readback flag required')
        BASE.need(author['total_Actions']==b['count']and
                  author['original17_native_SHA256']=={s:BASE.sha(BASE.TEMPLATE/'animations'/(s+'.bin'))for s in record['actual17_bindings']},
                  'Actual complete branch source/save-readback/old17 provenance changed: '+family)
        for slot,(path,h)in b['strict'].items():
            BASE.need(BASE.sha(folder/path)==h,'Actual individual strict bytes changed: '+slot)
            q=BASE.read(folder/path);spec=SPECS[slot]
            BASE.need(q['pass_all']and q['measurements_completed']and q['source_sha256']==b['source']and
                      q['authoring_sha256']==b['author']and(q['quarter_rows'],q['join_rows'])==(4*spec['duration']+1,2)and
                      (q['actual_vertices'],q['actual_native_faces'],q['owned_hurtboxes'])==(723,1249,11)and
                      q['native_format_sha256']==BASE.sha(folder/'animations'/(slot+'.bin')),
                      'Complete actual individual numeric proof required: '+slot)
        BASE.need(BASE.sha(folder/b['visual'])==b['visual_sha']and isinstance(b['visual_facts'],dict)and
                  'schema'in b['visual_facts']and len(b['visual_facts'])>=6,'Actual reviewed visual schema/facts required')
        visual=BASE.read(folder/b['visual'])
        BASE.need(all(visual.get(k)==v for k,v in b['visual_facts'].items()),
                  'Actual complete individual visual authority changed; never infer from partial render: '+family)
        result[family]=author
    return raw,current,record,result


def slot_record(author,slot):
    family=SPECS[slot]['family']
    return author['new_action']if family in('taunt','selected')else author['clips'][slot]['new_action']
