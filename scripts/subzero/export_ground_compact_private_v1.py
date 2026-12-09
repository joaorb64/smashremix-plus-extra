"""Fresh matched104 ground-motion trial; canonical102 remains untouched.

First export consumes actual accepted source65; repeat consumes only owned104
and the locked donor. A fresh complete public102 export precedes three typed
replacements. No artifact packet overlay, build, native, install or dispatch.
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
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.subzero import ground_compact_private_contract_v1 as Q
from scripts.subzero import derive_ground_compact_source65_v1 as D
from scripts.subzero import export_entry_low_ready_public_v1 as BASE
from scripts.subzero import export_run_articulated_public_v1 as MODEL
from scripts.subzero import preview_run_transitions_source65_v3 as V
from scripts.subzero import rotation_cubic_v1 as R
from scripts.subzero import transition_six_rotation_cubic_v1 as SIX
from scripts.subzero.source_contract import snapshot,compare
from scripts.subzero.author_run_articulated_study_v2 import context_record
from scripts.blitz_humanoid.profile import load_profile
C,P=Q.C,Q.P


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise ValueError('Coordinator existing sole heavy lease required')
    Q.complete_pins()
    ap=argparse.ArgumentParser(description=__doc__)
    for name in('package','donor-dir','output-dir'):ap.add_argument('--'+name,type=Path,required=True)
    ap.add_argument('--study-dir',type=Path);ap.add_argument('--visual-review',type=Path)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    package,donor=args.package.resolve(),args.donor_dir.resolve()
    roots=[package,donor,*([args.study_dir.resolve()]if args.study_dir else[]),*([args.visual_review.parent.resolve()]if args.visual_review else[])]
    for path in(package/'profile.json',donor/'main.bin',donor/'character.bin'):C.safe(path.parent,path.name)
    out=P.fresh_output(args.output_dir,roots);before=C.inventory(package)
    protected={str(p.resolve()):C.sha(p)for p in(Path(__file__),Path(Q.__file__),Path(D.__file__),Path(BASE.__file__),Path(MODEL.__file__),Path(V.__file__),donor/'main.bin',donor/'character.bin')}
    def retain_loaded_helpers():
        for module in list(sys.modules.values()):
            name=getattr(module,'__file__',None)
            if not name:continue
            path=Path(name).resolve()
            if path.suffix!='.py'or not path.is_relative_to(ROOT/'scripts'):continue
            key=str(path);actual=C.sha(path)
            if key in protected and protected[key]!=actual:raise ValueError('Consumed helper changed: '+key)
            protected.setdefault(key,actual)
    retain_loaded_helpers()
    report=dict(schema='subzero-ground-compact-private104-matched-export-v1',passed=False,input_package=str(package),output=str(out),
        new_native_allocation_compiled_GPU_public_or_install_accepted=False)
    failure=None;source=None;out.mkdir(parents=True,exist_ok=False)
    try:
        if(package/Q.PROFILE).exists():
            if args.study_dir is not None or args.visual_review is not None:raise ValueError('Owned104 repeat forbids every external source/review override')
            view=Q.guard(package);profile=copy.deepcopy(view['profile']);source=C.safe(package,Q.SCENE)
            public_input=out/'owned-public102-projection';Q.project_public102(package,public_input,profile)
            mode='owned-source65-private104-repeat'
        else:
            view=P.guard(package)
            if view['RAW']['export-manifest.json']!=Q.PREDECESSOR or args.study_dir is None or args.visual_review is None:
                raise ValueError('First104 requires exact public102 plus actual source65/full visual review')
            study=args.study_dir.resolve();author=V.verify(package,study);visual_raw=args.visual_review.read_bytes();visual_core=Q.validate_visual(visual_raw)
            for name,h in(('authoring.json',Q.AUTHOR),('saved-source-geometry.json',Q.SAVED_GEOMETRY),('physical-seams.json',Q.SEAMS)):
                if C.sha(study/name)!=h:raise ValueError('Actual saved source65 authority differs: '+name)
                protected[str(study/name)]=h
            if author['source_external_image_transport']:raise ValueError('This exact104 contract requires the actual fully-owned/packed image source')
            source=Path(author['candidate']);protected[str(args.visual_review.resolve())]=Q.FULL_VISUAL_REVIEW_SHA
            profile=dict(schema=Q.SCHEMA,scene=Q.SCENE,source65_sha256=Q.SOURCE,predecessor102_RAW=view['RAW'],
                predecessor_bindings_RAW=C.safe(package,'animation_sources.json').read_bytes().decode(),
                predecessor_manifest_patch=dict(schema=view['manifest']['schema'],animations={s:copy.deepcopy(view['manifest']['animations'][s])for s in Q.MOTIONS},files=copy.deepcopy(view['manifest']['files'])),
                predecessor_packet_hex={s:C.safe(package,'animations/'+s+'.bin').read_bytes().hex()for s in Q.MOTIONS},
                source_authorities=dict(authoring_sha256=Q.AUTHOR,saved_geometry_sha256=Q.SAVED_GEOMETRY,
                    physical_seams_sha256=Q.SEAMS,full_visual_review_core=visual_core,full_visual_review_sha256=Q.FULL_VISUAL_REVIEW_SHA),
                proposal=dict(source_actions=65,protected_parent_actions=63,active_animation_roles=61,native_flags=1,ordinary_body_DObjs=25,
                    source_programs=26,source_desired_array_digests=Q.ARRAYS,all_source_writer_integer_codes_exact=False,
                    native_allocation_compiled_GPU_public_manual_accepted=False))
            Q.validate_profile(profile);public_input=package;mode='first-actual-source65-private104'
        if C.sha(source)!=Q.SOURCE:raise ValueError('Actual accepted whole source65 bytes required')
        protected[str(source)]=Q.SOURCE
        # Entire unchanged public102 producer runs before any replacement.
        baseline=out/'public102-regenerated';argv=sys.argv[:]
        try:
            sys.argv=[argv[0],'--','--package',str(public_input),'--donor-dir',str(donor),'--output-dir',str(baseline)]
            BASE.main()
        finally:sys.argv[:]=argv
        retain_loaded_helpers()
        public=P.guard(baseline/'package');receipt=C.read(baseline/'export.json')
        if(public['RAW']!=profile['predecessor102_RAW']or receipt['passed']is not True or receipt['mode']!='owned-public102-repeat'):
            raise ValueError('Fresh full102 regeneration differs from exact predecessor')
        baseline=baseline/'package';layout=load_profile(C.safe(baseline,'profile.json'));manifest=C.read(C.safe(baseline,'export-manifest.json'))
        bindings=C.read(C.safe(baseline,'animation_sources.json'));active={s:r for s,r in bindings.items()if isinstance(r,dict)and'action'in r}
        if len(active)!=61:raise ValueError('Fresh61 predecessor role bindings required')
        def open_source(path):
            bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False);scene,rig=bpy.context.scene,bpy.data.objects['HumanoidRig']
            rig.animation_data.action=None
            for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
            idle=bpy.data.actions[active['IDLE']['action']];rig.animation_data.action=idle;rig.animation_data.action_slot=idle.slots[0]
            scene.frame_set(0);bpy.context.view_layer.update();return scene,rig
        scene,rig=open_source(C.safe(baseline,P.Q.SCENE));old_snapshot,old_context=snapshot(),context_record()
        if len(old_snapshot['actions'])!=62:raise ValueError('Real current62 source actions required')
        scene,rig=open_source(source);new_snapshot,new_context=snapshot(),context_record();added={v['action']for v in Q.MOTIONS.values()}
        if(compare(old_snapshot,new_snapshot)or len(new_snapshot['actions'])!=65 or set(new_snapshot['actions'])!=set(old_snapshot['actions'])|added):raise ValueError('Source65 changed an original62 Action/asset or exact3 additions')
        for name in added:del new_context['actions'][name]
        if C.encode(new_context)!=C.encode(old_context):raise ValueError('Source65 changed original rig/rest/constraints/NLA/driver/mode context')
        main,model,model_report=MODEL.export_model(layout,rig,(donor/'main.bin').read_bytes(),(donor/'character.bin').read_bytes())
        main,requests,unused=MODEL.append_bullet_dependency(layout,main)
        for name,data in{'main.bin':main,'character.bin':model,'main_reqlist.txt':requests}.items():
            if data!=C.safe(baseline,name).read_bytes():raise ValueError('Fresh source65 Main/model/dependency bytes changed: '+name)
        if model_report['triangles']!=741 or len(model_report['textures'])!=32:raise ValueError('Selected741 mesh/32 original textures required')
        air_reference=MODEL.air_record(C.read(C.safe(baseline,'air-source.json')),'reference')
        def historical_slot(slot,action,loop):
            raw,detail=MODEL.export_action(layout,rig,action,loop=loop)
            if slot=='DASH_ATTACK':
                old=manifest['dash_authoring'];raw=MODEL.dash_clip(raw,bytes.fromhex(old['original_root_script_hex']),old['native_reference'])
            elif slot in MODEL.AIR:raw=MODEL.air_clip(slot,raw,air_reference)
            return raw,detail
        historical={}
        for slot,row in active.items():
            raw,unused=historical_slot(slot,bpy.data.actions[row['action']],row['loop'])
            if raw!=C.safe(baseline,'animations/'+slot+'.bin').read_bytes():raise ValueError('Source65 historical current packet changed: '+slot)
            historical[slot]=C.digest(raw)
        run_profile=C.read(C.safe(baseline,'run_source/profile.json'));old_run=json.loads(run_profile['historical_bindings_RAW'])['RUN']['action']
        raw,unused=historical_slot('RUN',bpy.data.actions[old_run],True)
        if raw!=bytes.fromhex(run_profile['historical_RUN_hex']):raise ValueError('Original unbound RUN changed')
        packets={};source_reports={}
        for slot,row in Q.MOTIONS.items():
            action=bpy.data.actions[row['action']]
            if tuple(action.frame_range)!=(0.,float(row['duration'])):raise ValueError('Original ground motion clocks changed')
            if not Q.equal([[m.name,m.frame]for m in action.pose_markers],manifest['animations'][slot]['markers']):raise ValueError('Original motion markers changed')
            raw,detail=D.export(layout,rig,action,slot,C.safe(baseline,'animations/'+slot+'.bin').read_bytes())
            old_scripts,new_scripts=R.slices(C.safe(baseline,'animations/'+slot+'.bin').read_bytes()),R.slices(raw)
            changed=R.ARMS if slot=='RUN'else SIX.CHANGED
            if any(old_scripts[j]!=new_scripts[j]for j in range(26)if j not in changed):raise ValueError('Protected per-script RAW changed')
            if not Q.equal(detail,Q.report_for(slot)):raise ValueError('Exact typed report/endpoint authority differs')
            packets[slot]=raw;source_reports[slot]=detail
        idle=bpy.data.actions[active['IDLE']['action']];rig.animation_data.action=idle;rig.animation_data.action_slot=idle.slots[0];scene.frame_set(0);bpy.context.view_layer.update()
        if compare(new_snapshot,snapshot())or C.sha(source)!=Q.SOURCE:raise ValueError('Read-only export changed actual owned source context or bytes')
        retain_loaded_helpers()
        target=out/'package';target.mkdir()
        for name in public['RAW']:
            dest=target/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(C.safe(baseline,name),dest)
        dest=target/Q.SCENE;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,dest)
        for slot,raw in packets.items():(target/'animations'/f'{slot}.bin').write_bytes(raw)
        (target/Q.PROFILE).write_bytes(C.encode(profile));(target/'animation_sources.json').write_bytes(C.encode(Q.bindings(profile)))
        (target/'export-manifest.json').write_bytes(C.encode(Q.manifest(target,profile)));final=Q.guard(target)
        changes={name for name,h in public['RAW'].items()if final['RAW'][name]!=h}
        if changes!=Q.OVERLAYS:raise ValueError('Exactly3 packet+2 metadata overlays required')
        if mode=='owned-source65-private104-repeat'and final['RAW']!=before:raise ValueError('Owned104 repeat changed physical RAW')
        report.update(passed=True,mode=mode,producer_sha256=C.sha(Path(__file__)),contract_sha256=C.sha(Path(Q.__file__)),
            derive_helper_sha256=C.sha(Path(D.__file__)),source65_sha256=Q.SOURCE,source_actions=65,original62_Actions_assets_context_fresh_exact=True,
            parent63_preservation_authenticated_by_saved_source_author=True,all61_historical_packets_fresh_RAW_exact=historical,
            original_unbound_RUN_RAW_exact=True,other58_active_packet_bytes_exact=True,whole102_fresh_regeneration_exact=True,
            fresh_model_Main_dependency_RAW_exact=True,typed_packets=source_reports,predecessor102_RAW=public['RAW'],
            source_input_RAW=before,complete_package_RAW=final['RAW'],complete_package_count=len(final['RAW']),
            original102_changed=sorted(changes),added_paths=sorted(Q.ADDITIONS),
            nested_public102_receipt_sha256=C.sha(baseline.parent/'export.json'),
            new_native_consumer_active_heap_AObj_allocation_compiled_GPU_public_manual_accepted=False)
    except BaseException as error:
        failure=error;report.update(passed=False,error=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc()))
    finally:
        try:
            checks=dict(input_package_RAW_unchanged=C.inventory(package)==before,helpers_donor_source_unchanged=all(C.sha(Path(p))==h for p,h in protected.items()))
            report['protection']=dict(checks=checks,passed=all(checks.values()))
            if not all(checks.values()):raise ValueError('Closed104 exporter changed a protected input')
        except BaseException as error:
            report['passed']=False;report['protection_error']=repr(error)
            if failure is None:failure=error
        report['protected_readset_RAW']=protected
        with(out/'export.json').open('xb')as stream:stream.write(C.encode(report))
    if failure is not None:raise failure
    print(C.encode(dict(passed=True,files=104,owned_repeat=mode=='owned-source65-private104-repeat',new_native_compile_or_install=False)).decode())


if __name__=='__main__':main()
