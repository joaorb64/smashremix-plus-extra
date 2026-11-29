"""Read-only saved-source endpoint attribution; no native execution or repair."""
import argparse, hashlib, json, os, struct, sys, traceback
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.trex import rotary_motion_v2 as S
from scripts.dragonite.diagnose_native_bind_v1 import PrimaryLookup,local_matrix,sequential_point,words
import figatree as FT

STATES=(('IDLE',0),('IDLE',120),('FIVE_GUN',0),('FIVE_GUN',80),('FIVE_GUN',96))
AUTHOR=ROOT/'artifacts/trex/source-motion-v3/authoring.json'
AUDIT=ROOT/'artifacts/trex/source-motion-audit-v3/source-motion-audit.json'
FIT=ROOT/'artifacts/trex/native33-selected-world100_size025-v2'
ENC=ROOT/'artifacts/trex/original-clock-XYZ-encoded866-v1'
BANK=ROOT/'artifacts/trex/private-byte-f32-reference-bank-v1'
PREFIX=ROOT/'artifacts/trex/original-clock-native-prefix-f32-v2/native-prefix.json'
ROM=ROOT/'artifacts/subzero/builds/20261127-225356-018341/ssb64asm_extra.z64'

def word(x):return struct.unpack('>I',struct.pack('>f',float(x)))[0]
def encode(v):return json.loads(json.dumps(v,allow_nan=False))
def frozen(r):
    for table in('helper_sha256','actual_input_RAW_sha256'):
        S.need(all(S.sha(ROOT/k)==h for k,h in r[table].items()),'New exact source-only execution closure: '+table)
    for k,row in r['helper_archives'].items():
        S.need(S.sha(ROOT/row['path'])==row['sha256']==r['helper_sha256'][k],'Exact new helper archive')
    for row in r['historical_parent_helper_archives'].values():
        S.need(S.sha(ROOT/row['path'])==row['sha256'],'Preserved full old72 archive, including old native-only MIPS context')

def maximum(a,b,names=None):
    d=np.abs(np.asarray(a)-np.asarray(b));ix=np.unravel_index(d.argmax(),d.shape)
    return dict(maximum=float(d[ix]),index=[int(i)for i in ix],name=names[int(ix[0])]if names else None,
                first=float(np.asarray(a)[ix]),returned=float(np.asarray(b)[ix]))

def curve_record(c):
    return dict(path=c.data_path,index=c.array_index,extrapolation=c.extrapolation,
        modifiers=[m.type for m in c.modifiers],sampled_points=[list(k.co)for k in c.sampled_points],
        keys=[dict(co=list(k.co),left=list(k.handle_left),right=list(k.handle_right),
            interpolation=k.interpolation,left_type=k.handle_left_type,right_type=k.handle_right_type)for k in c.keyframe_points])

def raw_bone(b):
    values=dict(location=list(b.location),quaternion=list(b.rotation_quaternion),euler=list(b.rotation_euler),
                axis_angle=list(b.rotation_axis_angle),scale=list(b.scale))
    return dict(rotation_mode=b.rotation_mode,values=values,Float32_words={k:[word(x)for x in v]for k,v in values.items()})

def main():
    S.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator existing sole lease required')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--readiness',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);r=S.read(a.readiness);frozen(r)
    output=a.output.resolve();S.need(output.is_relative_to(ROOT/'artifacts/trex')and not output.exists(),'Fresh ignored read-only diagnostic output')
    output.mkdir(parents=True)
    result=dict(schema='trex-actual-saved-source43-finite-endpoint-attribution-v1',completed=False,
        source_curve_scene_packet_profile_Main_flags_clocks_or_bounds_changed=False,native_CPU_executed=False,
        actual_source_repair_native_full866_END_return_File_GPU_or_adoption=None,states=[])
    def save():(output/'finite-return-witness.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
    try:
        import bpy
        author,audit=S.read(AUTHOR),S.read(AUDIT)
        S.need(S.sha(AUTHOR)==r['actual_source_author_sha256']and S.sha(author['candidate'])==r['actual_source_scene_sha256']and
            author['saved_readback_passed']and author['actual_source_Actions']==3 and author['maximum_integer43_basis_error']==author['maximum_integer43_world_error']==0.,
            'Actual immutable source3/97x43 exact saved readback authority')
        S.need(S.sha(AUDIT)==r['actual_source_audit_sha256']and audit['measurements_completed']and audit['source_physical_pass']and
            audit['actual_quarter_poses']==866 and audit['maximum']['return_basis']==0.,'Original source43 local-basis return already passes; never relabel as authored failure')
        encoding=S.read(ENC/'original-clock-encoded866.json');prefix=S.read(PREFIX)
        S.need(S.sha(ENC/'original-clock-encoded866.json')==r['actual_encoding_sha256']and encoding['completed']and encoding['quarter_rows']==866 and
            S.sha(PREFIX)==r['actual_nine_row_prefix_sha256']and prefix['completed']and prefix['pass_prefix_only']and
            len(prefix['rows'])==9 and prefix['actual_point_queries']==26100,'Actual encoding and separate nine-row native geometry scope only')
        profile=S.read(FIT/'profile.json');rows=profile['joints'];world_ratio=profile['world_units_per_source_unit']
        S.need(len(rows)==33 and profile['own_Size']==.25 and profile['proposed_animation_flags']==8 and
            world_ratio==1091.622990330702,'Unchanged own33/Size.25/flags8 and explicit source-world units')
        fit=S.read(FIT/'selected-native33-fit.json')
        for slot,count,duration,loop in(('IDLE',17,120,True),('FIVE_GUN',16,96,False)):
            info=fit['clips'][slot];packet=FIT/'animations'/(slot+'.bin');array,_=FT.pointer_array(packet.read_bytes(),info['internal_head'])
            S.need(S.sha(packet)==info['sha256']and len(array)==33 and sum(x is not None for x in array)==count and
                info['frame_intervals']==duration and info['loop']==loop,'Exact original17/16 program domains and120/96 periods')
            new=encoding['clips'][slot]
            S.need(S.sha(new['path'])==new['sha256']and new['source_logical_duration']==duration and new['loop']==loop and
                new['flags_input_not_adopted']==8,'Exact new XYZ packets/periods/flags, not an endpoint repair')
        source_proof,bench,ledger=S.baseline(ROOT/'artifacts/trex/source-rig-v1',ROOT/'artifacts/trex/native33-feasibility-v2')
        bpy.ops.wm.open_mainfile(filepath=author['candidate'],load_ui=False)
        scene=S.SourceScene(source_proof,bench,ledger);S.validate_saved_actions(bpy,author)
        before_actions={x.name:S.action_fingerprint(x)for x in bpy.data.actions};before_assets=encode(S.assets())
        S.need(before_assets==author['preserved_assets']and (bpy.context.scene.render.fps,bpy.context.scene.render.fps_base)==(60,1.),'Exact original assets/clock before read-only evaluation')
        names=[b.name for b in scene.rig.pose.bones]
        S.need(len(names)==43 and names==list(author['preserved_assets']['rigs']['TrexAuthoringRig43']['bones']),'Actual43 source order; never substitute33 profile roles')
        result['all3_saved_action_keys_handles_markers']={x.name:dict(fingerprint=S.action_fingerprint(x),
            curves=[curve_record(c)for c in S.curves(x)],markers=[(m.name,m.frame)for m in x.pose_markers])for x in bpy.data.actions}
        arrays={};samples=[]
        with np.load(FIT/'source-native33-quarters.npz',allow_pickle=False)as z:old_source=z['source_world'].copy();packed=z['int16_vertices'].copy();floating=z['local_vertices'].copy();owners=z['owner_indices'].copy()
        with np.load(AUTHOR.parent/'original-repaired-integer43-matrices.npz',allow_pickle=False)as z:integer={k:z[k].copy()for k in z.files}
        S.need(S.sha(AUTHOR.parent/'original-repaired-integer43-matrices.npz')==author['integer43_matrix_archive_sha256'],'Exact already-measured original/repaired integer43 reference')
        for index,(slot,tick)in enumerate(STATES):
            action=bpy.data.actions[author['source43_actions'][slot]['action']]
            scene.rig.animation_data.action=action;scene.rig.animation_data.action_slot=action.slots[0]
            bpy.context.scene.frame_set(tick);bpy.context.view_layer.update()
            cloud,evaluated=scene.cloud();basis=np.asarray([np.asarray(scene.rig.pose.bones[n].matrix_basis).copy()for n in names],np.float32)
            local=np.asarray([np.asarray(scene.rig.pose.bones[n].matrix).copy()for n in names],np.float32)
            world=np.asarray([np.asarray(scene.rig.matrix_world@scene.rig.pose.bones[n].matrix).copy()for n in names],np.float32)
            skin=np.asarray([world[i].astype(float)@scene.inverse[n]@scene.inverse_rig_world for i,n in enumerate(names)])
            deform={n:skin[names.index(n)]for n in scene.positive}
            analytic=np.asarray([sum((w*(deform[n]@[*v['original_world_point'],1.])[:3]for n,w in v['original_weights']),np.zeros(3))for v in ledger])
            source_row=tick*4+(481 if slot=='FIVE_GUN'else 0)
            S.need(np.array_equal(cloud,old_source[source_row]),'Fresh all1388 evaluated points must reproduce existing saved866 source at '+slot+str(tick))
            if slot=='FIVE_GUN':
                S.need(np.array_equal(basis,integer['repaired_basis'][tick])and np.array_equal(world,integer['repaired_world'][tick]),'Fresh source43 basis/world differs from exact repaired integer archive')
            analytic_error=float(np.linalg.norm(cloud-analytic,axis=1).max())*scene.scale
            S.need(analytic_error<=.02,'Original independent blended source-skin .02 guard')
            item=dict(slot=slot,tick=tick,source_archive_row=source_row,all43_raw_channels={n:raw_bone(scene.rig.pose.bones[n])for n in names},
                source_analytic_error_in_original_native_guide=analytic_error,all1388_source_archive_components_BITEXACT=True,
                source_muzzles=scene.muzzle_points(evaluated))
            result['states'].append(item);samples.append(dict(basis=basis,pose=local,world=world,skin=skin,cloud=cloud))
            for key,value in samples[-1].items():arrays['state%d_%s'%(index,key)]=value
        comparisons=[]
        for first,end,label in((0,4,'Idle0_to_FIVE96'),(2,4,'FIVE0_to_FIVE96'),(2,3,'FIVE0_to_quiet80'),(0,1,'Idle0_to_Idle120')):
            differences={key:maximum(samples[first][key],samples[end][key],names if key!='cloud'else None)for key in('basis','pose','world','skin','cloud')}
            cloud_delta=np.linalg.norm(samples[first]['cloud']-samples[end]['cloud'],axis=1);worst=int(cloud_delta.argmax())
            comparisons.append(dict(comparison=label,all43_matrices=differences,maximum_surface_source=float(cloud_delta[worst]),
                maximum_surface_world_once=float(cloud_delta[worst])*world_ratio,worst_vertex=worst,original_vertex_ledger=ledger[worst],
                original_source_local_basis_2e_minus5_comparison=bool(differences['basis']['maximum']<=2e-5)))
        result['fresh_saved_source_comparisons']=comparisons
        graph=prefix['rows'][1]['after']['graph']['nodes']
        S.need(prefix['rows'][1]['scope']=='cold'and prefix['rows'][1]['slot']=='FIVE_GUN'and prefix['rows'][1]['tick']==0 and
            set(map(int,graph))=={0}|set(range(4,37)),'Use actual cold FIVE0 graph only, no fabricated parent/tree')
        lookup=PrimaryLookup(ROM.read_bytes())
        with np.load(BANK/'byte-scalar-arrays.npz',allow_pickle=False)as z:byte={k:z[k].copy()for k in z.files}
        native_comparisons=[]
        for who in('original','candidate'):
            values=byte[who+'_FIVE_GUN_first'];initial=values[0];returned=values[384]
            changed=np.argwhere(initial.view(np.uint32)!=returned.view(np.uint32));channel_rows=[];clouds=[]
            for joint,axis in changed:
                def sig(v):
                    sn,si=lookup.value(v);cs,ci=lookup.value(v,True)
                    return dict(sin_word=word(sn),cos_word=word(cs),sin=si,cos=ci)
                channel_rows.append(dict(joint=int(joint),game=int(joint)+4,name=rows[joint]['name'],source_role=rows[joint]['source_role'],
                    channel=('rx','ry','rz','tx','ty','tz','sx','sy','sz')[axis],initial=float(initial[joint,axis]),returned=float(returned[joint,axis]),
                    initial_word=word(initial[joint,axis]),returned_word=word(returned[joint,axis]),
                    initial_lookup=sig(initial[joint,axis]),returned_lookup=sig(returned[joint,axis])))
            S.need([(int(i),int(j))for i,j in changed]==[(15,0),(17,0)],'Actual finite return differs only in the two preserved rotor windings')
            local_deltas={}
            for tag,use_lookup in(('continuous_Float32',None),('primary_ROM_LUT_prediction',lookup)):
                states=[];local_states=[]
                for channels in(initial,returned):
                    matrices={0:local_matrix(words(graph['0']['local_TRS_words']),use_lookup),
                        **{g:local_matrix(channels[g-4],use_lookup)for g in range(4,37)}}
                    point=np.asarray([sequential_point(graph,matrices,int(owner)+4,p)for owner,p in zip(owners,packed)])*.25
                    floating_point=np.asarray([sequential_point(graph,matrices,int(owner)+4,p)for owner,p in zip(owners,floating)])*.25
                    states.append(point);local_states.append(np.asarray([matrices[g]for g in range(4,37)]))
                    arrays[who+'_'+tag+('_first'if len(states)==1 else '_returned')+'_packed_world']=point
                    arrays[who+'_'+tag+('_first'if len(states)==1 else '_returned')+'_float_local_world']=floating_point
                delta=np.linalg.norm(states[1]-states[0],axis=1);worst=int(delta.argmax())
                local_deltas[tag]=dict(maximum_local_rotation_scale=float(np.abs(local_states[1][:,:3,:3]-local_states[0][:,:3,:3]).max()),
                    maximum_surface_world=float(delta[worst]),surface_in_original_source_units=float(delta[worst])/world_ratio,
                    worst_vertex=worst,owner_index=int(owners[worst]),owner=rows[int(owners[worst])]['name'],original_vertex_ledger=ledger[worst],
                    first_world=states[0][worst].tolist(),returned_world=states[1][worst].tolist(),actual_native_query_or_source_return_credit=False)
            native_comparisons.append(dict(peer=who,all_other_channel_words_exact=True,differing_channel_words=channel_rows,diagnostics=local_deltas))
        actual=encoding['endpoint_diagnostics']['FIVE_GUN'];candidate=native_comparisons[1]['diagnostics']['primary_ROM_LUT_prediction']
        S.need(abs(candidate['maximum_surface_world']-actual['surface_return_world'])<=1e-12 and
            candidate['maximum_local_rotation_scale']==actual['rotation_scale_return'],'Reproduce existing PRIMARY-LUT endpoint diagnostic without changing source or metric')
        result['preserved_raw_byte_endpoint_diagnostics']=native_comparisons
        result['source_vs_transport_scope']=dict(original_source_local_basis_threshold=2e-5,all43_source_bones_measured=True,
            source_points=1388,source_world_units_per_source_unit=world_ratio,Size_once=.25,
            source_actual_return_and_primary_LUT_encoded_return_reported_separately=True,
            old_source_units_and_periodic_diagnostics_reused_not_reclassified=True,native_endpoint_queries=0)
        result['source_rest_all43']={n:scene.rest[n].tolist()for n in names}
        result['profile_33_source_role_mapping']=[dict(index=x['index'],game=x['engine_id'],name=x['name'],source_role=x['source_role'])for x in rows]
        S.need(before_actions=={x.name:S.action_fingerprint(x)for x in bpy.data.actions}and before_assets==encode(S.assets()),'Read-only evaluation must preserve all3 Actions/assets')
        frozen(r);np.savez_compressed(output/'finite-return-arrays.npz',**arrays)
        result.update(completed=True,scene_saved=False,all_old_sources_packets_Main_profile_flags_clocks_exact=True,
            arrays_sha256=S.sha(output/'finite-return-arrays.npz'),helper_sha256=S.sha(__file__),actual_source_author_sha256=S.sha(AUTHOR),
            actual_nine_row_prefix_sha256=S.sha(PREFIX),all_old43_source_bases_and1388_vertices_measured=True)
        save()
    except BaseException as primary:
        result['exception']=traceback.format_exc()
        try:save()
        except BaseException:primary.add_note('Secondary diagnostic save error: '+traceback.format_exc())
        raise

if __name__=='__main__':main()
