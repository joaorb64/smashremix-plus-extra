"""Explicit post-capture documentation-only update, with native-input equality."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.scorpion.source_contract import PACKAGE,sha,content_sha
from scripts.scorpion.verify_specials import verify,logical_bytes


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--capture',type=Path,required=True);a=p.parse_args();capture=a.capture.resolve();verify(PACKAGE)
    build=json.loads((capture/'build.json').read_text());inputs=json.loads((capture/'source-inputs.json').read_text());allowed={'README.md','special-source.json','source-manifest.json'}
    if any(sha(PACKAGE/n)!=v for n,v in inputs.items() if n not in allowed):raise ValueError('Source/native/runtime/reference input changed after capture')
    result=json.loads((capture/'special-runtime-summary.json').read_text());checks=json.loads((capture/'captured-checks-final.json').read_text())
    if not result['successful'] or result['tests_run']!=17 or any(r['exit_code'] for r in checks):raise ValueError('Requires the accepted complete captured checks')
    before={n:(PACKAGE/n).read_bytes() for n in allowed};readme=before['README.md'].decode().replace('\r\n','\n')
    replacements={
        '# Scorpion — actual MK4 source and first spear pass':'# Scorpion — MK4 source and first signature group',
        'editable native26 skeleton, all three saved Actions, and separate editable\nspear/rope source are preserved. Other combat and locomotion remain inherited.':'editable native26 skeleton, all three original Actions and separate spear/rope\nsource are preserved. Six new Actions add teleport-punch recovery, flame breath,\nhelpless fall and landing. A attacks, throws and locomotion remain inherited.',
        'victim stays in native hitstun/physics/map collision; there is no teleport or\nhard command-grab lock.':'victim stays in native hitstun/physics/map collision; the spear does not teleport\nthe victim or use a hard command-grab lock.',
        "new owner's spear; no fighter passive storage is borrowed from native up/down B.":"new owner's spear; the spear keeps its own weapon/port storage.",
        'Other attacks, locomotion, up/down specials and throws remain inherited.\nTeleport, custom A attacks, taunt and victory acting are still pending.':'A attacks, throws, locomotion, taunt and victory acting remain further passes.',
        'fresh ROM/symbol pair in `artifacts/scorpion/builds`, then executes the compiled\nspear callbacks offline against explicit native service boundaries.':'fresh ROM/symbol/File.asm/input/processed-package capture in\n`artifacts/scorpion/builds`. Captured callback/resource/voice/boot verification\nis a separate explicit gate against that capture.',
        'an explicit candidate `--blend` and atomically install its matched source with\n`--install-source`; `--source-assets` accepts an explicit staged selected-source\nand native-texture directory during a source replacement. Model, animations, generated events/projectile data, config,\nruntime/binding/audio identities are checked in the compact source manifest.':'an explicit reviewed study and atomically install all 22 matched outputs plus\n80 references with `--install-stage`. Raw fresh-stage and normalized durable\ntext checks, required reference closure and complete rollback are enforced.\nModel, animations, generated events/projectile data, source, config and\nruntime/binding/audio identities remain one matched set.'}
    for old,new in replacements.items():
        if readme.count(old)!=1:raise ValueError('Documentation baseline anchor changed: '+old[:60])
        readme=readme.replace(old,new)
    section='''## Up B / Down B first pass

These are original Smash adaptations of the named Teleport Punch and Flame
Breath in the Midway MK4 PlayStation manual, printed page 25. The body uses the
selected N64 source; no source-game animation or exact timing is imported.

- Up B: 44 ticks; 12 ticks of input-directed, collision-resolved transport at
  96 native units/tick, followed by reappearance and an 8-damage fist strike at
  ticks 28–31. Default direction is up. It consumes jumps after native SetAir,
  then commits to owned helpless fall and a 20-tick landing. Wall/ceiling contact
  stops further transport. There is no unchecked position warp or ECB edit.
- Down B: finite 48-tick breath, emitting three real native flame puffs at
  ticks 12/18/24. Each uses the saved jagged tongue/core geometry, lives 12
  updates, moves at 24 native units/tick and deals 3 fire damage. Hurt, shield,
  clang, reflection and absorption remove the puff; it does not rebound/control
  a reflected target. Native swept map collision blocks terrain.

The original VFX is editable in `ScorpionFlameSource`, separate from the body:
23 triangles/29 vertices, red-orange outer tongue and visible golden core.
Its derived radius is 124 native units. Default actor scale is baked once;
optional Size scales rendered/physical/map bounds once. Live owner/action/epoch
checks cancel interrupted, swapped, respawned or stale puffs. Teleport cleanup
checks its registered callback ownership, including native transitions whose
new action ID has already been installed.

Eight reviewed GIFs and complete source/native image/hash evidence are under
`artifacts/scorpion/specials-20261126/v3/`. Captions distinguish verified packed
poses and proposed puff motion from unsimulated transport/hide and emulator
footage. Source body, pixels, rig, both spear clips and authentic callout stay
exact. These are first-pass tunings; stage reach, hit feel and balance remain
user-operated gameplay gates.

'''
    readme=readme.replace('## Export and build\n',section+'## Export and build\n')
    readme+='\nCurrent scoped capture: `artifacts/scorpion/builds/20261126-210953-201873/`, fighter\n`0x4D`; ROM SHA-256\n`69a4677c918fcbd404192c124b811a7ca439de8c82feac3059ac3f8fc8435a1f`.\nAll seventeen new-special and thirteen existing-spear captured checks pass,\nas do ten exact processed resources, eight bindings, unchanged encoded voice\nand native boot/CRC checks. Live selection/combat acceptance is unobserved.\n'
    folder=ROOT/'artifacts/scorpion/metadata-updates'/datetime.now(timezone.utc).strftime('%Y%m%d-%H%M%S-%f');folder.mkdir(parents=True)
    try:
        (PACKAGE/'README.md').write_bytes(readme.encode())
        source=json.loads(before['special-source.json']);source['preserved_package_content_sha256']['README.md']=content_sha(PACKAGE/'README.md')
        source['documentation_update']=dict(capture=str(capture),captured_rom_sha256=build['rom_sha256'],old_readme_sha256=hashlib.sha256(before['README.md']).hexdigest(),
            current_readme_content_sha256=content_sha(PACKAGE/'README.md'),source_native_runtime_unchanged=True)
        (PACKAGE/'special-source.json').write_bytes((json.dumps(source,indent=2)+'\n').encode())
        manifest=json.loads(before['source-manifest.json'])
        for name,row in (('README.md',manifest['reference_files']['README.md']),('special-source.json',manifest['matched_outputs']['special-source.json'])):
            row.update(sha256=content_sha(PACKAGE/name),bytes=len(logical_bytes(PACKAGE/name)),raw_stage_sha256=sha(PACKAGE/name))
        (PACKAGE/'source-manifest.json').write_bytes((json.dumps(manifest,indent=2)+'\n').encode());verify(PACKAGE)
        if any(sha(PACKAGE/n)!=v for n,v in inputs.items() if n not in allowed):raise ValueError('Unexpected non-documentation change')
    except BaseException:
        for n,data in before.items():(PACKAGE/n).write_bytes(data)
        raise
    for n,data in before.items():(folder/('before-'+n)).write_bytes(data)
    report=dict(capture=str(capture),rom_sha256=build['rom_sha256'],captured_raw_inputs_untouched=True,native_source_runtime_reference_inputs_exact=len(inputs)-len(allowed),
        changed_files={n:dict(before_sha256=hashlib.sha256(data).hexdigest(),after_sha256=sha(PACKAGE/n)) for n,data in before.items()},
        purpose='Post-build README and only its declared preservation/manifest metadata; no rebuild or new gameplay claim')
    (folder/'metadata-update.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(dict(evidence=str(folder/'metadata-update.json'),unchanged_native_inputs=len(inputs)-3,changed_files=sorted(allowed))))


if __name__=='__main__':main()
