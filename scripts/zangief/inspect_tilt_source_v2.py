"""First read-only source gate plus actual native CrouchWait endpoint fitting.

Preserves the prepared V1 inspector. No new Action, source save or canonical
write. Fixed source links and immutable bones take precedence over interpreting
native quantized translation aliases as new editable rig lengths.
"""
import argparse,hashlib,json,math,os,struct,sys,traceback
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.zangief import inspect_tilt_source as original
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.zangief.pose_coverage import local

ENDPOINT='053acd5e7f360007daee8f238e173834c42251af7a8ba48fc27b55441237f11b'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def transform(q,m):return q@m[:3,:3].T+m[:3,3]
def worlds(profile,values):
    out=[]
    for j in profile['joints']:
        m=np.asarray(local(values[j['index']]),float);out.append(m if j['parent']is None else out[j['parent']]@m)
    return out

def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--inventory',type=Path,required=True);p.add_argument('--native-endpoint',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    if sha(a.native_endpoint)!=ENDPOINT:raise ValueError('Actual measured CrouchWait1D endpoint witness required')
    endpoint=json.loads(a.native_endpoint.read_text(encoding='utf-8'))
    if not endpoint['pass_all']or endpoint['action']!=0x1D or endpoint['flags']!=0 or len(endpoint['native_tick0_local_TRS'])!=25:raise ValueError('Measured actual ordinary25 CrouchWait contract changed')
    saved=sys.argv[:]
    try:
        sys.argv=[__file__,'--','--inventory',str(a.inventory),'--output-dir',str(a.output_dir)]
        original.main()
    finally:sys.argv=saved
    out=a.output_dir.resolve();result=dict(pass_all=False,source_saved=False,canonical_changed=False)
    try:
        base=json.loads((out/'source-inspection.json').read_text(encoding='utf-8'));package=original.PACKAGE
        profile=json.loads((package/'profile.json').read_text(encoding='utf-8'));rig=bpy.data.objects['HumanoidRig'];C=Matrix(profile['authoring_to_runtime']).to_4x4();Ci=C.inverted();bind=runtime_world_matrices(profile)
        bindings=json.loads((package/'animation_sources.json').read_text(encoding='utf-8'));idle_action=bpy.data.actions[bindings['IDLE']['action']];idle=original.sample(rig,idle_action,0)
        rest_inverse=[rig.data.bones[j['name']].matrix_local.inverted()for j in profile['joints']];index={j['name']:j['index']for j in profile['joints']}
        def source_world():return[np.asarray(C@rig.matrix_world@rig.pose.bones[j['name']].matrix@rest_inverse[j['index']]@Ci@bind[j['index']])for j in profile['joints']]
        groups={};objects=[];cursor=0
        for obj in sorted((o for o in bpy.context.scene.objects if o.type=='MESH'),key=lambda o:o.name):
            used=sorted({i for f in obj.data.polygons for i in f.vertices});positions={}
            for i in used:
                v=obj.data.vertices[i];weights=[g for g in v.groups if g.weight>1e-6]
                if len(weights)!=1 or abs(weights[0].weight-1)>1e-6:raise ValueError('Actual selected source rigid ownership changed')
                j=index[obj.vertex_groups[weights[0].group].name];q=bind[j].inverted()@C@obj.matrix_world@v.co
                groups.setdefault(j,[]).append((cursor,np.asarray([round(x)for x in q],float)));positions[i]=cursor;cursor+=1
            objects.append((obj,used,positions))
        def actual_skin():
            points=np.empty((cursor,3));graph=bpy.context.evaluated_depsgraph_get()
            for obj,used,positions in objects:
                evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh()
                try:
                    if len(mesh.vertices)!=len(obj.data.vertices):raise ValueError('Endpoint conversion changed evaluated topology')
                    m=np.asarray(C@evaluated.matrix_world)
                    for i in used:points[positions[i]]=(m@np.asarray((*mesh.vertices[i].co,1.)))[:3]
                finally:evaluated.to_mesh_clear()
            return points
        def rigid(matrices):
            points=np.empty((cursor,3))
            for j,rows in groups.items():
                ids=[r[0]for r in rows];q=np.asarray([r[1]for r in rows]);points[ids]=transform(q,matrices[j])
            return points
        for b in rig.pose.bones:b.matrix_basis=idle[b.name]
        bpy.context.view_layer.update();idle_skin=actual_skin()
        idle_tracks=decode_tracks((package/'animations/IDLE.bin').read_bytes(),26)
        native_idle=worlds(profile,[unpack_pose(idle_tracks[i].sample(0))for i in range(26)]);idle_packed=rigid(native_idle)
        native_values=[endpoint['native_tick0_local_TRS'][j['name']]['local_TRS']if j['index']<25 else[*j['bind_local']['rotation_radians'],*j['bind_local']['translation'],*j['bind_local']['scale']]for j in profile['joints']]
        target_world=worlds(profile,native_values);native_points=rigid(target_world);translation_projection={}
        rig.animation_data.action=None
        for j in profile['joints']:
            b=rig.pose.bones[j['name']]
            if j['index']in profile['authoring']['immutable_joints']:b.matrix_basis=idle[b.name]
            else:
                target=rig.matrix_world.inverted()@Ci@Matrix(target_world[j['index']])@bind[j['index']].inverted()@C@b.bone.matrix_local
                b.matrix=target;b.scale=(1,1,1)
                if j['index']not in profile['authoring']['translation_joints']:
                    translation_projection[b.name]=list(b.location);b.location=(0,0,0)
            bpy.context.view_layer.update()
        fitted=source_world();skin=actual_skin();main=(package/'main.bin').read_bytes();size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0]
        vertex=float(np.linalg.norm(skin-native_points,axis=1).max())*size
        source_floor=(float(skin[:,1].min())-float(idle_skin[:,1].min()))*size;native_floor=(float(native_points[:,1].min())-float(idle_packed[:,1].min()))*size
        soles={};source_soles={}
        for name in('foot.L','foot.R'):
            ids=[r[0]for r in groups[index[name]]];soles[name]=(float(native_points[ids,1].min())-float(idle_packed[ids,1].min()))*size;source_soles[name]=(float(skin[ids,1].min())-float(idle_skin[ids,1].min()))*size
        immutable=max(abs(rig.pose.bones[j['name']].matrix_basis[r][c]-idle[j['name']][r][c])for j in profile['joints']if j['index']in profile['authoring']['immutable_joints']for r in range(4)for c in range(4))
        fixed=max(max(map(abs,rig.pose.bones[j['name']].location))for j in profile['joints']if j['index']not in profile['authoring']['translation_joints'])
        result.update(source_inspection_sha256=sha(out/'source-inspection.json'),endpoint_sha256=sha(a.native_endpoint),source_sha256=base['source_sha256'],helper_sha256=sha(__file__),default_Size_once=size,actual_source_to_native_CrouchWait0_max_vertex=vertex,source_body_floor_delta=source_floor,native_body_floor_delta=native_floor,source_soles=source_soles,native_soles=soles,immutable_basis_error=immutable,fixed_source_location_error_m=fixed,projected_native_fixed_link_alias_source_locations=translation_projection,fitted_source_basis={b.name:[list(r)for r in b.matrix_basis]for b in rig.pose.bones},native_Idle0_local_TRS_reference=[list(unpack_pose(idle_tracks[i].sample(0)))for i in range(26)],boundaries=['Read-only fitted selected-source endpoint observation; no new tilt Action, constructor/body playback or world-physics claim','Actual CrouchWait1D tick0 target retained; fixed source links/immutable bones remain pinned, native grid aliases are projected rather than changing anatomy','Future author must reuse this measured source basis and full source/native/floor/contact/transition audit; decoded rest alone is not acceptance'])
        if vertex>2 or min(source_floor,native_floor,*source_soles.values(),*soles.values())< -2 or max(map(abs,[*source_soles.values(),*soles.values()]))>2 or immutable>2e-5 or fixed>2e-5:raise ValueError('Actual selected CrouchWait endpoint source conversion/plant gate failed')
        if original.digest(original.assets(rig))!=base['all_source_assets_sha256']or {x.name:original.digest(original.action_record(x))for x in bpy.data.actions}!=base['all_actual_Actions']:raise ValueError('Read-only endpoint fit changed persistent source assets/Actions')
        if any(sha(package/n)!=h for n,h in base['canonical33_RAW'].items()):raise ValueError('Read-only endpoint fit changed canonical inputs')
        result.update(pass_all=True,all33_RAW_unchanged=True,all_actual_Actions_unchanged=True)
        print(json.dumps(dict(pass_all=True,CrouchWait0_vertex=vertex,source_soles=source_soles,native_soles=soles)))
    except BaseException:result['exception']=traceback.format_exc();raise
    finally:(out/'source-crouch-inspection.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')

if __name__=='__main__':main()
