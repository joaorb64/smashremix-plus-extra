"""Explicit uninstalled181-file spear growth correction over real old181.

Three coordinator-only modes: host preflight, actual Blender projectile source
export, then independent host verification. No legacy proof is rewritten and no
canonical package, source scene, animation, geometry or runtime is installed.
"""
import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.scorpion.source_contract import PACKAGE,sha,digest

BASE_MANIFEST='da2b64bf3fda8dba83fcae1a09ad2cc6787bacc536985c6b7e6af4b309848b75'
BASE_INPUTS='d5205d03c707e61679ed78dda496e92e16e62b4ad013b251e6d29495be66744b'
BASE_PROJECTILE='f1432f1c89cffe6afe8dca4042801fb49a2c2a6c1155982924ecd910d3b5baf8'
OLD_CONTACT=ROOT/'artifacts/scorpion/native-spear-opponent-centered-20261206-v5/native-spear-opponent.json'
OLD_CONTACT_SHA='e82dfb99786293715c443febcebe46d538d40e1a7639661cfdf49d24cce4f31f'
CHANGED={'projectile_data.asm','source-manifest.json'}


def write_json(path,value):
    Path(path).write_bytes((json.dumps(value,indent=2)+'\n').encode('utf-8'))


def inventory(folder):
    return {p.relative_to(folder).as_posix():sha(p) for p in sorted(folder.rglob('*')) if p.is_file()}


def require_old(inputs,manifest,projectile):
    if len(inputs)!=181 or digest(inputs)!=BASE_INPUTS or hashlib.sha256(manifest).hexdigest()!=BASE_MANIFEST or hashlib.sha256(projectile).hexdigest()!=BASE_PROJECTILE:
        raise ValueError('Requires the exact real181 predecessor, not a rebased old proof')


def check_word_delta(old,new):
    """Independent emitted-text guard; generation itself reads saved meshes."""
    rows=list(re.finditer(rb'    dw (0x[0-9A-F]{8}), (0x[0-9A-F]{8}), (0x[0-9A-F]{8}), (0x[0-9A-F]{8})\n',old))
    if len(rows)!=1:raise ValueError('Original four-word WP attribute row is not unique')
    row=rows[0];words=tuple(int(v,16)for v in row.groups())
    if words!=(0x00F02D00,0x00014050,0x0060E11C,0):raise ValueError('Original native attributes differ')
    start,end=row.span(2)
    if new!=old[:start]+b'0x19014050'+old[end:]:
        raise ValueError('Source regeneration changed more than growth0 to100')


def current_manifest(old_text,new,inputs):
    manifest=json.loads(old_text)
    correction=dict(schema='scorpion-spear-growth-reference-correction-v1',
        old_manifest_text=old_text,old_projectile_hex=None,old181_RAW_sha256=inputs,
        actual_old_contact_sha256=OLD_CONTACT_SHA,previous_scale=0,current_scale=100,
        unchanged_native_fields=dict(weight=80,base=0,damage=5,radius=120,angle=180),
        native_applied_damage_or_pull_verified=False)
    # The original file remains embedded evidence, not a claim that current
    # projectile bytes still equal the older layer's protected reference.
    manifest.update(schema='scorpion-mk4-matched-spear-growth-v17',spear_damage_correction=correction)
    h=hashlib.sha256(new).hexdigest()
    manifest['projectile_data_sha256']=h
    manifest['matched_outputs']['projectile_data.asm']=dict(sha256=h,raw_stage_sha256=h,bytes=len(new))
    return manifest


def prepare(work,package):
    from scripts.scorpion.verify_specials import verify
    package=package.resolve();work=work.resolve()
    if work.exists() or work.is_relative_to(package):raise ValueError('Fresh artifact sibling output required')
    verify(package)
    inputs=inventory(package);old=(package/'source-manifest.json').read_bytes();projectile=(package/'projectile_data.asm').read_bytes()
    require_old(inputs,old,projectile)
    if sha(OLD_CONTACT)!=OLD_CONTACT_SHA:raise ValueError('Actual native old-byte counterexample changed')
    witness=json.loads(OLD_CONTACT.read_text())
    if witness['native_knockback_inputs']['WP_scale']!=0 or witness['native_knockback_inputs']['WP_weight']!=80 or witness['native_knockback_inputs']['WP_base']!=0 or witness['opponent_rows'][0]['actual_before_ProcParams_knockback']!=0:
        raise ValueError('Actual native zero-knockback cause not reproduced')
    work.mkdir(parents=True)
    host=dict(schema='scorpion-spear-growth-host-preflight-v1',package=str(package),
        package_RAW_sha256=inputs,old_manifest_text=old.decode('utf-8'),old_projectile_hex=projectile.hex(),
        old_contact_sha256=OLD_CONTACT_SHA,producer_sha256=sha(__file__),
        full_real_old181_verification_passed=True)
    write_json(work/'host-preflight.json',host)


def source_export(work):
    import bpy
    from mathutils import Matrix
    from scripts.scorpion.source_contract import assert_preserved,action_fingerprint
    from scripts.scorpion.spear_data import build_projectile
    work=work.resolve();host=json.loads((work/'host-preflight.json').read_text());package=Path(host['package'])
    if host['producer_sha256']!=sha(__file__) or inventory(package)!=host['package_RAW_sha256'] or not host['full_real_old181_verification_passed']:
        raise ValueError('Verified host/source producer changed')
    old=bytes.fromhex(host['old_projectile_hex']);require_old(host['package_RAW_sha256'],host['old_manifest_text'].encode(),old)
    stage=work/'package'
    if stage.exists():raise FileExistsError('Preserve every candidate source export')
    proof=json.loads((package/'entrance-source.json').read_text());author=json.loads(proof['records']['authoring']['text'])
    source=package/'scorpion.blend';bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    assert_preserved(author['preserved_assets'])
    actions={**author['preserved_actions'],**author['new_action_fingerprints']}
    if len(actions)!=61 or set(actions)!=set(bpy.data.actions.keys()) or any(action_fingerprint(bpy.data.actions[n])!=h for n,h in actions.items()):
        raise ValueError('Full old61 Action ledger differs')
    profile=json.loads((package/'profile.json').read_text());conversion=Matrix(profile['authoring_to_runtime']).to_4x4();meshes={}
    for obj in bpy.data.scenes['ScorpionProjectileSource'].objects:
        role=obj['scorpion_projectile_role']
        if role in meshes:raise ValueError('Duplicate actual projectile source role')
        meshes[role]=dict(vertices=[tuple(round(v)for v in conversion@point.co)for point in obj.data.vertices],
            faces=[tuple(p.vertices)for p in obj.data.polygons],color=[round(v*255)for v in obj.data.materials[0].diffuse_color])
    if set(meshes)!={'head','rope'}:raise ValueError('Actual spear/rope source roles differ')
    generated=build_projectile(meshes);check_word_delta(old,generated)
    manifest=current_manifest(host['old_manifest_text'],generated,host['package_RAW_sha256'])
    manifest['spear_damage_correction']['old_projectile_hex']=old.hex()
    for name in host['package_RAW_sha256']:
        target=stage/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(package/name,target)
    (stage/'projectile_data.asm').write_bytes(generated);write_json(stage/'source-manifest.json',manifest)
    if inventory(package)!=host['package_RAW_sha256'] or sha(source)!=host['package_RAW_sha256']['scorpion.blend']:
        raise ValueError('Read-only source generation changed canonical source/package')
    write_json(work/'source-export.json',dict(schema='scorpion-spear-growth-source-export-v1',
        producer_sha256=sha(__file__),host_preflight_sha256=sha(work/'host-preflight.json'),
        source_sha256=sha(source),all61_Actions_exact=True,source_saved=False,
        actual_saved_projectile_source=meshes,new_projectile_sha256=sha(stage/'projectile_data.asm'),
        changed_word='growth0 to100',canonical181_RAW_unchanged=True,native_damage_or_pull_verified=False))


def verify_stage(stage):
    """Validate current181, then separately reconstruct and verify REAL old181."""
    from scripts.scorpion.verify_specials import verify
    stage=Path(stage);manifest=json.loads((stage/'source-manifest.json').read_text());proof=manifest['spear_damage_correction']
    old_text=proof['old_manifest_text'];old_projectile=bytes.fromhex(proof['old_projectile_hex']);inputs=proof['old181_RAW_sha256']
    require_old(inputs,old_text.encode('utf-8'),old_projectile)
    generated=(stage/'projectile_data.asm').read_bytes();check_word_delta(old_projectile,generated)
    expected=current_manifest(old_text,generated,inputs);expected['spear_damage_correction']['old_projectile_hex']=old_projectile.hex()
    if manifest!=expected:raise ValueError('Current correction metadata exceeds the exact declared change')
    actual=inventory(stage)
    if set(actual)!=set(inputs) or {n for n in actual if actual[n]!=inputs[n]}!=CHANGED:
        raise ValueError('Current full181 differs outside generated attributes/current manifest')
    # Never present current modified bytes as old181. Materialize its exact
    # immutable predecessor and run the original complete historical verifier.
    with tempfile.TemporaryDirectory(prefix='scorpion-real-old181-')as folder:
        old=Path(folder)
        for name in inputs:
            target=old/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(stage/name,target)
        (old/'source-manifest.json').write_bytes(old_text.encode('utf-8'));(old/'projectile_data.asm').write_bytes(old_projectile)
        if inventory(old)!=inputs:raise ValueError('Historical181 reconstruction is not RAW exact')
        verify(old,stage=True)
    return dict(schema='scorpion-spear-growth-current181-verification-v1',pass_all=True,
        current181_RAW_sha256=actual,real_old181_RAW_sha256=inputs,changed_files=sorted(CHANGED),
        one_generated_growth_word_only=True,all_other179_RAW_exact=True,
        original_geometry_actions58clips_runtime_voice_pixels_exact=True,
        native_damage_or_pull_verified=False,canonical_installed=False)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('prepare','source-export','verify-stage'))
    parser.add_argument('--work-dir',type=Path,required=True);parser.add_argument('--package',type=Path,default=PACKAGE)
    argv=sys.argv[sys.argv.index('--')+1:]if '--'in sys.argv else None;a=parser.parse_args(argv)
    if os.environ.get('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing resource lease required')
    if a.mode=='prepare':prepare(a.work_dir,a.package)
    elif a.mode=='source-export':source_export(a.work_dir)
    else:
        output=a.work_dir/'candidate-verification.json'
        if output.exists():raise FileExistsError('Preserve prior candidate verification')
        write_json(output,verify_stage(a.work_dir/'package'))
    print(json.dumps(dict(mode=a.mode,work=str(a.work_dir.resolve()))))


if __name__=='__main__':main()
