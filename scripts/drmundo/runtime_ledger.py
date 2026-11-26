"""Pin exported recovery code to an explicitly qualified frozen capture."""
import hashlib
import json
from pathlib import Path
from scripts.drmundo.signature_data import artifact_digest

RUNTIME='DrMundoRecovery.asm'
RUNTIME_KEY='extra_characters/DrMundo/'+RUNTIME


def validate_identity(path,record):
    if record.get('schema')!='drmundo-qualified-recovery-runtime-v1'or record.get('path')!=RUNTIME:raise ValueError('Qualified recovery runtime reference missing')
    if artifact_digest(RUNTIME,Path(path).read_bytes())!=record['artifact_sha256']:raise ValueError('Recovery runtime differs from qualified reference; refuse automatic metadata rebase')


def qualify(reference):
    reference=Path(reference).resolve()
    if reference.name!=RUNTIME or reference.parent.name!='source-inputs':raise ValueError('Use exact runtime from a qualified captured source-inputs directory')
    capture=reference.parent.parent;build=json.loads((capture/'build.json').read_text(encoding='utf-8-sig'));boot=json.loads((capture/'boot-verification.json').read_text())
    if build.get('status')not in ('classic_recovery_callbacks_resources_heap_boot_passed_gameplay_unverified','classic_recovery_and_A_callbacks_resources_heap_boot_passed_gameplay_unverified')or not build.get('own_recovery'):
        raise ValueError('Runtime capture is not fully qualified')
    if any(build.get(k)!='passed'for k in ('compiled_callback_checks','complete_classic_route_and_constructor_checks','actual_native_animation_heap_checks')):
        raise ValueError('Runtime capture callback/resource/heap qualification missing')
    for field,key in (('rom','rom_sha256'),('symbols','symbols_sha256')):
        path=capture/Path(build[field]).name
        if hashlib.sha256(path.read_bytes()).hexdigest()!=build[key]:raise ValueError('Actual qualified captured file changed: '+field)
    if not boot.get('offline_boot_checks_passed')or boot['rom_sha256']!=build['rom_sha256']or boot['symbols_sha256']!=build['symbols_sha256']:raise ValueError('Runtime capture boot identity differs')
    raw=reference.read_bytes();raw_sha=hashlib.sha256(raw).hexdigest()
    if raw_sha!=build['runtime_sources'][RUNTIME_KEY]:raise ValueError('Frozen qualified runtime bytes changed')
    manifest=reference.parent/'source-manifest.json'
    if hashlib.sha256(manifest.read_bytes()).hexdigest()!=build['source_manifest_sha256']:raise ValueError('Qualified source capture manifest changed')
    return dict(schema='drmundo-qualified-recovery-runtime-v1',path=RUNTIME,artifact_sha256=artifact_digest(RUNTIME,raw),
        captured_raw_sha256=raw_sha,qualified_capture=capture.name,qualified_rom_sha256=build['rom_sha256'],qualified_symbols_sha256=build['symbols_sha256'],
        captured_source_manifest_sha256=build['source_manifest_sha256'],qualification='Captured native callbacks, complete resources/routes/constructor, actual animation allocation and native boot/CRC passed; gameplay unverified')


def select(package,reference=None):
    package=Path(package)
    if reference:record=qualify(reference)
    else:
        manifest=json.loads((package/'source-manifest.json').read_text());record=manifest.get('recovery_runtime_reference',{})
    validate_identity(package/RUNTIME,record)
    return (package/RUNTIME).read_bytes(),record
