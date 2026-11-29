"""Read-only saved Run7.75/8/8.25 whole-surface/grid/codec attribution."""
import argparse,json,math,os,struct,sys,traceback
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix,Vector,Euler
ROOT=Path.cwd().resolve();sys.path[:0]=[str(Path(__file__).parent),str(ROOT)]
from scripts.achilles import ground_reach_data_v4 as D
from scripts.achilles import ground_reach_scene_v4 as S
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose,pack_pose,FACTORS,CHANNELS
from scripts.achilles.native_audit import worlds,local as channel_matrix,multiply

STUDY=ROOT/'artifacts/achilles/ground-study-source-v4'
PINS={'authoring.json':'8d9224b45b797652d53d1b12ed21417d262007335a5833c70061f2dd5ae1dfe1',
      'achilles-ground-study.blend':'0a17f0d2252d659998df18ee0401f72518fa58f9838491ed1b503f9cc1d3f37d',
      'source-packed-audit.json':'f792cef28212836633b4e0e3e27a3c391f03ba69e35388cef9d9ccdaa9c35cd1'}
SLOT='GROUND_RUN';TICKS=(0.,7.75,8.,8.25)


def vector(v):return [float(x)for x in v]
def matrix(v):return [[float(x)for x in row]for row in v]
def length(v):return float(np.linalg.norm(v))


def fk(profile,values):
    """Offline attribution only, same analytic scalar FK as existing reader."""
    result=[]
    for j,v in zip(profile['joints'],values):
        m=channel_matrix(v);parent=j['parent'];result.append(m if parent is None else multiply(result[parent],m))
    return [Matrix(m)for m in result]


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator existing sole lease only')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output-dir',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output_dir.resolve();out.mkdir(parents=True,exist_ok=False)
    r=dict(schema='achilles-source55-run8-grid-codec-readonly-witness-v1',diagnostic_completed=False,rows=[],
        source_or_packet_or_pose_changed=False,full1319_or_native_CPU_or_GPU_positive=False,
        counterfactuals_are_attribution_only_and_never_acceptance=True)
    def save():(out/'run-codec-witness.json').write_text(json.dumps(r,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    try:
        D.need(all(D.sha(STUDY/n)==h for n,h in PINS.items()),'Actual source55/author/negative immutable pins required')
        failure=D.read(STUDY/'source-packed-audit.json')
        D.need(not failure['pass_all']and len(failure['samples'])==1076 and len(failure['joins'])==8 and
               (failure['samples'][-1]['slot'],failure['samples'][-1]['tick'])==(SLOT,7.75),
               'Preserved actual RUN8 failure1076 rows/eight joins required')
        before=D.inventory();refs=D.reference_inventory();author=D.require_study(STUDY,PINS['authoring.json'])
        bpy.ops.wm.open_mainfile(filepath=str(STUDY/'achilles-ground-study.blend'),load_ui=False)
        scene,rig=bpy.context.scene,bpy.data.objects['HumanoidRig'];profile=S.load_profile(D.PACKAGE/'profile.json');D.require_mapping(profile)
        old_actions=S.actions();old_assets=D.digest(S.assets(rig))
        D.need(old_actions==author['all55_Actions']and old_assets==author['original_assets_sha256']and
               (scene.render.fps,scene.render.fps_base)==(60,1.),'Exact source55 assets/Actions/60Hz required')
        data=(STUDY/'animations'/f'{SLOT}.bin').read_bytes()
        D.need(D.sha(STUDY/'animations'/f'{SLOT}.bin')==author['actions'][SLOT]['sha256'],'Actual Run packet changed')
        tracks=decode_tracks(data,26);duration=D.MOTIONS[SLOT]['duration']
        D.need(duration==32 and all(t.duration==32 and t.loop for t in tracks.values()),'Original Run32 LOOP retained')
        main=(D.PACKAGE/'main.bin').read_bytes();size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0]
        C=Matrix(profile['authoring_to_runtime']).to_4x4();Ci=C.inverted();rest=runtime_world_matrices(profile)
        inv=[m.inverted()for m in rest];bone_inv=[rig.data.bones[j['name']].matrix_local.inverted()for j in profile['joints']]
        owners={j['name']:j['index']for j in profile['joints']};mapping=[];objects={};feet={s:[]for s in'LR'}
        for obj in scene.objects:
            if obj.type!='MESH':continue
            start=len(mapping)
            for vi,v in enumerate(obj.data.vertices):
                weights=[(obj.vertex_groups[g.group].name,g.weight)for g in v.groups if g.weight>1e-6]
                D.need(len(weights)==1 and abs(weights[0][1]-1)<1e-6,'Unchanged one-owner source skin required')
                owner=owners[weights[0][0]];q=inv[owner]@C@obj.matrix_world@v.co;rounded=Vector(tuple(round(x)for x in q))
                D.need(all(-32768<=x<=32767 for x in rounded),'Actual VTX coordinate outside signed16')
                mapping.append((obj.name,vi,owner,q,rounded))
                for side in'LR':
                    if weights[0][0]=='foot.'+side:feet[side].append(len(mapping)-1)
            objects[obj.name]=(start,len(mapping))
        D.need(len(mapping)==6695 and all(feet.values()),'All6695 original points/full feet required')
        owner_ids=np.array([x[2]for x in mapping]);local_points=np.array([tuple(x[3])for x in mapping])
        words=np.array([tuple(x[4])for x in mapping],dtype=np.int16)
        action=bpy.data.actions[author['actions'][SLOT]['action']]
        def source_at(tick):
            S.bind(rig,action,tick);graph=bpy.context.evaluated_depsgraph_get();evaluated=rig.evaluated_get(graph)
            sw=[C@evaluated.pose.bones[j['name']].matrix@bone_inv[j['index']]@Ci@rest[j['index']]for j in profile['joints']]
            cloud=[]
            for name in objects:
                obj=bpy.data.objects[name].evaluated_get(graph);mesh=obj.to_mesh()
                try:
                    D.need(len(mesh.vertices)==objects[name][1]-objects[name][0],'Evaluated source topology/cardinality changed')
                    cloud.extend(size*(C@obj.matrix_world@v.co)for v in mesh.vertices)
                finally:obj.to_mesh_clear()
            return sw,cloud
        # Reconstruct only source channel samples, not an export. This is the
        # original Euler-continuity/rounding rule at all33 integer ticks.
        integer_values=[];previous=[None]*26;integer_words=[]
        for tick in range(33):
            sw,unused=source_at(tick);values=[];packed=[]
            for j in profile['joints']:
                i,parent=j['index'],j['parent'];m=sw[i]if parent is None else sw[parent].inverted()@sw[i]
                angles=m.to_euler('XYZ')if previous[i]is None else m.to_euler('XYZ',previous[i]);previous[i]=angles.copy()
                value=(*angles,*m.translation,*m.to_scale());values.append(value);packed.append(pack_pose(value))
                D.need(packed[-1]==tracks[i].sample(tick),'Actual source integer packing differs from retained packet')
            integer_values.append(values);integer_words.append(packed)
        integer_values=np.asarray(integer_values);integer_words=np.asarray(integer_words,dtype=np.int16)
        hurt=[];attr=profile['engine']['attribute_offset']
        for i in range(11):
            joint,placement,grab,*floats=struct.unpack_from('>3i6f',main,attr+0x104+i*0x24)
            if joint<0:continue
            D.need(4<=joint<30,'Original owned hurt joint mapping')
            center=Vector(floats[:3]);half=Vector(floats[3:])/2
            hurt.append((joint-4,[center+Vector((x*half.x,y*half.y,z*half.z))for x in(-1,1)for y in(-1,1)for z in(-1,1)]))
        archive={'owner_ids':owner_ids,'source_local':local_points,'VTX_int16':words,
            'source_integer_values33':integer_values,'source_packed_integer_words33':integer_words}
        baseline=None
        for row_index,tick in enumerate(TICKS):
            sw,skin=source_at(tick);native=[Matrix(m)for m in worlds(profile,data,tick)]
            decoded=np.array([unpack_pose(tracks[i].sample(tick))for i in range(26)])
            source_values=[];locals_source=[]
            for j in profile['joints']:
                i,parent=j['index'],j['parent'];m=sw[i]if parent is None else sw[parent].inverted()@sw[i]
                e=m.to_euler('XYZ',Euler(decoded[i,:3],'XYZ'));source_values.append([*e,*m.translation,*m.to_scale()]);locals_source.append(m)
            source_values=np.asarray(source_values)
            translation_only=decoded.copy();translation_only[:,3:6]=source_values[:,3:6]
            rotation_only=decoded.copy();rotation_only[:,:3]=source_values[:,:3]
            cases={'actual_source_rigid_float':sw,'actual_source_rigid_rounded':sw,'actual_decoded_rounded':native,
                'counterfactual_all_source_channels_rounded':fk(profile,source_values),
                'counterfactual_source_translation_only_rounded':fk(profile,translation_only),
                'counterfactual_source_rotation_only_rounded':fk(profile,rotation_only)}
            clouds={'actual_source_skin':np.array([tuple(v)for v in skin])}
            for label,frames in cases.items():
                points=[size*(frames[o]@(p if label=='actual_source_rigid_float'else q))for name,vi,o,p,q in mapping]
                clouds[label]=np.array([tuple(v)for v in points])
            actual=clouds['actual_decoded_rounded'];skin_array=clouds['actual_source_skin'];floating=clouds['actual_source_rigid_float'];rounded=clouds['actual_source_rigid_rounded']
            total_dist=np.linalg.norm(actual-skin_array,axis=1);motion_dist=np.linalg.norm(actual-rounded,axis=1)
            rigid_dist=np.linalg.norm(floating-skin_array,axis=1);grid_dist=np.linalg.norm(rounded-floating,axis=1)
            # Exact strict metric uses the same mathutils Float32 vector
            # subtraction/length path as the failed audit.
            packed_vectors=[size*(native[o]@q)for name,vi,o,p,q in mapping]
            strict_total=max((a-b).length for a,b in zip(skin,packed_vectors))
            strict_motion=max((size*(sw[o]@q)-packed_vectors[i]).length for i,(name,vi,o,p,q)in enumerate(mapping))
            strict_rigid=max((skin[i]-size*(sw[o]@p)).length for i,(name,vi,o,p,q)in enumerate(mapping))
            hurt_error=max((size*(sw[j]@p)-size*(native[j]@p)).length for j,corners in hurt for p in corners)
            soles=[{s:min(cloud[i,1]for i in feet[s])for s in'LR'}for cloud in(skin_array,actual)]
            floors=[float(cloud[:,1].min())for cloud in(skin_array,actual)]
            if baseline is None:baseline=(soles,floors)
            stance=max([abs(soles[k][s]-baseline[0][k][s])for s in'LR'if D.swing(SLOT,tick,s)['stance']for k in range(2)]+[0.])
            worst=int(np.argmax(total_dist));name,vi,owner,local_point,q=mapping[worst]
            path=[];node=owner
            while node is not None:path.append(node);node=profile['joints'][node]['parent']
            channel_rows=[];t0=math.floor(tick);t1=min(t0+1,32);alpha=tick-t0
            for j in profile['joints']:
                i=j['index'];source_linear=(1-alpha)*integer_values[t0,i]+alpha*integer_values[t1,i]
                segment=next((s for s in tracks[i].segments if s.start<=tick<s.end),None)
                channel_rows.append(dict(joint=i,name=j['name'],in_worst_owner_ancestor_path=i in path,
                    source_float=source_values[i].tolist(),decoded_values=decoded[i].tolist(),
                    actual_decoded_packed_values=list(tracks[i].sample(tick)),
                    previous_integer=t0,next_integer=t1,previous_source_values=integer_values[t0,i].tolist(),next_source_values=integer_values[t1,i].tolist(),
                    previous_signed16_words=integer_words[t0,i].tolist(),next_signed16_words=integer_words[t1,i].tolist(),
                    source_float_minus_decoded=(source_values[i]-decoded[i]).tolist(),
                    actual_source_minus_float_endpoint_linear=(source_values[i]-source_linear).tolist(),
                    actual_decoded_segment=(dict(start=segment.start,end=segment.end,initial=segment.initial,target=segment.target,
                        amount=(tick-segment.start)/(segment.end-segment.start))if segment is not None else None),
                    source_local=matrix(locals_source[i]),source_world=matrix(sw[i]),decoded_world=matrix(native[i])))
            vectors=dict(rigid=floating[worst]-skin_array[worst],grid=rounded[worst]-floating[worst],
                decoded_motion=actual[worst]-rounded[worst],total=actual[worst]-skin_array[worst])
            closure=vectors['rigid']+vectors['grid']+vectors['decoded_motion']-vectors['total']
            D.need(length(closure)<=1e-9,'Actual rigid/grid/codec vectors fail full error closure')
            per_owner=[]
            for owner_id in sorted(set(owner_ids.tolist())):
                ids=np.where(owner_ids==owner_id)[0];wi=int(ids[np.argmax(total_dist[ids])])
                per_owner.append(dict(owner=owner_id,bone=profile['joints'][owner_id]['name'],vertices=len(ids),
                    maximum_total=float(total_dist[ids].max()),maximum_motion=float(motion_dist[ids].max()),
                    maximum_grid=float(grid_dist[ids].max()),maximum_rigid=float(rigid_dist[ids].max()),
                    worst_point=[mapping[wi][0],mapping[wi][1]]))
            record=dict(tick=tick,all6695_evaluated=True,strict_metrics=dict(total=strict_total,motion=strict_motion,
                rigid=strict_rigid,hurt_corner_error=hurt_error,stance=stance,floor_delta=min(x-y for x,y in zip(floors,baseline[1]))),
                worst=dict(object=name,vertex=vi,owner=owner,bone=profile['joints'][owner]['name'],
                    source_local=vector(local_point),VTX_signed16_words=[int(x)for x in q],source_world=skin_array[worst].tolist(),
                    source_rigid_float=floating[worst].tolist(),source_rounded_VTX=rounded[worst].tolist(),decoded_native=actual[worst].tolist(),
                    vectors={k:v.tolist()for k,v in vectors.items()},vector_lengths={k:length(v)for k,v in vectors.items()},
                    closure_error=length(closure),owner_ancestor_path=path),
                worst_motion=dict(index=int(np.argmax(motion_dist)),object=mapping[int(np.argmax(motion_dist))][0],
                    vertex=mapping[int(np.argmax(motion_dist))][1],owner=mapping[int(np.argmax(motion_dist))][2],
                    maximum=float(motion_dist.max())),
                counterfactual_maximum_total={k:float(np.linalg.norm(v-skin_array,axis=1).max())for k,v in clouds.items()if k.startswith('counterfactual')},
                per_owner=per_owner,all26_source_and_decoded_channels=channel_rows,
                phase_stance={s:D.swing(SLOT,tick,s)['stance']for s in'LR'},source_and_packed_soles=soles)
            r['rows'].append(record)
            for label,cloud in clouds.items():archive[f'row{row_index}_{label}']=cloud
            archive[f'row{row_index}_source_world26']=np.array([matrix(m)for m in sw]);archive[f'row{row_index}_decoded_world26']=np.array([matrix(m)for m in native])
            save()
        failed=next(row for row in r['rows']if row['tick']==8.)['strict_metrics']
        D.need(abs(failed['total']-2.1305659342954693)<=2e-5 and abs(failed['motion']-1.3530827107935197)<=2e-5 and
               failed['stance']<=2 and failed['floor_delta']>=-2,'Actual failedTOTAL/motion and improved stance must reproduce')
        D.need(S.actions()==old_actions and D.digest(S.assets(rig))==old_assets and D.inventory()==before and
               D.reference_inventory()==refs and all(D.sha(STUDY/n)==h for n,h in PINS.items()),
               'Readonly witness changed source/Actions/assets/packet/reference/current86')
        np.savez_compressed(out/'whole-clouds.npz',**archive)
        (out/'point-identity.json').write_text(json.dumps([dict(object=n,vertex=i,owner=o)for n,i,o,p,q in mapping],indent=2)+'\n',encoding='utf-8')
        r.update(diagnostic_completed=True,actual_source55_sha256=PINS['achilles-ground-study.blend'],actual_author_sha256=PINS['authoring.json'],
            actual_negative_audit_sha256=PINS['source-packed-audit.json'],actual_packet_sha256=author['actions'][SLOT]['sha256'],
            actual_Size_once=size,actual_evaluated_vertices=6695,source33_integer_26x9_words_exact=True,channels=list(CHANNELS),value_factors=list(FACTORS),
            all4_clouds_per_representation_saved_losslessly=True,cloud_npz_sha256=D.sha(out/'whole-clouds.npz'),
            point_identity_sha256=D.sha(out/'point-identity.json'),no_export_reencoding_Bpy_save_or_native_execution=True,
            unchanged_source55_old53_old52_packets_current86=True,helper_sha256=D.sha(__file__))
        save()
    except BaseException:
        r['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(r['exception'],encoding='utf-8');raise


if __name__=='__main__':main()
