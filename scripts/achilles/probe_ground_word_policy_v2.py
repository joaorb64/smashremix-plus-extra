"""Finite Run24..26 two-source-word interval; retain the actual Run8 policy."""
import argparse,json,os,struct,sys,traceback
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix,Vector
ROOT=Path.cwd().resolve();sys.path[:0]=[str(Path(__file__).parent),str(ROOT)]
from scripts.achilles import ground_reach_data_v4 as D
from scripts.achilles import ground_reach_scene_v4 as S
from scripts.achilles import ground_word_policy_v2 as P
from scripts.achilles import ground_word_export_contract_v2 as WC
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.achilles.native_audit import worlds


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator existing sole lease only')
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output-dir',type=Path,required=True)
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output_dir.resolve();out.mkdir(parents=True,exist_ok=False)
    r=dict(schema='achilles-source55-retained-word8-Run25-second-word-adjacent-interval-v2',pass_interval_only=False,rows=[],
        full1319_or_visual_or_native_CPU_or_GPU_positive=False,source_pose_physics_or_limits_changed=False)
    def save():(out/'interval-study.json').write_text(json.dumps(r,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    try:
        author=P.guard();unused,current_export=WC.require_export(P.CURRENT,P.CURRENT_EXPORT)
        before=D.inventory();references=D.reference_inventory();current_files=WC.inventory(P.CURRENT)
        oldfiles={str(q):D.sha(q)for q in P.STUDY.rglob('*')if q.is_file()}
        profile=S.load_profile(D.PACKAGE/'profile.json');D.require_mapping(profile)
        original=(P.CURRENT/'animations/GROUND_RUN.bin').read_bytes();candidates=[];policies=[];reports=[]
        # Two actual saved-source loads and independent source->writer exports.
        # No new .blend is written; the source55 scene and Actions stay exact.
        for attempt in range(2):
            bpy.ops.wm.open_mainfile(filepath=str(P.STUDY/'achilles-ground-study.blend'),load_ui=False)
            rig=bpy.data.objects['HumanoidRig'];scene=bpy.context.scene
            D.need((scene.render.fps,scene.render.fps_base)==(60,1.)and S.actions()==author['all55_Actions']and
                   D.digest(S.assets(rig))==author['original_assets_sha256'],'Exact saved55/assets/60Hz required')
            action=bpy.data.actions[author['actions']['GROUND_RUN']['action']]
            legacy,unused=S.export_action(profile,rig,action,loop=True)
            D.need(legacy==(P.STUDY/'animations/GROUND_RUN.bin').read_bytes(),'Original source Run must remain reproducible under its unchanged writer')
            candidate,report,policy=P.export_run(profile,rig,action)
            candidates.append(candidate);policies.append(policy);reports.append(report)
            D.need(S.actions()==author['all55_Actions']and D.digest(S.assets(rig))==author['original_assets_sha256'],
                   'In-memory source quantizer changed an Action or asset')
        D.need(candidates[0]==candidates[1]and policies[0]==policies[1],'Saved-source deterministic neighboring-word export differs')
        data=candidates[0];(out/'proposed-GROUND_RUN.bin').write_bytes(data)
        r.update(source55_sha256=P.SOURCE,original_author_sha256=P.AUTHOR,original_Run_sha256=P.RUN,
            candidate_Run_sha256=D.sha(out/'proposed-GROUND_RUN.bin'),candidate_bytes=len(data),
            retained_current_word8_Run_sha256=P.CURRENT_RUN,actual_Run25_witness_sha256=P.WITNESS,
            actual_Run25_root_review_sha256=P.REVIEW,actual_complete_first_policy_export_sha256=P.CURRENT_EXPORT,
            source_reexport_policy=policies[0],actual_exporter_reports=reports,two_saved_source_reexports_RAW_equal=True)
        main=(D.PACKAGE/'main.bin').read_bytes();attr=profile['engine']['attribute_offset'];size=struct.unpack_from('>f',main,attr)[0]
        C=Matrix(profile['authoring_to_runtime']).to_4x4();Ci=C.inverted();rest=runtime_world_matrices(profile)
        inv=[m.inverted()for m in rest];bone_inv=[rig.data.bones[j['name']].matrix_local.inverted()for j in profile['joints']]
        names={j['name']:j['index']for j in profile['joints']};mapping=[];objects={};feet={s:[]for s in'LR'}
        for obj in scene.objects:
            if obj.type!='MESH':continue
            start=len(mapping)
            for vi,v in enumerate(obj.data.vertices):
                weights=[(obj.vertex_groups[g.group].name,g.weight)for g in v.groups if g.weight>1e-6]
                D.need(len(weights)==1 and abs(weights[0][1]-1)<1e-6,'Original one-owner skin required')
                owner=names[weights[0][0]];local=inv[owner]@C@obj.matrix_world@v.co;rounded=Vector(tuple(round(x)for x in local))
                mapping.append((obj.name,vi,owner,local,rounded))
                for side in'LR':
                    if weights[0][0]=='foot.'+side:feet[side].append(len(mapping)-1)
            objects[obj.name]=(start,len(mapping))
        D.need(len(mapping)==6695 and all(feet.values()),'All6695 original source/packed points and whole feet required')
        hurt=[]
        for i in range(11):
            joint,placement,grab,*floats=struct.unpack_from('>3i6f',main,attr+0x104+i*0x24)
            if joint<0:continue
            D.need(4<=joint<30,'Original owned hurt joint mapping required')
            center=Vector(floats[:3]);half=Vector(floats[3:])/2
            hurt.append((joint-4,[center+Vector((x*half.x,y*half.y,z*half.z))for x in(-1,1)for y in(-1,1)for z in(-1,1)]))
        tracks=decode_tracks(data,26);idle=decode_tracks((D.PACKAGE/'animations/IDLE.bin').read_bytes(),26)
        clouds={};baseline=None;active=[]
        for tick in(0.,*tuple(q/4 for q in range(96,105))):
            S.bind(rig,action,tick);graph=bpy.context.evaluated_depsgraph_get();evaluated=rig.evaluated_get(graph)
            sw=[C@evaluated.pose.bones[j['name']].matrix@bone_inv[j['index']]@Ci@rest[j['index']]for j in profile['joints']]
            native=[Matrix(m)for m in worlds(profile,data,tick)];skin=[]
            for name in objects:
                obj=bpy.data.objects[name].evaluated_get(graph);mesh=obj.to_mesh()
                try:
                    D.need(len(mesh.vertices)==objects[name][1]-objects[name][0],'Source evaluated topology changed')
                    skin.extend(size*(C@obj.matrix_world@v.co)for v in mesh.vertices)
                finally:obj.to_mesh_clear()
            packed=[size*(native[o]@q)for name,vi,o,p,q in mapping]
            totals=[(a-b).length for a,b in zip(skin,packed)]
            total=max(totals);motion=max((size*(sw[o]@q)-packed[i]).length for i,(name,vi,o,p,q)in enumerate(mapping))
            rigid=max((skin[i]-size*(sw[o]@p)).length for i,(name,vi,o,p,q)in enumerate(mapping))
            hurt_error=max((size*(sw[j]@p)-size*(native[j]@p)).length for j,corners in hurt for p in corners)
            soles=[{s:min(points[i].y for i in feet[s])for s in'LR'}for points in(skin,packed)]
            floors=[min(p.y for p in points)for points in(skin,packed)]
            if baseline is None:baseline=(soles,floors)
            stance=max([abs(soles[k][s]-baseline[0][k][s])for s in'LR'if D.swing('GROUND_RUN',tick,s)['stance']for k in range(2)]+[0.])
            floor_delta=min(x-y for x,y in zip(floors,baseline[1]));wi=int(np.argmax(totals));name,vi,owner,p,q=mapping[wi]
            record=dict(tick=tick,TOTAL=total,motion=motion,rigid=rigid,hurt_corner_error=hurt_error,stance=stance,floor_delta=floor_delta,
                source_packed_soles=soles,worst=dict(object=name,vertex=vi,owner=owner,bone=profile['joints'][owner]['name']))
            if tick==25.:
                old_native=[Matrix(m)for m in worlds(profile,original,tick)]
                original_total=max((skin[i]-size*(old_native[o]@q)).length for i,(name,vi,o,p,q)in enumerate(mapping))
                D.need(abs(original_total-2.0147868306291237)<=2e-5,'Actual current word8-derived Run25 source/packed failure must still reproduce')
                record['original_negative_TOTAL_reproduced']=original_total
            r['rows'].append(record);save()
            D.need(total<=2 and motion<=2 and rigid<=.003 and hurt_error<=2 and stance<=2 and floor_delta>=-2,
                   'Original whole geometry/rigid/codec/hurt/support interval bound failed')
            D.need(rig.pose.bones['root'].matrix_basis==Matrix.Identity(4),'Source/gameplay root changed')
            for j in profile['authoring']['immutable_joints']:
                D.need(unpack_pose(tracks[j].sample(tick))==unpack_pose(idle[j].sample(0)),'Immutable native channels changed')
            D.need(unpack_pose(tracks[1].sample(tick))[6:]==unpack_pose(idle[1].sample(0))[6:],'Pelvis scale changed')
            index=len(r['rows'])-1;clouds[f'row{index}_source']=np.array([tuple(v)for v in skin]);clouds[f'row{index}_packed']=np.array([tuple(v)for v in packed])
        D.need(len(r['rows'])==10 and S.actions()==author['all55_Actions']and D.digest(S.assets(rig))==author['original_assets_sha256']and
               D.inventory()==before and D.reference_inventory()==references and
               {str(q):D.sha(q)for q in P.STUDY.rglob('*')if q.is_file()}==oldfiles and WC.inventory(P.CURRENT)==current_files,
               'Readonly experiment changed source55/packets/current word8 export/references/current86')
        np.savez_compressed(out/'interval-clouds.npz',**clouds)
        r.update(pass_interval_only=True,adjacent_quarters=9,baseline_samples=1,actual_all_points=6695,
            cloud_npz_sha256=D.sha(out/'interval-clouds.npz'),unchanged54_old_packets_and55_Actions_on_disk=True,
            protected54_original_source_reexports_still_required_before_full_derived_export=True,
            full1319_same_policy_and_full_source_packed_movies_still_required=True,
            matched_File_heap_native_body_player_install_public_and_GPU_still_pending=True,helper_sha256=D.sha(__file__))
        save()
    except BaseException:
        r['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(r['exception'],encoding='utf-8');raise


if __name__=='__main__':main()
