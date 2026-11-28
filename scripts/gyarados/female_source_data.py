"""Ordinary X/Y female DAE contract; no male geometry, UV or skin substitution.

All counts, transforms and material bindings come from the supplied female
document. The full visual hierarchy includes unweighted nodes. Source inverse
bind rounding is retained and measured, never silently replaced in the input.
"""
from collections import Counter,defaultdict
import hashlib
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET
import numpy as np

NS={'c':'http://www.collada.org/2005/11/COLLADASchema'}
DAE_SHA='a73e921668380348cee41d830bfc6a865edc3db2d5a746786a130bfb7ab85c58'
MALE_PLAN_SHA='c2a1c068335d9161fe48ea4f6965d32edae09b73a3e7720c6434801ec224459c'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def need(value,message):
    if not value:raise ValueError(message)


def sources(parent):
    result={}
    for s in parent.findall('c:source',NS):
        accessor=s.find('c:technique_common/c:accessor',NS);stride=int(accessor.get('stride','1'));offset=int(accessor.get('offset','0'));count=int(accessor.get('count'))
        array=s.find('c:float_array',NS)
        if array is not None:raw=list(map(float,array.text.split()))
        else:
            array=s.find('c:Name_array',NS)
            if array is None:array=s.find('c:IDREF_array',NS)
            need(array is not None,'Actual source array type unsupported');raw=array.text.split()
        need(offset+count*stride<=len(raw),'Truncated actual accessor')
        result[s.get('id')]=dict(rows=[raw[offset+i*stride:offset+(i+1)*stride]for i in range(count)],stride=stride,params=[p.get('name')for p in accessor.findall('c:param',NS)])
    return result


def node_local(node):
    result=np.eye(4)
    for x in node:
        kind=x.tag.rsplit('}',1)[-1]
        if kind not in('translate','rotate','scale','matrix'):continue
        v=list(map(float,x.text.split()));m=np.eye(4)
        if kind=='translate':m[:3,3]=v
        elif kind=='scale':m[:3,:3]=np.diag(v)
        elif kind=='matrix':m=np.asarray(v).reshape(4,4)
        else:
            axis=np.asarray(v[:3]);need(np.linalg.norm(axis)>0,'Source rotation has zero axis');axis/=np.linalg.norm(axis);a=math.radians(v[3]);xx,yy,zz=axis;sk=np.asarray([[0,-zz,yy],[zz,0,-xx],[-yy,xx,0]]);m[:3,:3]=np.eye(3)+math.sin(a)*sk+(1-math.cos(a))*(sk@sk)
        result=result@m
    return result


def load(source_dir,male_plan):
    source_dir=Path(source_dir);path=source_dir/'GyaradosF_OpenCollada.DAE';need(sha(path)==DAE_SHA and sha(male_plan)==MALE_PLAN_SHA,'Exact supplied female DAE and historical male role proposal required')
    root=ET.parse(path).getroot();asset=root.find('c:asset',NS);unit=asset.find('c:unit',NS).attrib;need(asset.find('c:up_axis',NS).text=='Z_UP','Measure alternate source axis before recovery')
    need(not root.findall('.//c:animation',NS)and not root.findall('.//c:channel',NS),'Preserve and inspect supplied female animation before an unanimated recovery')
    meter=float(unit['meter']);need(meter>0,'Actual source metre conversion invalid')
    geometries=root.findall('c:library_geometries/c:geometry',NS);controllers=root.findall('c:library_controllers/c:controller',NS);need(len(geometries)==len(controllers)==1,'Female-specific single supplied mesh/controller required')
    geometry=geometries[0];mesh=geometry.find('c:mesh',NS);sa=sources(mesh);vertices=mesh.find('c:vertices',NS);position=vertices.find('c:input[@semantic="POSITION"]',NS).get('source').lstrip('#');positions=sa[position]['rows'];need(all(len(v)==3 for v in positions),'Actual source position accessor must be XYZ')
    faces=[];material_symbols=[]
    for primitive in mesh.findall('c:triangles',NS):
        ins={i.get('semantic'):i for i in primitive.findall('c:input',NS)};width=1+max(int(i.get('offset'))for i in ins.values());raw=list(map(int,primitive.find('c:p',NS).text.split()));need(len(raw)==int(primitive.get('count'))*3*width,'Actual full triangle index count changed')
        no,uo=(int(ins[k].get('offset'))for k in('NORMAL','TEXCOORD'));vo=int(ins['VERTEX'].get('offset'));normal=sa[ins['NORMAL'].get('source').lstrip('#')];uv=sa[ins['TEXCOORD'].get('source').lstrip('#')];need(normal['stride']==3 and uv['stride']==3 and uv['params'][:2]==['S','T'],'Actual female normal XYZ/stride3 STP accessor required')
        symbol=primitive.get('material');material_symbols.append(symbol)
        for start in range(0,len(raw),3*width):
            corners=[raw[i:i+width]for i in range(start,start+3*width,width)]
            faces.append(dict(vertices=[c[vo]for c in corners],normals=[normal['rows'][c[no]]for c in corners],UVP=[uv['rows'][c[uo]]for c in corners],material=symbol))
    skin=controllers[0].find('c:skin',NS);ss=sources(skin);joints=skin.find('c:joints',NS);ji=joints.find('c:input[@semantic="JOINT"]',NS).get('source').lstrip('#');bi=joints.find('c:input[@semantic="INV_BIND_MATRIX"]',NS).get('source').lstrip('#');joint_ids=[v[0]for v in ss[ji]['rows']];inverse=ss[bi]['rows'];bind_shape=np.asarray(list(map(float,skin.find('c:bind_shape_matrix',NS).text.split()))).reshape(4,4)
    scene=root.find('c:library_visual_scenes/c:visual_scene',NS);all_nodes={};sid={};rig_rows=[]
    instance=scene.find('c:node[@name="GyaradosF"]',NS);need(instance is not None and np.max(np.abs(node_local(instance)-np.eye(4)))<1e-9 and np.max(np.abs(bind_shape-np.eye(4)))<1e-9,'Measure alternate female mesh-instance/bind-shape transforms before recovery')
    def visit(node,parent,parent_world,rig_active=False):
        name=node.get('name');local=node_local(node);world=parent_world@local
        active=rig_active or name=='pm0130_00_gyarados'
        if active:
            need(name and name not in all_nodes,'Unique actual full source visual bone names required');row=dict(name=name,parent=parent if rig_active else None,local=local.tolist(),world=world.tolist(),source_node=dict(node.attrib));rig_rows.append(row);all_nodes[name]=row
            if node.get('sid'):sid[node.get('sid')]=name
        for child in node.findall('c:node',NS):visit(child,name if active else parent,world,active)
    for n in scene.findall('c:node',NS):visit(n,None,np.eye(4))
    need(set(joint_ids)<=sid.keys(),'Every actual controller joint must resolve to its own visual node')
    names=[sid[j]for j in joint_ids];inverse={n:v for n,v in zip(names,inverse)};vw=skin.find('c:vertex_weights',NS);ins={i.get('semantic'):i for i in vw.findall('c:input',NS)};values=ss[ins['WEIGHT'].get('source').lstrip('#')]['rows'];width=1+max(int(i.get('offset'))for i in ins.values());jo,wo=(int(ins[k].get('offset'))for k in('JOINT','WEIGHT'));counts=list(map(int,vw.find('c:vcount',NS).text.split()));encoded=list(map(int,vw.find('c:v',NS).text.split()));cursor=0;weights=[]
    for count in counts:
        row=[]
        for _ in range(count):
            pair=encoded[cursor:cursor+width];cursor+=width;row.append((names[pair[jo]],values[pair[wo]][0]))
        weights.append(row)
    need(cursor==len(encoded)and len(weights)==len(positions)and all(abs(sum(v for n,v in row)-1)<.001 for row in weights),'Actual full female skin rows/weights must remain bounded')
    images={i.get('id'):i.find('c:init_from',NS).text for i in root.findall('c:library_images/c:image',NS)};effects={}
    for e in root.findall('c:library_effects/c:effect',NS):
        pars={p.get('sid'):p for p in e.findall('c:profile_COMMON/c:newparam',NS)};tex=e.find('.//c:technique/*/c:diffuse/c:texture',NS);need(tex is not None,'Actual female diffuse texture required');sampler=pars[tex.get('texture')];surface=pars[sampler.find('c:sampler2D/c:source',NS).text];image=surface.find('c:surface/c:init_from',NS).text;effects[e.get('id')]=images[image]
    mats={m.get('id'):effects[m.find('c:instance_effect',NS).get('url').lstrip('#')]for m in root.findall('c:library_materials/c:material',NS)}
    material_map={m.get('symbol'):mats[m.get('target').lstrip('#')]for m in scene.findall('.//c:instance_controller/c:bind_material/c:technique_common/c:instance_material',NS)};need(set(material_symbols)==material_map.keys(),'Every female triangle material must use its own binding')
    texture_paths={}
    for symbol,relative in material_map.items():
        normal=(source_dir/relative).resolve();shiny=source_dir/'images_shiny'/normal.name;need(normal.is_relative_to(source_dir.resolve())and normal.is_file()and shiny.is_file(),'Actual female normal/shiny matching source pixels required');texture_paths[symbol]=dict(normal=str(normal),shiny=str(shiny),normal_sha256=sha(normal),shiny_sha256=sha(shiny))
    male=json.loads(Path(male_plan).read_bytes());fold=male['proposed_secondary_bone_folds'];positive={n for row in weights for n,w in row if w>1e-6};need(set(fold)<=positive and set(fold.values())<=positive,'Historical secondary-role hypothesis does not cover actual female skin')
    wanted=positive-set(fold)|{'Waist'};selected=[r['name']for r in rig_rows if r['name']in wanted];native={n:i for i,n in enumerate(selected)};rows=[]
    for name in selected:
        parent=all_nodes[name]['parent']
        while parent is not None and parent not in native:parent=all_nodes[parent]['parent']
        rows.append(dict(index=native[name],name=name,parent=None if parent is None else native[parent],engine_joint=native[name]+4))
    need(all(r['parent']is None or r['parent']<r['index']for r in rows)and len(rows)<=33,'Actual female role plan exceeds37 minus4 roots or hierarchy is not topological')
    male_roles={r['name']:r for r in male['proposed_joints']};differences=[dict(name=r['name'],female_parent=None if r['parent']is None else rows[r['parent']]['name'],male_parent=None if male_roles[r['name']]['parent']is None else male['proposed_joints'][male_roles[r['name']]['parent']]['name'])for r in rows if r['name']in male_roles and(None if r['parent']is None else rows[r['parent']]['name'])!=(None if male_roles[r['name']]['parent']is None else male['proposed_joints'][male_roles[r['name']]['parent']]['name'])]
    return dict(schema='gyarados-female-own-DAE-source-contract-v1',source_DAE=str(path.resolve()),source_DAE_sha256=DAE_SHA,source_unit=unit,metres_per_source_unit=meter,up_axis='Z_UP',positions=positions,faces=faces,weights=weights,inverse_bind_source_values=inverse,bind_shape=bind_shape.tolist(),visual_bones=rig_rows,texture_bindings=texture_paths,source_vertices=len(positions),source_faces=len(faces),source_visual_bones=len(rig_rows),source_positive_weighted_bones=len(positive),source_influence_histogram=dict(Counter(counts)),source_material_triangles=dict(Counter(f['material']for f in faces)),proposed_joints=rows,proposed_secondary_bone_folds=fold,historical_male_plan_sha256=MALE_PLAN_SHA,selected_role_ancestry_differences=differences,female_roles_absent_from_male=sorted(set(selected)-male_roles.keys()),male_roles_absent_from_female=sorted(male_roles.keys()-set(selected)),original_skin_and_UVP_not_replaced_by_male=True,native_fit_and_material_binding_unaccepted=True)


def analytic_skin(contract,worlds):
    """Independent original DAE W*inverseBind*bindShape soft surface in metres."""
    points=np.asarray(contract['positions']);bind=np.asarray(contract['bind_shape']);out=np.zeros_like(points)
    for i,row in enumerate(contract['weights']):
        point=bind@np.asarray([*points[i],1.])
        for name,weight in row:out[i]+=(np.asarray(worlds[name])@np.asarray(contract['inverse_bind_source_values'][name]).reshape(4,4)@point)[:3]*weight
    return out*contract['metres_per_source_unit']
