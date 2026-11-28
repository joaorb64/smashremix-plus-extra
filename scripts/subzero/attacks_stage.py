"""Portable39file A ledger with exact30file original-source/runtime baseline."""
import json
from pathlib import Path
import shutil
from scripts.subzero.attack_data import ATTACKS,artifact_digest,bindings,move_data

CHANGED={'subzero.blend','animation_sources.json','main.asm','export-manifest.json'}
ADDED={'attacks_data.asm','SubZeroAttacks.asm',*('animations/'+s+'.bin'for s in ATTACKS)}


def digest(path):
    import hashlib
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def binding_reference(package,author):
    current=json.loads((package/'export-manifest.json').read_text())
    reference=current['attack_binding_reference']if current.get('own_attacks')else{n:(package/n).read_text()for n in ('main.asm','animation_sources.json')}
    for name,text in reference.items():
        if artifact_digest(name,text.encode())!=author['baseline30_files'][name]:raise ValueError('Original A source-binding reference differs: '+name)
    if set(reference)!={'main.asm','animation_sources.json'}:raise ValueError('Incomplete A binding reference')
    return reference


def expected_main(reference):
    text=reference['main.asm'];needle='include "./SubZeroSpecials.asm"'
    if text.count(needle)!=1:raise ValueError('Original accepted specials include differs')
    return text.replace(needle,needle+'\ninclude "./SubZeroAttacks.asm"')


def expected_bindings(reference):
    value=json.loads(reference['animation_sources.json']);value.update({s:dict(action='SUBZERO_'+s,loop=False)for s in ATTACKS})
    value['_status']='Nine prior owned clips/specials preserved; original finite physical punches/roundhouse heights/uppercut/sweep; native common callbacks, live acceptance pending.'
    return value


def finalize(stage,package):
    report=json.loads((stage/'report.json').read_text());manifest=json.loads((stage/'export-manifest.json').read_text());author=manifest['attack_authoring'];baseline=author['baseline30_files']
    if len(baseline)!=30:raise ValueError('Expected complete30file baseline')
    reference=binding_reference(package,author)
    for name,expected in baseline.items():
        if name in CHANGED:continue
        current=package/name
        if artifact_digest(name,current.read_bytes())!=expected:raise ValueError('Old package/code identity changed: '+name)
        destination=stage/name;destination.parent.mkdir(parents=True,exist_ok=True)
        if destination.exists():
            if artifact_digest(name,destination.read_bytes())!=expected:raise ValueError('A export changed old asset/runtime: '+name)
        else:shutil.copyfile(current,destination)
    (stage/'main.asm').write_text(expected_main(reference));(stage/'animation_sources.json').write_text(json.dumps(expected_bindings(reference),indent=2)+'\n')
    names=set(baseline)|ADDED
    if len(names)!=39:raise ValueError('A output inventory differs')
    manifest.update(schema='subzero-full-original-attacks-source-v1',attack_binding_reference=reference,original30_preserved_except_declared_source_and_bindings=True,declared_original30_changes=sorted(CHANGED))
    manifest['files']={n:dict(bytes=(stage/n).stat().st_size,sha256=digest(stage/n))for n in sorted(names)if n!='export-manifest.json'}
    (stage/'export-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    full_model=report['model'];report=dict(manifest,model=full_model);report['files']={n:dict(bytes=(stage/n).stat().st_size,sha256=digest(stage/n))for n in sorted(names)}
    (stage/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    if not report.get('own_combat'):guard(stage,report)
    return report


def guard(stage,report):
    ui_history = None
    if report.get('own_source_head_UI'):
        from scripts.subzero.head_ui_subject import historical87_view
        ui_history = historical87_view(stage, report)
        report = ui_history['report']

    air_proof = None
    if report.get('own_air_motions'):
        from scripts.subzero.air_stage import outer_guard
        air_proof, prior72 = outer_guard(stage, None if ui_history is not None else report)
    author=report['attack_authoring'];baseline=author['baseline30_files'];reference=report['attack_binding_reference']
    if len(baseline)!=30 or len(author['original_native_clips'])!=9 or len(author['original_pose_markers'])!=9:raise ValueError('Original complete30file/nineAction/nineclip baseline differs')
    for name,expected in baseline.items():
        if ui_history is not None and name in ('portrait.png', 'stock_icon_0.png'):
            from scripts.subzero.head_ui_subject import historical_UI_record
            if historical_UI_record(ui_history, name)['sha256'] != expected:raise ValueError('Exact historical87 UI baseline differs: '+name)
        elif name not in CHANGED and artifact_digest(name,(stage/name).read_bytes())!=expected:raise ValueError('Protected original source/runtime differs: '+name)
    for name,text in reference.items():
        if artifact_digest(name,text.encode())!=baseline[name]:raise ValueError('Original source binding identity differs: '+name)
    if report.get('own_combat'):
        from scripts.subzero.combat_stage import expected_main as full_main,expected_bindings as full_bindings
        main=full_main(report['combat_binding_reference']);sources=full_bindings(report['combat_binding_reference'])
    else:main=expected_main(reference);sources=expected_bindings(reference)
    if report.get('own_grabs'):
        from scripts.subzero.grabs_stage import expected_main as full_main,expected_bindings as full_bindings
        main=full_main(report['grab_binding_reference']);sources=full_bindings(report['grab_binding_reference'])
    if report.get('own_dash'):
        from scripts.subzero.dash_moves import expected_main as full_main,expected_bindings as full_bindings
        main=full_main(report['dash_binding_reference']);sources=full_bindings(report['dash_binding_reference'])
    if report.get('own_motions'):
        from scripts.subzero.motion_moves import expected_main as full_main,expected_bindings as full_bindings
        main=full_main(report['motion_binding_reference']);sources=full_bindings(report['motion_binding_reference'],report['motion_authoring'])
    if air_proof is not None:
        from scripts.subzero.air_moves import expected_main as air_main, expected_bindings as air_bindings
        main = air_main(air_proof['previous_binding_reference'])
        sources = air_bindings(air_proof['previous_binding_reference'], report['air_authoring'])
    actual_main = (stage / 'main.asm').read_text(encoding='utf-8')
    actual_sources = json.loads((stage / 'animation_sources.json').read_text(encoding='utf-8'))
    if report.get('own_taunt'):
        from scripts.subzero.taunt_stage import previous_bytes
        actual_main = previous_bytes(stage, 'main.asm').decode('utf-8')
        actual_sources = json.loads(previous_bytes(stage, 'animation_sources.json'))
    if actual_main != main or actual_sources != sources:raise ValueError('Unexpected A source binding overlay')
    for name,data in [('SubZeroAttacks.asm',bindings()),('attacks_data.asm',move_data(report['animations'],report['attack_geometry']))]:
        if artifact_digest(name,(stage/name).read_bytes())!=artifact_digest(name,data):raise ValueError('Generated A bindings/contact data differ: '+name)
    for slot,row in author['actions'].items():
        if digest(stage/'animations'/(slot+'.bin'))!=row['sha256']:raise ValueError('Saved A native clip differs: '+slot)
    geometry=report['attack_geometry']
    if geometry['actual_native_faces']!=741 or geometry['maximum_contact_outside_native']>0 or geometry['maximum_support_sole_delta_native']>2 or geometry['minimum_body_floor_delta_native']< -2 or geometry['maximum_direct_source_native_vertex_delta_native']>2:raise ValueError('Strict actual A geometry/source proof fails')
    names=set(baseline)|ADDED
    if report.get('own_combat'):
        from scripts.subzero.combat_stage import ADDED as COMBAT_ADDED
        names|=COMBAT_ADDED
    if report.get('own_grabs'):
        from scripts.subzero.grabs_stage import ADDED as GRAB_ADDED
        names|=GRAB_ADDED
    if report.get('own_dash'):
        from scripts.subzero.dash_stage import ADDED as DASH_ADDED
        names|=DASH_ADDED
    if report.get('own_motions'):
        from scripts.subzero.motion_stage import ADDED as MOTION_ADDED
        names|=MOTION_ADDED
    if air_proof is not None:
        from scripts.subzero.air_stage import ADDED as AIR_ADDED
        names |= AIR_ADDED
    if report.get('own_taunt'):
        from scripts.subzero.taunt_stage import ADDED as TAUNT_ADDED
        names |= TAUNT_ADDED
    if set(report['files'])!=names:raise ValueError('Incomplete full A/combat source ledger')
    manifest= ui_history['manifest'] if ui_history is not None else json.loads((stage/'export-manifest.json').read_text())
    if {k:v for k,v in report.items()if k not in ('model','files')}!={k:v for k,v in manifest.items()if k not in ('model','files')}:raise ValueError('A report/installed metadata differ')
    if {n:r for n,r in report['files'].items()if n!='export-manifest.json'}!=manifest['files']:raise ValueError('A manifest/report file ledger differs')
    if {k:v for k,v in report['model'].items()if k!='packed_triangles'}!=manifest['model']:raise ValueError('A report/model identity differs')
