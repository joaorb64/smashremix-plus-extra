"""Read-only actual source25 Idle locals for four finite-Win CUBIC channels."""
import argparse, hashlib, json, os, sys, traceback
from pathlib import Path
import bpy
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.mises import menu_group_data_v1 as D
from scripts.mises.taunt_scene_v1 import SourceScene, actions, assets
from scripts.mises.cubic_interval import BITS, VALUE_FACTORS, RATE_FACTORS, fit_rates, encode_interval, sample_interval
from scripts.blitz_humanoid.animation import decode_tracks, unpack_pose, encode_track, serialize_tracks
from scripts.godzilla.motion_samples import sample16

SELECTED=ROOT/'artifacts/mises/selected-hold-diagnosis-v1/witness-v1/hold-witness.json'
SELECTED_SHA='96d66ca3ea72a2931f06eb63974778d93e20efe5bacb2dbccfbde6db5ac54c59'
READY=ROOT/'artifacts/mises/menu-group-hold-diagnosis-v1/readiness.json'
CHANNELS=('rx','ry','rz','tx','ty','tz','sx','sy','sz')


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator existing sole heavy lease only')
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output-dir',type=Path,required=True)
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output_dir.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(schema='mises-actual-source25-Idle26-finite-Win-hold-float-witness-v1',diagnostic_completed=False,
        source_saved=False,group_Action_authored=False,group_packet_generated_or_qualified=False,
        writer_or_source_or_hold_gate_changed=False,group_strict_visual_native_or_install_accepted=False)
    def save():(out/'idle-hold-witness.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    def guard():
        ready=D.read(READY)
        for field in('helper_sha256','actual_input_RAW_sha256'):
            for name,h in ready[field].items():D.need(D.sha(ROOT/name)==h,'Immutable float-witness input changed: '+name)
        for name,archive in ready['helper_archives'].items():
            D.need(D.sha(ROOT/archive)==ready['helper_sha256'][name],'Immutable helper archive changed: '+name)
    try:
        guard();D.need(D.sha(SELECTED)==SELECTED_SHA,'Actual selected120 source-constant Hermite counterexample required')
        selected=D.read(SELECTED)
        D.need(selected['diagnostic_completed']and selected['actual_original_hold_guard_rejected']and
               selected['first_difference']['joint']==0 and selected['differing_hold_scalars']==1026,
               'Keep actual selected root witness separate from unmeasured four-joint group')
        raw,current,record=D.baseline();bpy.ops.wm.open_mainfile(filepath=str(D.TEMPLATE/'mises.blend'),load_ui=False)
        before_actions,before_assets=actions(),assets()
        D.need(len(before_actions)==25 and set(before_actions)==set(record['preserved24_actions'])|{'MISES_DTILT_CROUCH'}and
               before_assets['core']==record['preserved_assets']and
               all(before_actions[n]['curve_fingerprint']==h for n,h in record['preserved24_actions'].items())and
               (bpy.context.scene.render.fps,bpy.context.scene.render.fps_base)==(60,1.),
               'Actual source25/old24/owned DTilt/assets/60Hz required')
        subject=SourceScene();protected=subject.reexport17()
        idle_bytes=(D.TEMPLATE/'animations/IDLE.bin').read_bytes();reference=decode_tracks(idle_bytes,26)
        idle_packed=np.array([reference[j].sample(0)for j in range(26)],int)
        idle_native=np.array([unpack_pose(row)for row in idle_packed])
        subject.select('MISES_IDLE');source=[];bases=[]
        # Every finite group hold pose is the exact Idle0 pose, not successive
        # frames of the breathing Idle loop. Sample the actual same pose five
        # times; do not substitute the profile bind or assume float identity.
        for unused in range(5):
            local,unused_skin,unused_world=subject.sample(0,reference);source.append(local)
            bases.append({b.name:np.asarray(b.matrix_basis).copy()for b in subject.rig.pose.bones})
        source=np.asarray(source)
        D.need(source.shape==(5,26,9)and np.array_equal(source,np.repeat(source[:1],5,axis=0))and
               all(all(np.array_equal(r[n],bases[0][n])for n in bases[0])for r in bases),
               'Actual repeated source Idle0 bases and all26 local channels must be constant')
        D.need(float(source[0,0,4])==selected['hold_quarters'][0]['source_first_joint_local'][4],
               'Actual own source25 Idle root must reproduce selected witness, not profile rest')
        scripts={};joint_rows=[];authored=set()
        for joint in subject.profile['joints']:
            j=joint['index'];fixed=np.repeat(idle_packed[None,j,:],2,axis=0)
            if joint['name']in D.ALLOWED:
                authored.add(j);rates=fit_rates(source[:,j],fixed);script=encode_interval(fixed,rates)
                independent=np.array([sample_interval(script,t)for t in(0.,.25,.5,.75,1.)])
                joint_rows.append(dict(joint=j,name=joint['name'],actual_source_Idle0=source[0,j].tolist(),
                    actual_native_Idle0=idle_native[j].tolist(),fixed_packed_integer_endpoints=fixed.tolist(),
                    actual_fitted_rate_words=rates.tolist(),rate_float=(rates/RATE_FACTORS).tolist(),
                    independent_Hermite_quarters=independent.tolist(),
                    differs_from_exact_native_Idle0=bool(np.any(independent!=idle_native[j])),
                    differing_channels=[CHANNELS[c]for c in range(9)if np.any(independent[:,c]!=idle_native[j,c])]))
            else:script=encode_track(fixed.tolist(),loop=False)
            scripts[j]=script
        D.need(len(authored)==4 and len(scripts)==26,'Exactly four authored CUBIC joints and22 constant programs required')
        binary=serialize_tracks(scripts,26);values=np.empty((5,26,9));import figatree as FT
        for j in range(26):
            pointer=(int.from_bytes(binary[j*4:j*4+4],'big')&65535)*4
            parsed,end=sample16(binary,pointer,5,step=.25);integer,integer_end=FT.simulate16(binary,pointer,2)
            D.need((end,integer_end,len(parsed),len(integer))==(4,1,5,2),'Actual finite one-tick diagnostic clocks changed')
            values[:,j]=[[row[b]for b in BITS]for row in parsed]
            D.need(np.array_equal(np.array([[row[b]for b in BITS]for row in integer]),
                                  np.repeat(idle_native[None,j,:],2,axis=0)),
                   'Any actual native integer Idle0 endpoint changed')
            if j not in authored:D.need(np.array_equal(values[:,j],np.repeat(idle_native[None,j,:],5,axis=0)),
                                       'Any unauthored/root STEP/WAIT channel differs')
            else:
                row=next(r for r in joint_rows if r['joint']==j)
                D.need(np.array_equal(values[:,j],np.asarray(row['independent_Hermite_quarters'])),
                       'Independent actual-stream reader differs from independent Hermite calculation')
        bad=np.argwhere(values!=idle_native[None,:,:]);first=None
        if len(bad):
            q,j,c=map(int,bad[0]);first=dict(quarter=q,tick=q/4,joint=j,name=subject.profile['joints'][j]['name'],
                channel=CHANNELS[c],expected=float(idle_native[j,c]),actual=float(values[q,j,c]))
        D.need(actions()==before_actions and assets()==before_assets and D.baseline()[0]==raw,
               'Read-only actual-float witness changed source25/old17/assets/current27/prospective41')
        guard();np.savez_compressed(out/'actual-Idle26.npz',source_Idle0_five=source,native_Idle0=idle_native,
                                   fixed_packed_Idle0=idle_packed,one_tick_actual_reader=values)
        result.update(diagnostic_completed=True,actual_source25_sha256=D.SOURCE_SHA,
            actual_selected_root_counterexample_sha256=SELECTED_SHA,actual_all26_source_Idle0=source[0].tolist(),
            actual_all26_native_Idle0=idle_native.tolist(),actual_four_CUBIC_joint_rows=joint_rows,
            actual_one_tick_source_constant_endpoint_exact_counterexample=bool(len(bad)),first_actual_interval_difference=first,
            differing_interval_scalars=int(len(bad)),original22_static_programs_including_root_exact=True,
            one_tick_diagnostic_program_SHA256=hashlib.sha256(binary).hexdigest(),
            one_tick_diagnostic_bytes=len(binary),source_or_group_packet_not_written=True,
            source_basis_Idle0_exact_and_all26_integer_endpoints_exact=True,
            actual_protected17_reexports=protected,source_old25_Actions_assets_current27_prospective41_exact=True,
            native_value_factors=VALUE_FACTORS.tolist(),native_rate_factors=RATE_FACTORS.tolist(),
            group_runtime_actual_hold_counterexample_still_required_before_any_policy=True,
            Wait275_Lose36_loop_programs_and_shared_writer_unchanged=True,
            float_archive_SHA256=D.sha(out/'actual-Idle26.npz'),helper_SHA256=D.sha(__file__))
        save()
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8');raise


if __name__=='__main__':main()
