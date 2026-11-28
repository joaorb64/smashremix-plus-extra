"""Blender author/audit seed scaffold, gated on actual source inspection.

No CLI, source save or Action creation. The later author consumes measured
Actions, arm anatomy, exact Idle bases and fitted native CrouchWait bases.
Missing/failed inspector output is an error, never a guessed rest fallback.
"""
import hashlib,json,math
from pathlib import Path
import bpy
from mathutils import Matrix
from scripts.zangief import inspect_tilt_source as inspect
from scripts.zangief.tilt_data import TILTS,validate_reference
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))

def consume_measurements(folder):
    folder=Path(folder);source=read(folder/'source-inspection.json');crouch=read(folder/'source-crouch-inspection.json')
    if not source['pass_all']or not crouch['pass_all']or source['source_saved']or crouch['source_saved']:raise ValueError('Actual passed read-only source and fitted CrouchWait inspection required')
    if source['source_sha256']!=inspect.SOURCE or crouch['source_sha256']!=inspect.SOURCE or crouch['source_inspection_sha256']!=sha(folder/'source-inspection.json'):raise ValueError('Measured saved source/endpoint identity mismatch')
    if source['actual_source_Action_count']!=len(source['all_actual_Actions'])or len(source['all9_source_reexports'])!=9:raise ValueError('Actual Action count must be measured; all nine old native bindings remain required')
    if crouch['actual_source_to_native_CrouchWait0_max_vertex']>2 or crouch['immutable_basis_error']>2e-5 or crouch['fixed_source_location_error_m']>2e-5:raise ValueError('Measured source CrouchWait compatibility did not pass unchanged bounds')
    if min(crouch['source_body_floor_delta'],crouch['native_body_floor_delta'],*crouch['source_soles'].values(),*crouch['native_soles'].values())< -2 or max(map(abs,[*crouch['source_soles'].values(),*crouch['native_soles'].values()]))>2:raise ValueError('Actual selected source endpoint plant/floor proof required')
    if len(source['canonical33_RAW'])!=33 or any(sha(inspect.PACKAGE/n)!=h for n,h in source['canonical33_RAW'].items()):raise ValueError('All33 current selected inputs must remain RAW exact')
    # These bases are the measured outputs, not reconstructed guesses from a
    # generic humanoid or decoded rest alone.
    references={'IDLE0':{n:Matrix(m)for n,m in source['source_Idle_samples']['0']['basis'].items()},'CROUCH_WAIT0':{n:Matrix(m)for n,m in crouch['fitted_source_basis'].items()}}
    return source,crouch,references

def load_author_seed(folder,reference):
    """Open the pinned selected scene and return actual measured author inputs."""
    source,crouch,references=consume_measurements(folder);validate_reference(reference)
    bpy.ops.wm.open_mainfile(filepath=str(inspect.PACKAGE/'zangief.blend'),load_ui=False)
    rig=bpy.data.objects['HumanoidRig'];profile=load_profile(inspect.PACKAGE/'profile.json')
    current={a.name:inspect.digest(inspect.action_record(a))for a in bpy.data.actions}
    if current!=source['all_actual_Actions']or inspect.digest(inspect.assets(rig))!=source['all_source_assets_sha256']:raise ValueError('Actual saved persistent Actions/assets differ from measured source')
    if any(row['action']in current for row in TILTS.values()):raise ValueError('Never overwrite an existing source Action')
    names={j['name']for j in profile['joints']}
    if any(set(values)!=names for values in references.values()):raise ValueError('Measured complete native-rig endpoint bases required')
    old_native={}
    for slot,row in source['all9_source_reexports'].items():
        action=bpy.data.actions[row['action']];binary,report=export_action(profile,rig,action,loop=row['report']['loop'])
        if binary!=(inspect.PACKAGE/'animations'/(slot+'.bin')).read_bytes()or hashlib.sha256(binary).hexdigest()!=row['sha256']:raise ValueError('Actual old source reexport changed: '+slot)
        old_native[slot]=row['sha256']
    # Derive guides separately from each actual endpoint. Do not assign Idle
    # anatomy/roll to CrouchWait, and never silently select a degenerate pole.
    guides={}
    for ref,values in references.items():
        rig.animation_data.action=None
        for b in rig.pose.bones:b.matrix_basis=values[b.name]
        bpy.context.view_layer.update();guides[ref]={}
        for side in('L','R'):
            upper,forearm,hand=[rig.pose.bones[n+'.'+side]for n in('upper_arm','forearm','hand')]
            a,b,c=upper.head.copy(),forearm.head.copy(),hand.head.copy();axis=(c-a).normalized();pole=(b-a)-axis*(b-a).dot(axis)
            guides[ref][side]=dict(shoulder=a,elbow=b,wrist=c,upper_length_m=(b-a).length,lower_length_m=(c-b).length,source_pole=pole,source_pole_magnitude_m=pole.length,source_pole_degenerate=pole.length<1e-5,authored_fallback_pole_used=False,upper_basis=upper.matrix.copy(),lower_basis=forearm.matrix.copy(),hand_basis=hand.matrix.copy())
            if min(guides[ref][side]['upper_length_m'],guides[ref][side]['lower_length_m'])<=1e-5:raise ValueError('Actual source arm anatomy is degenerate')
    return dict(rig=rig,profile=profile,source_proof=source,crouch_proof=crouch,references=references,guides=guides,old_actions=current,old_native=old_native,asset_sha256=source['all_source_assets_sha256'],old_Action_count=len(current),expected_new_Action_count=len(current)+len(TILTS))

def assert_preserved(seed):
    """Author/audit postcondition scaffold; no source save or acceptance claim."""
    if inspect.digest(inspect.assets(seed['rig']))!=seed['asset_sha256']:raise ValueError('Acquired mesh/UVs/four skins/rest rig/material state changed')
    if any(inspect.digest(inspect.action_record(bpy.data.actions[n]))!=h for n,h in seed['old_actions'].items()):raise ValueError('An actual measured old Action/marker/key changed')
    if any(sha(inspect.PACKAGE/n)!=h for n,h in seed['source_proof']['canonical33_RAW'].items()):raise ValueError('Canonical selected package must remain RAW unchanged during source study')
    return True
