"""Current v17 data and separately materialized REAL historical181 subjects.

No checksum is overridden. Current data is checked against the generated
one-word correction and complete179-file preservation before old source/layer
proofs may inspect a physically reconstructed, RAW-exact old181 directory.
"""
import functools
import inspect
import json
from pathlib import Path
import shutil
import tempfile

from scripts.scorpion.export_spear_damage import inventory,verify_stage

SCHEMA='scorpion-mk4-matched-spear-growth-v17'
_PREDECESSORS={}


def corrected_manifest(manifest):
    return manifest.get('schema')==SCHEMA or 'spear_damage_correction'in manifest


def _read(package):
    return json.loads((Path(package)/'source-manifest.json').read_text(encoding='utf-8'))


def _products(package,manifest):
    actual=inventory(package)
    # Existing transaction receipts live beside staged products. They are not
    # installed resources, and must still cover every actual product exactly.
    if 'report.json'in actual:
        receipt=json.loads((package/'report.json').read_text(encoding='utf-8'))
        if set(receipt['files'])!=set(manifest['matched_outputs'])|{'source-manifest.json'} or set(receipt['reference_files'])!=set(manifest['reference_files']):
            raise ValueError('Partial current correction transaction receipt')
        records={**receipt['files'],**receipt['reference_files']}
        if set(receipt['files'])&set(receipt['reference_files']) or set(records)!=set(actual)-{'report.json'}:
            raise ValueError('Current receipt must name each bounded actual product exactly once')
        for name,row in records.items():
            if actual.get(name)!=row['sha256'] or (package/name).stat().st_size!=row['bytes']:
                raise ValueError('Current correction transaction bytes differ: '+name)
        del actual['report.json']
    return actual


def real_predecessor(package):
    """Return an actual old181 directory only after validating current181.

    The cached directory stays alive for returned historical reader closures.
    Every reuse checks the complete current RAW inventory. A mutation cannot
    inherit a successful check cached for earlier bytes.
    """
    package=Path(package).resolve();manifest=_read(package)
    if not corrected_manifest(manifest):return package
    actual=_products(package,manifest);cached=_PREDECESSORS.get(package)
    if cached is not None and cached['current_RAW']==actual:
        if inventory(cached['path'])!=cached['old_RAW']:
            raise ValueError('Materialized real historical181 was modified')
        return cached['path']
    try:
        if (package/'report.json').exists():
            with tempfile.TemporaryDirectory(prefix='scorpion-current181-products-')as folder:
                products=Path(folder)
                for name in actual:
                    target=products/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(package/name,target)
                report=verify_stage(products)
        else:report=verify_stage(package)
    except (ValueError,KeyError,FileNotFoundError)as error:
        raise ValueError('Spear correction changed protected qualified input: '+str(error))from error
    proof=manifest['spear_damage_correction'];temporary=tempfile.TemporaryDirectory(prefix='scorpion-real-historical181-')
    old=Path(temporary.name)
    try:
        for name in report['real_old181_RAW_sha256']:
            target=old/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(package/name,target)
        (old/'source-manifest.json').write_bytes(proof['old_manifest_text'].encode('utf-8'))
        (old/'projectile_data.asm').write_bytes(bytes.fromhex(proof['old_projectile_hex']))
        if inventory(old)!=report['real_old181_RAW_sha256']:
            raise ValueError('Historical reconstruction differs from real old181')
    except BaseException:
        temporary.cleanup();raise
    _PREDECESSORS[package]=dict(temporary=temporary,path=old,current_RAW=actual,old_RAW=report['real_old181_RAW_sha256'])
    return old


def verify_current(package,*,stage=False):
    package=Path(package);manifest=_read(package)
    if not corrected_manifest(manifest):raise ValueError('Explicit current spear correction required')
    real_predecessor(package)
    # The original full stage verifier and exact current bytes are both
    # checked by verify_stage. No logical-text normalization is introduced.
    return manifest


def historical_scope(label):
    """Explicit adapter for legacy proof APIs, with unchanged legacy bodies."""
    def decorate(function):
        @functools.wraps(function)
        def wrapped(package,*args,**kwargs):
            inspect.signature(function).bind(package,*args,**kwargs)
            package=Path(package);current=_read(package)
            if not corrected_manifest(current):return function(package,*args,**kwargs)
            supplied=args[0]if args and isinstance(args[0],dict)else kwargs.get('manifest')
            if supplied is not None and supplied!=current:
                raise ValueError('Supplied '+label+' subject differs from actual current manifest (protected qualified input)')
            old=real_predecessor(package);prior=_read(old)
            if args and isinstance(args[0],dict):args=(prior,*args[1:])
            elif 'manifest'in kwargs:kwargs=dict(kwargs,manifest=prior)
            return function(old,*args,**kwargs)
        return wrapped
    return decorate
