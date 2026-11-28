"""Export reviewed saved identity scene through preserved41 exporter, then add2.

No source authoring or installation. The predecessor exporter still checks and
emits the complete actual body, rig,41 resources and physical move contracts.
Only the additive identity representation, source/metadata and two bindings
are new. All per-frame visual evidence remains in ignored artifacts.
"""
import argparse
import base64
import json
from pathlib import Path
import sys

import bpy

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.achilles import export_signatures as predecessor
from scripts.achilles.identity_layer import (SOURCE, BASELINE83, REVIEW, AUDIT722,
    CLIPS, BINDINGS, ALLOWED_OLD_CHANGES, sha, dictionary_sha, main_asm, check_record, validate_stage)
from scripts.achilles.identity_data import IDENTITY
from scripts.achilles.signature_data import artifact_digest
from scripts.blitz_humanoid.export_animation import export_action

PACKAGE = ROOT/'extra_characters/Achilles'
STUDY = ROOT/'artifacts/achilles/identity-20261128'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--donor',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    source=Path(bpy.data.filepath)
    if sha(source.read_bytes()) != SOURCE:
        raise ValueError('Exact actual visually reviewed saved identity scene required')
    author=json.loads(bpy.context.scene['achilles_identity_authoring'])
    if not author['original_body_props_textures_rest_exact'] or len(author['original_reviewed_animation_bytes']) != 41:
        raise ValueError('Full original41 source/export preservation record required')
    old_manifest=json.loads((PACKAGE/'source-manifest.json').read_text())
    if old_manifest.get('own_quiet_identity'):
        record=old_manifest['quiet_identity']
        original_main=check_record(record)
    else:
        review_path=STUDY/'root-full-identity-visual-review-v1.json'
        audit_path=STUDY/'source-v1/source-packed-audit.json'
        if sha(review_path.read_bytes()) != REVIEW or sha(audit_path.read_bytes()) != AUDIT722:
            raise ValueError('Actual full source/packed review and strict722 required')
        review=json.loads(review_path.read_text())
        audit=json.loads(audit_path.read_text())
        if not review['accepted_for_prospective_matched_native_integration'] or not audit['pass_all'] or audit['quarter_poses'] != 722:
            raise ValueError('Actual review or geometry did not pass')
        baseline=json.loads((STUDY/'source-v1/authoring.json').read_text())['complete_package_RAW_before']
        if dictionary_sha(baseline) != BASELINE83 or len(baseline) != 83:
            raise ValueError('Exact historic83 required')
        original_main=(PACKAGE/'main.asm').read_bytes()
        record=dict(candidate_sha256=SOURCE,original83_RAW=baseline,original83_RAW_sha256=BASELINE83,
            original_main_asm_base64=base64.b64encode(original_main).decode(),
            review_sha256=REVIEW,audit722_sha256=AUDIT722,identity_animation_sha256=CLIPS,
            geometry_summary=dict(quarter_poses=722,actual_source_vertices=6695,maximum_source_native_error=1.5702439051207524,
                source_foot_drift=0.,packed_foot_drift=0.,minimum_floor_delta=0.),
            visual_summary='Root reviewed14 full boards,728RAW+527 decoded frames and6 timedGIFs; packed-v2 only, interrupted-v1 excluded',
            renderer_limitation='Unlit RGBA16 source/native references; darker shield center is recorded. Native lighting/filter/VI/GPU unproved.',
            original_callbacks_and_flags0_preserved=True,quiet_native_event='Own END word0; no new audio/effect/hitbox/reflector commands',
            native_bindings_and_full_matched_build_gameplay_pending=True)
        check_record(record)
    for name,digest in record['original83_RAW'].items():
        if name in ALLOWED_OLD_CHANGES and old_manifest.get('own_quiet_identity'):
            continue
        if sha((PACKAGE/name).read_bytes()) != digest:
            raise ValueError('Predecessor package differs before export: '+name)
    predecessor.main()
    stage=args.output
    manifest=json.loads((stage/'source-manifest.json').read_text())
    files={name:(stage/name).read_bytes() for name in manifest['generated_files']}
    # Existing generator's documented text mode is LF-normalized. Keep the
    # historic package RAW bytes when the only roundtrip change is CRLF/LF.
    # Any other text or binary difference in a protected old file is rejected.
    for name,data in list(files.items()):
        if name in ALLOWED_OLD_CHANGES:
            continue
        original=(PACKAGE/name).read_bytes()
        if sha(data) != record['original83_RAW'][name]:
            if not name.endswith(('.asm','.txt')) or data.replace(b'\r\n',b'\n') != original.replace(b'\r\n',b'\n'):
                raise ValueError('Actual old41 export differs beyond permitted text line endings: '+name)
            files[name]=original
    rig=bpy.data.objects['HumanoidRig']
    for slot,spec in IDENTITY.items():
        action=bpy.data.actions['ACHILLES_'+slot]
        data,report=export_action(json.loads((PACKAGE/'profile.json').read_text()),rig,action,loop=spec['loop'])
        if sha(data) != CLIPS[slot] or dict((m.name,m.frame) for m in action.pose_markers):
            raise ValueError('Actual saved new source Action changed: '+slot)
        files['animations/'+slot+'.bin']=data
        manifest['animations'][slot]=dict(action=action.name,report=report,markers=[])
    bindings=json.loads(files['animation_sources.json'])
    bindings['gameplay']['custom_action_overrides'].update({slot:dict(action='ACHILLES_'+slot,loop=spec['loop'],markers=[],duration_ticks=spec['duration']) for slot,spec in IDENTITY.items()})
    bindings['gameplay']['quiet_identity']='Original120-tick looping guard and finite60-tick salute; inherited ordinary callbacks/flags0, own END events; no game-source animation supplied'
    files['animation_sources.json']=(json.dumps(bindings,indent=2)+'\n').encode()
    files['main.asm']=main_asm(original_main)
    files['AchillesIdentity.asm']=BINDINGS
    manifest.update(schema='achilles-quiet-identity-source-export-v6',own_quiet_identity=True,
        quiet_identity=record,inherited_native_idle_unchanged=False,
        inherited_native_idle_replaced_by_reviewed_original_loop=True,
        generated_files={name:artifact_digest(name,data) for name,data in files.items()})
    files['source-manifest.json']=(json.dumps(manifest,indent=2)+'\n').encode()
    for name,data in files.items():
        path=stage/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
    report=dict(**manifest,files={name:dict(bytes=len(data),sha256=sha(data)) for name,data in files.items()})
    (stage/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    validate_stage(stage,manifest,PACKAGE)
    if sha(source.read_bytes()) != SOURCE:
        raise ValueError('Read-only stage changed approved source')
    print(json.dumps(dict(status='matched_identity43_stage_only',source_sha256=SOURCE,
        clips=43,registered_resources=45,preserved_old_clips=41,model_bytes=len(files['character.bin']),
        native_bindings_and_build_pending=True)))


if __name__=='__main__':
    main()
