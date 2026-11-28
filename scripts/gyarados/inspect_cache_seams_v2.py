"""Read-only actual-accessor source seams; no owner, mesh or native mutation.

TEXCOORD is S/T/P stride3 in the selected DAE. Count complete wedges separately
from exact position/normal geometry that might support an explicit MODIFYVTX
ST program. Such a program is only a hypothesis until actual cache roundtrip.
"""
import argparse
from collections import Counter,defaultdict
import hashlib
import json
import math
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.gyarados.plan_native_contract import NS,arrays
PLAN='c2a1c068335d9161fe48ea4f6965d32edae09b73a3e7720c6434801ec224459c'
DAE='1b10615dbb2f81feb0c9ea1727035eae4175422a4e542d7aaf084128d8dc22ce'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser();p.add_argument('--plan',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():raise FileExistsError('Fresh actual-accessor seam evidence required')
    if sha(a.plan)!=PLAN:raise ValueError('Actual original source33 plan required')
    plan=json.loads(a.plan.read_bytes());source=ROOT/'artifacts/giants/supplied-20261127/Gyarados/original/Pokemon XY/Gyarados/GyaradosM_OpenCollada.DAE'
    if sha(source)!=DAE:raise ValueError('Exact selected ordinary male DAE required')
    tree=ET.parse(source).getroot();mesh=tree.find('c:library_geometries/c:geometry/c:mesh',NS);skin=tree.find('c:library_controllers/c:controller/c:skin',NS);ma,sa=arrays(mesh),arrays(skin);names={r['name']:r['index']for r in plan['proposed_joints']};labels={v:k for k,v in names.items()};fold=plan['proposed_secondary_bone_folds'];sid_names={n.get('sid'):n.get('name')for n in tree.findall('c:library_visual_scenes/c:visual_scene//c:node',NS)if n.get('sid')};joint_source=skin.find('c:joints/c:input[@semantic="JOINT"]',NS).get('source').lstrip('#');joint_map=[names[fold.get(sid_names[n],sid_names[n])]for n in sa[joint_source]]
    weights_node=skin.find('c:vertex_weights',NS);inputs={n.get('semantic'):n for n in weights_node.findall('c:input',NS)};stride=max(int(n.get('offset'))for n in inputs.values())+1;raw=list(map(int,weights_node.find('c:v',NS).text.split()));counts=list(map(int,weights_node.find('c:vcount',NS).text.split()));weight_values=sa[inputs['WEIGHT'].get('source').lstrip('#')];jo,wo=[int(inputs[k].get('offset'))for k in('JOINT','WEIGHT')];weights=[];cursor=0
    for count in counts:
        row=defaultdict(float)
        for start in range(cursor,cursor+count*stride,stride):row[joint_map[raw[start+jo]]]+=weight_values[raw[start+wo]]
        cursor+=count*stride
        if abs(sum(row.values())-1)>.001:raise ValueError('Original aggregated source skin weights lost unity')
        weights.append(dict(row))
    owners=[max(row,key=lambda i:(row[i],-i))for row in weights];hist=Counter(owners)
    if len(owners)!=2940 or{str(k):v for k,v in sorted(hist.items())}!=plan['proposed_dominant_owner_histogram']:raise ValueError('Actual source2940/33 dominant owner assignment changed')
    accessors={}
    def attribute(source_id,columns):
        node=next(n for n in mesh.findall('c:source',NS)if n.get('id')==source_id);acc=node.find('c:technique_common/c:accessor',NS);params=[n.get('name')for n in acc.findall('c:param',NS)];step=int(acc.get('stride','1'));offset=int(acc.get('offset','0'));count=int(acc.get('count'));values=ma[source_id];indices=[params.index(k)for k in columns]
        if offset+step*count>len(values):raise ValueError('Actual source accessor exceeds array')
        accessors[source_id]=dict(stride=step,count=count,offset=offset,params=params,selected_columns=indices)
        return[tuple(values[offset+i*step+j]for j in indices)for i in range(count)]
    vertices={n.get('id'):n for n in mesh.findall('c:vertices',NS)};wedges={};triangles=[];shared=defaultdict(set)
    for primitive in mesh.findall('c:triangles',NS):
        ins={n.get('semantic'):n for n in primitive.findall('c:input',NS)};offsets={k:int(n.get('offset'))for k,n in ins.items()};width=max(offsets.values())+1;raw=list(map(int,primitive.find('c:p',NS).text.split()));pos_id=vertices[ins['VERTEX'].get('source').lstrip('#')].find('c:input[@semantic="POSITION"]',NS).get('source').lstrip('#');positions=attribute(pos_id,('X','Y','Z'));normals=attribute(ins['NORMAL'].get('source').lstrip('#'),('X','Y','Z'));uv=attribute(ins['TEXCOORD'].get('source').lstrip('#'),('S','T'))
        for start in range(0,len(raw),3*width):
            keys=[]
            for at in range(start,start+3*width,width):
                vi,ni,ui=[raw[at+offsets[k]]for k in('VERTEX','NORMAL','TEXCOORD')];key=(vi,ni,ui,primitive.get('material'));wedges[key]=dict(source_vertex=vi,position=positions[vi],normal=normals[ni],UV=uv[ui],material=primitive.get('material'),owner=owners[vi]);keys.append(key)
            triangles.append(keys);later=max(wedges[k]['owner']for k in keys)
            for key in keys:
                earlier=wedges[key]['owner']
                if earlier!=later:shared[earlier,later].add(key)
    if len(triangles)!=5598:raise ValueError('All actual5598 source faces required')
    seams=[]
    for(earlier,later),keys in sorted(shared.items(),key=lambda r:len(r[1]),reverse=True):
        rows=[wedges[k]for k in keys];geometry={(r['position'],r['normal'])for r in rows};pos={r['position']for r in rows};normal8={(r['position'],tuple(max(-127,min(127,round(v*127)))for v in r['normal']))for r in rows};full={(r['position'],r['normal'],r['UV'],r['material'])for r in rows}
        seams.append(dict(earlier=labels[earlier],later=labels[later],complete_attribute_ID_wedges=len(keys),distinct_source_vertices=len({r['source_vertex']for r in rows}),distinct_exact_positions=len(pos),distinct_exact_position_normal=len(geometry),distinct_position_quantized_s8_normal=len(normal8),distinct_exact_position_normal_UV_material=len(full),material_histogram=dict(Counter(r['material']for r in rows)),source_UV_bounds=dict(min=[min(r['UV'][i]for r in rows)for i in range(2)],max=[max(r['UV'][i]for r in rows)for i in range(2)]),minimum_23_slot_batches_for_full_wedges=math.ceil(len(keys)/23),minimum_23_slot_batches_for_exact_position_normal=math.ceil(len(geometry)/23)))
    zero=[dict(index=i,name=labels[i],dominant_vertices=hist[i],positive_source_weight_vertices=sum(row.get(i,0)>1e-6 for row in weights),source_motion_contribution_to_children_must_be_baked=True)for i in range(33)if not hist[i]]
    result=dict(schema='gyarados-exact-accessor-cache-seam-inventory-v2',measurement_only=True,source_saved=False,source_DAE_sha256=DAE,source33_plan_sha256=PLAN,helper_sha256=sha(__file__),actual_accessors=accessors,actual_faces=5598,actual_source_vertices=2940,actual_source33_owners=2940,all_original62_40_UVs_weights_pixels_untouched=True,seams=seams,zero_dominant_geometry_runtime_joints=zero,unchanged_native_limits=dict(body_joints=33,total_joints=37,cache_slots=32,MIN_FREE=9),actual_native_cache_emitted=False,MODIFYVTX_ST_program_or_helper_traversal_accepted=False,notes=['Older stride2 TEXCOORD values were unsuitable for UV-value duplicate attribution; complete source attribute-ID wedge counts remain meaningful.','Distinct position/normal counts only identify a possible explicit native MODIFYVTX ST program; UV/material/palette/tile state must still roundtrip every corner.','Zero dominant geometry does not imply zero original skin weights or no motion effect on children.','No low-weight owner reassignment, seam welding, source reduction, native cap increase or runtime adoption.'])
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n');print(json.dumps(dict(measurement_only=True,seams=seams[:4],zero_dominant_geometry=zero)))


if __name__=='__main__':main()
