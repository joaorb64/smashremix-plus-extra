"""Six original punch takes gated on qualified ground43 and real dispatch.

Source-only new23-Action study; canonical43, all17 reference Actions, acquired
assets/profile and17 native clips remain exact. No binding or runtime writes.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import traceback
import bpy
from mathutils import Matrix, Vector, Euler, Quaternion

ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from scripts.zangief import ground_kit_contract as contract
from scripts.zangief import inspect_tilt_source as inspect
from scripts.zangief.punch_data import PUNCHES, ARMS, GUARD, PUNCH, acting, join_reference, validate_dispatch, PASSED_DISPATCH_SHA256
from scripts.zangief.tilt_pose import guide_from_reference, solve_hinge_chain, apply
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.rig import runtime_world_matrices


def read(path):
    return json.loads(Path(path).read_bytes().decode('utf-8-sig'))


def qualified_seed(package, capture, dispatch_path, reference_path, plan_path):
    proof, _ = contract.guard(package); before = contract.inventory(package)
    build = read(capture/'build.json'); native = read(capture/'ground-kit-native/native-ground-kit.json')
    boot = read(capture/'verify.json'); dispatch = read(dispatch_path); reference = read(reference_path); plan = read(plan_path)
    if build.get('owned_ground_kit') != 'focused_native6_passed_manual_gameplay_unverified' or build.get('compiled_callback_checks') != 'passed' or build.get('matched43_RAW') != before or contract.inventory(capture/'source-inputs') != before:
        raise ValueError('Actual qualified captured ground43 must match canonical43 exactly')
    if not native['pass_all'] or native['actual_native_cases'] != 6 or native['skipped'] or native['failures'] or len(native['cases']) != 6 or native['source_sha256'] != proof['source_sha256']:
        raise ValueError('Complete actual new six-case captured native ground qualification required')
    for field,key in (('rom','rom_sha256'),('symbols','symbols_sha256')):
        if contract.sha(build[field]).lower() != build[key].lower() or native[key].lower() != build[key].lower():
            raise ValueError('Qualified immutable capture bytes changed')
    if boot['rom_sha256'].lower() != build['rom_sha256'].lower():
        raise ValueError('Same-capture native boot proof required')
    if contract.sha(dispatch_path) != PASSED_DISPATCH_SHA256 or dispatch['reference_sha256'] != contract.sha(reference_path) or dispatch['rom_sha256'] != reference['rom_sha256'] or reference['source_sha256'] != proof['source_sha256']:
        raise ValueError('Actual own same-source native dispatch/reference proof required')
    validate_dispatch(reference,dispatch)
    if plan['source_sha256'] != proof['source_sha256'] or plan['all17_reference_Action_hashes'] != proof['all17_Actions'] or plan['native_reference_sha256'] != contract.sha(reference_path) or plan['source_new_Action_count'] != 6 or plan.get('native_dispatch_sha256') != PASSED_DISPATCH_SHA256:
        raise ValueError('Exact accepted seventeen-Action anatomy and six-punch plan required')
    # Ground integration cannot change the jab/rapid callback implementation
    # measured by the earlier dispatch: compare actual fresh native bytes.
    from tests.blitz_mips import CompiledRom,symbols
    rom = CompiledRom(Path(build['rom'])); labels = symbols(Path(build['symbols']))
    char = labels['Character.ZANGIEF_character_struct']; kind = rom.fighter_id(char)
    for row in reference['actual_native_rows']:
        for role,callback in zip(('main','interrupt','physics','map'),row['callbacks']):
            address = int(callback,16)
            if address and rom.block(address,96).hex() != row['callback_first96_hex'][role]:
                raise ValueError('Fresh ground capture changed measured punch callback bytes')
    for name,row in reference['actual_own_tables'].items():
        if rom.word(labels['Character.'+name+'.table']+kind*4) != int(row['actual_value'],16):
            raise ValueError('Fresh native jab/rapid selector/timer changed')
    bpy.ops.wm.open_mainfile(filepath=str((package/'zangief.blend').resolve()),load_ui=False)
    rig = bpy.data.objects['HumanoidRig']; profile = load_profile(package/'profile.json')
    if {a.name:inspect.digest(inspect.action_record(a)) for a in bpy.data.actions} != proof['all17_Actions'] or inspect.digest(inspect.assets(rig)) != proof['source_asset_sha256']:
        raise ValueError('Actual preserved seventeen-Action source/assets required')
    for slot,row in proof['animations'].items():
        binary,_ = export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
        if binary != (package/'animations'/(slot+'.bin')).read_bytes():
            raise ValueError('Qualified original seventeen native source reexports changed: '+slot)
    return dict(proof=proof,before=before,build=build,rig=rig,profile=profile,
        dispatch_sha256=contract.sha(dispatch_path),reference_sha256=contract.sha(reference_path),plan_sha256=contract.sha(plan_path),
        qualified_native_proof_sha256=contract.sha(capture/'ground-kit-native/native-ground-kit.json'))


def pose(rig,idle,guides,slot,tick):
    apply(rig,idle); guard,strikes = acting(slot,tick); details=[]
    for side in ('L','R'):
        weight = strikes[side]
        delta = Vector(GUARD[side])*guard+(Vector(PUNCH[side])-Vector(GUARD[side])*guard)*weight
        if delta.length < 1e-10:
            continue
        g = guides['arms'][side]; target = g['shoulder']+g['offset']+delta
        details.append(solve_hinge_chain(rig,side,g,idle,Quaternion(),target))
    if max(abs(b.matrix_basis[r][c]-idle[b.name][r][c]) for b in rig.pose.bones if b.name not in ARMS for r in range(4) for c in range(4)) > 2e-5:
        raise ValueError('Punch pose changed Idle body/whole feet/hand basis or compatibility source channels')
    return dict(guard_weight=guard,strike_weights=strikes,arms=details)


def refine_native_coordinates(rig,profile,action,duration,original_binary,loop):
    """Proven unquantized native-coordinate quarter interpolation, new arms only."""
    C = Matrix(profile['authoring_to_runtime']).to_4x4(); Ci = C.inverted(); joints = profile['joints']
    bind = runtime_world_matrices(profile); rest = [rig.data.bones[j['name']].matrix_local.copy() for j in joints]
    inverse = [m.inverted() for m in rest]; names = {j['name']:j['index'] for j in joints}
    def world(i):
        return C@rig.pose.bones[joints[i]['name']].matrix@inverse[i]@Ci@bind[i]
    integers = {t:inspect.sample(rig,action,t) for t in range(duration+1)}; angles = {n:[] for n in ARMS}
    for tick in integers:
        inspect.sample(rig,action,tick)
        for name in ARMS:
            i = names[name]; parent = joints[i]['parent']; local = world(parent).inverted()@world(i)
            previous = angles[name][-1] if angles[name] else None
            value = local.to_euler('XYZ') if previous is None else local.to_euler('XYZ',previous)
            angles[name].append(value.copy())
    pending=[]
    for quarter in range(1,duration*4):
        if quarter%4 == 0:
            continue
        tick = quarter/4; left = math.floor(tick); f = tick-left; inspect.sample(rig,action,tick)
        desired={}; values={}
        for j in joints:
            i=j['index']; name=j['name']; parent=j['parent']
            if name in ARMS:
                e = [(1-f)*a+f*b for a,b in zip(angles[name][left],angles[name][left+1])]
                local=Matrix.LocRotScale(j['bind_local']['translation'],Euler(e,'XYZ').to_quaternion(),j['bind_local']['scale'])
                desired[i] = desired[parent]@local
                bone=rig.pose.bones[name];bone.matrix=Ci@desired[i]@bind[i].inverted()@C@rest[i]
                bone.location=(0,0,0);bone.scale=(1,1,1);bpy.context.view_layer.update()
                values[name]=list(bone.matrix_basis.to_euler('XYZ',integers[left][name].to_euler('XYZ')))
            else:
                desired[i]=world(i)
        pending.append((tick,values))
    rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
    curves={(c.data_path,c.array_index):c for c in inspect.curves(action)}
    for tick,values in pending:
        for name,value in values.items():
            for axis,angle in enumerate(value):
                key=curves[(f'pose.bones["{name}"].rotation_euler',axis)].keyframe_points.insert(tick,angle,options={'FAST'})
                key.interpolation='LINEAR'
    for curve in curves.values():curve.update()
    action.update_tag();maximum=0.
    for tick,expected in integers.items():
        actual=inspect.sample(rig,action,tick);error=max(abs(actual[n][r][c]-m[r][c]) for n,m in expected.items() for r in range(4) for c in range(4));maximum=max(maximum,error)
    again,_=export_action(profile,rig,action,loop=loop)
    if maximum>2e-5 or again!=original_binary:
        raise ValueError('New punch quarter refinement changed actual integer poses/native BIN')
    return dict(inserted_quarter_poses=len(pending),maximum_integer_basis_error=maximum,all_native_bytes_exact=True)


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--ground-capture',type=Path,required=True);p.add_argument('--dispatch',type=Path,required=True)
    p.add_argument('--reference',type=Path,required=True);p.add_argument('--plan',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output.resolve()
    if out.exists():raise FileExistsError('Preserve each original punch source study')
    out.mkdir(parents=True);result=dict(pass_all=False,installed=False,new_native_or_gameplay_accepted=False)
    def save():(out/'authoring.json').write_bytes(contract.encode(result))
    try:
        package=ROOT/'extra_characters/Zangief';seed=qualified_seed(package,a.ground_capture,a.dispatch,a.reference,a.plan)
        rig,profile=seed['rig'],seed['profile'];proof=seed['proof'];old=proof['all17_Actions']
        idle=inspect.sample(rig,bpy.data.actions[proof['animations']['IDLE']['action']],0)
        guides=guide_from_reference(rig,idle,profile)
        pose(rig,idle,guides,'RAPID_LOOP',0);guard={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
        reports={};construction=[];join_rows=[]
        for slot,row in PUNCHES.items():
            if row['action'] in bpy.data.actions:raise ValueError('Never overwrite an existing punch Action')
            poses=[]
            for tick in range(row['duration']+1):
                detail=pose(rig,idle,guides,slot,tick);poses.append({b.name:b.matrix_basis.copy() for b in rig.pose.bones})
                construction.append(dict(slot=slot,tick=tick,**detail))
            action=bpy.data.actions.new(row['action']);action.use_fake_user=True
            action['original_design']='Original source-derived wrestling punch adaptation; no extracted motion'
            rig.animation_data.action=action;previous={}
            for tick,values in enumerate(poses):
                bpy.context.scene.frame_set(tick)
                for b in rig.pose.bones:b.matrix_basis=values[b.name]
                for joint in profile['joints']:
                    if joint['index'] in profile['authoring']['immutable_joints']:continue
                    b=rig.pose.bones[joint['name']];b.rotation_euler=b.matrix_basis.to_euler('XYZ',previous[b.name]) if b.name in previous else b.matrix_basis.to_euler('XYZ');previous[b.name]=b.rotation_euler.copy();b.keyframe_insert('rotation_euler',frame=tick,group=b.name)
                    if joint['index'] in profile['authoring']['translation_joints']:b.keyframe_insert('location',frame=tick,group=b.name)
            for curve in inspect.curves(action):
                for key in curve.keyframe_points:key.interpolation='LINEAR'
            for i,(on,off) in enumerate(row['windows']):
                action.pose_markers.new('HIT_'+str(i)+'_ON').frame=on;action.pose_markers.new('HIT_'+str(i)+'_OFF').frame=off
            if 'ready' in row:action.pose_markers.new('NATIVE_READY').frame=row['ready']
            binary,report=export_action(profile,rig,action,loop=row['loop'])
            interpolation=refine_native_coordinates(rig,profile,action,row['duration'],binary,row['loop'])
            path=out/'animations'/(slot+'.bin');path.parent.mkdir(exist_ok=True);path.write_bytes(binary)
            reports[slot]=dict(action=action.name,sha256=contract.sha(path),report=report,interpolation=interpolation)
            for quarter in range(row['duration']*4+1):
                tick=quarter/4;actual=inspect.sample(rig,action,tick);label=join_reference(slot,tick)
                if any(max(abs(actual[b.name][r][c]-idle[b.name][r][c]) for r in range(4) for c in range(4))>2e-5 for b in rig.pose.bones if b.name not in ARMS):raise ValueError('New keyed punch moved unowned Idle body/feet/wrist bases')
                if label:
                    target=idle if label=='IDLE' else guard;error=max(abs(actual[n][r][c]-m[r][c]) for n,m in target.items() for r in range(4) for c in range(4))
                    if error>2e-5:raise ValueError('Actual keyed source missed planned native transition/ready join: '+str((slot,tick,label,error)))
                    join_rows.append(dict(slot=slot,tick=tick,reference=label,maximum_basis_error=error))
        if inspect.digest(inspect.assets(rig))!=proof['source_asset_sha256'] or any(inspect.digest(inspect.action_record(bpy.data.actions[n]))!=h for n,h in old.items()) or len(bpy.data.actions)!=23:raise ValueError('Original seventeen source Actions/assets changed')
        candidate=out/'zangief-punches.blend';bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(candidate),relative_remap=False);bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False);rig=bpy.data.objects['HumanoidRig']
        if inspect.digest(inspect.assets(rig))!=proof['source_asset_sha256'] or any(inspect.digest(inspect.action_record(bpy.data.actions[n]))!=h for n,h in old.items()) or len(bpy.data.actions)!=23:raise ValueError('Save/readback lost original reference Actions/assets')
        for slot,row in {**proof['animations'],**{s:dict(action=r['action'],loop=PUNCHES[s]['loop']) for s,r in reports.items()}}.items():
            binary,_=export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop']);expected=(package if slot in proof['animations'] else out)/'animations'/(slot+'.bin')
            if binary!=expected.read_bytes():raise ValueError('Saved original/new punch source reexport changed: '+slot)
        if contract.inventory(package)!=seed['before']:raise ValueError('Source-only punch author changed canonical43')
        result.update(pass_all=True,candidate=str(candidate),candidate_sha256=contract.sha(candidate),source_lineage_sha256=proof['source_sha256'],
            canonical43_RAW=seed['before'],source_asset_sha256=proof['source_asset_sha256'],preserved17_actions=old,
            new6_actions={r['action']:inspect.digest(inspect.action_record(bpy.data.actions[r['action']])) for r in reports.values()},
            preserved17_native=proof['animations'],new_animation_reports=reports,actual_old_Action_count=17,actual_new_Action_count=23,
            qualified_ground_capture=str(a.ground_capture.resolve()),qualified_ground_ROM_sha256=seed['build']['rom_sha256'],
            qualified_native_proof_sha256=seed['qualified_native_proof_sha256'],dispatch_sha256=seed['dispatch_sha256'],reference_sha256=seed['reference_sha256'],plan_sha256=seed['plan_sha256'],
            source_status_ready_joins=join_rows,source_integer_construction=construction,own_guard_basis={n:[list(r) for r in m] for n,m in guard.items()},
            save_reload_all17_and_new6_reexports_passed=True,helper_sha256=contract.sha(__file__),strict522_geometry_full_movies_native_acceptance_pending=True)
        result['punch_data_sha256']=contract.sha(ROOT/'scripts/zangief/punch_data.py')
        result['native_dispatch_scope']=read(a.dispatch)['boundaries']
        result['native_dispatch_non1P_control']=read(a.dispatch)['native_non1P_bonus_control']
        save();print(json.dumps(dict(pass_all=True,source_Actions=23,preserved17=True,new_clips=6,installed=False)))
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception']);raise


if __name__=='__main__':main()
