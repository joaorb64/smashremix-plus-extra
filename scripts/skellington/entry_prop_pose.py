"""Packed preview also drives the prop from its real quantized native table.

The separate v3 source audit stays unchanged. This helper changes only an
in-memory preview mesh after the saved-source readback proof has completed.
"""
from collections import Counter
import json
import struct

import bpy
from mathutils import Matrix,Vector

from scripts.skellington import entrance_study as base
from scripts.skellington.entry_native_pose import PackedEntry,display_triangles
from scripts.skellington_humanoid.profile import load_profile


class PackedActorAndHill(PackedEntry):
    def __init__(self,rig,folder,manifest):
        self.prop_bytes=(folder/'hill-native-feasibility.bin').read_bytes()
        self.prop_info=manifest['native_prop'];self.prop_motion=(struct.unpack_from('>I',self.prop_bytes,12)[0]&65535)*4
        self.prop_a=Matrix(load_profile()['authoring_to_runtime']).to_4x4();self.prop_ai=self.prop_a.inverted()
        lookup={base.runtime_xyz(v):i for i,v in enumerate(base.hill_vertices(0))}
        self.prop_indices=[lookup[struct.unpack_from('>hhh',self.prop_bytes,o)] for o in range(64,64+self.prop_info['vertex_buffer_bytes'],16)]
        initial={index:struct.unpack_from('>hhh',self.prop_bytes,64+i*16) for i,index in enumerate(self.prop_indices)}
        expected=Counter(tuple(sorted(initial[i] for i in face[:3])) for face in base.hill_faces())
        display=(struct.unpack_from('>I',self.prop_bytes,8)[0]&65535)*4
        actual=Counter(tuple(sorted(face)) for face in display_triangles(self.prop_bytes,display))
        if actual!=expected:raise ValueError('Rendered hill topology differs from actual exported native display')
        self.prop_object=bpy.data.objects['OriginalCurledHillStudy']
        self.prop_object.data=self.prop_object.data.copy();self.prop_object.shape_key_clear()
        self.maximum_prop_vertex_error=0.;self.prop_frames=set()
        super().__init__(rig,folder,manifest)

    def set(self,frame,check=False):
        super().set(frame,check=check)
        if frame!=int(frame):raise ValueError('Packed hill preview currently supports actual integer entry ticks only')
        vertices={}
        for i,index in enumerate(self.prop_indices):
            point=struct.unpack_from('>hhh',self.prop_bytes,self.prop_motion+(int(frame)*len(self.prop_indices)+i)*6)
            if index in vertices and vertices[index]!=point:raise ValueError('Native prop cache copies disagree')
            vertices[index]=point
        for i,point in vertices.items():self.prop_object.data.vertices[i].co=self.prop_ai@Vector(point)
        self.prop_object.data.update();bpy.context.view_layer.update()
        ev=self.prop_object.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh()
        for i,point in vertices.items():
            actual=self.prop_a@ev.matrix_world@mesh.vertices[i].co
            self.maximum_prop_vertex_error=max(self.maximum_prop_vertex_error,(actual-Vector(point)).length)
        ev.to_mesh_clear()
        if self.maximum_prop_vertex_error>.001:raise ValueError('Actual rendered hill vertices differ from native table')
        self.prop_frames.add(int(frame))

    def report(self):
        return dict(super().report(),actual_native_prop_triangles=self.prop_info['triangle_count'],
            actual_native_prop_table_poses=sorted(self.prop_frames),
            maximum_actual_prop_vertex_error_native=self.maximum_prop_vertex_error,
            prop_shape_keys_not_used_for_native_preview=True)
