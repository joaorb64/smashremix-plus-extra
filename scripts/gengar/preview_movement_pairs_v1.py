"""Read-only saved Gengar Action OR packed-pose preview on the same original mesh.

Thin adapter over the existing protected CPU renderer. Separate invocations use
the same explicit frame-pose/camera; no library generation or source save.
"""
import argparse
import ast
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import bpy

ROOT=Path(__file__).absolute().parents[2];sys.path.insert(0,str(ROOT))
PACKAGE=ROOT/'extra_characters/Gengar'
BASE=ROOT/'scripts/preview_gengar_ghost_animations.py'
BASE_SHA='8c1e6ba44e3c0ff0ac2001ecc0fca51fc01641ba54372a1cc919cfceb963c367'


def need(ok,message):
    if not ok:raise ValueError(message)


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def inventory(package):
    result={}
    for path in sorted(package.rglob('*')):
        need(not path.is_symlink() and not getattr(path.lstat(),'st_file_attributes',0)&0x400,'Reparse source input refused')
        if path.is_file():result[path.relative_to(package).as_posix()]=sha(path)
        need(len(result)<=1024,'Current matched source inventory exceeds declared bound')
    return result


class Adapt(ast.NodeTransformer):
    def __init__(self):self.hits=dict(set_pose=0,camera=0,view_choices=0,front_direction=0)
    def visit_FunctionDef(self,n):
        if n.name=='set_pose':
            n.name='_decoded_set_pose';self.hits['set_pose']+=1
            dispatch=ast.parse('def set_pose(rig,world,context="preview",local=None,values=None):\n    return _apply_pose(_decoded_set_pose,rig,world,context,local,values)').body[0]
            return [n,dispatch]
        if n.name=='frame_camera':
            n=self.generic_visit(n);n.name='_native_frame_camera';self.hits['camera']+=1
            dispatch=ast.parse('def frame_camera(model,camera,light,view="three-quarter"):\n    return _fixed_camera(_native_frame_camera,model,camera,light,view)').body[0]
            return [n,dispatch]
        return self.generic_visit(n)
    def visit_Tuple(self,n):
        if [v.value for v in n.elts if isinstance(v,ast.Constant)]==['three-quarter','side'] and len(n.elts)==2:
            n.elts.insert(0,ast.Constant('front'));self.hits['view_choices']+=1
        return self.generic_visit(n)
    def visit_Assign(self,n):
        if isinstance(n.targets[0],ast.Name) and n.targets[0].id=='direction':
            expected=ast.parse("direction=(2.3,.2,.25) if view=='side' else (.72,.25,2.3)").body[0]
            if ast.dump(n)==ast.dump(expected):
                self.hits['front_direction']+=1
                return ast.parse("direction={'front':(0.,0.,2.3),'side':(2.3,0.,0.),'three-quarter':(.72,.25,2.3)}[view]").body[0]
        return self.generic_visit(n)


def main():
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing coordinator shared heavy-resource lease required')
    args0=sys.argv[sys.argv.index('--')+1:]
    p=argparse.ArgumentParser(add_help=False,allow_abbrev=False)
    p.add_argument('--pose-mode',choices=('saved-source','decoded'),required=True)
    selected,rest=p.parse_known_args(args0)
    need(not any(v in rest for v in ('--library','--no-render')),'Read-only preview cannot generate a library')
    q=argparse.ArgumentParser(add_help=False,allow_abbrev=False);q.add_argument('--output-dir',type=Path,required=True)
    q.add_argument('--frame-pose',default='HOVER_IDLE:0')
    output,_=q.parse_known_args(rest);out=output.output_dir.absolute()
    if '--frame-pose' not in rest:rest.extend(['--frame-pose',output.frame_pose])
    need(not out.exists() and out.is_relative_to(ROOT/'artifacts'),'Fresh ignored preview output required')
    metadata=json.loads((PACKAGE/'animation-actions.json').read_bytes());book=json.loads((PACKAGE/'ghost-pose-book.json').read_bytes())
    source=Path(bpy.data.filepath).absolute()
    need(source==(PACKAGE/metadata['derivative_scene']).absolute() and sha(source)==metadata['blender_library_sha256'],
         'Open the exact saved editable ghost Action library')
    need(sha(BASE)==BASE_SHA,'Protected existing renderer differs')
    watched=[source,BASE,Path(__file__).absolute(),PACKAGE/'animation-actions.json',PACKAGE/'ghost-pose-book.json',
             PACKAGE/'main.bin',PACKAGE/'character.bin',PACKAGE/'presentation.bin']
    watched.extend(ROOT/n for n in ('scripts/gengar_figatree_runtime.py','scripts/gengar_runtime_layout.py',
        'scripts/gengar_action_contract.py','scripts/gengar_model_contract.py','scripts/gengar_transform_contract.py',
        'scripts/ssb64_model/model_files.py','scripts/ssb64_model/figatree.py','src/InputDelay.asm','smashremix/src/InputDelay.asm'))
    before={str(v):sha(v) for v in watched};package_before=inventory(PACKAGE);samples={};checked=set()
    def apply(decoded,rig,world,context,local,values):
        if selected.pose_mode=='decoded':return decoded(rig,world,context,local,values)
        stem,frame=context.rsplit(':',1);frame=int(frame);name=metadata['blender_actions'][stem]
        action=bpy.data.actions.get(name);need(action is not None,'Saved source Action missing: '+name)
        if name not in checked:
            need(action.get('binary_sha256')==book['clips'][stem]['sha256']==sha(PACKAGE/f'animations/{stem}.bin'),
                 'Saved Action/actual current binary identity differs: '+stem)
            curves=[c for layer in action.layers for strip in layer.strips for bag in strip.channelbags for c in bag.fcurves]
            actual={(c.data_path,c.array_index) for c in curves};expected=set()
            for bone in rig.pose.bones:
                need(bone.rotation_mode=='QUATERNION','Saved library rotation mode differs: '+bone.name)
                for channel,size in (('rotation_quaternion',4),('location',3),('scale',3)):
                    expected.update((bone.path_from_id(channel),i) for i in range(size))
            need(len(rig.pose.bones)==32 and len(action.slots)==1 and actual==expected and len(curves)==len(expected),
                 'Complete saved32-joint Action channels required')
            checked.add(name)
        rig.animation_data.action=None;rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
        bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
        bones={int(b.name[1:3]):b for b in rig.pose.bones}
        residual,joint,row,col=max((abs(b.matrix[r][c]-world[j][r][c]),j,r,c)
                                  for j,b in bones.items() for r in range(4) for c in range(4))
        need(math.isfinite(residual),'Nonfinite actual saved-source pose')
        samples[context]=dict(actual_saved_Action=name,all_native32_channels_evaluated=True,
            source_to_decoded_joint_matrix_max=residual,worst_matrix=dict(joint=joint,row=row,column=col),
            numeric_difference_is_observation_not_acceptance=True)
        return bones
    def fixed_camera(frame_camera,model,camera,light,view):
        # Both modes use the SAME decoded framing pose. Only the camera is
        # derived here; the original main immediately restores its actual pose.
        stem,frame=output.frame_pose.rsplit(':',1);entry=book['clips'][stem]
        native=ns['simulate']((PACKAGE/f'animations/{stem}.bin').read_bytes(),ns['CHARACTER'].read_bytes(),int(frame),entry['flags'])
        rig=bpy.data.objects['GengarRuntimeRig'];rig.animation_data.action=None
        ns['_decoded_set_pose'](rig,native['world'],output.frame_pose,native['local'],native['values'])
        frame_camera(model,camera,light,view)
    adapter=Adapt();tree=adapter.visit(ast.parse(BASE.read_bytes()));need(adapter.hits==dict(set_pose=1,camera=1,view_choices=1,front_direction=1),'Exact narrow renderer adapter shape differs')
    ns=dict(__name__='_gengar_current_saved_and_decoded_preview_v1',__file__=str(BASE),_apply_pose=apply,_fixed_camera=fixed_camera)
    exec(compile(ast.fix_missing_locations(tree),str(BASE)+'::<read-only-source-mode-and-front-view>','exec'),ns)
    sys.argv=[sys.argv[0],'--',*rest];failure=None
    try:ns['main']()
    except BaseException as e:failure=e
    checks=dict(inputs_exact=all(sha(Path(n))==h for n,h in before.items()),whole_matched_package_exact=inventory(PACKAGE)==package_before)
    out.mkdir(parents=True,exist_ok=True)
    context=dict(schema='gengar-current-saved-source-or-decoded-preview-context-v1',
        passed=failure is None and all(checks.values()),pose_mode=selected.pose_mode,source_saved=False,
        inputs=before,whole_package_before=package_before,protections=checks,
        original_renderer_AST_changes=adapter.hits,native_GPU_or_gameplay_accepted=False)
    if failure is not None:context['error']=dict(type=type(failure).__name__,message=str(failure))
    (out/'paired-mode-context.json').write_text(json.dumps(context,indent=2)+'\n',encoding='utf-8')
    if failure is not None:raise failure
    need(all(checks.values()),'Protected source/renderer input changed')
    path=out/'preview-manifest.json';rows=json.loads(path.read_bytes())
    for row in rows:
        context=f"{row['stem']}:{row['frame']}"
        row.update(pose_mode=selected.pose_mode,exact_binary_pose=selected.pose_mode=='decoded',
            actual_saved_Action=samples.get(context,{}).get('actual_saved_Action'),
            source_pose_comparison=samples.get(context),adapter_SHA256=before[str(Path(__file__).absolute())],
            common_decoded_camera_frame=output.frame_pose,
            actual_camera_direction={'front':[0,0,2.3],'side':[2.3,0,0],'three-quarter':[.72,.25,2.3]}[row['view']],
            space='Original source rigid mesh/common-model coordinates; actual TopN/facing/floor/GPU not rendered')
    path.write_text(json.dumps(rows,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=True,frames=len(rows),pose_mode=selected.pose_mode,manifest_sha256=sha(path))))


if __name__=='__main__':main()
