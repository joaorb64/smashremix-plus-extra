"""Read-only complete boot/leg and offending whole-body floor attribution."""
import argparse,json,os,struct,sys,traceback
from collections import Counter
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix
ROOT=Path.cwd().resolve();sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
from scripts.zangief import ground_reach_data_v2 as D
from scripts.zangief import ground_reach_scene_v2 as S
from scripts.zangief.audit_punches import transform,native_worlds
from scripts.blitz_humanoid.animation import decode_tracks
from scripts.blitz_humanoid.rig import runtime_world_matrices

STUDY=ROOT/'artifacts/zangief/ground-motion-source-v2'
AUTHOR='01a134ce22a436ec0f2413c4b90835e27f0c78b230dc0e1d521c67a66343b967'
SOURCE='fdd8d668e024bfc250e66d7cb2d403315d0b7597a72b656cb13af43e6c2a4887'
AUDIT=STUDY/'audit-v2/source-native-ground-audit.json'
AUDIT_SHA='69a6ae0df70ae1ae25c3a3224d716bd09b21bc719001262e70969559ddb60fa1'
REVIEW=ROOT/'artifacts/zangief/root-ground-reach-full1347-job-v2/root-full-strict-negative.json'
REVIEW_SHA='15b88c63ed89ae7be673d88cd324ea75cafcac418639cf55fd1709fa36d27108'


def main():
    D.need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1','Coordinator existing sole lease only')
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output-dir',type=Path,required=True)
    a=ap.parse_args(sys.argv[sys.argv.index('--')+1:]);out=a.output_dir.resolve();out.mkdir(parents=True,exist_ok=False)
    r=dict(schema='zangief-source30-whole-body-floor-attribution-v1',diagnostic_completed=False,rows=[],
        original_full1347_pass=False,pose_solver_bound_mesh_owner_or_packet_changed=False,native_CPU_or_GPU_verified=False)
    def save():(out/'whole-floor-witness.json').write_bytes(D.encode(r))
    try:
        D.need(D.sha(STUDY/'authoring.json')==AUTHOR and D.sha(STUDY/'zangief-ground7.blend')==SOURCE and
               D.sha(AUDIT)==AUDIT_SHA and D.sha(REVIEW)==REVIEW_SHA,'Actual complete source30 floor-only negative required')
        negative=D.read(AUDIT);review=D.read(REVIEW)
        D.need(not negative['pass_all']and(len(negative['quarters']),len(negative['hurt_rows']),len(negative['joins']),len(negative['violations']))==(1347,14817,14,193)and
               review['only_measured_whole_body_floor_violates']and review['hurt_failures']==0,
               'Preserve all1347/14817/14 measured rows and193 whole-body floor failures')
        author=D.require_study(STUDY,AUTHOR);before=D.inventory(D.PACKAGE);sourcefiles=D.inventory(STUDY)
        profile=D.read(D.PACKAGE/'profile.json');D.require_mapping(profile)
        bpy.ops.wm.open_mainfile(filepath=str(STUDY/'zangief-ground7.blend'),load_ui=False);rig=bpy.data.objects['HumanoidRig']
        D.need(S.actions()==author['all30_actions']and S.I.digest(S.I.assets(rig))==author['source_asset_sha256']and
               (bpy.context.scene.render.fps,bpy.context.scene.render.fps_base)==(60,1.),'Exact saved30/old23/assets/60Hz')
        main=(D.PACKAGE/'main.bin').read_bytes();size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0]
        fighter=MF.load(D.PACKAGE/'main.bin',D.PACKAGE/'character.bin',profile['donor']['main']['table_head'],
                        profile['donor']['main']['resource_head'],profile['donor']['character']['table_head'])
        hi=fighter.details['hi'];geo,unused=MF.decode_model(fighter,hi['joints'],hi['mobjs'],[(j.index,j.dl)for j in hi['joints']])
        faces=Counter((t.corners[0][0],tuple(sorted(tuple(c[1])for c in t.corners)))for t in geo.tris)
        conv=np.eye(4);conv[:3,:3]=profile['authoring_to_runtime'];Ci=np.linalg.inv(conv)
        C=Matrix(profile['authoring_to_runtime']).to_4x4();bind32=runtime_world_matrices(profile);bind=[np.asarray(m)for m in bind32]
        rest_inv=[np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local))for j in profile['joints']]
        names={j['name']:j['index']for j in profile['joints']};objects=[];identity=[];q64=[];qcanon=[];owners=[];source_faces=Counter();half=[]
        for obj in sorted((o for o in bpy.context.scene.objects if o.type=='MESH'),key=lambda o:o.name):
            D.need(max(abs(obj.matrix_world[i][j]-(i==j))for i in range(4)for j in range(4))<=1e-6,'Original identity mesh transform required')
            used=sorted({i for f in obj.data.polygons for i in f.vertices});start=len(identity);canonical={};owner_map={}
            for vi in used:
                v=obj.data.vertices[vi];weights=[g for g in v.groups if g.weight>1e-6]
                D.need(len(weights)==1 and abs(weights[0].weight-1)<=1e-6,'Exact original rigid owner required')
                owner=names[obj.vertex_groups[weights[0].group].name];owner_map[vi]=owner
                local=(np.linalg.inv(bind[owner])@conv@np.asarray((*v.co,1.)))[:3]
                q=tuple(round(x)for x in bind32[owner].inverted()@C@v.co);canonical[vi]=q
                if tuple(round(float(x))for x in local)!=q:half.append(dict(object=obj.name,vertex=vi,owner=owner))
                identity.append(dict(object=obj.name,vertex=vi,owner=owner,bone=profile['joints'][owner]['name']))
                owners.append(owner);q64.append(local);qcanon.append(q)
            for f in obj.data.polygons:
                D.need(len(f.vertices)==3 and len({owner_map[i]for i in f.vertices})==1,'Same-owner source triangles required')
                source_faces[owner_map[f.vertices[0]],tuple(sorted(canonical[i]for i in f.vertices))]+=1
            objects.append((obj,used,start))
        D.need(len(geo.tris)==4093 and source_faces==faces and half==negative['actual_half_cell_identities']and
               len({(q['object'],q['vertex'])for q in identity})==len(identity),
               'Full4093 source/native face pairing and original six half-cells required')
        owners=np.asarray(owners,int);q64=np.asarray(q64);qcanon=np.asarray(qcanon)
        def sample(slot,tick):
            action=author['new_animation_reports'][slot]['action'];S.I.sample(rig,bpy.data.actions[action],tick)
            sw=[conv@np.asarray(rig.matrix_world)@np.asarray(rig.pose.bones[j['name']].matrix)@rest_inv[j['index']]@Ci@bind[j['index']]for j in profile['joints']]
            graph=bpy.context.evaluated_depsgraph_get();skin=[]
            for obj,used,start in objects:
                evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh()
                try:
                    D.need(len(mesh.vertices)==len(obj.data.vertices),'Original evaluated topology required')
                    m=conv@np.asarray(evaluated.matrix_world)
                    skin.extend((m@np.asarray((*mesh.vertices[i].co,1.)))[:3]for i in used)
                finally:evaluated.to_mesh_clear()
            packet=(STUDY/'animations'/(slot+'.bin')).read_bytes()
            D.need(D.sha(STUDY/'animations'/(slot+'.bin'))==author['new_animation_reports'][slot]['sha256'],'Actual packet changed')
            nw=native_worlds(profile,decode_tracks(packet,26),tick)
            def rigid(frames,points):
                posed=np.empty((len(identity),3))
                for owner in sorted(set(owners.tolist())):
                    ids=np.where(owners==owner)[0];posed[ids]=transform(points[ids],frames[owner])
                return posed*size
            return sw,nw,np.asarray(skin)*size,rigid(sw,q64),rigid(sw,qcanon),rigid(nw,qcanon)
        # Full lower-leg/boot coverage is hierarchy+Idle-height defined, not a
        # guessed boot material, foot-owner-only subset or repaired skin map.
        sw0,nw0,idle,unused,unused2,unused3=sample('GROUND_RUN',0.)
        regions={}
        for side in'LR':
            chain=[names[n+'.'+side]for n in('hip','thigh','shin','ankle','foot')]
            whole=np.where(np.isin(owners,chain))[0];below=whole[idle[whole,1]<=size*sw0[names['shin.'+side]][1,3]]
            lower=np.where(np.isin(owners,[names[n+'.'+side]for n in('shin','ankle','foot')]))[0]
            boot=np.union1d(below,lower);D.need(len(boot)>0 and len(whole)>=len(boot),'Complete own leg/boot candidate region missing')
            regions[side]=dict(whole_leg_ids=whole.tolist(),full_lower_leg_and_Idle_below_knee_ids=boot.tolist(),
                owners=chain,knee_height_Idle_world=float(size*sw0[names['shin.'+side]][1,3]),
                policy='All shin/ankle/foot points UNION every own-leg point at/below actual Idle knee; not a visual material segmentation')
        badslots=sorted({q['slot']for q in negative['violations']});requested={(s,0.)for s in badslots}
        requested.add(('GROUND_WALK_MIDDLE',22.5));requested.update(('GROUND_RUN',t)for t in(4.75,5.,5.25))
        for slot in badslots:
            low=min((q for q in negative['quarters']if q['slot']==slot),key=lambda q:q['absolute_floor']);requested.add((slot,float(low['tick'])))
        arrays={'owner_ids':owners,'source_local_float64':q64,'canonical_int16':qcanon.astype(np.int16)}
        for index,(slot,tick)in enumerate(sorted(requested)):
            sw,nw,skin,floating,rounded,packed=sample(slot,tick);mins={'source':int(np.argmin(skin[:,1])),'packed':int(np.argmin(packed[:,1]))}
            def describe(i):
                o=int(owners[i]);obj=bpy.data.objects[identity[i]['object']];vi=identity[i]['vertex'];materials=set();uvs=set()
                for face in obj.data.polygons:
                    if vi not in face.vertices:continue
                    materials.add(obj.data.materials[face.material_index].name)
                    if obj.data.uv_layers.active:
                        for loop in face.loop_indices:
                            if obj.data.loops[loop].vertex_index==vi:uvs.add(tuple(obj.data.uv_layers.active.data[loop].uv))
                origin=float(size*sw[o][1,3]);lever=float(floating[i,1]-origin)
                return dict(**identity[i],source=skin[i].tolist(),source_rigid_float=floating[i].tolist(),source_rounded=rounded[i].tolist(),
                    packed=packed[i].tolist(),canonical_VTX=qcanon[i].astype(int).tolist(),source_local=q64[i].tolist(),
                    height=dict(source_owner_origin=origin,source_orientation_lever=lever,source_skin_vs_rigid=float(skin[i,1]-floating[i,1]),
                        grid=float(rounded[i,1]-floating[i,1]),decoded_motion=float(packed[i,1]-rounded[i,1]),
                        packed_owner_origin=float(size*nw[o][1,3]),packed_orientation_lever=float(packed[i,1]-size*nw[o][1,3])),
                    source_materials=sorted(materials),source_vertex_UV=sorted(uvs),
                    source_owner_world=sw[o].tolist(),packed_owner_world=nw[o].tolist())
            per_owner=[]
            for o in sorted(set(owners.tolist())):
                ids=np.where(owners==o)[0];si=int(ids[np.argmin(skin[ids,1])]);pi=int(ids[np.argmin(packed[ids,1])])
                per_owner.append(dict(owner=o,bone=profile['joints'][o]['name'],vertices=len(ids),
                    minimum_source_y=float(skin[si,1]),minimum_packed_y=float(packed[pi,1]),
                    source_minimum=identity[si],packed_minimum=identity[pi]))
            boot_rows={}
            for side,region in regions.items():
                ids=np.array(region['full_lower_leg_and_Idle_below_knee_ids'],int)
                boot_rows[side]=dict(vertices=len(ids),minimum_source_y=float(skin[ids,1].min()),minimum_packed_y=float(packed[ids,1].min()),
                    source_below_minus2=[dict(**identity[int(i)],y=float(skin[i,1]))for i in ids if skin[i,1]<-2],
                    packed_below_minus2=[dict(**identity[int(i)],y=float(packed[i,1]))for i in ids if packed[i,1]<-2],
                    foot_owner_only_source_min=float(skin[owners==names['foot.'+side],1].min()),
                    foot_owner_only_packed_min=float(packed[owners==names['foot.'+side],1].min()),
                    source_bone_matrices={n:np.asarray(rig.pose.bones[n+'.'+side].matrix).tolist()for n in('hip','thigh','shin','ankle','foot')},
                    source_bone_heads={n:list(rig.pose.bones[n+'.'+side].head)for n in('hip','thigh','shin','ankle','foot')})
            floor=min(float(skin[:,1].min()),float(packed[:,1].min()));old=next(q for q in negative['quarters']if q['slot']==slot and q['tick']==tick)
            total=float(np.linalg.norm(skin-packed,axis=1).max());rigid=float(np.linalg.norm(skin-floating,axis=1).max())
            D.need(abs(floor-old['absolute_floor'])<=2e-5 and abs(total-old['TOTAL'])<=2e-5,
                   'Exact old full-body floor/TOTAL measurement did not reproduce')
            r['rows'].append(dict(slot=slot,tick=tick,whole_body_minimum=floor,original_strict_floor=old['absolute_floor'],
                source_minimum=describe(mins['source']),packed_minimum=describe(mins['packed']),all_owner_minima=per_owner,
                full_boot_regions=boot_rows,original_phase_foot_soles=old['soles'],original_TOTAL=old['TOTAL'],
                measured_TOTAL=total,measured_rigid_skin=rigid))
            for name,value in [('source',skin),('source_float_rigid',floating),('source_rounded',rounded),('packed',packed)]:arrays[f'row{index}_{name}']=value
            save()
        worst=next(q for q in r['rows']if(q['slot'],q['tick'])==('GROUND_RUN',5.))
        D.need(abs(worst['whole_body_minimum']-(-6.386685759974793))<=2e-5 and
               worst['packed_minimum']['owner']==22 and worst['packed_minimum']['canonical_VTX']==[198,-45,-4],
               'Actual measured shin.R boot/calf packed-floor counterexample required')
        D.need(S.actions()==author['all30_actions']and S.I.digest(S.I.assets(rig))==author['source_asset_sha256']and
               D.inventory(D.PACKAGE)==before and D.inventory(STUDY)==sourcefiles and D.sha(AUDIT)==AUDIT_SHA,
               'Read-only witness changed source30/old23/current43/packets/negative')
        np.savez_compressed(out/'whole-boot-clouds.npz',**arrays)
        (out/'point-identity.json').write_bytes(D.encode(identity));(out/'boot-regions.json').write_bytes(D.encode(regions))
        r.update(diagnostic_completed=True,source_sha256=SOURCE,author_sha256=AUTHOR,negative_full_audit_sha256=AUDIT_SHA,
            root_negative_sha256=REVIEW_SHA,Size_applied_once=size,source_faces_paired=4093,source_point_count=len(identity),
            exact_six_half_cells=half,samples=len(requested),no_feet_only_floor_projection=True,
            cloud_npz_sha256=D.sha(out/'whole-boot-clouds.npz'),point_identity_sha256=D.sha(out/'point-identity.json'),
            boot_region_sha256=D.sha(out/'boot-regions.json'),all_source_Actions_weights_UV_pixels_packets_solver_and_current43_unchanged=True,
            no_Bpy_source_save_export_render_native_or_bound_change=True,helper_sha256=D.sha(__file__))
        save()
    except BaseException:r['exception']=traceback.format_exc();save();(out/'exception.txt').write_text(r['exception']);raise


if __name__=='__main__':main()
