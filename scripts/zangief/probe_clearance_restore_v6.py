"""Root-only measured channel-restore control or held fresh matched1347 study."""
import argparse,hashlib,json,os,sys,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import bpy
from mathutils import Quaternion
from scripts.zangief import ground_clearance_restore_v6 as R
from scripts.zangief import ground_clearance_rule_v6 as RULE
from scripts.zangief import probe_ground_clearance_matched_v5 as P
D,S=R.D,P.S


def frozen(ready):
    for name,value in ready['helper_sha256'].items():
        D.need(D.sha(ROOT/name)==value and D.sha(ROOT/ready['helper_archives'][name])==value,'Current/archive helper changed: '+name)
    for name,value in ready['input_sha256'].items():D.need(D.sha(ROOT/name)==value,'Frozen actual input changed: '+name)


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole heavy lease required')
    p=argparse.ArgumentParser();p.add_argument('--readiness',required=True,type=Path);p.add_argument('--mode',choices=['restore','full'],required=True)
    p.add_argument('--output',required=True,type=Path)
    for name in('restore-proof','restore-root'):p.add_argument('--'+name,type=Path)
    for name in('restore-proof-sha256','restore-root-sha256'):p.add_argument('--'+name)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);ready=D.read(a.readiness);frozen(ready)
    D.need(ready['schema']=='zangief-measured-exact-channel-restore-v6-ready'and
           ready['actual_full1347']is None,'V6 restore/full launch must not predeclare a full-study result')
    if a.mode=='restore':
        D.need(ready['actual_runtime_restore']is None and ready['actual_runtime_restore_root']is None,
               'Preserve the first actual readonly restore-control launch')
    else:
        D.need(ready['actual_runtime_restore']is not None and ready['actual_runtime_restore_root']is not None and
               ready['actual_runtime_restore']==a.restore_proof_sha256 and
               ready['actual_runtime_restore_root']==a.restore_root_sha256,
               'Full study requires a named actual-control/root-pinned launch transition')
    witness=R.causal_guard();author=D.require_study(RULE.PRIOR.W.STUDY,RULE.PRIOR.W.AUTHOR)
    out=a.output.resolve();D.need(not out.exists()and out!=D.PACKAGE and D.PACKAGE not in out.parents and
        out!=RULE.PRIOR.W.STUDY and RULE.PRIOR.W.STUDY not in out.parents,'Fresh isolated output required')
    result=dict(schema='zangief-source30-exact-channel-restore-runtime-control-v6'if a.mode=='restore'else'zangief-full1347-exact-restore-study-adapter-v6',
        diagnostic_completed=False,source_scene_saved=False,source35_authored_or_adopted=False,
        visual_or_native_or_GPU_positive=False,actual_old_witness_sha256=R.WITNESS_SHA,actual_old_root_review_sha256=R.REVIEW_SHA)
    def save():
        if out.exists():(out/'restore-control.json').write_bytes(D.encode(result))
    try:
        if a.mode=='full':
            D.need(all(x is not None for x in(a.restore_proof,a.restore_root,a.restore_proof_sha256,a.restore_root_sha256)),
                'Full study held until actual root-reviewed readonly restore control; no source authoring')
            R.RUNTIME_AUTHORITY=(a.restore_proof,a.restore_proof_sha256,a.restore_root,a.restore_root_sha256);R.require_runtime_proof()
            P.RULE=RULE;old_argv=sys.argv[:]
            try:
                sys.argv=[P.__file__,'--','--study',str(RULE.PRIOR.W.STUDY),'--author-sha256',RULE.PRIOR.W.AUTHOR,'--output',str(out)]
                P.main()
            finally:sys.argv=old_argv
            actual=D.read(out/'source-native-ground-audit.json')
            D.need(actual['pass_all']and len(actual['quarters'])==1347 and actual['rule_helper_sha256']==D.sha(RULE.__file__),
                'Actual fresh full1347 original numerical study and V6 rule required')
            result.update(diagnostic_completed=True,actual_full1347_study_sha256=D.sha(out/'source-native-ground-audit.json'),
                original_V5_numeric_audit_reused_unchanged=True,actual_runtime_restore_sha256=a.restore_proof_sha256,
                actual_runtime_restore_root_sha256=a.restore_root_sha256,restore_events=R.EVENTS,all_restores_exact=True)
            frozen(ready);save();return
        out.mkdir(parents=True,exist_ok=False)
        package_before=D.inventory(D.PACKAGE);unused,unused2,proof=D.base();profile=D.read(D.PACKAGE/'profile.json')
        bpy.ops.wm.open_mainfile(filepath=author['candidate'],load_ui=False);rig=bpy.data.objects['HumanoidRig']
        D.need(S.actions()==author['all30_actions']and S.I.digest(S.I.assets(rig))==author['source_asset_sha256'],'Actual immutable source30 required')
        S.protected23(rig,profile,proof)
        idle=S.I.sample(rig,bpy.data.actions[proof['animations']['IDLE']['action']],0);guides=S.guide(rig,idle)
        slot,tick=R.TARGET;S.I.sample(rig,bpy.data.actions[D.MOTIONS[slot]['action']],tick);baseline=R.capture(rig)
        old_original=witness['observations'][0]['bones']
        D.need(all(baseline[n]['basis_words']==R.matrix_words(row['basis'])and baseline[n]['world_words']==R.matrix_words(row['world'])
                   for n,row in old_original.items()),'All26 source original basis/world words differ from actual witness')
        result['source_original_matches_actual_old_witness_all26_words']=True;result['source_original']=baseline
        feet={side:rig.pose.bones['foot.'+side].matrix.copy()for side in'LR'}
        old_bases={b.name:b.matrix_basis.copy()for b in rig.pose.bones};S.apply(rig,old_bases)
        old_roundtrip=R.capture(rig);other=max(RULE.matrix_error(b.matrix_basis,old_bases[b.name])for b in rig.pose.bones if b.name not in RULE.MUTABLE)
        errors={side:RULE.matrix_error(rig.pose.bones['foot.'+side].matrix,feet[side])for side in'LR'}
        result.update(old_matrix_roundtrip=old_roundtrip,old_roundtrip_other=other,old_roundtrip_feet=errors,
            old_roundtrip_differences=R.compare(old_roundtrip,baseline));save()
        D.need(other==2**-24 and old_roundtrip['spine']['basis_words']==R.matrix_words(witness['observations'][1]['bones']['spine']['basis'])and
               max(errors.values())<=2e-5,'Actual measured old apply spine/whole-foot counterexample did not reproduce')
        try:D.need(other==0. and max(errors.values())<=2e-5,R.MESSAGE)
        except ValueError as error:D.need(str(error)==R.MESSAGE,'Unexpected old guard');result['old_original_compound_guard_rejected']=True
        else:raise ValueError('Original old compound guard unexpectedly accepted')
        result['baseline_restore']=R.restore(rig,baseline,'source MID18 after original failing apply')
        result['baseline_restore_all26_exact']=True
        # Execute the original zero-cost first-candidate pole and both solvers.
        legs=[];targets={}
        for side in'LR':
            g=dict(guides[side]);g['foot_target']=rig.pose.bones['foot.'+side].head.copy();g['foot_q']=feet[side].to_quaternion()
            targets[side]=g
        for side in'LR':
            g=dict(targets[side])
            axis=(g['foot_target']-rig.pose.bones['thigh.'+side].head).normalized()
            transported=g['axis'].rotation_difference(axis)@g['pole'];transported-=axis*transported.dot(axis)
            D.need(transported.length>=1e-6,'No original finite knee plane');transported.normalize();g['goal_pole']=Quaternion(axis,0.)@transported
            legs.append(S.solve_leg(rig,side,g,1.))
        other=max(RULE.matrix_error(b.matrix_basis,old_bases[b.name])for b in rig.pose.bones if b.name not in RULE.MUTABLE)
        errors={side:RULE.matrix_error(rig.pose.bones['foot.'+side].matrix,feet[side])for side in'LR'}
        result.update(original_solver_results=legs,post_original_solver_other=other,post_original_solver_feet=errors);save()
        D.need(other==0. and max(errors.values())<=2e-5,R.MESSAGE)
        result['post_original_solver_other_equals_zero']=True;chosen=R.capture(rig)
        S.I.sample(rig,bpy.data.actions[proof['animations']['IDLE']['action']],0)
        result['chosen_restore']=R.restore(rig,chosen,'chosen zero-cost own solver candidate after different actual Idle pose')
        result['chosen_restore_all26_exact']=True
        S.protected23(rig,profile,proof)
        for key,row in D.MOTIONS.items():
            packet,unused=S.export_action(profile,rig,bpy.data.actions[row['action']],loop=row['loop'])
            D.need(packet==(RULE.PRIOR.W.STUDY/'animations'/(key+'.bin')).read_bytes(),'Original source seven packet changed')
        D.need(S.actions()==author['all30_actions']and S.I.digest(S.I.assets(rig))==author['source_asset_sha256']and
               D.inventory(D.PACKAGE)==package_before and D.sha(author['candidate'])==author['candidate_sha256'],
               'Readonly control changed original30/source30/current43/old23/assets')
        frozen(ready);result.update(diagnostic_completed=True,restore_events=R.EVENTS,
            original30_Actions_assets_source30_current43_old7_and23_preserved=True,
            source30_sha256=author['candidate_sha256'],restore_helper_sha256=D.sha(R.__file__),helper_sha256=D.sha(__file__),
            full1347_source35_visual_native_GPU_accepted=False)
        save()
    except BaseException:
        result['exception']=traceback.format_exc();result['last_restore']=R.LAST_RESTORE;result['restore_events']=R.EVENTS;save();raise


if __name__=='__main__':main()
