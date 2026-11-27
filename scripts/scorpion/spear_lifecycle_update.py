"""Explicit, evidenced refresh of the one preserved spear-runtime reference.

The body, source scene, all eight clips, projectile data, tuning and callout
remain ordinary strict references. This exception is available only before
export, and the resulting stage/install has no skipped identity checks.
"""
import copy
import hashlib
import json
from pathlib import Path

from scripts.scorpion.source_contract import content_sha

SPEAR='ScorpionSpear.asm'
RUNTIME_UPDATES=('ScorpionSpecial.asm','ScorpionFlame.asm',SPEAR,'ScorpionGrabs.asm')


def update_reference(preservation,package,updates,evidence=None):
    result=copy.deepcopy(preservation)
    if SPEAR not in updates:return result
    before=result['preserved_package_content_sha256'][SPEAR];after=content_sha(Path(package)/SPEAR)
    if before==after:raise ValueError('Explicit spear refresh requires an actual correction')
    if evidence is None:raise ValueError('Spear correction requires captured old-ROM counterexamples')
    evidence=Path(evidence).resolve();proof=json.loads(evidence.read_text());capture=evidence.parent
    build=json.loads((capture/'build.json').read_text())
    if proof['tests_run']<8 or proof['failures']<1 or proof['errors'] or proof['skipped'] or proof['successful']:
        raise ValueError('Requires assertion-only old-ROM lifecycle counterexamples')
    if proof['rom_sha256']!=build['rom_sha256'].lower():raise ValueError('Counterexample ROM identity differs')
    if content_sha(capture/'inputs'/SPEAR)!=before:raise ValueError('Counterexamples do not target this exact prior spear source')
    result['preserved_package_content_sha256'][SPEAR]=after
    result.setdefault('runtime_update_ledger',[]).append(dict(
        schema='scorpion-spear-lifecycle-reference-update-v1',file=SPEAR,
        previous_content_sha256=before,current_content_sha256=after,
        reason='Captured initial-frame, stale/foreign callback and native status-order lifecycle corrections; no assets or tuning changed',
        counterexamples=dict(summary_sha256=hashlib.sha256(evidence.read_bytes()).hexdigest(),
            rom_sha256=proof['rom_sha256'],fixture_sha256=proof['fixture_sha256'],
            tests_run=proof['tests_run'],failures=proof['failures'],errors=proof['errors'],skipped=proof['skipped'])))
    return result


def validate_ledger(source,manifest):
    ledger=source.get('runtime_update_ledger',[])
    if manifest.get('runtime_update_ledger',[])!=ledger:raise ValueError('Spear reference history differs between source/manifest')
    previous=None
    for entry in ledger:
        if entry['schema']!='scorpion-spear-lifecycle-reference-update-v1' or entry['file']!=SPEAR:raise ValueError('Unexpected preserved reference exception')
        for field in ('previous_content_sha256','current_content_sha256'):
            value=entry[field]
            if len(value)!=64 or any(c not in '0123456789abcdef' for c in value):raise ValueError('Invalid spear reference history digest')
        if previous is not None and entry['previous_content_sha256']!=previous:raise ValueError('Spear reference history is discontinuous')
        if entry['previous_content_sha256']==entry['current_content_sha256']:raise ValueError('Empty spear correction history')
        proof=entry['counterexamples']
        if proof['tests_run']<8 or proof['failures']<1 or proof['errors'] or proof['skipped']:raise ValueError('Spear correction history lacks assertion-only evidence')
        previous=entry['current_content_sha256']
    if ledger and previous!=source['preserved_package_content_sha256'][SPEAR]:raise ValueError('Current spear reference is outside its correction history')
