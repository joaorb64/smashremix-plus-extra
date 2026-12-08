"""V2: evaluated-parent inverse and actual exporter full-matrix readback.

Append one four-clock victim capture Action to the original Hero source53.

Source-only study: no packet, package, native code, orientation or installation
change. A matching preview must precede any export/build proposal.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import struct
import sys
import traceback

ROOT = Path(__file__).absolute().parents[2]
sys.path[:0] = [str(ROOT),str(ROOT/'scripts/ssb64_model')]
site = ROOT/'.venv/Lib/site-packages'
if str(site) not in sys.path:
    sys.path.append(str(site))
import bpy
import numpy as np
from mathutils import Matrix
import figatree as FT
import jointanim as JA
import model_files as MF
from blend_gamespace import _GameSpace
from scripts.bomberman import author_grabs_v8 as A
from scripts.bomberman import inspect_grab_source_reach_v1 as I
from scripts.bomberman import hurt_audio_contract_v2 as V2
from scripts.bomberman.prepare import REFERENCE

SCHEMA = 'bomberman-original53-captured-body-four-clock-pitch-study-v2'
V1_HELPER_SHA = '09ac0c2b852cf0c0ec0c80ffeb32468c553e3fddab66811d4eb408fc6214ee1c'
ACTION = 'BOMBERMAN_CAPTURE_BODY_PITCH_V2'
SOURCE_SCENE_SHA = 'e00e592a0409f496e5bcca516283490ba9ef2580b78e61bbde30af067aa188de'
PACKET_SHA = '5429a9fa0aaf3c0a451f5a6d4c6e7968910d60f41e02be089486bbf297818b36'
NATIVE_SHA = 'e471793e0792d263a0b4319d0ab6ca06916e0c4c9810e86d0a18a1d50701a921'
BUILD_SHA = 'f20f99ea952955964c7f18dcaf172bc28b40af073b99a0143db0cb16d8eb1859'
PITCH_DEGREES = (0.,5.,10.,15.)
FLAGS = 0x80000001
EPS = 2e-5
RETAIN = ('BomberJetGreen','BomberJetShell')
HELPERS = ('scripts/bomberman/study_captured_body_pitch_v2.py',
    'scripts/bomberman/study_captured_body_pitch_v1.py',
    'scripts/bomberman/author_grabs_v8.py','scripts/bomberman/author.py',
    'scripts/bomberman/inspect_grab_source_reach_v1.py',
    'scripts/bomberman/hurt_audio_contract_v1.py','scripts/bomberman/hurt_audio_contract_v2.py',
    'scripts/bomberman/prepare.py','scripts/bomberman/grab_author_pair_v1.py',
    'scripts/ssb64_model/blend_gamespace.py','scripts/ssb64_model/model_files.py',
    'scripts/ssb64_model/figatree.py','scripts/ssb64_model/jointanim.py')


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def need(value,message):
    if not value:
        raise ValueError(message)


def path(value,missing=False):
    p = Path(value)
    return V2.chain(p if p.is_absolute() else Path.cwd()/p,missing=missing)


def material_users():
    owners = bpy.data.user_map()
    return {m.name:dict(users=int(m.users),fake_user=bool(m.use_fake_user),
        owners=sorted((o.bl_rna.identifier,o.name_full) for o in owners.get(m,set())))
        for m in sorted(bpy.data.materials,key=lambda m:m.name)}


def local_matrix(values):
    matrix = np.eye(4)
    matrix[:3,:3] = MF.rot_zyx(values['rx'],values['ry'],values['rz']) * [values['sx'],values['sy'],values['sz']]
    matrix[:3,3] = [values['tx'],values['ty'],values['tz']]
    return Matrix(matrix.tolist())


def worst(expected,actual):
    records = [(abs(float(expected[n][r][c]-actual[n][r][c])),n,r,c)
        for n in expected for r in range(4) for c in range(4)]
    error,name,r,c = max(records)
    return dict(error=error,bone=name,row=r,column=c,
        expected=float(expected[name][r][c]),actual=float(actual[name][r][c]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source-package','capture','native-control','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Existing sole root lease required')
    source,capture,native_path,out = (path(args.source_package),path(args.capture),
        path(args.native_control),path(args.output,True))
    need(not out.exists() and out.is_relative_to(ROOT/'artifacts/bomberman'),'Fresh own source study output required')
    for protected in (source,capture,native_path.parent,ROOT/'extra_characters/Bomberman'):
        need(not(out==protected or out.is_relative_to(protected) or protected.is_relative_to(out)),
             'Source study overlaps a protected input')
    checked = V2.guard_v2(source)
    before = dict(checked.source_files)
    need(len(before)==275 and sha(before['bomberman.blend'])==SOURCE_SCENE_SHA,'Actual original Hero source53 required')
    build_raw = path(capture/'build.json').read_bytes()
    native_raw = native_path.read_bytes()
    need(sha(build_raw)==BUILD_SHA and sha(native_raw)==NATIVE_SHA,'Exact completed matched277/V7 context required')
    build,native = json.loads(build_raw),json.loads(native_raw)
    need(build['passed'] is True and native['passed'] is True
         and native['subject']['build_sha256']==BUILD_SHA,'Actual completed context required')
    need({n:sha(b) for n,b in before.items()}==build['canonical_predecessor275_RAW'],
         'Original275 predecessor differs from the actual native subject')
    matched277_before = V2.snapshot(path(capture/'inputs'),277)
    need({n:sha(b) for n,b in matched277_before.items()}==build['source_inputs_RAW'],
         'Preserved actual matched277 source differs')
    actor_raw = path(native_path.parent/'actor.json').read_bytes()
    need(sha(actor_raw)==native['actor_sha256'],'Actual native event receipt differs')
    actor = json.loads(actor_raw)
    readback_raw = path(capture/'compiled-readback.json').read_bytes()
    need(sha(readback_raw)==build['compiled_readback_sha256'],'Actual compiled resource receipt differs')
    resources = json.loads(readback_raw)['compiled_resources']
    resource = [r for r in resources if r['alias']=='BOMBERMAN_ANIM_COMPAT_079']
    need(len(resource)==1,'Unique actual CapturePulled resource required')
    resource = resource[0]
    packet = before['animations/COMPAT_079.bin']
    need(sha(packet)==PACKET_SHA==resource['sha256'] and len(packet)==resource['bytes']==712,
         'Exact consumed original CapturePulled packet required')
    target = actor['native_two_Man']['actors'][1]['gobj']
    status = [e for e in actor['events'] if e['kind']=='SetStatus' and e['args'][:2]==[target,171]]
    need(len(status)==1,'Actual target CapturePulled status entry required')
    loads = [e for e in actor['events'] if e['kind']=='FileLoad' and e['args'][0]==resource['file_id']
        and status[0]['id'] in e['ancestry'] and e['returned']]
    need(loads,'Capture source must be joined to its actual consumed native File')
    need(sha(path(ROOT/'scripts/bomberman/study_captured_body_pitch_v1.py').read_bytes())==V1_HELPER_SHA,
         'Preserve the exact failed V1 source helper')
    helpers = {name:sha(path(ROOT/name).read_bytes()) for name in HELPERS}
    out.mkdir(parents=True,exist_ok=False)
    report = dict(schema=SCHEMA,passed=False,source_saved=False,installed=False,
        native_or_GPU_or_gameplay_accepted=False,visual_review_accepted=False,
        source275_RAW={n:sha(b) for n,b in before.items()},helpers=helpers,
        native_control_sha256=NATIVE_SHA,build_sha256=BUILD_SHA,
        consumed_capture=dict(action=171,motion=150,source_packet='animations/COMPAT_079.bin',
            source_packet_sha256=PACKET_SHA,actual_File_id=resource['file_id'],flags=FLAGS,
            frames=4,native_status_event=status[0]['id'],native_File_events=[e['id'] for e in loads],
            CaptureWait_action=172,CaptureWait_motion=-2),
        action=ACTION,pitch_degrees_by_source_clock=list(PITCH_DEGREES),
        previous_failed_helper_sha256=V1_HELPER_SHA,
        source_mapping='Parent-first global assignments with per-parent depsgraph evaluation; actual GS.sample full-matrix readback',
        scale_normalization_or_topology_change=False,
        baseline_roundtrip=[],candidate_samples=[],
        source_or_native_orientation_fix=False,
        limits=['One original-Hero victim Action; package bindings and native code remain untouched.',
            'Pitch is an authored body-joint rotation, not a TopN/root/carrier/flag correction.',
            'Native inherited facing reset remains unchanged.',
            'Source and paired host-counterfactual visual review is required before packets/builds.'])
    try:
        cfg = json.loads(before['animation_sources.json'])
        need(len(cfg['owned'])==53 and cfg['compatibility']['COMPAT_079']['flags']==FLAGS
             and cfg['compatibility']['COMPAT_079']['frames']==4,'Actual53/native4-clock metadata required')
        f = MF.load(source/'main.bin',source/'character.bin',0x420,0,8)
        decoded = FT.load(f,packet,flags=FLAGS)
        need(not decoded.get('note') and decoded['frames']==4
             and FT.joint_order(f,FLAGS)==[2,*range(4,28)],'Actual XRotN plus24-body traversal required')
        bpy.ops.wm.open_mainfile(filepath=str(source/'bomberman.blend'),load_ui=False)
        rig = bpy.data.objects['fighter']
        gs = _GameSpace.make(REFERENCE)
        need(gs is not None and gs.arm==rig,'Original selected source rig/GameSpace required')
        need(len(bpy.data.actions)==53 and ACTION not in bpy.data.actions,'Append-only original53 study required')
        need(all(rig.pose.bones[n].rotation_mode=='QUATERNION' for n in gs.bones),
             'Preserve original quaternion pose-channel contract')
        need(not any(not c.mute for b in rig.pose.bones for c in b.constraints),
             'Active pose constraints require explicit source mapping')
        gs.use(bpy.data.actions['BOMBERMAN_IDLE']); gs.sample(0); bpy.context.view_layer.update()
        old_actions = {a.name:A.digest(A.record(a)) for a in bpy.data.actions}
        old_assets = A.digest(I.asset_records(rig))
        old_users = material_users()
        physical_parents = {n:rig.data.bones[n].parent.name if rig.data.bones[n].parent else None for n in gs.bones}
        # This is precisely the effective parent selection in _GameSpace.sample.
        parents = {}
        for n in gs.bones:
            bp = rig.data.bones[n].parent
            if bp is not None and bp.name in gs.bones:
                parent = bp.name
            elif n in gs.added_parent:
                parent = gs.added_parent[n]
            else:
                pi = gs.parent.get(gs.by_name[n])
                parent = gs.nodes[pi].get('name') if pi is not None else None
            parents[n] = parent if parent in gs.bones else None
        need(parents==physical_parents,'This source study requires effective and physical parent chains to agree')
        report['effective_exporter_parents'] = parents
        report['physical_source_parents'] = physical_parents
        report['effective_and_physical_parents_equal'] = True
        native_scale_tracks = {}
        for j in f.details['hi']['joints']:
            name = f'joint_{j.index:02d}'
            rest = JA.rest_values(j)
            values = decoded['values'].get(name,{})
            native_scale_tracks[name] = [[values.get(k,[rest[k]]*4)[fr]
                for k in ('sx','sy','sz')] for fr in range(4)]
        need(all(struct.pack('>f',x)==bytes.fromhex('3f800000')
            for rows in native_scale_tracks.values() for row in rows for x in row),
            'Actual inherited capture body scale words must remain unit')
        report['native_body_scale_tracks'] = native_scale_tracks
        report['all_native_body_scale_words_unit'] = True
        def exported_pose(frame):
            return {n:Matrix(m.tolist()) for n,m in gs.sample(frame).items()}
        def source_scale_triples():
            return {n:list(rig.pose.bones[n].scale) for n in gs.bones}
        def expected_pose(frame,pitch):
            local = {}
            for j in f.details['hi']['joints']:
                name = f'joint_{j.index:02d}'
                v = JA.rest_values(j)
                v.update({k:seq[frame] for k,seq in decoded['values'].get(name,{}).items()})
                if j.index==0:
                    v['rx'] += math.radians(pitch)
                local[name] = local_matrix(v)
            for name in ('TransN','XRotN','YRotN'):
                v = dict(tx=0.,ty=0.,tz=0.,rx=0.,ry=0.,rz=0.,sx=1.,sy=1.,sz=1.)
                v.update({k:seq[frame] for k,seq in decoded['values'].get(name,{}).items()})
                local[name] = local_matrix(v)
            need(set(gs.bones)==set(local),'Actual full25/common source mapping differs')
            return local
        def apply_pose(local):
            rig.animation_data.action = None
            world,visiting = {},set()
            def get(name):
                need(name not in visiting,'Cyclic source rig')
                if name in world:
                    return world[name]
                visiting.add(name)
                parent = parents[name]
                world[name] = get(parent)@local[name] if parent in local else local[name]
                visiting.remove(name)
                return world[name]
            for name in sorted(local,key=lambda n:len(rig.data.bones[n].parent_recursive)):
                rig.pose.bones[name].matrix = gs.A@get(name)@gs.Ai@gs.corr[name]
                # PoseBone.matrix is converted to channels against its evaluated
                # parent. Evaluate now, before assigning any physical child.
                bpy.context.view_layer.update()
            return exported_pose(frame)
        # Prove every unmodified native clock before attempting the new gesture.
        for frame in range(4):
            base = expected_pose(frame,0.)
            actual = apply_pose(base)
            witness = worst(base,actual)
            report['baseline_roundtrip'].append(dict(clock=frame,worst=witness,
                native_body4_T=list(base['joint_00'].translation),
                source_body4_T=list(actual['joint_00'].translation),
                source_local={n:I.matrix(m) for n,m in actual.items()},
                actual_source_pose_scale_triples=source_scale_triples(),
                exporter_snapped=sorted(gs.snapped)))
            need(witness['error']<=EPS,'Full native-to-source inverse roundtrip exceeds2e-5')
        report['all4_baseline_roundtrips_passed'] = True
        candidate_channels = []
        for frame,pitch in enumerate(PITCH_DEGREES):
            desired = expected_pose(frame,pitch)
            actual = apply_pose(desired)
            witness = worst(desired,actual)
            need(witness['error']<=EPS,'Candidate source mapping exceeds2e-5')
            report['candidate_samples'].append(dict(clock=frame,pitch_degrees=pitch,worst=witness,
                source_local={n:I.matrix(m) for n,m in actual.items()},
                actual_source_pose_scale_triples=source_scale_triples(),
                exporter_snapped=sorted(gs.snapped)))
            candidate_channels.append({b.name:(b.location.copy(),b.rotation_quaternion.copy(),b.scale.copy())
                for b in rig.pose.bones})
        action = bpy.data.actions.new(ACTION); action.use_fake_user=True
        action.use_frame_range=True; action.frame_start=0; action.frame_end=3
        for key,value in dict(n64_flags='80000001',n64_loop=False,bomberman_ticks=3,
                bomberman_source_role='victim_capture',bomberman_private_pitch_study=True).items():
            action[key]=value
        gs.use(action)
        for frame,channels in enumerate(candidate_channels):
            bpy.context.scene.frame_set(frame)
            for b in rig.pose.bones:
                b.location,b.rotation_quaternion,b.scale = channels[b.name]
                for prop in ('location','rotation_quaternion','scale'):
                    b.keyframe_insert(prop,frame=frame,group=b.name)
        for curve in A.curves(action):
            for key in curve.keyframe_points:
                key.interpolation='LINEAR'
        action.pose_markers.new('native_capture_begin').frame=0
        action.pose_markers.new('retained_CaptureWait_pose').frame=3
        report['keyed_samples'] = []
        for frame in range(4):
            actual = exported_pose(frame)
            witness = worst(expected_pose(frame,PITCH_DEGREES[frame]),actual)
            report['keyed_samples'].append(dict(clock=frame,worst=witness,
                actual_source_pose_scale_triples=source_scale_triples(),
                exporter_snapped=sorted(gs.snapped)))
            need(witness['error']<=EPS,'Keyed candidate readback differs')
        action_sha = A.digest(A.record(action))
        gs.use(bpy.data.actions['BOMBERMAN_IDLE']);gs.sample(0);bpy.context.view_layer.update()
        need(len(bpy.data.actions)==54 and all(A.digest(A.record(bpy.data.actions[n]))==h
            for n,h in old_actions.items()),'Original53 Actions changed')
        need(A.digest(I.asset_records(rig))==old_assets,'Selected source assets/rig/pixels changed')
        need(material_users()==old_users,'Source material ownership changed')
        # Same explicit two orphan-material retention policy as the saved55 study.
        for name in RETAIN:
            bpy.data.materials[name].use_fake_user=True
        expected_users = material_users()
        need(all(expected_users[n]==row for n,row in old_users.items() if n not in RETAIN),
             'Unrelated material persistence changed')
        need(A.digest(I.asset_records(rig))==old_assets,'Material content changed')
        candidate = out/'bomberman-captured-body-pitch-source54.blend'
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(candidate),relative_remap=False)
        candidate_sha=sha(candidate.read_bytes())
        bpy.ops.wm.open_mainfile(filepath=str(candidate),load_ui=False)
        rig=bpy.data.objects['fighter'];gs=_GameSpace.make(REFERENCE)
        need(len(bpy.data.actions)==54 and all(A.digest(A.record(bpy.data.actions[n]))==h
            for n,h in old_actions.items()),'Saved source54 changed an original Action')
        need(A.digest(A.record(bpy.data.actions[ACTION]))==action_sha,'New Action did not survive save/reload')
        gs.use(bpy.data.actions['BOMBERMAN_IDLE']);gs.sample(0);bpy.context.view_layer.update()
        need(A.digest(I.asset_records(rig))==old_assets and material_users()==expected_users,
             'Saved source54 asset/material readback differs')
        saved=[];gs.use(bpy.data.actions[ACTION])
        for frame in range(4):
            local=exported_pose(frame)
            witness=worst(expected_pose(frame,PITCH_DEGREES[frame]),local)
            saved.append(dict(clock=frame,pitch_degrees=PITCH_DEGREES[frame],worst=witness,
                source_local={n:I.matrix(m) for n,m in local.items()},
                actual_source_pose_scale_triples=source_scale_triples(),
                exporter_snapped=sorted(gs.snapped)))
            need(witness['error']<=EPS,'Saved candidate source/native mapping differs')
        report.update(passed=True,source_saved=True,candidate=str(candidate),candidate_sha256=candidate_sha,
            source_Actions=54,original53_Action_records=old_actions,assets_sha256=old_assets,
            action_record_sha256=action_sha,saved_source_samples=saved,
            exact_common_prefix_bodyT_scales_expected=True,
            explicit_material_retention={'before':{n:old_users[n] for n in RETAIN},
                'after':{n:expected_users[n] for n in RETAIN}},
            source_native_axis_roundtrip_all4=True,paired_counterfactual_and_source_visual_review_pending=True)
    except BaseException:
        report['exception']=traceback.format_exc()
        raise
    finally:
        primary=sys.exc_info()[1];checks={};errors=[]
        for name,fn in (
            ('original275_RAW_exact',lambda:V2.snapshot(source,275)==before),
            ('matched277_RAW_exact',lambda:V2.snapshot(path(capture/'inputs'),277)==matched277_before),
            ('build_receipt_exact',lambda:path(capture/'build.json').read_bytes()==build_raw),
            ('native_V7_receipt_exact',lambda:native_path.read_bytes()==native_raw),
            ('native_actor_receipt_exact',lambda:path(native_path.parent/'actor.json').read_bytes()==actor_raw),
            ('compiled_resource_receipt_exact',lambda:path(capture/'compiled-readback.json').read_bytes()==readback_raw),
            ('declared_helpers_exact',lambda:helpers=={n:sha(path(ROOT/n).read_bytes()) for n in HELPERS})):
            try:
                checks[name]=fn()
            except Exception as error:
                errors.append(name+': '+repr(error))
        report['final_protection']=dict(checks=checks,errors=errors)
        if primary is not None or errors or not all(checks.values()):
            report['passed']=False
        with (out/'capture-body-study.json').open('x',encoding='utf-8') as stream:
            json.dump(report,stream,indent=2,allow_nan=False);stream.write('\n')
        if primary is None:
            need(report['passed'],'Source study input protection failed')
    print(json.dumps(dict(passed=report['passed'],candidate=report.get('candidate'),source_Actions=54)))


if __name__=='__main__':
    main()
