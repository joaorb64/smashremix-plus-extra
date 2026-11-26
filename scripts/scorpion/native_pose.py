"""Deterministic native26 preview: direct basis solve and real vertex parity."""
from collections import Counter
import math
import numpy as np
import bpy
from mathutils import Matrix,Euler

from scripts.blitz_humanoid.animation import unpack_pose
from scripts.blitz_humanoid.rig import runtime_world_matrices
from scripts.scorpion.source_contract import display_triangles


class PackedPose:
    def __init__(self,rig,profile):
        self.rig=rig;self.profile=profile;self.a=Matrix(profile['authoring_to_runtime']).to_4x4();self.inverse=self.a.inverted()
        self.bind=runtime_world_matrices(profile);self.rest=[rig.data.bones[j['name']].matrix_local.copy() for j in profile['joints']]
        # Prevent Euler-compatible decomposition from choosing a different
        # 2*pi branch after a scrambled previous pose. Preview memory only.
        for bone in rig.pose.bones:bone.rotation_mode='QUATERNION'
        self.maximum_bone_error=0.;self.world=None

    def set(self,tracks,frame):
        self.rig.animation_data.action=None;bpy.context.scene.frame_set(frame);world=[];desired=[]
        for joint in self.profile['joints']:
            i=joint['index'];v=unpack_pose(tracks[i].sample(frame))
            if max(abs(s-1) for s in v[6:])>1e-6:raise ValueError('Scorpion own preview expects constant unit joint scales')
            local=Matrix.Translation(v[3:6])@Euler(v[:3],'XYZ').to_matrix().to_4x4()@Matrix.Diagonal((*v[6:],1))
            matrix=local if joint['parent'] is None else world[joint['parent']]@local;world.append(matrix)
            desired.append(self.inverse@matrix@self.bind[i].inverted()@self.a@self.rest[i])
        # PoseBone.matrix assignment depends on the current parent's evaluated
        # pose. Solve ALL basis matrices from desired/rest parents instead.
        for joint in self.profile['joints']:
            i=joint['index'];parent=joint['parent']
            if parent is None:basis=self.rest[i].inverted()@desired[i]
            else:
                rest_local=self.rest[parent].inverted()@self.rest[i]
                basis=rest_local.inverted()@desired[parent].inverted()@desired[i]
            self.rig.pose.bones[joint['name']].matrix_basis=basis
        bpy.context.view_layer.update()
        error=max(abs(self.rig.pose.bones[j['name']].matrix[r][c]-desired[j['index']][r][c]) for j in self.profile['joints'] for r in range(4) for c in range(4))
        if error>2e-5:raise ValueError(f'Packed preview bone reconstruction differs: {error}')
        self.maximum_bone_error=max(self.maximum_bone_error,error);self.world=world


class NativeGeometry:
    def __init__(self,profile,model,rig):
        self.profile=profile;self.a=Matrix(profile['authoring_to_runtime']).to_4x4();self.inverse=self.a.inverted();bind=runtime_world_matrices(profile)
        owners={j['name']:j['index'] for j in profile['joints']};actual={};self.mapping={};self.triangles=0;self.maximum_vertex_error=0.;self.repeated={};self.repeat_error=0.
        for obj in bpy.context.scene.objects:
            if obj.type!='MESH':continue
            mapping={};groups={g.index:g.name for g in obj.vertex_groups};used={i for p in obj.data.polygons for i in p.vertices}
            for i in used:
                v=obj.data.vertices[i];weight=[(groups[g.group],g.weight) for g in v.groups if g.weight>0]
                if len(weight)!=1 or weight[0][1]!=1:raise ValueError('Native preview requires exact rigid source ownership')
                joint=owners[weight[0][0]];q=tuple(round(x) for x in bind[joint].inverted()@self.a@obj.matrix_world@v.co);mapping[i]=(joint,q)
                if joint not in actual:
                    import struct
                    field=profile['descriptor']['high_offset']+joint*44+4;display=(struct.unpack_from('>I',model,field)[0]&65535)*4
                    actual[joint]=Counter(tuple(sorted(tuple(v[:3]) for v in tri)) for tri in display_triangles(model,display))
            for polygon in obj.data.polygons:
                joint=mapping[polygon.vertices[0]][0]
                if any(mapping[i][0]!=joint for i in polygon.vertices):raise ValueError('Mixed rigid source face ownership')
                key=tuple(sorted(mapping[i][1] for i in polygon.vertices))
                if not actual[joint][key]:raise ValueError('A rendered source face is absent from actual native geometry')
                actual[joint][key]-=1;self.triangles+=1
            # In-memory native display geometry, derived from actual source
            # faces verified in the real BIN. The saved scene is untouched.
            obj.data=obj.data.copy()
            for i,(joint,q) in mapping.items():obj.data.vertices[i].co=self.inverse@bind[joint]@__import__('mathutils').Vector(q)
            obj.data.update();self.mapping[obj.name]=mapping
        if any(any(v for v in counts.values()) for counts in actual.values()):raise ValueError('Native display contains a body face missing from source preview')

    def check(self,world,key):
        graph=bpy.context.evaluated_depsgraph_get();flat=[];maximum=0.
        for name,mapping in self.mapping.items():
            obj=bpy.data.objects[name];evaluated=obj.evaluated_get(graph);mesh=evaluated.to_mesh()
            for i,(joint,q) in sorted(mapping.items()):
                expected=world[joint]@__import__('mathutils').Vector(q);actual=self.a@evaluated.matrix_world@mesh.vertices[i].co
                maximum=max(maximum,(expected-actual).length);flat.extend(actual)
            evaluated.to_mesh_clear()
        if maximum>.05:raise ValueError(f'Actual native rendered vertex cloud differs: {maximum}')
        self.maximum_vertex_error=max(self.maximum_vertex_error,maximum);flat=np.asarray(flat)
        if key in self.repeated:
            repeat=float(np.abs(flat-self.repeated[key]).max());self.repeat_error=max(self.repeat_error,repeat)
            if repeat>1e-5:raise ValueError('Packed preview depends on prior frame/pose order')
        else:self.repeated[key]=flat
