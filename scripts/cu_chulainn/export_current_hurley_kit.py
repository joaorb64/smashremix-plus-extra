"""Draft canonical-only source27/16 reexport and full matched42 reproduction.

Rebuilds retained actor/props from the actual canonical scene and donor input,
then appends the actual76-face source hurley. No ignored source/model fallback.
No install, source save or native-qualification claim.
"""
import argparse
import os
from pathlib import Path
import shutil
import sys
import traceback

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
ATTEMPT_OUTPUT=None


def main():
    global ATTEMPT_OUTPUT
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--package',type=Path,required=True);p.add_argument('--donor-dir',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);package,donor,out=a.package.resolve(),a.donor_dir.resolve(),a.output.resolve()
    out.mkdir(parents=True,exist_ok=False);ATTEMPT_OUTPUT=out
    import bpy
    from scripts.cu_chulainn import hurley_contract as C,export_signatures as legacy,inspect_weapon_source as inspect
    from scripts.cu_chulainn.author_hurley_source_v3 import old_assets_only,only_new_prop
    from scripts.cu_chulainn.hurley_prop import append_native
    from scripts.cu_chulainn.hurley_data import STUDY
    from scripts.blitz_humanoid.profile import load_profile
    from scripts.blitz_humanoid.export_model import collect_triangles
    from scripts.blitz_humanoid.export_animation import export_action
    from scripts.cu_chulainn.signature_data import artifact_digest
    proof,before=C.guard(package);author,export=C.source_records(proof)
    source=package/'cu_chulainn.blend';bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    rig,scene=bpy.data.objects['HumanoidRig'],bpy.context.scene;profile=load_profile(package/'profile.json')
    original_action=rig.animation_data.action;original_frame=(scene.frame_current,scene.frame_subframe)
    original_basis={b.name:b.matrix_basis.copy()for b in rig.pose.bones}
    actions={**author['old23_actions'],**author['new4_actions']}
    def restore():
        rig.animation_data.action=None
        for b in rig.pose.bones:b.matrix_basis=original_basis[b.name]
        if original_action is not None:rig.animation_data.action=original_action;rig.animation_data.action_slot=original_action.slots[0]
        scene.frame_set(original_frame[0],subframe=original_frame[1]);bpy.context.view_layer.update()
    def guard_source():
        restore()
        if len(bpy.data.actions)!=27 or {x.name:inspect.digest(inspect.action_record(x))for x in bpy.data.actions}!=actions or inspect.digest(old_assets_only(inspect.assets()))!=author['old_source_assets_sha256']:
            raise ValueError('Canonical source lost actual original23/new4 Actions/selected assets')
    guard_source();retained=out/'retained-source-export';saved_argv=sys.argv
    try:
        sys.argv=[str(Path(legacy.__file__)),'--','--donor-dir',str(donor),'--output-dir',str(retained)];legacy.main()
    finally:sys.argv=saved_argv
    guard_source();old=proof['predecessor35_RAW']
    for name in ('main.bin','character.bin','spear.bin',*('animations/'+s+'.bin'for s in author['old12_native_SHA256'])):
        if C.sha(retained/name)!=old[name]:raise ValueError('Canonical source no longer rebuilds the immutable original35 model/Main/projectile/old12: '+name)
    for name in ('moves_data.asm','main_reqlist.txt','character_reqlist.txt'):
        if artifact_digest(name,(retained/name).read_bytes())!=artifact_digest(name,(package/name).read_bytes()):raise ValueError('Canonical retained source dependency/move meaning changed: '+name)
    generated={name:(retained/name).read_bytes()for name in ('main.bin','spear.bin',*('animations/'+s+'.bin'for s in author['old12_native_SHA256']))}
    for slot,row in STUDY.items():
        data,_=export_action(profile,rig,bpy.data.actions[row['action']],loop=False)
        if C.digest(data)!=export['files']['animations/'+slot+'.bin']['sha256']:raise ValueError('Canonical own source/native clip changed: '+slot)
        generated['animations/'+slot+'.bin']=data
    with only_new_prop():triangles=collect_triangles(profile,rig)
    flat=[[(tuple(round(v)for v in p),tuple(t['color']))for p in t['vertices']]for t in triangles]
    model,report=append_native(profile,(retained/'character.bin').read_bytes(),flat,export['model']['reuses_actual_old_hand_empty_display'])
    if model!=(package/'character.bin').read_bytes()or report!=export['model']:raise ValueError('Actual canonical76-face append/native model report changed')
    generated['character.bin']=model;guard_source()
    actual=out/'actual-source-export'
    for name,data in generated.items():
        path=actual/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
        if data!=(package/name).read_bytes():raise ValueError('Canonical source reexport differs from actual matched package: '+name)
    complete=out/'package';shutil.copytree(package,complete)
    for name,data in generated.items():(complete/name).write_bytes(data)
    (complete/'animation_sources.json').write_bytes(C.bindings(proof));(complete/'main.asm').write_bytes(C.main_bytes(proof))
    runtime,events=C.generated_gameplay(proof,model,profile);(complete/'CuHurley.asm').write_bytes(runtime);(complete/'hurley_data.asm').write_bytes(events)
    (complete/'source-manifest.json').write_bytes(C.source_manifest(proof));(complete/'export-manifest.json').write_bytes(C.export_manifest(complete,proof))
    _,after=C.guard(complete)
    if after!=before or C.inventory(package)!=before or C.sha(source)!=C.SOURCE:raise ValueError('Full42 RAW reproduction or read-only source preservation failed')
    result=dict(pass_all=True,installed=False,source_saved=False,canonical_only=True,source_Actions=27,native_clips=16,source_sha256=C.SOURCE,
        actual_source_exports={n:dict(bytes=len(v),sha256=C.digest(v))for n,v in generated.items()},all42_RAW=after,all42_RAW_equal_before=True,
        original23_and_new4_Actions_exact=True,old35_history_not_rebased=True,helper_sha256=C.sha(__file__),new_compiled_qualification_pending=True)
    (out/'source-reexport.json').write_bytes(C.encode(result));print(C.encode(dict(pass_all=True,source_Actions=27,native_clips=16,all42_RAW_exact=True)).decode())


if __name__=='__main__':
    try:main()
    except BaseException:
        if ATTEMPT_OUTPUT is not None:(ATTEMPT_OUTPUT/'exception.txt').write_text(traceback.format_exc(),encoding='utf-8',newline='\n')
        raise
