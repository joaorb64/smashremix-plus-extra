"""Fail-closed public51 prerequisites after actual source/native/install/repeat.

Install needs an actual first export/native/stage, then a reversible first
install. Public builds additionally need canonical-only complete51 reproduction.
No pending future proof is treated as a positive result.
"""
from pathlib import Path
from scripts.zangief import punch_contract_v2 as P

ROOT=Path(__file__).resolve().parents[2]
INSTALL_RECORD=None
CANONICAL_REPEAT_RECORD=None
LEGACY26_CASE_IDS_SHA256='ac24f06041f7217b2e8713814456063efbf47f4e66989696fd3307a47c80bd44'
INPUT_DELAY='a7bf31d8878f167f6038b6847d9a2f455515e92d619d2f78a7e4752cfe4f80d6'


def require(ok,message):
    if not ok:raise ValueError(message)


def source_guard(package):
    require((Path(package)/'jab-source.json').is_file(),'Actual complete51 marker/source record is required')
    proof,raw=P.guard(package)
    require(len(raw)==51 and len(proof['all23_Actions'])==23 and len(proof['animations'])==23,
        'Actual complete51/23 source/native set required')
    return proof,raw


def build_guard(package,install_path,repeat_path):
    proof,raw=source_guard(package)
    require(INSTALL_RECORD is not None and CANONICAL_REPEAT_RECORD is not None,
        'Pin actual reversible first51 install and canonical-only full51 repeat before public build')
    require(P.sha(install_path)==INSTALL_RECORD and P.sha(repeat_path)==CANONICAL_REPEAT_RECORD,
        'Actual install/canonical-repeat literal pins differ')
    install=P.read(install_path);repeat=P.read(repeat_path)
    require(install['schema']=='zangief-actual-A0C-stale24-reversible51-install-v2' and
        install['current_context_short_sha256']==P.E.SHORT and install['current_execution_ready_sha256']==P.E.READY_SHA and
        install['actual_full_contact_sha256']==P.NATIVE and install['pass_all'] and install['installed'] and install['full51_RAW']==raw and
        install['original43_RAW']==proof['predecessor43_RAW'] and install['protected39_RAW_exact'],
        'Actual first install must preserve original43 rollback and protected39')
    backup=Path(install['backup_path'])
    require(P.inventory(backup)==proof['predecessor43_RAW'],'Complete original43 backup must remain actual and exact')
    require(repeat['pass_all'] and repeat['canonical_only'] and repeat['full51_RAW_repeat_exact'] and
        repeat['current_inputs_RAW']==raw and repeat['source_sha256']==P.SOURCE and
        (repeat['source_Actions'],repeat['native_clips'])==(23,23),
        'Actual full canonical51 source/model/Main/23-clip reproduction required')
    reproduced=Path(repeat_path).parent/'package'
    require(P.inventory(reproduced)==raw,'Repeat must materialize every51 physical input, including PNG/support')
    require(P.sha(ROOT/'src/InputDelay.asm')==P.sha(ROOT/'smashremix/src/InputDelay.asm')==INPUT_DELAY,
        'Current and canonical InputDelay must match the exact protected hash')
    return proof,raw


def legacy_export_guard(package):
    """Explicit complete51 branch, returning new authority rather than old17."""
    proof,raw=source_guard(package)
    return proof,P.manifest(package,proof)
