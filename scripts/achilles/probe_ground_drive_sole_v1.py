"""Read-only V2/V3 saved-foot/recipe/packed witness, never a source repair."""
import argparse,json,math,os,struct,sys,traceback
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
ROOT=Path.cwd().resolve();sys.path[:0]=[str(Path(__file__).parent),str(ROOT)]
from scripts.achilles import ground_drive_data_v3 as D
from scripts.achilles import ground_drive_scene_v3 as S3
from scripts.achilles import ground_study_scene_v3 as S2
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.achilles.native_audit import worlds

V3=ROOT/'artifacts/achilles/ground-study-source-v3'
V3_AUTHOR='d08f2c6cdcfa5221b5219e26fc79f05b1883e72c178695e6d6997439654f6e2e'
V3_SOURCE='d374b7d29901aeb1cb5acc5a81367bbef63559088089a0d8a23588d4d98dc857'
V3_FAILURE='d51daa34641189881391dd75d5c204ad7a13c25d0fc02ec9e2fb0d57869f6e80'
TICKS=(0.,7.,7.5,7.75,8.)
SLOT='GROUND_DASH'


def matrix(value):return [[float(x) for x in row] for row in value]
def vector(value):return [float(x) for x in value]
def maximum(a,b):return max(abs(x-y) for ar,br in zip(a,b) for x,y in zip(ar,br))


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Root existing sole heavy lease only')
    p=argparse.ArgumentParser();p.add_argument('--output-dir',type=Path,required=True)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output_dir.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(schema='achilles-ground-drive-whole-foot-readonly-witness-v1',diagnostic_completed=False,
        source_or_bound_repaired=False,full1319_or_visual_pass=False,native_CPU_or_GPU_executed=False,rows=[])
    def save():(out/'whole-foot-witness.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    try:
        D.need(D.sha(V3/'authoring.json')==V3_AUTHOR and D.sha(V3/'achilles-ground-study.blend')==V3_SOURCE and
               D.sha(V3/'source-packed-audit.json')==V3_FAILURE,'Preserve actual V3 source/author/negative capture')
        failure=D.read(V3/'source-packed-audit.json')
        D.need(not failure['pass_all'] and len(failure['samples'])==1010 and len(failure['joins'])==6 and
               (failure['samples'][-1]['slot'],failure['samples'][-1]['tick'])==(SLOT,7.5),
               'Actual source1010/joins6 failed before dash7.75; no completed1319')
        before=D.inventory();references=D.reference_inventory();v3=D.require_study(V3,V3_AUTHOR)
        result.update(actual_Size=struct.unpack_from('>f',(D.PACKAGE/'main.bin').read_bytes(),
            D.read(D.PACKAGE/'profile.json')['engine']['attribute_offset'])[0],profile_sha256=D.sha(D.PACKAGE/'profile.json'))
        sources={}
        for version,folder,recipe in (('V2',D.REFERENCE,S2),('V3',V3,S3)):
            author=D.read(folder/'authoring.json');scene_path=folder/'achilles-ground-study.blend'
            bpy.ops.wm.open_mainfile(filepath=str(scene_path),load_ui=False)
            scene,rig=bpy.context.scene,bpy.data.objects['HumanoidRig'];profile=S2.load_profile(D.PACKAGE/'profile.json')
            D.require_mapping(profile);D.need((scene.render.fps,scene.render.fps_base)==(60,1.),'Saved60/1')
            actions=S2.actions();assets=D.digest(S2.assets(rig))
            D.need(actions==author['all51_Actions' if version=='V2' else 'all53_Actions'] and assets==author['original_assets_sha256'],
                   'Exact saved source Action/asset contract')
            source_action=author['actions'][SLOT]['action'];packet=(folder/'animations'/f'{SLOT}.bin').read_bytes()
            D.need(D.sha(folder/'animations'/f'{SLOT}.bin')==author['actions'][SLOT]['sha256'],'Actual saved packet must remain exact')
            main=(D.PACKAGE/'main.bin').read_bytes();size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0]
            C=Matrix(profile['authoring_to_runtime']).to_4x4();Ci=C.inverted();rest=runtime_world_matrices(profile)
            inv=[m.inverted() for m in rest];bone_inv=[rig.data.bones[j['name']].matrix_local.inverted() for j in profile['joints']]
            owners={j['name']:j['index'] for j in profile['joints']};mapping={};feet={s:[] for s in 'LR'}
            for obj in scene.objects:
                if obj.type!='MESH':continue
                vertices=[]
                for vi,v in enumerate(obj.data.vertices):
                    weights=[(obj.vertex_groups[g.group].name,g.weight) for g in v.groups if g.weight>1e-6]
                    D.need(len(weights)==1 and abs(weights[0][1]-1)<1e-6,'Existing one-owner source skin')
                    owner=owners[weights[0][0]];local=inv[owner]@C@obj.matrix_world@v.co;rounded=Vector(tuple(round(x) for x in local))
                    vertices.append((owner,local,rounded))
                    for side in 'LR':
                        if weights[0][0]=='foot.'+side:feet[side].append((obj.name,vi))
                mapping[obj.name]=vertices
            D.need(sum(map(len,mapping.values()))==6695 and all(feet.values()),'Same whole6695/complete foot ownership as strict audit')
            tracks=decode_tracks(packet,26);rows=[]
            for mode in ('saved_Action','direct_recipe_diagnostic_only'):
                for tick in TICKS:
                    if mode=='saved_Action':S2.bind(rig,bpy.data.actions[source_action],tick)
                    else:
                        scene.frame_set(math.floor(tick),subframe=tick%1);recipe.pose(rig,SLOT,tick)
                    graph=bpy.context.evaluated_depsgraph_get();evaluated=rig.evaluated_get(graph)
                    source_world=[C@evaluated.pose.bones[j['name']].matrix@bone_inv[j['index']]@Ci@rest[j['index']] for j in profile['joints']]
                    packed=[Matrix(m) for m in worlds(profile,packet,tick)]
                    source={};native={};total=motion=rigid=0.
                    for name,vertices in mapping.items():
                        obj=bpy.data.objects[name].evaluated_get(graph);mesh=obj.to_mesh()
                        try:source[name]=[size*(C@obj.matrix_world@v.co) for v in mesh.vertices]
                        finally:obj.to_mesh_clear()
                        native[name]=[size*(packed[o]@q) for o,l,q in vertices]
                        for vi,(o,l,q) in enumerate(vertices):
                            total=max(total,(source[name][vi]-native[name][vi]).length)
                            motion=max(motion,(size*(source_world[o]@q)-native[name][vi]).length)
                            rigid=max(rigid,(source[name][vi]-size*(source_world[o]@l)).length)
                    full_floor=[min(p.y for points in subject.values() for p in points) for subject in(source,native)]
                    record=dict(version=version,mode=mode,tick=tick,source_action=source_action,whole6695_errors=dict(total=total,motion=motion,rigid=rigid),
                        floor=full_floor,sourceNative_world=[matrix(x) for x in source_world],packed_world=[matrix(x) for x in packed],feet={})
                    for side in 'LR':
                        points=[]
                        for name,vi in feet[side]:
                            owner,local,q=mapping[name][vi];skin=source[name][vi];rounded_source=size*(source_world[owner]@q)
                            floating_source=size*(source_world[owner]@local);packed_point=native[name][vi]
                            points.append(dict(object=name,index=vi,owner=owner,local=vector(local),int16=vector(q),
                                source=vector(skin),source_float=vector(floating_source),source_rounded=vector(rounded_source),packed=vector(packed_point),
                                rigid_vector=vector(floating_source-skin),grid_vector=vector(rounded_source-floating_source),motion_vector=vector(packed_point-rounded_source)))
                        bone_rows={}
                        for name in ('pelvis',*tuple(n+'.'+side for n in ('thigh','shin','ankle','foot'))):
                            bone=evaluated.pose.bones[name];bone_rows[name]=dict(source_world_author=matrix(bone.matrix),
                                source_basis=matrix(rig.pose.bones[name].matrix_basis),head_author=vector(bone.head),
                                head_world=vector(size*(C@bone.head)))
                        guide=D.swing(SLOT,tick,side);length=min(S2.leg_length(rig,s) for s in 'LR')
                        target=rig.data.bones['foot.'+side].head_local+Vector((0,length*guide['forward'],length*guide['lift']))
                        source_min=min(points,key=lambda row:row['source'][1]);packed_min=min(points,key=lambda row:row['packed'][1])
                        record['feet'][side]=dict(stance=guide['stance'],guide=guide,points=points,bones=bone_rows,
                            source_sole=source_min['source'][1],packed_sole=packed_min['packed'][1],
                            source_minimum_vertex=[source_min['object'],source_min['index']],packed_minimum_vertex=[packed_min['object'],packed_min['index']],
                            declared_target_author=vector(target),head_target_error_source_units=(evaluated.pose.bones['foot.'+side].head-target).length)
                    rows.append(record)
            for mode in ('saved_Action','direct_recipe_diagnostic_only'):
                selected=[r for r in rows if r['mode']==mode];baseline=selected[0]
                for row in selected:
                    stance=0.
                    for side,foot in row['feet'].items():
                        old=baseline['feet'][side];foot['source_sole_delta']=foot['source_sole']-old['source_sole']
                        foot['packed_sole_delta']=foot['packed_sole']-old['packed_sole']
                        if foot['stance']:stance=max(stance,abs(foot['source_sole_delta']),abs(foot['packed_sole_delta']))
                        owner=owners['foot.'+side];sw=Matrix(row['sourceNative_world'][owner]);s0=Matrix(baseline['sourceNative_world'][owner])
                        foot['source_foot_origin_delta_y']=size*(sw.translation.y-s0.translation.y)
                        for point,old_point in zip(foot['points'],old['points']):
                            D.need((point['object'],point['index'])==(old_point['object'],old_point['index']),'Full foot vertex identity/order changed')
                            point['source_delta_y']=point['source'][1]-old_point['source'][1]
                            point['source_orientation_lever_delta_y']=size*((sw.to_3x3()@Vector(point['local'])).y-(s0.to_3x3()@Vector(point['local'])).y)
                    row['strict_stance_height']=stance;row['strict_floor_delta']=min(x-y for x,y in zip(row['floor'],baseline['floor']))
            sources[version]=rows;result['rows']+=rows
            D.need(S2.actions()==actions and D.digest(S2.assets(rig))==assets and D.sha(scene_path)==author['candidate_sha256'],
                   'Read-only witness changed source Actions/assets/file')
            save()
        v3_failed=next(r for r in sources['V3'] if r['mode']=='saved_Action' and r['tick']==7.75)
        D.need(abs(v3_failed['strict_stance_height']-2.4409713745117188)<=2e-5 and
               abs(v3_failed['strict_floor_delta']-2.0735034942626953)<=2e-5,
               'Actual failed saved-source support witness must reproduce; positive floor delta is allowed')
        comparisons=[]
        for mode in ('saved_Action','direct_recipe_diagnostic_only'):
            for tick in TICKS:
                a=next(r for r in sources['V2'] if r['mode']==mode and r['tick']==tick)
                b=next(r for r in sources['V3'] if r['mode']==mode and r['tick']==tick)
                comparisons.append(dict(mode=mode,tick=tick,feet={side:dict(
                    source_sole_V3_minus_V2=b['feet'][side]['source_sole']-a['feet'][side]['source_sole'],
                    packed_sole_V3_minus_V2=b['feet'][side]['packed_sole']-a['feet'][side]['packed_sole'],
                    foot_source_world_matrix_max_difference=maximum(a['feet'][side]['bones']['foot.'+side]['source_world_author'],b['feet'][side]['bones']['foot.'+side]['source_world_author']),
                    ankle_source_world_matrix_max_difference=maximum(a['feet'][side]['bones']['ankle.'+side]['source_world_author'],b['feet'][side]['bones']['ankle.'+side]['source_world_author'])) for side in 'LR'}))
        D.need(D.inventory()==before and D.reference_inventory()==references and D.sha(V3/'source-packed-audit.json')==V3_FAILURE,
               'Current86/V1/V2/V3 negative changed')
        result.update(diagnostic_completed=True,source_V2=D.REFERENCE_PINS['achilles-ground-study.blend'],source_V3=V3_SOURCE,
            author_V3=V3_AUTHOR,failed_V3_audit=V3_FAILURE,completed_negative_rows1010_and_joins6=True,
            failed_stance_reproduced=True,floor_delta_positive_and_not_a_breach=True,comparisons=comparisons,
            source_samples=20,foot_points_are_all_exact_strict_audit_owned_foot_vertices=True,
            direct_recipe_is_only_an_interpolation_diagnostic_not_replacement_source=True,
            no_Bpy_save_keying_export_render_or_native_CPU=True,source_physics_or_limits_changed=False,
            all_source_and_packet_bytes_unchanged=True,helper_sha256=D.sha(__file__))
        save()
    except BaseException:
        result['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8');raise


if __name__=='__main__':main()
