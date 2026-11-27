"""Source-authoritative TAUNT export for a host-validated reviewed evidence set.

Blender uses its own NumPy and does not import host image/transaction tools.
The explicit source argument is authoritative; historical candidate paths in
provenance are never opened, making a canonical-only repeat portable.
"""
import argparse,hashlib,json,os,sys
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.export_model import export_model
from scripts.humanoid.neutral_special import append_bullet_dependency
from scripts.drmundo.dash_data import native_clip as dash_clip
from scripts.drmundo.air_data import SLOTS as AIR_SLOTS
from scripts.drmundo.air_layout import native_clip as air_clip
from scripts.drmundo.source_contract import snapshot
from scripts.drmundo.author_taunt import fingerprints
from scripts.drmundo.taunt_data import ACTION,DURATION


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--evidence',type=Path,required=True);p.add_argument('--evidence-sha256',required=True);p.add_argument('--profile',type=Path,required=True);p.add_argument('--package',type=Path,required=True);p.add_argument('--donor',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);source=a.source.resolve();out=a.output_dir.resolve()
    if out.exists():raise FileExistsError('Preserve every source-authoritative body export')
    if sha(a.evidence)!=a.evidence_sha256:raise ValueError('Host-validated exact reviewed proof required')
    evidence=json.loads(a.evidence.read_text(encoding='utf-8'));author=json.loads(evidence['subjects']['authoring']);audit=json.loads(evidence['subjects']['geometry']);before=sha(source)
    if before!=author['candidate_sha256']or before!=audit['source_sha256']or not audit['pass_all']or audit['quarter_count']!=241 or audit['hurtbox_rows']!=2651 or audit['actual_native_faces']!=5295 or audit['actual_held_cleaver_faces']!=104 or sha(a.profile)!=author['profile_sha256']:raise ValueError('Exact reviewed saved source/profile/complete geometry required')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];actual=snapshot();ids=fingerprints(actual)
    if len(actual['actions'])!=55 or actual['actions'][ACTION]!=author['new_action_curves']:raise ValueError('Exact55 source Actions/new taunt curves required')
    for kind,names in author['saved_original54_fingerprints'].items():
        if any(ids[kind].get(n)!=h for n,h in names.items()):raise ValueError('Original54 source/art/rig/pixels record changed: '+kind)
    if author['old54_markers']!={n:[[m.name,m.frame]for m in bpy.data.actions[n].pose_markers]for n in author['old54_markers']}:raise ValueError('Original54 source markers changed')
    if [[m.name,m.frame]for m in bpy.data.actions[ACTION].pose_markers]!=[[n,t]for n,t in author['markers'].items()]:raise ValueError('Reviewed new source markers changed')
    saved_author=json.loads(scene['drmundo_taunt_authoring'])
    if any(author.get(k)!=v for k,v in saved_author.items()):raise ValueError('Saved scene taunt authoring metadata changed')
    profile=load_profile(a.profile);old=evidence['qualified250_manifest'];bindings=json.loads(evidence['qualified250_bindings']['animation_sources.json'])['bindings']
    if len(bindings)!=53:raise ValueError('Exactly53 prior source Actions must reexport')
    integration=json.loads((a.package/'classic-integration.json').read_text(encoding='utf-8'));air_reference=integration['air_motion_overlay']['reviewed_evidence']['reference']
    main,model,model_report=export_model(profile,rig,(a.donor/'main.bin').read_bytes(),(a.donor/'character.bin').read_bytes())
    main,requests,residency=append_bullet_dependency(profile,main)
    if model_report['triangles']!=5295 or hashlib.sha256(model).hexdigest()!=author['model_sha256'] or model!=(a.package/'character.bin').read_bytes() or hashlib.sha256(main).hexdigest()!=integration['base_export_main_sha256']:
        raise ValueError('Actual selected5295 model/base native Main reexport changed')
    old_native={}
    for slot,row in bindings.items():
        payload,unused=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
        if slot=='DASH_ATTACK':
            d=old['dash_authoring'];payload=dash_clip(payload,bytes.fromhex(d['original_root_script_hex']),d['native_reference'])
        elif slot in AIR_SLOTS:payload=air_clip(slot,payload,air_reference)
        if hashlib.sha256(payload).hexdigest()!=author['old53_native_reexports'][slot] or payload!=(a.package/'animations'/f'{slot}.bin').read_bytes():
            raise ValueError('Actual preserved editable Action/native reexport changed: '+slot)
        old_native[slot]=payload
    data,report=export_action(profile,rig,bpy.data.actions[ACTION],loop=False)
    if report['duration_ticks']!=DURATION or report['loop']or report['pointer_count']!=26 or hashlib.sha256(data).hexdigest()!=author['native_animation_sha256']or len(data)!=author['native_animation_bytes']:raise ValueError('Actual editable source export differs from reviewed native body')
    if sha(source)!=before:raise ValueError('Read-only body exporter changed saved source')
    out.mkdir(parents=True);(out/'animations').mkdir();path=out/'TAUNT.bin';path.write_bytes(data)
    (out/'character.bin').write_bytes(model);(out/'main-before-classic.bin').write_bytes(main)
    for slot,payload in old_native.items():(out/'animations'/f'{slot}.bin').write_bytes(payload)
    result=dict(pass_all=True,source_sha256=before,reviewed_evidence_sha256=sha(a.evidence),profile_sha256=sha(a.profile),actual_source_Action=ACTION,actual_source_Action_exported=True,export=report,output_sha256=sha(path),output_bytes=len(data),all54_old_source_records_exact=True,actual5295_model_reexport_RAW_exact=True,actual53_old_native_reexports={s:hashlib.sha256(v).hexdigest() for s,v in old_native.items()},actual_base_Main_reexport_sha256=sha(out/'main-before-classic.bin'),historical_ignored_source_paths_opened=False,scene_saved=False)
    (out/'source-export.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result))


if __name__=='__main__':main()
