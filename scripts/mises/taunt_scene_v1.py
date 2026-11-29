"""Actual Mises geometry and the unchanged source17 CUBIC reproduction recipe."""
from collections import Counter
import hashlib
import json
import math
import bpy
import numpy as np
from mathutils import Matrix,Euler
from scripts.mises.taunt_study_data_v1 import *
from scripts.mises.source_contract import scene_fingerprint,action_fingerprint,curves,actual_book_contract
from scripts.mises.attack_data import ATTACKS
from scripts.mises.cubic_interval import BITS,fit_rates,encode_interval
from scripts.godzilla.motion_samples import sample16
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose,serialize_tracks
from scripts.blitz_humanoid.rig import runtime_world_matrices


def plain(v):
    if v is None or isinstance(v,(str,int,float,bool)):return v
    if isinstance(v,bpy.types.ID):return dict(type=v.bl_rna.identifier,name=v.name)
    if hasattr(v,'items'):return{k:plain(x)for k,x in v.items()}
    return[plain(x)for x in v]


def actions():
    return{a.name:dict(curve_fingerprint=action_fingerprint(a),properties={k:plain(a[k])for k in a.keys()})for a in bpy.data.actions}


def assets():
    images={}
    for im in bpy.data.images:
        pixels=np.empty(len(im.pixels),np.float32);im.pixels.foreach_get(pixels)
        images[im.name]=dict(filepath=im.filepath,pixels=hashlib.sha256(pixels.astype('<f4',copy=False).tobytes()).hexdigest())
    return dict(core=scene_fingerprint(),images=images,
        object_properties={o.name:{k:plain(o[k])for k in o.keys()}for o in bpy.data.objects},
        original_ID_flags={kind:{x.name:x.use_fake_user for x in getattr(bpy.data,kind)}for kind in('objects','meshes','armatures','materials','images')})


class SourceScene:
    def __init__(self):
        import sys
        sys.path.insert(0,str(ROOT/'scripts/ssb64_model'))
        import model_files as MF
        import gamedata as GD
        self.profile=load_profile(TEMPLATE/'profile.json');self.record=read(TEMPLATE/'normal-source.json')
        self.rig=bpy.data.objects['HumanoidRig'];self.scene=bpy.context.scene
        self.a=Matrix(self.profile['authoring_to_runtime']).to_4x4();self.ai=self.a.inverted()
        self.bind=runtime_world_matrices(self.profile)
        self.rest=[self.rig.data.bones[j['name']].matrix_local.inverted()for j in self.profile['joints']]
        self.book=actual_book_contract(self.profile,(TEMPLATE/'character.bin').read_bytes())
        need(json.loads(json.dumps(self.book,allow_nan=False))==self.record['actual_book'],'Exact48-face left-hand book contract changed')
        self.size=self.book['actual_default_size'];donor=self.profile['donor']
        f=MF.load(TEMPLATE/'main.bin',TEMPLATE/'character.bin',donor['main']['table_head'],donor['main']['resource_head'],donor['character']['table_head'])
        self.boxes=GD.read_hurtboxes(f.main,f.attr);detail=f.details['hi']
        geometry,_=MF.decode_model(f,detail['joints'],detail['mobjs'],[(j.index,j.dl)for j in detail['joints']])
        actual=Counter(tuple(sorted((int(o),*map(int,p),*map(int,c))for o,p,n,st,c in tri.corners))for tri in geometry.tris)
        names={j['name']:j['index']for j in self.profile['joints']};self.mapping=[];self.by_object={};expected=Counter()
        for obj in bpy.context.scene.objects:
            if obj.type!='MESH':continue
            records=[]
            for v in obj.data.vertices:
                weights=[(obj.vertex_groups[g.group].name,g.weight)for g in v.groups if g.weight>1e-6]
                need(len(weights)==1 and weights[0][1]==1.,'Every original vertex needs its exact rigid owner')
                owner=names[weights[0][0]];point=np.asarray(self.bind[owner].inverted()@self.a@obj.matrix_world@v.co)
                records.append((owner,np.rint(point).astype(int)));self.by_object.setdefault(obj.name,[]).append(len(self.mapping))
                self.mapping.append((obj.name,v.index,owner,point))
            for p in obj.data.polygons:
                color=obj.data.materials[p.material_index].node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value
                expected[tuple(sorted((records[i][0],*map(int,records[i][1]),*tuple(round(v*255)for v in color))for i in p.vertices))]+=1
        need(actual==expected and len(geometry.tris)==1249 and len(self.mapping)==723 and len(self.boxes)==11,
             'All original1249 faces/723 vertices/11 owned volumes required')
        self.owner_ids=np.array([r[2]for r in self.mapping]);self.points=np.array([r[3]for r in self.mapping]);self.rounded=np.rint(self.points)
        self.body=np.array([i for i,r in enumerate(self.mapping)if r[0]!=self.book['source_object']])
        self.book_ids=np.array(self.by_object[self.book['source_object']])
        self.feet=np.array([i for i,r in enumerate(self.mapping)if self.profile['joints'][r[2]]['name']in('foot.L','foot.R')])

    def select(self,name):
        self.rig.animation_data.action=None
        for bone in self.rig.pose.bones:bone.matrix_basis=Matrix.Identity(4)
        action=bpy.data.actions[name];self.rig.animation_data.action=action;self.rig.animation_data.action_slot=action.slots[0]
        return action

    def sample(self,frame,reference):
        self.scene.frame_set(math.floor(frame),subframe=frame%1)
        graph=bpy.context.evaluated_depsgraph_get();evaluated=self.rig.evaluated_get(graph)
        true=[self.a@evaluated.pose.bones[j['name']].matrix@self.rest[j['index']]@self.ai@self.bind[j['index']]for j in self.profile['joints']]
        values=[]
        for joint in self.profile['joints']:
            i,parent=joint['index'],joint['parent'];local=true[i]if parent is None else true[parent].inverted()@true[i]
            ref=unpack_pose(reference[i].sample(frame));angle=local.to_euler('XYZ',Euler(ref[:3],'XYZ'))
            values.append([*angle,*local.translation,*local.to_scale()])
        objects={}
        for name in self.by_object:
            obj=bpy.data.objects[name].evaluated_get(graph);mesh=obj.to_mesh()
            try:objects[name]=np.array([tuple(self.size*(self.a@obj.matrix_world@v.co))for v in mesh.vertices])
            finally:obj.to_mesh_clear()
        return np.asarray(values),np.array([objects[n][i]for n,i,owner,point in self.mapping]),np.asarray(true)

    def transform(self,points,pose):
        matrices=np.asarray(pose)[self.owner_ids]
        return self.size*(np.einsum('nij,nj->ni',matrices[:,:3,:3],points)+matrices[:,:3,3])

    def cubic_packet(self,name):
        action=self.select(name);binary,report=export_action(self.profile,self.rig,action,loop=False)
        linear=decode_tracks(binary,26);duration=report['duration_ticks'];self.select(name)
        desired=np.array([self.sample(q/4,linear)[0]for q in range(duration*4+1)])
        fixed=np.array([[linear[j].sample(t)for j in range(26)]for t in range(duration+1)])
        scripts={}
        for j in range(26):
            segments=[]
            for t in range(duration):
                interval=encode_interval(fixed[t:t+2,j],fit_rates(desired[t*4:t*4+5,j],fixed[t:t+2,j]))
                if not segments:segments.append(interval[:20])
                segments.append(interval[20:80])
            script=b''.join(segments)+b'\0\0';scripts[j]=script+bytes(-len(script)%4)
        binary=serialize_tracks(scripts,26)
        import figatree as FT
        values=np.empty((duration*4+1,26,9))
        for j in range(26):
            pointer=(int.from_bytes(binary[j*4:j*4+4],'big')&65535)*4
            parsed,end=sample16(binary,pointer,duration*4+1,step=.25);integer,integer_end=FT.simulate16(binary,pointer,duration+1)
            need(end==duration*4 and integer_end==duration,'Unchanged finite native END clock required')
            values[:,j]=[[row[b]for b in BITS]for row in parsed]
            need(np.array_equal(np.array([[row[b]for b in BITS]for row in integer]),np.array([unpack_pose(v[j])for v in fixed])),
                 'Every original packed integer endpoint must stay exact')
        return binary,report,values,linear

    def reexport17(self):
        result={}
        for slot,row in self.record['actual17_bindings'].items():
            action=self.select(row['action'])
            if slot in ATTACKS:binary,_,_,_=self.cubic_packet(action.name)
            else:binary,_=export_action(self.profile,self.rig,action,loop=row['loop'])
            need(binary==(TEMPLATE/'animations'/(slot+'.bin')).read_bytes(),'Protected actual source17 packet differs: '+slot)
            result[slot]=hashlib.sha256(binary).hexdigest()
        need(len(result)==17,'Every protected prospective clip must reproduce')
        return result
