"""DISABLED portable Blender producer proposal, actual owned183 source only.

This is the proven private complete58 writer body with explicit package/marker
authority replacing study/readiness routing. There is no artifact fallback.
"""
import argparse,hashlib,json,os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
if str(ROOT)not in sys.path:sys.path.insert(0,str(ROOT))

def _regenerate(package,output,owned):
    from scripts.scorpion import owned_idle62_v1 as O
    view=O.guard(package);O.need(view is not None,'Explicit qualified owned62 source required')
    package=Path(package).resolve();output=Path(output).resolve()
    O.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing Root heavy lease required')
    O.need(not output.exists()and not output.is_relative_to(package)and not package.is_relative_to(output),'Fresh disjoint source-repeat output required')
    record=view['record'];before={n:O.sha(p)for n,p in view['files'].items()}
    # Imports occur only after current/public role authentication.
    import bpy
    from scripts.scorpion.source_contract import action_fingerprint,assert_preserved
    from scripts.blitz_humanoid.export_animation import export_action
    from scripts.scorpion.dash_layout import native_clip as dash_clip
    from scripts.scorpion.air_layout import native_clip as air_clip
    from scripts.scorpion.air_data import ROOT_PROGRAM_SHA
    from scripts.scorpion.entrance_native16 import native_clip as entry_clip
    bpy.ops.wm.open_mainfile(filepath=str(package/'scorpion.blend'),load_ui=False)
    rig=bpy.data.objects['HumanoidRig'];profile=json.loads((package/'profile.json').read_bytes())
    def current_source():
        O.need(len(bpy.data.actions)==62 and {a.name:action_fingerprint(a)for a in bpy.data.actions}==record['current62_fingerprints'],'Every current62 Action record must regenerate exactly')
        assert_preserved(record['source_assets'])
    current_source();bindings=record['binding_document'];manifest=record['source_manifest']
    dash_root=bytes.fromhex(json.loads((package/'dash-source.json').read_bytes())['root_script_hex'])
    air_proof=json.loads((package/'air-source.json').read_bytes());air_author=json.loads(air_proof['records']['authoring']['text'])
    O.need(len(bindings['bindings'])==len(manifest['animations'])==58,'Exact complete58 bindings/motions required')
    packets={};rows={}
    for slot,binding in bindings['bindings'].items():
        action=bpy.data.actions[binding['action']];body,row=export_action(profile,rig,action,loop=binding['loop']);native=body;route='original ordinary26 body'
        if slot=='DASH_ATTACK':native=dash_clip(body,dash_root);route='existing DashAttack TransN wrapper'
        elif slot in ROOT_PROGRAM_SHA:
            root=air_author['original_hidden_roots'][slot];native=air_clip(slot,body,bytes.fromhex(root['original_span_hex']),bytes.fromhex(root['executed_program_hex']));route='existing original air hidden-root wrapper'
        elif slot in('ENTRY_START','ENTRY_END'):native=entry_clip(body,binding['measured_duration_ticks']);route='existing neutral16 entry wrapper'
        expected=(package/'animations'/f'{slot}.bin').read_bytes();markers={m.name:m.frame for m in action.pose_markers}
        O.need(native==expected,'Fresh saved-source packet differs: '+slot)
        O.need(row['duration_ticks']==manifest['animations'][slot]['duration_ticks']and markers==manifest['animations'][slot]['markers'],'Actual current duration/markers differ: '+slot)
        packets[slot]=(body,native);rows[slot]=dict(source_action=binding['action'],source_export=row,route=route,bytes=len(native),SHA=hashlib.sha256(native).hexdigest(),markers=markers)
    # The original Idle Action is retained as a real current saved Action;
    # regenerate it too, rather than overriding a historical checksum reader.
    old,old_report=export_action(profile,rig,bpy.data.actions['SCORPION_MOTION_IDLE'],loop=True)
    O.need(hashlib.sha256(old).hexdigest()==record['original182_RAW']['animations/IDLE.bin']and len(old)==16292,'Original saved Idle RAW reproduction differs')
    current_source();O.need({n:O.sha(p)for n,p in O.guard(package)['files'].items()}==before,'Portable source changed during generation')
    output.mkdir(parents=True);owned['identity']=(output.stat().st_dev,output.stat().st_ino);stage=output/'package';stage.mkdir();body_dir=output/'strict-body';body_dir.mkdir()
    for n,source in view['files'].items():
        target=stage/n;target.parent.mkdir(parents=True,exist_ok=True)
        if n.startswith('animations/')and n.endswith('.bin'):
            slot=Path(n).stem;target.write_bytes(packets[slot][1]);(body_dir/(slot+'.bin')).write_bytes(packets[slot][0])
        else:target.write_bytes(source.read_bytes())
    after={n:O.sha(p)for n,p in O.guard(stage)['files'].items()}
    O.need(after==before and len(rows)==58,'Fresh complete183 source/58-motions repeat differs')
    report=dict(schema='scorpion-owned62-complete58-portable-repeat-v1',passed=True,source_input_RAW=before,output_RAW=after,current_exporter_report=str(output/'export.json'),actual_source_Actions=62,original61_full_records_preserved=True,actual_binding_rows=58,fresh_native_packets=58,rows=rows,original_Idle_reexport=old_report,source_saved=False,Main_model_and_aux_authenticated_copied_not_regenerated=True,native_GPU_gameplay_or_delivery_accepted=False)
    return report

def regenerate(package,output):
    """Retain failed producer evidence and every whole-source/code protection."""
    from scripts.scorpion import owned_idle62_v1 as O
    package=Path(package).resolve();output=Path(output).resolve()
    view=O.guard(package);O.need(view is not None,'Explicit actual owned62 source required')
    O.need(not output.exists()and not output.is_relative_to(package)and not package.is_relative_to(output),'Fresh disjoint normal export output required')
    before={n:O.sha(p)for n,p in view['files'].items()};code=view['record']['routine_code_RAW'];error=None;report=None;owned={}
    try:report=_regenerate(package,output,owned)
    except BaseException as exc:error=exc
    finally:
        try:source_equal={n:O.sha(p)for n,p in O.inventory(package).items()}==before
        except BaseException:source_equal=False
        try:code_equal=all(O.sha(O.ROOT/n)==h for n,h in code.items())
        except BaseException:code_equal=False
        try:guard_equal=O.guard_code_AST()==view['record']['guard_AST_SHA']
        except BaseException:guard_equal=False
        protections=dict(source183_RAW_exact=source_equal,routine_code_RAW_exact=code_equal,guard_methods_exact=guard_equal)
        if report is None:report=dict(schema='scorpion-owned62-complete58-portable-repeat-v1',passed=False,exception=repr(error),source_input_RAW=before,native_GPU_gameplay_or_delivery_accepted=False)
        report['final_protections']=protections;report['passed']=report['passed']and all(protections.values())
        # Only a directory created by this call is eligible for a receipt.
        # A pre-output source refusal stays in the Root job's actual logs.
        if owned.get('identity')is not None and output.is_dir()and not output.is_symlink()and (output.stat().st_dev,output.stat().st_ino)==owned['identity']:
            with(output/'export.json').open('x',encoding='utf-8')as f:json.dump(report,f,indent=2,allow_nan=False);f.write('\n')
    if error:raise error
    O.need(report['passed'],'Owned62 normal export final source/code protection failed')
    return report

def main():
    p=argparse.ArgumentParser(allow_abbrev=False);p.add_argument('--package',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);regenerate(a.package,a.output)
if __name__=='__main__':main()
