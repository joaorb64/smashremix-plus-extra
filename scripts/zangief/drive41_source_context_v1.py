"""Data-only private41 eligibility shared by Blender and host movie readers.

No bpy/PIL, renderer or native fixture import. Actual receipt SHA remains an
explicit caller input; the incomplete author cannot pass this boundary.
"""
from scripts.zangief import ground_reach_data_v2 as D
from scripts.zangief import ground_drive38_data_v2 as M

NAMES = {slot: 'ZANGIEF_' + slot + '_WHOLE_BOOT_CONTACT_V1' for slot in M.MOTIONS}

def require_source41(study, digest):
    parent = M.require_study(M.STUDY, 'c1986d6f877acb9603fb8ae1368db11864f10d8b091d2a5cff3a53b27f7d6053')
    path = study / 'authoring.json'
    D.need(study == D.ROOT / 'artifacts/zangief/drive41-whole-boot-contact-author-preparation-20261209-v1/candidate' and
           len(digest) == 64 and D.sha(path) == digest, 'Explicit actual private source41 author receipt required')
    a = D.read(path)
    D.need(a['schema'] == 'zangief-source41-whole-boot-author-source319-v1' and
           a['source41_author_source319_only_pass'] and a['source_Action_count'] == 41 and a['active_packet_count'] == 30 and
           a['all319_source_contact_and_instantaneous_storage_guards'] and
           a['save_reopen_all319_and_fresh_matched30_repeat_pass'] and
           a['old38_actions'] == parent['all38_actions'] and len(a['all41_actions']) == 41 and
           all(a['all41_actions'].get(n) == h for n, h in parent['all38_actions'].items()) and
           a['source_asset_sha256'] == parent['source_asset_sha256'] and D.sha(a['candidate']) == a['candidate_sha256'] and
           a['helper_sha256'] == '4f3ba838ca55729fe67f83271402aa11732587677b570feb9e16b7d89909d4e0' and
           D.sha(D.ROOT / 'scripts/zangief/author_drive41_whole_boot_contact_v1.py') == a['helper_sha256'] and
           D.sha(D.ROOT / 'scripts/zangief/drive41_whole_boot_source_v1.py') == 'af59ab0df5b4b5c19bda52c332d937cd4f31bc0ec665fef01ee971431ef00d76',
           'Completed source-only41, immutable38 history and exact producer closure required; no temporal credit borrowed')
    D.need(a['matched30']['protected23'] == parent['protected23_exports'], 'Exact original23 export roles required')
    for p in (M.STUDY / 'animations').glob('*.bin'):
        if p.stem not in M.MOTIONS:
            D.need((study / 'animations' / p.name).read_bytes() == p.read_bytes(), 'Every protected27 packet must remain RAW exact')
        D.need((study / 'parent38-active30' / p.name).read_bytes() == p.read_bytes(), 'Complete old30 packet history must remain exact')
    for name in ('main.bin', 'character.bin', 'moves_data.asm', 'tilt_data.asm', 'jab_data.asm'):
        D.need((study / name).read_bytes() == (M.STUDY / name).read_bytes(), 'Original Main/model/commands changed')
    D.need(len(list((study / 'animations').glob('*.bin'))) == 30, 'Exact active30 inventory required')
    return a
