"""Mundo source identity, including unused materials and shader defaults."""
from array import array
import hashlib
import json
from pathlib import Path
import bpy
from scripts.blitz_humanoid.export_animation import _curves
from scripts.drmundo.image_identity import relocation

KINDS=('materials','images','meshes','armatures','actions','node_groups','curves','cameras','lights','collections','objects')


def value(v):
    if v is None or isinstance(v,(str,int,float,bool)):return v
    if isinstance(v,bpy.types.ID):return dict(id_type=v.bl_rna.identifier,name=v.name_full)
    try:return [value(x)for x in v]
    except TypeError:return dict(rna_type=getattr(getattr(v,'bl_rna',None),'identifier',type(v).__name__))


def properties(owner):
    result={}
    for p in owner.bl_rna.properties:
        if p.identifier in ('rna_type','tag','use_fake_user')or p.is_readonly or p.type=='COLLECTION':continue
        try:result[p.identifier]=value(getattr(owner,p.identifier))
        except (AttributeError,TypeError,ValueError):raise ValueError('Unresolved persistent source property: '+p.identifier)
    return result


def graph(tree):
    if tree is None:return None
    return dict(nodes={n.name:dict(properties=properties(n),
        inputs={s.identifier:dict(name=s.name,default=value(s.default_value)if hasattr(s,'default_value')else None)for s in n.inputs},
        outputs={s.identifier:dict(name=s.name,default=value(s.default_value)if hasattr(s,'default_value')else None)for s in n.outputs})for n in tree.nodes},
        links=sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier)for l in tree.links))


def snapshot():
    materials={m.name:dict(properties=properties(m),nodes=graph(m.node_tree),custom={k:value(v)for k,v in m.items()})for m in bpy.data.materials}
    images={i.name:dict(properties=properties(i),colorspace=i.colorspace_settings.name,alpha_mode=i.alpha_mode,
        packed_sha256=hashlib.sha256(i.packed_file.data).hexdigest()if i.packed_file else None,
        actual_pixel_sha256=hashlib.sha256(array('f',i.pixels).tobytes()).hexdigest(),pixel_count=len(i.pixels),
        resolved_filepaths={k:str(Path(bpy.path.abspath(getattr(i,k),library=i.library)).resolve()).casefold()if getattr(i,k)else None for k in ('filepath','filepath_raw')})for i in bpy.data.images}
    meshes={m.name:dict(vertices=[list(v.co)for v in m.vertices],faces=[(list(p.vertices),p.material_index)for p in m.polygons],
        uv={l.name:[list(v.uv)for v in l.data]for l in m.uv_layers},materials=[i.name if i else None for i in m.materials],
        color_attributes={a.name:dict(domain=a.domain,data_type=a.data_type,colors=[list(v.color)for v in a.data])for a in m.color_attributes})for m in bpy.data.meshes}
    objects={o.name:dict(type=o.type,data=o.data.name if o.data else None,parent=o.parent.name if o.parent else None,
        matrix=[list(r)for r in o.matrix_world],groups=[g.name for g in o.vertex_groups],
        weights=[[(o.vertex_groups[g.group].name,g.weight)for g in v.groups]for v in o.data.vertices]if o.type=='MESH'else None)for o in bpy.data.objects}
    armatures={a.name:[dict(name=b.name,parent=b.parent.name if b.parent else None,head=list(b.head_local),tail=list(b.tail_local),matrix=[list(r)for r in b.matrix_local])for b in a.bones]for a in bpy.data.armatures}
    actions={a.name:[dict(path=c.data_path,index=c.array_index,keys=[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation)for k in c.keyframe_points])for c in _curves(a)]for a in bpy.data.actions}
    result=dict(materials=materials,images=images,meshes=meshes,objects=objects,armatures=armatures,actions=actions,
        node_groups={g.name:graph(g)for g in bpy.data.node_groups},ids={k:[v.name for v in getattr(bpy.data,k)]for k in KINDS})
    return json.loads(json.dumps(result)) # stable persisted contract representation


def compare(before,after):
    differences=[]
    for kind in ('materials','images','meshes','objects','armatures','actions','node_groups'):
        for name,original in before[kind].items():
            if name not in after[kind]:differences.append(dict(kind=kind,name=name,reason='missing original datablock'))
            elif kind=='images'and relocation(name,original,after[kind][name]):continue
            elif original!=after[kind][name]:differences.append(dict(kind=kind,name=name,reason='persistent source contents changed',
                original_sha256=hashlib.sha256(json.dumps(original,sort_keys=True).encode()).hexdigest(),candidate_sha256=hashlib.sha256(json.dumps(after[kind][name],sort_keys=True).encode()).hexdigest()))
    for kind,names in before['ids'].items():
        if set(names)-set(after['ids'][kind]):differences.append(dict(kind=kind,missing_ids=sorted(set(names)-set(after['ids'][kind]))))
    return differences


def retain_original_ids():
    """Bookkeeping only: fake users keep original zero-user data across save."""
    changed=[]
    for kind in KINDS:
        for item in getattr(bpy.data,kind):
            if hasattr(item,'use_fake_user')and item.users==0 and not item.use_fake_user:
                item.use_fake_user=True;changed.append([kind,item.name])
    return changed
