"""Exact saved35 source/serializer authority around the actual V6 matched rule.

Only the append/save/readback boundary is new; no rule, codec or bound changes.
"""
import hashlib,json,os,struct
from collections import Counter
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix
from scripts.zangief import probe_ground_clearance_matched_v5 as P
from scripts.zangief import ground_clearance_rule_v6 as RULE
from scripts.zangief import ground_clearance_restore_v6 as RESTORE
D,S=P.D,P.S
MF,SP=P.MF,P.SP
transform,native_worlds=P.transform,P.native_worlds
descriptors,derive_regions,compare=P.descriptors,P.derive_regions,P.compare
decode_tracks=P.decode_tracks
runtime_world_matrices=P.runtime_world_matrices
ROOT=D.ROOT
FULL=ROOT/'artifacts/zangief/ground-clearance-matched-study-v6/source-native-ground-audit.json'
FULL_SHA='b09a9c521621146d4547ec3f85747267dba14e435b8afdbb62008036908b0b58'
REVIEW=FULL.with_name('root-full1347-clearance-review-v6.json')
REVIEW_SHA='3181f1224278861cba95aad5fa1473af44868a7b0b4852d59e7ad90971be8163'
STUDY=RULE.PRIOR.W.STUDY
AUTHOR=RULE.PRIOR.W.AUTHOR
RESTORE_PROOF=ROOT/'artifacts/zangief/ground-clearance-restore-control-v6/restore-control.json'
RESTORE_SHA='747b6c74b955873d05169a7d135404b9b9bb7a82f8bebeb09bfe5854835e54d1'
RESTORE_ROOT=RESTORE_PROOF.with_name('root-actual-restore-review-v6.json')
RESTORE_ROOT_SHA='77aa18cb405710e3faa45487ce7153a8fc4118bac9f2dce2022a2fe54edfe35e'


def require_ready(path):
    ready=D.read(path)
    for name,value in ready['helper_sha256'].items():
        D.need(D.sha(ROOT/name)==value and D.sha(ROOT/ready['helper_archives'][name])==value,
               'Saved35 exact current/archive helper changed: '+name)
    for name,value in ready['input_sha256'].items():D.need(D.sha(ROOT/name)==value,'Saved35 actual input changed: '+name)
    D.need(ready['schema']=='zangief-saved35-matched-clearance-source-preparation-v1' and
           D.sha(FULL)==FULL_SHA and D.sha(REVIEW)==REVIEW_SHA,'Actual full1347/root literals required')
    full,root=D.read(FULL),D.read(REVIEW)
    D.need(full['pass_all'] and not full['violations'] and len(full['quarters'])==1347 and
           len({(x['slot'],x['tick'])for x in full['quarters']})==1347 and len(full['hurt_rows'])==14817 and
           len(full['joins'])==14 and len(full['loop_endpoints'])==4 and
           full['rule_helper_sha256']==D.sha(RULE.__file__) and
           full['original30_Actions_and_all_original7_packets_preserved'] and not full['source_scene_saved'] and
           root['schema']=='zangief-root-full1347-matched-clearance-study-review-v6' and
           root['actual_full1347_result_sha256']==FULL_SHA and
           root['accepted_for_saved_source35_and_matched_export_preparation_only'] and
           not root['saved_source35_visual_native_binding_GPU_or_installation_accepted'] and
           root['matched_active7_packet_sha256']==full['matched_active7_packet_sha256'],
           'Actual complete unadopted in-memory7 rule, never a saved-source/native result')
    RESTORE.RUNTIME_AUTHORITY=(RESTORE_PROOF,RESTORE_SHA,RESTORE_ROOT,RESTORE_ROOT_SHA)
    RESTORE.require_runtime_proof();D.base()
    return ready,full


def require_saved(study,author_sha,readiness):
    ready,full=require_ready(readiness);study=Path(study).resolve();path=study/'authoring.json';a=D.read(path)
    D.need(D.sha(path)==author_sha and a['schema']=='zangief-source35-saved-matched-clearance-v1' and a['pass_all'] and
           a['actual_source_Actions']==35 and a['protected30_actions_old23_packets_and_original7_exact'] and
           a['actual_inmemory_full1347_sha256']==FULL_SHA and a['actual_inmemory_root_sha256']==REVIEW_SHA and
           a['helper_sha256']==D.sha(ROOT/'scripts/zangief/author_ground_clearance_saved35_v1.py') and
           a['saved35_helper_sha256']==D.sha(__file__) and a['rule_helper_sha256']==D.sha(RULE.__file__) and
           D.sha(a['candidate'])==a['candidate_sha256'] and
           a['matched_active7_packet_sha256']==full['matched_active7_packet_sha256'] and
           a['all35_actions']==full['geometry_rule_construction']['temporary35_actions'],
           'Actual same-author saved/readback35 and seven exact matched packets required')
    for slot,digest in a['matched_active7_packet_sha256'].items():
        D.need(D.sha(study/'animations'/(slot+'.bin'))==digest,'Saved35 active packet changed: '+slot)
    return a,full


def reconstruct(out):
    """Exact copied V5 setup/closures followed by the frozen actual V6 rule."""
    study=STUDY
    class Args:author_sha256=AUTHOR
    a=Args();result={}
    def save():(out/'construction-progress.json').write_bytes(D.encode(result))
    author=D.require_study(study,a.author_sha256);old,export,proof=D.base();before=D.inventory(D.PACKAGE)
    profile=D.read(D.PACKAGE/'profile.json');D.require_mapping(profile);main=(D.PACKAGE/'main.bin').read_bytes()
    size=struct.unpack_from('>f',main,profile['engine']['attribute_offset'])[0]
    fighter=MF.load(D.PACKAGE/'main.bin',D.PACKAGE/'character.bin',main_int_head=profile['donor']['main']['table_head'],
        main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head'])
    hi=fighter.details['hi'];geometry,_=MF.decode_model(fighter,hi['joints'],hi['mobjs'],[(j.index,j.dl)for j in hi['joints']])
    D.need(len(geometry.tris)==4093,'All actual selected4093 faces required')
    faces=Counter((t.corners[0][0],tuple(sorted(tuple(c[1])for c in t.corners)))for t in geometry.tris)
    clouds={}
    for t in geometry.tris:clouds.setdefault(t.corners[0][0],set()).update(tuple(c[1])for c in t.corners)
    clouds={i:np.asarray(sorted(v),float)for i,v in clouds.items()}
    bpy.ops.wm.open_mainfile(filepath=author['candidate'],load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig']
    D.need((scene.render.fps,scene.render.fps_base)==(60,1.)and S.actions()==author['all30_actions']and
        S.I.digest(S.I.assets(rig))==author['source_asset_sha256'],'Actual saved30/old23/assets/60Hz required')
    S.protected23(rig,profile,proof)
    C=Matrix(profile['authoring_to_runtime']).to_4x4();conv=np.eye(4);conv[:3,:3]=profile['authoring_to_runtime'];Ci=np.linalg.inv(conv)
    bind32=runtime_world_matrices(profile);bind=[np.asarray(m)for m in bind32]
    rest_inv=[np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local))for j in profile['joints']]
    names={j['name']:j['index']for j in profile['joints']};groups={};q64={};qcanon={};qindependent={};objects=[];source_faces=Counter();cursor=0;half_cells=[]
    for obj in sorted((o for o in scene.objects if o.type=='MESH'),key=lambda o:o.name):
        D.need(max(abs(obj.matrix_world[r][c]-(r==c))for r in range(4)for c in range(4))<=1e-6,'Original identity mesh transforms required')
        used=sorted({i for f in obj.data.polygons for i in f.vertices});positions={i:cursor+k for k,i in enumerate(used)};owners={};canonical={}
        for i in used:
            v=obj.data.vertices[i];weights=[g for g in v.groups if g.weight>1e-6]
            D.need(len(weights)==1 and abs(weights[0].weight-1)<=1e-6,'Original rigid weight1 source required')
            owner=names[obj.vertex_groups[weights[0].group].name];owners[i]=owner
            independent=(np.linalg.inv(bind[owner])@conv@np.asarray((*v.co,1.)))[:3]
            integer=tuple(round(x)for x in bind32[owner].inverted()@C@v.co);canonical[i]=integer
            if tuple(round(float(x))for x in independent)!=integer:half_cells.append(dict(object=obj.name,vertex=i,owner=owner))
            groups.setdefault(owner,[]).append(positions[i]);q64.setdefault(owner,[]).append(independent)
            qcanon.setdefault(owner,[]).append(integer);qindependent.setdefault(owner,[]).append([round(float(x))for x in independent])
        for f in obj.data.polygons:
            D.need(len(f.vertices)==3 and len({owners[i]for i in f.vertices})==1,'Original same-owner triangles required')
            source_faces[owners[f.vertices[0]],tuple(sorted(canonical[i]for i in f.vertices))]+=1
        objects.append((obj,used,positions));cursor+=len(used)
    D.need(source_faces==faces and len(half_cells)==6,'Actual full face pairing and six serializer half-cells changed')
    groups={i:np.asarray(v,int)for i,v in groups.items()};q64={i:np.asarray(v,float)for i,v in q64.items()}
    qcanon={i:np.asarray(v,float)for i,v in qcanon.items()};qindependent={i:np.asarray(v,float)for i,v in qindependent.items()}
    def pose(action,tick):
        S.I.sample(rig,bpy.data.actions[action],tick)
        return[conv@np.asarray(rig.matrix_world)@np.asarray(rig.pose.bones[j['name']].matrix)@rest_inv[j['index']]@Ci@bind[j['index']]for j in profile['joints']]
    def skin():
        values=np.empty((cursor,3));graph=bpy.context.evaluated_depsgraph_get()
        for obj,used,positions in objects:
            evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh()
            try:
                D.need(len(mesh.vertices)==len(obj.data.vertices),'Evaluated topology changed');matrix=conv@np.asarray(evaluated.matrix_world)
                for i in used:values[positions[i]]=(matrix@np.asarray((*mesh.vertices[i].co,1.)))[:3]
            finally:evaluated.to_mesh_clear()
        return values
    def rigid(world,coordinates):
        values=np.empty((cursor,3))
        for i,ids in groups.items():values[ids]=transform(coordinates[i],world[i])
        return values
    idle_name=proof['animations']['IDLE']['action'];idle_basis=S.I.sample(rig,bpy.data.actions[idle_name],0)
    idle_source=pose(idle_name,0);idle_skin=skin();idle_tracks=decode_tracks((D.EXPORT/'animations/IDLE.bin').read_bytes(),26)
    idle_native=native_worlds(profile,idle_tracks,0);idle_packed=rigid(idle_native,qcanon)
    raw,boxes=descriptors(main,profile);regions,region_proof=derive_regions(profile,boxes,clouds,idle_native)
    reference=D.read(D.GROUND_AUDIT)
    D.need({str(k):v for k,v in regions.items()}==reference['own_tree_derived_hurt_regions']and
        hashlib.sha256(raw).hexdigest()==reference['hurt_descriptor_RAW_sha256'],'Original strict649 hurt regions/descriptors changed')
    envelope={int(k):v for k,v in reference['inherited_regional_exposure_native'].items()}
    idle_controls=[compare(box,idle_source,idle_native,clouds,regions,envelope[box['engine_joint']])for box in boxes]
    result.update(source_sha256=author['candidate_sha256'],authoring_sha256=a.author_sha256,default_size_applied_once=size,
        source_faces_exact=4093,actual_half_cell_identities=half_cells,original_ground_audit_sha256=D.GROUND_AUDIT_SHA,
        original_hurt_descriptor_sha256=hashlib.sha256(raw).hexdigest(),original_regional_envelope=envelope,
        derived_regions=regions,derived_region_proof=region_proof,unchanged_Idle_controls=idle_controls,
        maximum_TOTAL=0.,maximum_motion=0.,maximum_rigid_skin=0.,maximum_stance_sole=0.,minimum_floor=None)
    D.need(cursor==12279,'All original12279 source face-corner vertices required')
    def progress(units,rows):
        result['rule_construction_progress']=dict(units=units,integer_rows=rows);save()
    motions,packets,new_reports,construction=RULE.construct(rig,profile,author,proof,pose,skin,rigid,q64,size,progress)
    return dict(author=author,proof=proof,profile=profile,rig=rig,before=before,motions=motions,packets=packets,
                new_reports=new_reports,construction=construction)
