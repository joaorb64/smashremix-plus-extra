"""Supported owned69 source replay; only output-local native reference input."""
import argparse,ast,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman import owned_run69_v1 as O
def main():
    p=argparse.ArgumentParser(allow_abbrev=False)
    for n in('source-package','reference','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);checked=O.guard(a.source_package);files=checked['files'];profile=checked['profile'];out=O.safe(a.output);O.need(not out.exists(),'Fresh owned69 extraction output')
    import bpy,numpy as np
    from mathutils import Matrix,Vector
    from blend_gamespace import _GameSpace,sample_action
    from scripts.bomberman.compatibility import linear_animation
    from scripts.bomberman import run69_source_math_v1 as M
    import model_files as MF
    O.need('Blender Foundation'in np.__file__ and np.__version__=='2.3.4'and str(ROOT/'.venv/Lib/site-packages')not in sys.path,'Use only locked Blender numerical ABI')
    source=O.safe(a.source_package);ref=O.safe(a.reference);O.need(O.sha((ref/'model.gltf').read_bytes())==profile['reference_gltf_SHA256'],'Actual fresh reference differs from source69 authority')
    # Same six source helpers; avoid importing the legacy top-level venv path.
    helper=ROOT/'scripts/bomberman/author_playtest_feedback_v2.py';names=('plain','digest','record','assets','restore_control','rotate_world');nodes=[n for n in ast.parse(helper.read_bytes()).body if isinstance(n,ast.FunctionDef)and n.name in names];O.need(tuple(n.name for n in nodes)==names,'Exact six established source helper definitions')
    ns=dict(bpy=bpy,Matrix=Matrix,Vector=Vector,A=Matrix(((1,0,0),(0,0,-1),(0,1,0))),sha=O.sha,json=json);exec(compile(ast.Module(body=nodes,type_ignores=[]),str(helper)+'::<six unchanged helpers only>', 'exec'),ns)
    bpy.ops.wm.open_mainfile(filepath=str(source/O.SCENE),load_ui=False);gs=_GameSpace.make(ref);O.need(gs is not None and gs.arm.name=='fighter'and len(bpy.data.actions)==69,'Actual69 source/rig only')
    control=json.loads(files[profile['parent_control_profile']])['complete_original_control_context'];ns['restore_control'](gs,control)
    evaluation_before={n:M.evaluation_record(bpy.data.actions[n])for n in profile['complete69_Action_record_SHA256']}
    def identity():
        O.need({n:ns['digest'](ns['record'](bpy.data.actions[n]))for n in profile['complete69_Action_record_SHA256']}==profile['complete69_Action_record_SHA256'],'Every original68/new69 full record differs')
        O.need(ns['digest'](ns['assets'](gs.arm))==profile['asset_sha256'],'Original selected rig/meshes/UV/packed assets differ')
        O.need(O.sha(O.canonical(M.evaluation_record(bpy.data.actions[O.ACTION])))==profile['new_Action_evaluation_SHA256'],'New69 published evaluation state differs')
    identity();f=MF.load(source/'main.bin',source/'character.bin',0x420,0,8,{})
    quality=M.verify_stream(gs,f,profile,ns,linear_animation,O);ns['restore_control'](gs,control);identity()
    out.mkdir(parents=True);(out/'animations').mkdir();rows=[];original=_GameSpace.sample;probe={}
    try:
        for s in O.OLD12:
            meta=profile['clips'][s];n,v,_=sample_action(gs,bpy.data.actions[meta['action']]);raw=linear_animation(f,1,v,meta['loop']);O.need(n==meta['frames']and O.sha(raw)==meta['sha256']==O.sha(files[f'animations/{s}.bin']),'Unchanged current feedback packet failed normal replay: '+s);(out/'animations'/f'{s}.bin').write_bytes(raw);rows.append(dict(slot=s,frames=n,SHA256=O.sha(raw)))
        _GameSpace.sample=M.source_sampler(original,probe);n,v,_=sample_action(gs,bpy.data.actions[O.ACTION]);raw=linear_animation(f,1,v,True);O.need(n==33 and raw==files['animations/RUN.bin'],'Fresh owned RUN69 packet differs');(out/'animations/RUN.bin').write_bytes(raw);rows.append(dict(slot='RUN',frames=33,SHA256=O.sha(raw)))
        ns['restore_control'](gs,control);identity();O.need({n:M.evaluation_record(bpy.data.actions[n])for n in evaluation_before}==evaluation_before,'Every69 published curve evaluation state must remain exact during replay');O.need(O.source_files(source)==files,'Owned69 source changed')
        report=dict(schema='bomberman-owned69-saved-source13-replay-v1',passed=True,source_scene_SHA=O.SCENE_SHA,complete69_records_exact=True,all69_evaluation_before_after_exact=True,all_assets_exact=True,source_quality=quality,actual_fresh_clips=13,clips=rows,no_historical_artifact_input=True,no_scene_save=True,no_physics_serializer_or_scalar_replacement=True)
        (out/'replay.json').write_bytes(O.encoded(report))
    finally:_GameSpace.sample=original
if __name__=='__main__':main()
