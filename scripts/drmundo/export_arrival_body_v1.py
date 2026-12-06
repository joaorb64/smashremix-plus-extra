"""First-stage actual source61 model/old58/new2 export; no source/package save.

Held until the genuine unbound native entry chain and its root review pass.
This leaf runs inside the existing Mundo export pipeline's root-owned lease.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import bpy

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.drmundo import arrival_entry_carrier_v1 as C
from scripts.drmundo import arrival_package_v1 as K
from scripts.drmundo.source_contract import snapshot,compare
from scripts.drmundo.author_taunt import fingerprints
from scripts.drmundo.entrance_study_data_v1 import MENU,MARKERS
from scripts.drmundo.dash_data import native_clip as dash_clip
from scripts.drmundo.air_layout import native_clip as air_clip
from scripts.drmundo.air_data import SLOTS as AIR
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.export_model import export_model
from scripts.blitz_humanoid.profile import load_profile
from scripts.humanoid.neutral_special import append_bullet_dependency
F=C.F


def native_authority():
    F.need(all(v is not None for v in (K.NATIVE_PATH,K.RECORD_SHA['native'],K.NATIVE_ROOT_PATH,
        K.RECORD_SHA['native_root'],K.NATIVE_SCHEMA)), 'Held for actual unbound entry chain/root before matched export')
    path,root=ROOT/K.NATIVE_PATH,ROOT/K.NATIVE_ROOT_PATH
    actual,review=F.read(path),F.read(root)
    F.need(F.sha(path)==K.RECORD_SHA['native'] and F.sha(root)==K.RECORD_SHA['native_root'] and
        actual['schema']==K.NATIVE_SCHEMA and actual['completed'] and actual['pass_unbound_native_entry_lifecycle_only'] and
        (len(actual['cases']),len(actual['begin_controls']),actual['body_rows'],actual['role_observations'],
         actual['ordinary_updates'],actual['natural_Wait_calls'])==(2,5,242,6050,240,2) and
        actual['source_sha256']==F.SOURCE_SHA and
        review['actual_result_sha256']==K.RECORD_SHA['native'] and review['accepted_for_first_matched_source61_stage_only'] and
        not review['compiled_File_or_GPU_or_install_accepted'], 'Exact unbound native scope cannot imply compiled/runtime acceptance')
    return actual,review


def main():
    F.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing root resource lease only')
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('source','package','donor','output-dir'):
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    source,package,output=args.source.resolve(),args.package.resolve(),args.output_dir.resolve()
    F.need(F.sha(source)==K.SOURCE and not output.exists(),'Exact reviewed source61 and fresh export only')
    actual_manifest=F.read(package/'source-manifest.json')
    canonical=bool(actual_manifest.get('own_original_arrival'))
    if canonical:
        F.need(source==package/'drmundo.blend','Installed arrival reexports only its actual canonical source')
        records,current,previous_export=K.outer_guard(package)
        proof=F.read(package/K.PROOF)
        baseline=K.inventory(package); author,audit=records['authoring'],records['geometry']
        native,review=records['native'],records['native_root']
        profile_record=F.read(package/'profile.json')
        bindings=json.loads(proof['previous265_sources']['animation_sources.json'])['bindings']
        carrier=records['carrier']
    else:
        F.need(package==F.S.PACKAGE.resolve(),'First export uses the current qualified265 package only')
        native,review=native_authority()
        baseline,author,audit,profile_record=F.authority()
        current=actual_manifest; bindings=F.read(package/'animation_sources.json')['bindings']
        carrier=F.read(F.BASE/'typed16-entry-carrier-v1/entry-carrier.json')
    integration=F.read(package/'classic-integration.json')
    F.need(len(bindings)==len(current['animations'])==58,'All actual58 current native exports must be regenerated')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    scene,rig=bpy.context.scene,bpy.data.objects['HumanoidRig']
    F.need((scene.render.fps,scene.render.fps_base)==(60,1),'Saved exact60/1 source, no retiming')
    original=json.loads(scene['drmundo_entrance_original_source_contract']); before=snapshot()
    F.need(not compare(original,before) and len(before['actions'])==61 and
        fingerprints(original)==author['preserved59_fingerprints'], 'Actual original59 records and61 total source Actions')
    saved=fingerprints(before)
    F.need(all(saved[kind].get(name)==value for kind,rows in author['saved59_fingerprints'].items()
               for name,value in rows.items()), 'Source art/rig/UV/pixels/old59 Action identities exact')
    F.need(author['old59_markers']=={name:[[m.name,m.frame] for m in bpy.data.actions[name].pose_markers]
                                   for name in author['old59_markers']},'Every original59 marker set exact')
    profile=load_profile(package/'profile.json')
    F.need(all(F.sha(args.donor/(name+'.bin'))==profile_record['donor'][name]['sha256']
               for name in ('main','character')), 'Exact own original donor bytes from locked profile')
    main,model,model_report=export_model(profile,rig,(args.donor/'main.bin').read_bytes(),
                                       (args.donor/'character.bin').read_bytes())
    main,requests,residency=append_bullet_dependency(profile,main)
    F.need(model_report['triangles']==5295 and model==(package/'character.bin').read_bytes() and
        hashlib.sha256(main).hexdigest()==integration['base_export_main_sha256'],
        'Actual whole5295-face model and original base Main must reexport exactly')
    air_reference=integration['air_motion_overlay']['reviewed_evidence']['reference']
    binaries={}; ordinary={}; details={}
    for slot,row in bindings.items():
        data,unused=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
        if slot=='DASH_ATTACK':
            old=current['dash_authoring']; data=dash_clip(data,bytes.fromhex(old['original_root_script_hex']),old['native_reference'])
        elif slot in AIR:data=air_clip(slot,data,air_reference)
        F.need(data==(package/'animations'/(slot+'.bin')).read_bytes() and
            hashlib.sha256(data).hexdigest()==author['old58_native_reexports'][slot],
            'Actual protected old58 source reexport differs: '+slot)
        binaries[slot]=data
    for slot,spec in MENU.items():
        action=bpy.data.actions[spec['action']]
        data,detail=export_action(profile,rig,action,loop=False)
        F.need(detail==author['new_animation_reports'][slot]['report'] and
            {m.name:m.frame for m in action.pose_markers}==MARKERS[slot] and
            hashlib.sha256(data).hexdigest()==author['new_animation_reports'][slot]['report']['sha256'],
            'Actual new source Action/markers/ordinary export differs: '+slot)
        converted=C.derive(data,spec['duration_ticks'])
        expected=(package/'animations'/(slot+'.bin')) if canonical else Path(carrier['resources'][slot]['path'])
        F.need(converted==expected.read_bytes() and hashlib.sha256(converted).hexdigest()==carrier['resources'][slot]['sha256'],
               'Fresh source→writer transport must match the exact native-probed carrier')
        ordinary[slot]=data; binaries[slot]=converted
        details[slot]=dict(ordinary_source_report=detail,source_action=spec['action'],duration_ticks=spec['duration_ticks'],
            native_flags=C.ENTRY_FLAGS,native_order=C.ENTRY_ORDER,native_bytes=len(converted),
            native_sha256=hashlib.sha256(converted).hexdigest(),compatibility_program_omitted_without_body_change=True)
    F.need(len(binaries)==60 and not compare(before,snapshot()) and F.sha(source)==K.SOURCE and
           (K.inventory(package) if canonical else F.S.baseline265())==baseline,
           'Actual60 exports without source/canonical physical inputs mutation')
    output.mkdir(parents=True); (output/'animations').mkdir(); (output/'ordinary-source').mkdir()
    for slot,data in binaries.items():(output/'animations'/(slot+'.bin')).write_bytes(data)
    for slot,data in ordinary.items():(output/'ordinary-source'/(slot+'.bin')).write_bytes(data)
    (output/'character.bin').write_bytes(model); (output/'main-before-classic.bin').write_bytes(main)
    result=dict(schema='drmundo-source61-matched-entry-source-export-v1',pass_all=True,
        source_sha256=F.SOURCE_SHA,source_actions=61,native_clips=60,original59_actions_and58_native_exact=True,
        actual5295_model_reexport_RAW_exact=True,base_Main_reexport_sha256=hashlib.sha256(main).hexdigest(),
        actual60_source_exports={slot:hashlib.sha256(data).hexdigest() for slot,data in binaries.items()},
        entry_source_reports=details,actual_unbound_native_sha256=K.RECORD_SHA['native'],
        actual_unbound_native_root_sha256=K.RECORD_SHA['native_root'],baseline265_RAW=author['baseline265_RAW'],
        helper_sha256=F.sha(__file__),scene_saved=False,canonical_inputs_unchanged=True,
        compiled_File_or_install_or_GPU_accepted=False)
    F.write(output/'source-export.json',result)
    print(json.dumps(dict(pass_all=True,source_actions=61,native_clips=60,actual_faces=5295)))


if __name__=='__main__':main()
