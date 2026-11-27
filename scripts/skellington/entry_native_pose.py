"""Owned entry study: actual BIN face/vertex proof and deterministic packed pose.

No other character's exporter or preview defaults are imported or modified.
"""
from collections import Counter
import json
import math
from pathlib import Path
import struct

import bpy
from mathutils import Matrix,Euler,Vector

from scripts.skellington import entrance_study as base
from scripts.skellington_humanoid.animation import decode_tracks,unpack_pose
from scripts.skellington_humanoid.rig import runtime_world_matrices
from scripts.skellington_humanoid.profile import load_profile,target


def worlds(profile,tracks,frame):
    result=[]
    for joint in profile['joints']:
        v=unpack_pose(tracks[joint['index']].sample(frame))
        local=Matrix.Translation(v[3:6])@Euler(v[:3],'XYZ').to_matrix().to_4x4()@Matrix.Diagonal((*v[6:],1))
        result.append(local if joint['parent'] is None else result[joint['parent']]@local)
    return result


def display_triangles(data,start):
    cache={};triangles=[];active=set()
    def walk(start):
        if start in active:raise ValueError('Recursive native body display')
        active.add(start)
        for address in range(start,len(data)-7,8):
            first,second=struct.unpack_from('>II',data,address);opcode=first>>24
            if opcode==1:
                count=first>>12&255;end=first>>1&127;offset=(second&65535)*4
                if not 0<count<=30 or end<count or offset+count*16>len(data):raise ValueError('Invalid native vertex cache')
                for i in range(count):cache[end-count+i]=struct.unpack_from('>hhh',data,offset+i*16)
            elif opcode in (5,6):
                for word in ((first,second) if opcode==6 else (first,)):
                    ids=[(word>>shift&255)//2 for shift in (16,8,0)]
                    if any(i not in cache for i in ids):raise ValueError('Native triangle outside cache')
                    triangles.append(tuple(cache[i] for i in ids))
            elif opcode==0xDE:
                walk((second&65535)*4)
                if first>>16&255:active.remove(start);return
            elif opcode==0xDF:active.remove(start);return
            elif opcode in (0xDA,0xD8):raise ValueError('Unexpected matrix in ordinary actor display')
        raise ValueError('Unterminated native body display')
    walk(start);return triangles


def actor_mapping(profile,rig):
    a=Matrix(profile['authoring_to_runtime']).to_4x4();bind=runtime_world_matrices(profile)
    owners={j['name']:j['index'] for j in profile['joints']};mapping={};counts={};triangles=0
    model=(base.PACKAGE/'character.bin').read_bytes()
    for obj in bpy.context.scene.objects:
        if obj.type!='MESH' or obj.get('study_original_prop') or obj.get('skellington_role'):continue
        groups={g.index:g.name for g in obj.vertex_groups};rows={}
        for i in {i for p in obj.data.polygons for i in p.vertices}:
            v=obj.data.vertices[i];weight=[(groups[g.group],g.weight) for g in v.groups if g.weight>0]
            if len(weight)!=1 or weight[0][1]!=1:raise ValueError('Actor lost native rigid ownership')
            joint=owners[weight[0][0]];exact=bind[joint].inverted()@a@obj.matrix_world@v.co
            rows[i]=(joint,exact,Vector(tuple(round(x) for x in exact)))
            if joint not in counts:
                field=profile['descriptor']['high_offset']+joint*44+4
                counts[joint]=Counter(tuple(sorted(t)) for t in display_triangles(model,target(model,field)))
        for face in obj.data.polygons:
            joint=rows[face.vertices[0]][0]
            if any(rows[i][0]!=joint for i in face.vertices):raise ValueError('Mixed native face ownership')
            key=tuple(sorted(tuple(rows[i][2]) for i in face.vertices))
            if not counts[joint][key]:raise ValueError('Actual saved actor face absent from canonical BIN')
            counts[joint][key]-=1;triangles+=1
        mapping[obj.name]=rows
    if any(any(c.values()) for c in counts.values()):raise ValueError('Canonical ordinary actor face absent from preview')
    return mapping,triangles


class PackedEntry:
    def __init__(self,rig,folder,manifest):
        self.rig=rig;self.profile=load_profile();self.a=Matrix(self.profile['authoring_to_runtime']).to_4x4();self.ai=self.a.inverted()
        self.bind=runtime_world_matrices(self.profile);self.rest=[rig.data.bones[j['name']].matrix_local.copy() for j in self.profile['joints']]
        self.tracks=decode_tracks((folder/'ENTRY_STUDY.bin').read_bytes(),26)
        self.mapping,self.triangles=actor_mapping(self.profile,rig)
        # Quantize only the preview copy, after actual face ownership was proved.
        for name,rows in self.mapping.items():
            obj=bpy.data.objects[name];obj.data=obj.data.copy()
            for i,(joint,exact,q) in rows.items():obj.data.vertices[i].co=self.ai@self.bind[joint]@q
            obj.data.update()
        for bone in rig.pose.bones:bone.rotation_mode='QUATERNION'
        self.max_bone=0.;self.max_vertex=0.;self.repeated={};self.repeat_error=0.
        # All critical phases are checked twice in a deliberately changed order.
        for frame in (0,1,6,15,30,46,54,60,30,1,60,0):self.set(frame,check=True)

    def set(self,frame,check=False):
        self.rig.animation_data.action=None;bpy.context.scene.frame_set(frame)
        native=worlds(self.profile,self.tracks,frame)
        desired=[self.ai@native[i]@self.bind[i].inverted()@self.a@self.rest[i] for i in range(26)]
        for joint in self.profile['joints']:
            i=joint['index'];parent=joint['parent']
            local=self.rest[i].inverted()@desired[i] if parent is None else (self.rest[parent].inverted()@self.rest[i]).inverted()@desired[parent].inverted()@desired[i]
            self.rig.pose.bones[joint['name']].matrix_basis=local
        bpy.context.view_layer.update()
        error=max(abs(self.rig.pose.bones[j['name']].matrix[r][c]-desired[j['index']][r][c]) for j in self.profile['joints'] for r in range(4) for c in range(4))
        if error>2e-5:raise ValueError('Packed entry reconstruction differs from decoded native matrices')
        self.max_bone=max(self.max_bone,error)
        # The source objects remain in memory after head-preview splitting;
        # check their real evaluated vertices, independently of visibility.
        graph=bpy.context.evaluated_depsgraph_get();values=[]
        for name,rows in self.mapping.items():
            obj=bpy.data.objects[name];ev=obj.evaluated_get(graph);mesh=ev.to_mesh()
            for i,(joint,exact,q) in sorted(rows.items()):
                actual=self.a@ev.matrix_world@mesh.vertices[i].co;expected=native[joint]@q
                self.max_vertex=max(self.max_vertex,(actual-expected).length);values.extend(actual)
            ev.to_mesh_clear()
        if self.max_vertex>.05:raise ValueError('Actual rendered native entry vertices differ')
        if frame in self.repeated:
            difference=max(abs(x-y) for x,y in zip(values,self.repeated[frame]));self.repeat_error=max(self.repeat_error,difference)
            if difference>1e-5:raise ValueError('Packed entry depends on previous frame order')
        else:self.repeated[frame]=values

    def report(self):
        return dict(actual_canonical_body_triangles=self.triangles,maximum_bone_matrix_error=self.max_bone,
            maximum_actual_vertex_error_native=self.max_vertex,repeated_order_error=self.repeat_error,
            no_canonical_mesh_changes=True)


def audit(folder, *, configure_callback=None,unrotate_point=None,surface_height=None):
    from scripts.skellington.refine_entrance import configure,surface
    surface_height=surface_height or surface
    (configure_callback or configure)();manifest=json.loads((folder/'study.json').read_text());author=json.loads((folder/'authoring.json').read_text());base.verify(manifest)
    source=Path(author['candidate'])
    if base.sha(source)!=author['candidate_sha256']:raise ValueError('Candidate source changed')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    rig=bpy.data.objects['HumanoidRig'];hill=bpy.data.objects['OriginalCurledHillStudy']
    base.audit_saved_study(folder,manifest,author,rig,hill)
    profile=load_profile();a=Matrix(profile['authoring_to_runtime']).to_4x4();ai=a.inverted();bind=runtime_world_matrices(profile)
    mapping,triangles=actor_mapping(profile,rig);tracks=decode_tracks((folder/'ENTRY_STUDY.bin').read_bytes(),26)
    rest=[rig.data.bones[j['name']].matrix_local.inverted() for j in profile['joints']]
    rig.animation_data.action=bpy.data.actions[manifest['body_action']];rig.animation_data.action_slot=rig.animation_data.action.slots[0]
    rows=[];max_error=0.;max_rigid=0.;minimum=math.inf
    for frame in range(61):
        bpy.context.scene.frame_set(frame);bpy.context.view_layer.update();packed=worlds(profile,tracks,frame)
        src=[a@rig.pose.bones[j['name']].matrix@rest[j['index']]@ai@bind[j['index']] for j in profile['joints']]
        rb=[];tb=[]
        for joint in profile['joints']:
            i=joint['index'];p=joint['parent'];s=src[i] if p is None else src[p].inverted()@src[i];n=packed[i] if p is None else packed[p].inverted()@packed[i]
            angle=s.to_quaternion().rotation_difference(n.to_quaternion()).angle;translation=max(abs(s[r][3]-n[r][3]) for r in range(3))
            if angle>.01201 or translation>.1252:raise ValueError('Actual saved body differs beyond unchanged codec contract')
            rd=math.sqrt(sum((s[r][c]-n[r][c])**2 for r in range(3) for c in range(3)));te=(s.translation-n.translation).length
            rb.append(rd if p is None else rb[p]+rd);tb.append(te if p is None else tb[p]+rb[p]*s.translation.length+te)
        graph=bpy.context.evaluated_depsgraph_get();error=0.;rigid=0.;boot=math.inf
        for name,vertices in mapping.items():
            obj=bpy.data.objects[name];ev=obj.evaluated_get(graph);mesh=ev.to_mesh()
            for i,(joint,exact,q) in vertices.items():
                actual=a@ev.matrix_world@mesh.vertices[i].co;encoded=packed[joint]@q
                rigid=max(rigid,(actual-src[joint]@exact).length);distance=(actual-encoded).length
                bound=tb[joint]+rb[joint]*q.length+(exact-q).length+.01
                if distance>bound:raise ValueError('Direct saved actor/native vertex error exceeds derived accumulated codec bound')
                error=max(error,distance)
                if frame<48 and profile['joints'][joint]['name'] in ('foot.L','foot.R'):
                    point=ai@encoded
                    if unrotate_point:point=unrotate_point(point,frame)
                    boot=min(boot,(point.z-surface_height(frame,point.y))*1000/3)
            ev.to_mesh_clear()
        if rigid>.003:raise ValueError('Actual saved rigid skin differs from native bone ownership')
        if frame<48 and boot<-2:raise ValueError(f'Actual packed boot penetrates hill beyond2native: {frame}, {boot}')
        max_error=max(max_error,error);max_rigid=max(max_rigid,rigid);minimum=min(minimum,boot)
        rows.append(dict(frame=frame,source_native_vertex_error_native=error,source_rigid_skin_error_native=rigid,packed_boot_clearance_native=None if boot==math.inf else boot))
    pose=PackedEntry(rig,folder,manifest)
    for frame in range(61):pose.set(frame)
    result=dict(schema='skellington-entry-direct-source-native-v1',candidate_sha256=base.sha(source),body_sha256=base.sha(base.PACKAGE/'character.bin'),
        profile_sha256=base.sha(base.PACKAGE/'profile.json'),helper_sha256=base.sha(Path(__file__)),source_actions_preserved=65,canonical_files_unchanged=len(manifest['protected_source_hashes']),
        actual_body_triangles=triangles,all_integer_frames=61,source_poses_evaluated_directly=True,maximum_source_native_vertex_error_native=max_error,
        maximum_source_rigid_skin_error_native=max_rigid,minimum_packed_boot_clearance_native=minimum,packing_floor_guard_native=-2,
        packed_preview=pose.report(),prop_saved_packed_readback='saved-source-audit.json',source_unchanged=base.sha(source)==author['candidate_sha256'],installed=False,pass_all=True,samples=rows)
    base.verify(manifest)
    (folder/'source-native-audit.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='samples'}))
