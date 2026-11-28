"""Actual27-Action/16-clip reexport and local weapon-fit evidence, no install.

The proven signature exporter rebuilds all retained actor/weapon/vehicle data.
Only the reviewed76-face hurley display is appended. Native integration and its
prospective captured-ROM proof remain separate from this source/geometry job.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import traceback
from collections import Counter

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'scripts/ssb64_model')]
SOURCE = 'd986d54b2b086a4ff002bfa98cd390f89a913fcc9a35367c2d7eaebde05f1e49'
AUTHOR = '209c9a7b2d54e407a5af94add3affba2a35b25e9de2c4e4583592b40e8665cb2'
AUDIT = 'f026ef5a0dec62dd8aa7d1763d5b10787d7077a4ae4ac39c766b8010a2ddac9a'
REVIEW = 'e1577a79c5e3f203ba9ba64170746f2ec302279a0cd7cc523a19e654841d6d1c'
ATTEMPT_OUTPUT = None


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_bytes())


def write(path, value):
    Path(path).write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8',newline='\n')


def main():
    global ATTEMPT_OUTPUT
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Coordinator existing sole outer lease required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--study', type=Path, required=True)
    parser.add_argument('--donor-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    study, donor, output = args.study.resolve(), args.donor_dir.resolve(), args.output.resolve()
    output.mkdir(parents=True,exist_ok=False)
    ATTEMPT_OUTPUT = output
    import bpy
    import numpy as np
    from mathutils import Matrix, Vector
    from scripts.cu_chulainn import inspect_weapon_source as inspect
    from scripts.cu_chulainn import export_signatures as legacy
    from scripts.cu_chulainn.author_hurley_source_v3 import old_assets_only, only_new_prop
    from scripts.cu_chulainn.hurley_prop import append_native
    from scripts.cu_chulainn.hurley_data import STUDY, HURLEY_MESH, INSPECTION_SHA256
    from scripts.cu_chulainn.native_audit import display_triangles
    from scripts.cu_chulainn.audit_hurley_source import worlds
    from scripts.blitz_humanoid.animation import decode_tracks
    from scripts.blitz_humanoid.export_animation import export_action
    from scripts.blitz_humanoid.export_model import collect_triangles
    from scripts.blitz_humanoid.profile import load_profile
    from scripts.cu_chulainn.signature_data import artifact_digest

    author_path, audit_path, review_path = study/'authoring.json', study/'audit-v1/source-native-hurley-audit.json', study/'root-full-visual-review-v1.json'
    author, audit, review = map(read,(author_path,audit_path,review_path))
    source = Path(author['candidate'])
    if (sha(author_path),sha(audit_path),sha(review_path),sha(source)) != (AUTHOR,AUDIT,REVIEW,SOURCE):
        raise ValueError('Exact actually reviewed source27/strict524/full movies required')
    if not author['pass_all'] or not audit['pass_all'] or not review['accepted_to_prepare_native_integration'] or (audit['quarter_rows'],audit['hurt_rows_count'],audit['join_rows']) != (524,5764,8):
        raise ValueError('Complete source/native geometry and actual full-movie acceptance required')
    package = ROOT/'extra_characters/CuChulainn'
    baseline = author['baseline35_RAW']
    if len(baseline) != 35 or any(sha(package/n) != h for n,h in baseline.items()):
        raise ValueError('Original35 physical inputs must remain RAW exact before first source export')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    rig, scene = bpy.data.objects['HumanoidRig'], bpy.context.scene
    expected_actions = {**author['old23_actions'],**author['new4_actions']}
    profile = load_profile(package/'profile.json')
    original_action = rig.animation_data.action.name if rig.animation_data.action else None
    original_frame = (scene.frame_current,scene.frame_subframe)
    original_basis = {b.name:b.matrix_basis.copy() for b in rig.pose.bones}

    def restore():
        rig.animation_data.action = None
        for bone in rig.pose.bones:
            bone.matrix_basis = original_basis[bone.name]
        if original_action is not None:
            action = bpy.data.actions[original_action]
            rig.animation_data.action = action
            rig.animation_data.action_slot = action.slots[0]
        scene.frame_set(original_frame[0],subframe=original_frame[1])
        bpy.context.view_layer.update()

    def source_guard():
        restore()
        if ({a.name:inspect.digest(inspect.action_record(a)) for a in bpy.data.actions} != expected_actions
                or len(expected_actions) != 27 or inspect.digest(old_assets_only(inspect.assets())) != author['old_source_assets_sha256']):
            raise ValueError('All27 saved Actions/original actor/props/rig/material assets must remain exact')

    source_guard()
    legacy_output = output/'retained-source-export'
    argv = sys.argv
    try:
        sys.argv = [str(Path(legacy.__file__)),'--','--donor-dir',str(donor),'--output-dir',str(legacy_output)]
        legacy.main()
    finally:
        sys.argv = argv
    source_guard()
    retained_names = ('main.bin','character.bin','spear.bin',*('animations/'+s+'.bin' for s in author['old12_native_SHA256']))
    for name in retained_names:
        if (legacy_output/name).read_bytes() != (package/name).read_bytes():
            raise ValueError('Actual retained source model/Main/projectile/old12 differs RAW: '+name)
    if artifact_digest('moves_data.asm',(legacy_output/'moves_data.asm').read_bytes()) != artifact_digest('moves_data.asm',(package/'moves_data.asm').read_bytes()):
        raise ValueError('Actual retained source generated B timing/geometry changed')
    files = {n:(package/n).read_bytes() for n in ('main.bin','spear.bin','moves_data.asm','main_reqlist.txt','character_reqlist.txt')}
    files.update({n:(legacy_output/n).read_bytes() for n in retained_names if n.startswith('animations/')})
    reports = {}
    for slot,row in STUDY.items():
        action = bpy.data.actions[row['action']]
        data, detail = export_action(profile,rig,action,loop=False)
        if data != (study/'animations'/(slot+'.bin')).read_bytes():
            raise ValueError('Actual saved-source new native clip changed: '+slot)
        files['animations/'+slot+'.bin'] = data
        reports[slot] = dict(action=action.name,report=detail,markers=[[m.name,m.frame] for m in action.pose_markers])
    with only_new_prop():
        prop_triangles = collect_triangles(profile,rig)
    flat = [[(tuple(round(v) for v in p),tuple(t['color'])) for p in t['vertices']] for t in prop_triangles]
    model, model_report = append_native(profile,(legacy_output/'character.bin').read_bytes(),flat,author['native_prop_model']['reuses_actual_old_hand_empty_display'])
    if model != (study/'character-with-hurley.bin').read_bytes():
        raise ValueError('Actual source reexport must reproduce the reviewed appended76-face native model RAW')
    decoded = display_triangles(model,model_report['display'],head=profile['donor']['character']['table_head'])
    key = lambda t:tuple(sorted((tuple(p),tuple(c)) for p,c in t))
    if Counter(map(key,decoded)) != Counter(map(key,flat)) or len(decoded) != 76:
        raise ValueError('All76 actual source/native prop faces/colors required')
    files['character.bin'] = model

    inspection_path = study.parent/'source-inspection-v1/source-inspection.json'
    if sha(inspection_path) != INSPECTION_SHA256:
        raise ValueError('Actual preserved source Idle basis required')
    idle = {n:Matrix(m) for n,m in read(inspection_path)['source_Idle_samples']['0']['basis'].items()}
    conversion = np.eye(4)
    conversion[:3,:3] = profile['authoring_to_runtime']
    head_faces = author['actual_prop']['head_faces']
    head_indices = sorted({i for f in head_faces for i in bpy.data.objects[HURLEY_MESH].data.polygons[f].vertices})
    head_native = sorted({p for f in head_faces for p,c in flat[f]})
    shaft_native = sorted({p for i,t in enumerate(flat) if i not in head_faces for p,c in t})
    if len(head_indices) != 16 or len(head_native) != 16:
        raise ValueError('Actual16 blade vertex attribution required')
    active_rows = []
    for slot,row in STUDY.items():
        if not slot.startswith('HURLEY'):
            continue
        tracks = decode_tracks(files['animations/'+slot+'.bin'],26)
        for quarter in range(row['markers']['REFLECT_ON']*4,row['markers']['REFLECT_OFF']*4):
            tick = quarter/4
            rig.animation_data.action = None
            for bone in rig.pose.bones:
                bone.matrix_basis = idle[bone.name]
            action = bpy.data.actions[row['action']]
            rig.animation_data.action,rig.animation_data.action_slot = action,action.slots[0]
            scene.frame_set(math.floor(tick),subframe=tick%1)
            bpy.context.view_layer.update()
            obj = bpy.data.objects[HURLEY_MESH].evaluated_get(bpy.context.evaluated_depsgraph_get())
            mesh = obj.to_mesh()
            try:
                source_world = conversion @ np.asarray(obj.matrix_world,float)
                native_inverse = np.linalg.inv(worlds(profile,tracks,tick)[12])
                local = [(native_inverse @ source_world @ np.asarray((*mesh.vertices[i].co,1.),float))[:3].tolist() for i in head_indices]
            finally:
                obj.to_mesh_clear()
            active_rows.append(dict(slot=slot,tick=tick,source_head_in_actual_native_hand_local=local))
    if len(active_rows) != 60:
        raise ValueError('All60 actual active reflector quarters required')
    # Attribute the preserved spear's actual eight iron leaf faces separately
    # from its wood shaft, collars and butt. Do not use a generic tip sphere.
    spear_obj = bpy.data.objects['CuChulainnVisualSpear']
    grip_author = rig.data.bones['hand.R'].head_local+Vector((0,-.018,0))
    spear_heads = legacy.actual_spear_head(spear_obj,grip_author,1.)
    spear_flat = legacy.flat(legacy.owned_triangles(profile,rig,('CuChulainnVisualSpear',)))
    spear_head_native = sorted({p for f in spear_heads for p,c in spear_flat[f]})
    spear_shaft_native = sorted({p for i,t in enumerate(spear_flat) if i not in spear_heads for p,c in t})
    geometry = dict(source_sha256=SOURCE,author_sha256=AUTHOR,strict_audit_sha256=AUDIT,root_full_review_sha256=REVIEW,
        default_actor_size=__import__('struct').unpack_from('>f',files['main.bin'],profile['engine']['attribute_offset'])[0],
        owner_source_joint=12,owner_engine_joint=16,head_faces=head_faces,head_native_points=head_native,
        shaft_and_grip_native_points=shaft_native,actual60_active_source_head_rows=active_rows,
        spear_iron_head_faces=spear_heads,spear_head_native_points=spear_head_native,spear_shaft_native_points=spear_shaft_native,
        all76_native_positions_colors_faces_exact=True,reflector_or_physical_spheres_not_yet_accepted=True,
        native_collider_semantics='Primary gmCollisionTestSphere800EE750: joint-local offset/three ellipsoid radii, projectile hitsize divided by actual world scale; no actor Size baked into descriptor')
    write(output/'weapon-fit-inputs.json',geometry)
    source_guard()
    for name,data in files.items():
        path = output/name
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(data)
    if sha(source) != SOURCE or any(sha(package/n) != h for n,h in baseline.items()):
        raise ValueError('Read-only actual source export changed original35 or reviewed candidate')
    result = dict(pass_all=True,source_saved=False,installed=False,source_sha256=SOURCE,actual_source_Actions=27,actual_native_clips=16,
        all23_old_Actions_and12_BINs_preserved=True,all35_canonical_RAW_unchanged=True,
        all4_new_BINs_and_appended_model_RAW_exact_to_reviewed_V6=True,model=model_report,new_animation_reports=reports,
        helper_sha256=sha(__file__),weapon_fit_inputs_sha256=sha(output/'weapon-fit-inputs.json'),
        retained_source_report_sha256=sha(legacy_output/'report.json'),
        files={n:dict(sha256=sha(output/n),bytes=len(data)) for n,data in files.items()},
        prospective_native_runtime_contact_reflection_display_and_cleanup_pending=True,live_gameplay_verified=False)
    write(output/'source-reexport.json',result)
    print(json.dumps(dict(pass_all=True,source_Actions=27,native_clips=16,model_bytes=len(model),active_head_rows=60,installed=False)))


if __name__ == '__main__':
    try:
        main()
    except BaseException:
        if ATTEMPT_OUTPUT is not None:
            (ATTEMPT_OUTPUT/'exception.txt').write_text(traceback.format_exc(),encoding='utf-8',newline='\n')
        raise
