"""All actual741 faces and quarter poses for two original entrance Actions."""
import argparse
from collections import Counter
import json
import math
import os
from pathlib import Path
import struct
import sys
import traceback
import bpy
import numpy as np
from mathutils import Matrix
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
import figatree as FT
from scripts.scorpion.source_contract import PACKAGE,sha,assert_preserved,action_fingerprint
from scripts.scorpion.entrance_data import ENTRY as MENU,MARKERS,NATIVE_FLAGS,native_clip,neutral_root,split_body
from scripts.scorpion.audit_specials import matrix,worlds,transform
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.rig import runtime_world_matrices
CHANNELS=('rx','ry','rz','tx','ty','tz','sx','sy','sz')


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use coordinator existing lease')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--receipt-dir',type=Path,required=True);p.add_argument('--host-preflight',type=Path,required=True)
    args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=args.study_dir.resolve();out=args.receipt_dir.resolve()
    if out.exists():raise FileExistsError('Preserve all source/native audits')
    out.mkdir(parents=True);author=json.loads((folder/'authoring.json').read_text(encoding='utf-8'));source=Path(author['candidate'])
    host=json.loads(args.host_preflight.read_text(encoding='utf-8'))
    if sha(args.host_preflight)!=author['host_preflight_sha256']or not host['full_host_package_verification_passed']or host['canonical177_RAW_sha256']!=author['canonical_package_sha256']or host['verified_manifest']!=json.loads((PACKAGE/'source-manifest.json').read_text(encoding='utf-8')):raise ValueError('Exact full host image/package verification subject changed')
    if sha(source)!=author['candidate_sha256']or len(author['canonical_package_sha256'])!=177 or any(sha(PACKAGE/n)!=v for n,v in author['canonical_package_sha256'].items()):raise ValueError('Frozen candidate/current177 inputs changed')
    profile=json.loads((PACKAGE/'profile.json').read_text(encoding='utf-8'));bindings=json.loads((PACKAGE/'animation_sources.json').read_text(encoding='utf-8'))['bindings']
    fighter=MF.load(PACKAGE/'main.bin',PACKAGE/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head'])
    detail=fighter.details['hi'];native_geometry,unused=MF.decode_model(fighter,detail['joints'],detail['mobjs'],[(j.index,j.dl)for j in detail['joints']])
    native_faces=Counter((t.corners[0][0],tuple(sorted(tuple(c[1])for c in t.corners)))for t in native_geometry.tris)
    if sum(native_faces.values())!=741:raise ValueError('The actual selected741-face model changed')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);scene=bpy.context.scene;rig=bpy.data.objects['HumanoidRig'];assert_preserved(author['preserved_assets'])
    if len(author['preserved_actions'])!=59 or any(action_fingerprint(bpy.data.actions[n])!=v for n,v in{**author['preserved_actions'],**author['new_action_fingerprints']}.items()):raise ValueError('Old59/new2 source curves changed')
    A=Matrix(profile['authoring_to_runtime']).to_4x4();An=np.asarray(A);Ai=np.linalg.inv(An);bind_m=runtime_world_matrices(profile);bind=[np.asarray(m)for m in bind_m]
    ri=[np.linalg.inv(np.asarray(rig.data.bones[j['name']].matrix_local))for j in profile['joints']];owners={j['name']:j['index']for j in profile['joints']};mapping={};source_faces=Counter()
    for obj in scene.objects:
        if obj.type!='MESH':continue
        used=sorted({i for face in obj.data.polygons for i in face.vertices});groups={g.index:g.name for g in obj.vertex_groups};ids=[];exact=[];quantized=[]
        for i in used:
            v=obj.data.vertices[i];weights=[(groups[g.group],g.weight)for g in v.groups if g.weight>0]
            if len(weights)!=1 or weights[0][1]!=1:raise ValueError('Original rigid source ownership changed')
            j=owners[weights[0][0]];q=bind_m[j].inverted()@A@obj.matrix_world@v.co
            ids.append(j);exact.append(tuple(q));quantized.append(tuple(round(x)for x in q))
        at={i:k for k,i in enumerate(used)}
        for face in obj.data.polygons:
            if len(face.vertices)!=3 or len({ids[at[i]]for i in face.vertices})!=1:raise ValueError('Source rigid native triangle ownership differs')
            source_faces[ids[at[face.vertices[0]]],tuple(sorted(quantized[at[i]]for i in face.vertices))]+=1
        mapping[obj.name]=dict(indices=used,owners=np.asarray(ids),exact=np.asarray(exact),packed=np.asarray(quantized))
    if source_faces!=native_faces:raise ValueError('Every source face/quantized vertex must match actual native geometry')
    def pose(name,tick):
        rig.animation_data.action=None
        for bone in rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
        action=bpy.data.actions[name];rig.animation_data.action=action;rig.animation_data.action_slot=action.slots[0]
        whole=math.floor(tick);scene.frame_set(whole,subframe=tick-whole);bpy.context.view_layer.update()
        sw=[An@np.asarray(rig.pose.bones[j['name']].matrix)@ri[j['index']]@Ai@bind[j['index']]for j in profile['joints']]
        graph=bpy.context.evaluated_depsgraph_get();points={}
        for name,row in mapping.items():
            obj=scene.objects[name].evaluated_get(graph);mesh=obj.to_mesh();vertices=np.asarray([tuple(mesh.vertices[i].co)for i in row['indices']]);ow=An@np.asarray(obj.matrix_world)
            points[name]=vertices@ow[:3,:3].T+ow[:3,3];obj.to_mesh_clear()
        return sw,points
    def packed_points(w):
        points={}
        for name,row in mapping.items():
            result=np.empty_like(row['packed'],dtype=float)
            for j in set(row['owners']):
                mask=row['owners']==j;result[mask]=transform(row['packed'][mask],w[j])
            points[name]=result
        return points
    def delta(a,b):return max(float(np.linalg.norm(v-b[n],axis=1).max())for n,v in a.items())
    def floor(points):return min(float(v[:,1].min())for v in points.values())
    def sole(points,side):return min(float(v[mapping[n]['owners']==owners['foot.'+side],1].min())for n,v in points.items()if np.any(mapping[n]['owners']==owners['foot.'+side]))
    idle_world,idle_source=pose(bindings['IDLE']['action'],0);idle_tracks=decode_tracks((PACKAGE/'animations/IDLE.bin').read_bytes(),26);idle_native=packed_points(worlds(idle_tracks,0,profile))
    idle_basis={b.name:np.asarray(b.matrix_basis).copy()for b in rig.pose.bones};baseline_floor=(floor(idle_source),floor(idle_native));feet={s:(sole(idle_source,s),sole(idle_native,s))for s in'LR'}
    default_scale=struct.unpack_from('>f',(PACKAGE/'main.bin').read_bytes(),profile['engine']['attribute_offset'])[0]
    changed={'spine','head','upper_arm.R','forearm.R','upper_arm.L','forearm.L'};samples=[];joins=[];active=None;maximum=rigid_max=fixed=max_support=carry=0.;minimum_floor=math.inf;minimum_reach=math.inf
    try:
        for slot,spec in MENU.items():
            native_binary=(folder/'animations'/f'{slot}.bin').read_bytes();binary=(folder/'strict-body'/f'{slot}.bin').read_bytes();fresh,entry=export_action(profile,rig,bpy.data.actions[spec['action']],loop=False)
            if fresh!=binary or native_clip(binary,spec['duration_ticks'])!=native_binary or sha(folder/'animations'/f'{slot}.bin')!=author['animation_reports'][slot]['native_sha256']or{m.name:m.frame for m in bpy.data.actions[spec['action']].pose_markers}!=MARKERS[slot]:raise ValueError('Saved new source/strictbody/mixednative/marker mismatch')
            tracks=split_body(native_binary,binary,spec['duration_ticks']);decoded=FT.load(fighter,binary,0,1)
            if FT.joint_order(fighter,1)!=list(range(4,29))or decoded['entries']!=26 or decoded['frames']!=spec['duration_ticks']+1 or decoded['loop']or decoded['note']!='26 entries, the flags 00000001 give 25 joints':raise ValueError('Actual owned16-bit25-body/26-header finite contract differs')
            root,end=MF.simulate_anim(neutral_root(spec['duration_ticks']),{},0,spec['duration_ticks']+2)
            if end!=spec['duration_ticks']or any(any(row.get(i,0.)!=(1. if i>=7 else 0.)for i in(0,1,2,4,5,6,7,8,9))for row in root):raise ValueError('Explicit32-bit TransN is not zeroTRS/unitScale over actual duration')
            for quarter in range(spec['duration_ticks']*4+1):
                tick=quarter/4;active=dict(slot=slot,frame=tick);sw,points=pose(spec['action'],tick);nw=worlds(tracks,tick,profile);native=packed_points(nw);rb=[];tb=[];frame_error=rigid_error=0.
                for joint in profile['joints']:
                    i=joint['index'];parent=joint['parent'];v=unpack_pose(tracks[i].sample(tick));sl=sw[i]if parent is None else np.linalg.inv(sw[parent])@sw[i];nl=matrix(v);dt=sl[:3,3]-nl[:3,3]
                    angle=math.acos(float(np.clip((np.trace(sl[:3,:3].T@nl[:3,:3])-1)/2,-1,1)))
                    if angle>.01201 or np.abs(dt).max()>.1252 or max(abs(s-1)for s in v[6:])>1e-6:raise ValueError('Original local codec/unit-scale bound differs: '+str((slot,tick,i,angle,dt.tolist())))
                    if quarter%4==0 and i<25 and max(abs(a-b)for a,b in zip(v,(decoded['values'][f'joint_{i:02d}'][k][int(tick)]for k in CHANNELS)))>1e-5:raise ValueError('Actual native descriptor playback shifted')
                    rd=float(np.linalg.norm(sl[:3,:3]-nl[:3,:3],2));td=float(np.linalg.norm(dt));rb.append(rd if parent is None else rb[parent]+rd);tb.append(td if parent is None else tb[parent]+rb[parent]*float(np.linalg.norm(sl[:3,3]))+td)
                    if i not in profile['authoring']['translation_joints']:fixed=max(fixed,float(np.abs(np.asarray(v[3:6])-joint['bind_local']['translation']).max()))
                    if joint['name']not in changed:
                        if np.abs(np.asarray(rig.pose.bones[joint['name']].matrix_basis)-idle_basis[joint['name']]).max()>2e-5 or tracks[i].sample(tick)!=idle_tracks[i].sample(0):raise ValueError('Unrelated/closed-hand/lower-body source/native channel changed: '+str((slot,tick,joint['name'])))
                for name,row in mapping.items():
                    for i in set(row['owners']):
                        mask=row['owners']==i;rigid=transform(row['exact'][mask],sw[i]);rerror=float(np.linalg.norm(points[name][mask]-rigid,axis=1).max());errors=np.linalg.norm(points[name][mask]-native[name][mask],axis=1)
                        limits=tb[i]+rb[i]*np.linalg.norm(row['packed'][mask],axis=1)+np.linalg.norm(row['exact'][mask]-row['packed'][mask],axis=1)+.01
                        if rerror>.003 or np.any(errors>limits):raise ValueError('Actual source/native vertices exceed existing derived codec bounds: '+str((slot,tick,name,i,float(errors.max()),float(limits.max()),rerror)))
                        frame_error=max(frame_error,float(errors.max()));rigid_error=max(rigid_error,rerror)
                support=max(max(abs(sole(points,s)-feet[s][0]),abs(sole(native,s)-feet[s][1]))for s in'LR');low=min(floor(points)-baseline_floor[0],floor(native)-baseline_floor[1]);carry=max(carry,float(np.linalg.norm(nw[0][[0,2],3]-worlds(idle_tracks,0,profile)[0][[0,2],3])))
                if support>2 or low< -2 or carry>.25:raise ValueError('Unchanged actual sole/floor/root-carry limit failed: '+str((slot,tick,support,low,carry)))
                reach=[]
                for side in'LR':
                    u,l,h=[rig.pose.bones[n+'.'+side].head.copy()for n in('upper_arm','forearm','hand')];sr=(l-u).length+(h-l).length-(h-u).length
                    u,l,h=[nw[owners[n+'.'+side]][:3,3]for n in('upper_arm','forearm','hand')];nr=(np.linalg.norm(l-u)+np.linalg.norm(h-l)-np.linalg.norm(h-u))/float(np.linalg.norm(An[:3,0]))
                    if min(sr,nr)<.020:raise ValueError('Actual quarter arm reach reserve below20mm: '+str((slot,tick,side,sr,nr)))
                    reach.append(float(min(sr,nr)))
                if frame_error*default_scale>2:raise ValueError('Actual source/packed default-Size vertex error exceeds2native: '+str((slot,tick,frame_error,default_scale)))
                minimum_reach=min(minimum_reach,*reach);maximum=max(maximum,frame_error);rigid_max=max(rigid_max,rigid_error);max_support=max(max_support,support);minimum_floor=min(minimum_floor,low)
                samples.append(dict(slot=slot,frame=tick,maximum_source_native_vertex_error_native=frame_error,maximum_source_rigid_error_native=rigid_error,maximum_sole_difference_native=support,minimum_body_floor_delta_native=low,minimum_actual_arm_reach_reserve_m=min(reach)))
                if(slot=='ENTRY_START'and tick==0)or(slot=='ENTRY_END'and tick==30):
                    ds=delta(points,idle_source);dn=delta(native,idle_native)
                    if ds>.003 or dn>1e-7:raise ValueError('Exact ownedIdle source/native entry endpoint differs: '+str((slot,tick,ds,dn)))
                    joins.append(dict(slot=slot,frame=tick,kind='ownedIdle',source_vertex_delta_native=ds,native_vertex_delta_native=dn))
        first_tracks=decode_tracks((folder/'strict-body/ENTRY_START.bin').read_bytes(),26);last_tracks=decode_tracks((folder/'strict-body/ENTRY_END.bin').read_bytes(),26)
        unused,start_end=pose(MENU['ENTRY_START']['action'],90);unused,end_zero=pose(MENU['ENTRY_END']['action'],0);source_join=delta(start_end,end_zero);native_join=delta(packed_points(worlds(first_tracks,90,profile)),packed_points(worlds(last_tracks,0,profile)))
        if source_join>.003 or native_join>1e-7:raise ValueError('Exact shared90→0 source/native stage join differs')
        joins.append(dict(kind='ENTRY_START90_to_ENTRY_END0',source_vertex_delta_native=source_join,native_vertex_delta_native=native_join))
        if len(samples)!=482 or fixed>.1251:raise ValueError('Full quarter coverage/fixed-link bound differs')
        assert_preserved(author['preserved_assets'])
        if sha(source)!=author['candidate_sha256']or any(sha(PACKAGE/n)!=v for n,v in author['canonical_package_sha256'].items()):raise ValueError('Read-only source/177 inputs changed')
    except Exception:
        (out/'source-native-entry-failed.json').write_text(json.dumps(dict(pass_all=False,active_case=active,samples=samples,joins=joins),indent=2)+'\n',encoding='utf-8')
        (out/'exception.txt').write_text(traceback.format_exc(),encoding='utf-8');raise
    result=dict(pass_all=True,candidate_sha256=sha(source),actual_source_attributed_native_faces=741,protected_files=177,preserved_original_actions=59,preserved_original_action_reexports=56,
        native_flags=NATIVE_FLAGS,actual_native_tree=[1,*range(4,29)],strict_body_tree=list(range(4,29)),ordinary_pointer_count=26,explicit_neutral32_root_program=True,neutral_root_native_MIPS_ownership_and_begin_pending=True,default_actor_Size=default_scale,maximum_default_Size_source_native_vertex_error=maximum*default_scale,source_native_quarter_samples=len(samples),samples=samples,joins=joins,
        maximum_source_native_vertex_error_native=maximum,maximum_source_rigid_error_native=rigid_max,maximum_fixed_link_error_native=fixed,
        maximum_support_sole_difference_native=max_support,minimum_body_floor_delta_native=minimum_floor,maximum_body_horizontal_carry_native=carry,
        minimum_actual_arm_reach_reserve_m=minimum_reach,unchanged_lower_body_and_closed_hand_source_native_channels=True,
        global_vertex_tolerance_not_added=True,codec_contract='Existing Scorpion .01201rad/.1252localNative; derived accumulated operator/translation/vertex quantization+.01native roundoff',
        actual_ownbegin_savedLR_anchor_native_MIPS_and_rendered_acceptance_pending=True,source_saved=False,live_gameplay_verified=False)
    (out/'source-native-entry-audit.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps({k:v for k,v in result.items()if k not in('samples','joins')}))

if __name__=='__main__':main()
