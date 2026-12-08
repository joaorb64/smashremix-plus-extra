"""Fresh private matched no-vehicle entry; current public97 is regenerated first.

First export uses the actual saved source62 study. Repeat uses only the owned
source62 scene/profile and all unchanged public97 source roles in its package.
Run under the coordinator's existing sole heavy lease, inside locked Blender.
"""
import argparse
import copy
import json
import os
from pathlib import Path
import shutil
import sys
import traceback
import bpy
from mathutils import Matrix

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.subzero import entry_low_ready_private_contract_v1 as Q
from scripts.subzero import export_run_articulated_public_v1 as E
from scripts.subzero import entrance_low_ready_visual_v1 as V
from scripts.subzero.source_contract import snapshot,compare
from scripts.subzero.author_run_articulated_study_v2 import context_record
from scripts.blitz_humanoid.profile import load_profile
C,P=Q.C,Q.P


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':
        raise RuntimeError('Coordinator existing sole heavy lease only')
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('package','donor-dir','output-dir'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--study-dir',type=Path)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    package,donor,out=(p.resolve()for p in (args.package,args.donor_dir,args.output_dir))
    roots=[package,donor,*([args.study_dir.parent.resolve()]if args.study_dir else [])]
    # C.safe rejects symlink/junction ancestors even for existing read roots.
    for path in (package/'profile.json',donor/'main.bin',donor/'character.bin'):
        C.safe(path.parent,path.name)
    if (out.exists() or not out.is_relative_to(ROOT/'artifacts/subzero')
            or any(out.is_relative_to(p)or p.is_relative_to(out)for p in roots)):
        raise ValueError('Fresh private output must be disjoint from all read roots')
    # Validate every existing output ancestor before creating anything.
    for parent in (out,*out.parents):
        if parent.exists():
            info=parent.lstat()
            if parent.is_symlink()or getattr(info,'st_file_attributes',0)&0x400:
                raise ValueError('No output reparse/junction ancestry')
    before=C.inventory(package)
    protected={str(p.resolve()):C.sha(p)for p in (
        Path(__file__),Path(Q.__file__),Path(E.__file__),Path(P.__file__),Path(C.__file__),
        Path(V.__file__),donor/'main.bin',donor/'character.bin')}
    context=None;profile=None;source=None;failure=None
    report=dict(schema='subzero-entry-low-ready-private-matched-export-v1',passed=False,
        package_input=str(package),output=str(out),
        new_compiled_File_native_chain_allocation_GPU_public_or_install_accepted=False)
    out.mkdir(parents=True,exist_ok=False)
    try:
        if (package/Q.PROFILE).exists():
            if args.study_dir is not None:raise ValueError('Owned private repeat forbids external study override')
            view=Q.guard(package);profile=copy.deepcopy(view['profile'])
            source=C.safe(package,Q.SCENE)
            public_input=out/'owned-public97-projection'
            Q.project_public97(package,public_input,profile)
            mode='owned-source62-private-repeat'
        else:
            view=P.guard(package)
            if view['RAW']['export-manifest.json']!=Q.PUBLIC97_MANIFEST or args.study_dir is None:
                raise ValueError('First private export needs actual installed97 and actual source62 study')
            study=args.study_dir.resolve()
            context=V.verify(package,study,study/'audit-v1/source-native-entrance-audit.json')
            source=context['source'];base=study.parent
            evidence_paths={base/'complete-source-packed-root-review-v1.json':Q.VISUAL,
                study/'authoring.json':Q.AUTHOR,
                study/'audit-v1/source-native-entrance-audit.json':Q.AUDIT,
                base/'native-float32-cold-v2.json':Q.FLOAT32_CONTROL}
            for path,h in evidence_paths.items():
                if C.sha(path)!=h:raise ValueError('Actual completed source/visual/control authority differs')
                protected[str(path)]=h
            visual=(base/'complete-source-packed-root-review-v1.json').read_bytes().decode('utf-8')
            profile=dict(schema=Q.SCHEMA,scene=Q.SCENE,source62_sha256=Q.SOURCE62,
                predecessor97_RAW=view['RAW'],
                predecessor_metadata_RAW={n:C.safe(package,n).read_bytes().decode('utf-8')for n in sorted(Q.OVERLAYS)},
                source_authorities=dict(authoring_sha256=Q.AUTHOR,audit_sha256=Q.AUDIT,
                    visual_review_RAW=visual,visual_review_sha256=Q.VISUAL,
                    historical_Float32_transport_control_sha256=Q.FLOAT32_CONTROL,new_native_acceptance=False),
                entry_native_reports={},entry_markers={},
                proposal=dict(native_flags=1,entry_script=0x8013DD68,ordinary_body_joints=25,
                    source_actions=62,preserved_original_actions=60,
                    native_entry_yaw='common initializer LR0; Wait restores saved facing',
                    native_chain_allocation_compiled_File_GPU_or_public_accepted=False))
            public_input=package;mode='first-actual-source62-study'
        if C.sha(source)!=Q.SOURCE62:raise ValueError('Actual accepted source62 scene required')
        protected[str(source)]=Q.SOURCE62
        # Unchanged public producer performs its entire original97 source/model/
        # old59+currentRUN comparison. No ignored export stage is a producer input.
        baseline=out/'public97-regenerated';old_argv=sys.argv[:]
        try:
            sys.argv=[old_argv[0],'--','--package',str(public_input),'--donor-dir',str(donor),
                '--output-dir',str(baseline),'--report',str(out/'public97-export.json')]
            E.main()
        finally:sys.argv[:]=old_argv
        public=P.guard(baseline)
        if public['RAW']!=profile['predecessor97_RAW']:
            raise ValueError('Fresh complete original97 RAW comparison failed')
        layout=load_profile(C.safe(baseline,'profile.json'))
        run_profile=public['profile'];old=public['historical95_manifest']
        original_bindings=json.loads(run_profile['historical_bindings_RAW'])
        original_bindings={s:r for s,r in original_bindings.items()if isinstance(r,dict)and'action'in r}

        def open_source(path):
            bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
            scene,rig=bpy.context.scene,bpy.data.objects['HumanoidRig']
            rig.animation_data.action=None
            for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
            idle=bpy.data.actions[original_bindings['IDLE']['action']]
            rig.animation_data.action=idle;rig.animation_data.action_slot=idle.slots[0]
            scene.frame_set(0);bpy.context.view_layer.update()
            return scene,rig

        scene,rig=open_source(C.safe(baseline,C.SCENE))
        old_snapshot,old_context=snapshot(),context_record()
        if len(old_snapshot['actions'])!=60:raise ValueError('Real current60 Actions required')
        scene,rig=open_source(source)
        new_snapshot,new_context=snapshot(),context_record()
        added={r['action']for r in Q.ENTRY.values()}
        if (compare(old_snapshot,new_snapshot)or set(new_snapshot['actions'])!=set(old_snapshot['actions'])|added
                or len(new_snapshot['actions'])!=62):
            raise ValueError('Source62 changed an original60 Action or scene asset')
        for name in added:del new_context['actions'][name]
        if C.encode(new_context)!=C.encode(old_context):
            raise ValueError('Source62 changed original modes/modifiers/NLA/constraints/rest context')
        main,model,model_report=E.export_model(layout,rig,(donor/'main.bin').read_bytes(),(donor/'character.bin').read_bytes())
        main,requests,unused=E.append_bullet_dependency(layout,main)
        for name,raw in {'main.bin':main,'character.bin':model,'main_reqlist.txt':requests}.items():
            if raw!=C.safe(baseline,name).read_bytes():
                raise ValueError('Source62 fresh geometry/Main/resources changed: '+name)
        if model_report['triangles']!=741 or len(model_report['textures'])!=32:
            raise ValueError('Selected741 mesh/32 textures required')
        air_reference=E.air_record(C.read(C.safe(baseline,'air-source.json')),'reference')

        def export_slot(slot,action,loop):
            binary,detail=E.export_action(layout,rig,action,loop=loop)
            if slot=='DASH_ATTACK':
                dash=old['dash_authoring']
                binary=E.dash_clip(binary,bytes.fromhex(dash['original_root_script_hex']),dash['native_reference'])
            elif slot in E.AIR:binary=E.air_clip(slot,binary,air_reference)
            return binary,detail

        reexported={}
        for slot,row in original_bindings.items():
            action=C.ACTION if slot=='RUN'else row['action']
            binary,unused=export_slot(slot,bpy.data.actions[action],row['loop'])
            if binary!=C.safe(baseline,'animations/'+slot+'.bin').read_bytes():
                raise ValueError('Source62 changed a current59 native packet: '+slot)
            reexported[slot]=C.digest(binary)
        historical_run,_=export_slot('RUN',bpy.data.actions[original_bindings['RUN']['action']],True)
        if historical_run!=bytes.fromhex(run_profile['historical_RUN_hex']):
            raise ValueError('Keep the real original unbound RUN Action/packet')
        entry_binaries,reports,markers={},{},{}
        for slot,row in Q.ENTRY.items():
            action=bpy.data.actions[row['action']]
            if tuple(action.frame_range)!=(0.,float(row['duration'])):
                raise ValueError('Exact native90/30 finite source clocks required')
            binary,detail=export_slot(slot,action,False)
            if C.digest(binary)!=row['sha256']:
                raise ValueError('Fresh reviewed ordinary entry bytes differ: '+slot)
            entry_binaries[slot]=binary;reports[slot]=detail
            markers[slot]=[[m.name,m.frame]for m in action.pose_markers]
        if mode=='owned-source62-private-repeat':
            if not Q.equal(profile['entry_native_reports'],reports)or not Q.equal(profile['entry_markers'],markers):
                raise ValueError('Fresh private entry reports/markers differ')
        else:profile.update(entry_native_reports=reports,entry_markers=markers)
        Q.validate_profile(profile)
        idle=bpy.data.actions[original_bindings['IDLE']['action']]
        rig.animation_data.action=idle;rig.animation_data.action_slot=idle.slots[0]
        scene.frame_set(0);bpy.context.view_layer.update()
        if compare(new_snapshot,snapshot())or C.sha(source)!=Q.SOURCE62:
            raise ValueError('Read-only entry export changed source context or bytes')
        target=out/'package';target.mkdir()
        for name in public['RAW']:
            path=target/name;path.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(C.safe(baseline,name),path)
        scene_target=target/Q.SCENE;scene_target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(source,scene_target)
        for slot,binary in entry_binaries.items():(target/'animations'/f'{slot}.bin').write_bytes(binary)
        (target/Q.RUNTIME).write_bytes(Q.RUNTIME_RAW)
        (target/Q.PROFILE).write_bytes(C.encode(profile))
        (target/'main.asm').write_bytes(Q.main_source(profile))
        (target/'animation_sources.json').write_bytes(C.encode(Q.bindings(profile)))
        (target/'export-manifest.json').write_bytes(C.encode(Q.manifest(target,profile)))
        final=Q.guard(target)
        changes=[name for name,h in public['RAW'].items()if final['RAW'][name]!=h]
        if set(changes)!=Q.OVERLAYS:raise ValueError('Only three original metadata/binding overlays permitted')
        if mode=='owned-source62-private-repeat'and final['RAW']!=before:
            raise ValueError('Standalone private repeat must reproduce every physical RAW file')
        report.update(passed=True,mode=mode,producer_sha256=C.sha(Path(__file__)),contract_sha256=C.sha(Path(Q.__file__)),
            original97_fresh_RAW_exact=True,source62_fresh_geometry_RAW_exact=True,
            all60_original_Actions_and_scene_assets_preserved=True,all59_current_packets_RAW_exact=reexported,
            historical_unbound_RUN_RAW_exact=True,source62_sha256=Q.SOURCE62,
            new_entry_packets={s:dict(bytes=len(raw),sha256=C.digest(raw))for s,raw in entry_binaries.items()},
            native_flags=1,ordinary_body_joints=25,source_actions=62,
            original97_metadata_changes=sorted(changes),added_paths=sorted(Q.ADDITIONS),
            complete_package_RAW=final['RAW'],complete_package_count=len(final['RAW']),
            predecessor97_RAW=public['RAW'],source_input_RAW=before,
            quiet_command_policy='WAIT1 SET_FLAG2 END; no car/B4/B5/dust; common entry yaw retained',
            compiled_native_chain_allocation_GPU_or_install_accepted=False)
    except BaseException as error:
        failure=error;report.update(passed=False,error=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc()))
    finally:
        try:
            checks=dict(package_RAW_unchanged=C.inventory(package)==before,
                helper_donor_source_unchanged=all(C.sha(Path(p))==h for p,h in protected.items()),
                source62_context_unchanged=True if context is None else V.unchanged(context))
            report['protection']=dict(checks=checks,passed=all(checks.values()))
            if not all(checks.values()):raise ValueError('Private export changed a protected read input')
        except BaseException as error:
            report['passed']=False;report['protection_error']=repr(error)
            if failure is None:failure=error
        report['protected_readset_RAW']=protected
        with(out/'export.json').open('xb')as stream:stream.write(C.encode(report))
    if failure is not None:raise failure
    print(json.dumps(dict(passed=True,files=report['complete_package_count'],old97_changed=report['original97_metadata_changes'],native_or_install=False)),flush=True)


if __name__=='__main__':main()
