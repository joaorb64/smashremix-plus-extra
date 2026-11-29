"""Held independent new-byte audit of source4 breath packets; no packet writes.

Actual source/transport and actual encoder/root/role receipts are prerequisites.
Continuous FK and static alias-semantic flattening are NOT native draw evidence.
"""
import argparse,hashlib,json,os,struct,sys
from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
import figatree as FT
import jointanim as JA
import gbi_writer as GW
from scripts.godzilla.motion_samples import sample16
from scripts.godzilla import atomic_coherent_data_v1 as D
from scripts.godzilla.audit_bank_surface import clouds,worlds,transformed

ALIASES={28:1,29:2,30:3,31:4}


def need(value,message):
    if not value:raise ValueError(message)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))


def prerequisite(ready):
    for group in('helper_sha256','actual_input_RAW_sha256'):
        for p,h in ready[group].items():need(sha(ROOT/p)==h,'Frozen input changed: '+p)
    actual=ready['actual_codec_subjects'];records={}
    for name in('encoding_report','encoding_root','role_report','role_root'):
        row=actual[name];need(isinstance(row,dict)and isinstance(row.get('path'),str)and isinstance(row.get('sha256'),str),'Held actual codec prerequisite: '+name)
        need(sha(ROOT/row['path'])==row['sha256'],'Actual codec receipt changed: '+name);records[name]=read(ROOT/row['path'])
    encoding=records['encoding_report'];role=records['role_report'];review=records['encoding_root']
    need(encoding['schema']=='godzilla-source4-unbound-two-packet-encoding-v1'and encoding['encoding_completed']and
         encoding['source_rows']==578 and encoding['logical_duration']==72 and encoding['source_fps']==60 and
         encoding['flags']==0 and set(encoding['packets'])=={'GROUND','AIR'},'Exact two-File finite72 source4 encoding receipt')
    source=ready['actual_source4_prerequisites']
    need(encoding['actual_author_sha256']==source['author']['sha256']and
         encoding['actual_source578_sha256']==source['source578']['sha256']and
         encoding['actual_transport_sha256']==source['transport578']['sha256']and
         encoding['actual_transport_archive_sha256']==source['transport_npz']['sha256'],'Encoder must name the actual source/transport subjects')
    need(role['schema']=='godzilla-source4-all156-actual-codec-role-preflight-v1'and role['measurement_completed']and len(role['all156'])==156,
         'Actual all156 Main/parser and source578 role measurement')
    need(review['actual_encoding_sha256']==actual['encoding_report']['sha256']and review['accepted_for_independent_new_byte_source578_audit_only'],
         'Actual unbound encoder root review only')
    need(records['role_root']['actual_role_report_sha256']==actual['role_report']['sha256']and
         records['role_root']['accepted_for_unbound_source4_packet_trial_only'],'Actual NULL/helper role review required')
    return encoding,role


def actual_geometry(own,payload):
    flattened=[]
    for node,joint in enumerate(own.details['hi']['joints']):
        need(joint.dl is not None,'Actual source32 descriptor pair missing')
        for phase in(0,1):
            target=own.char_int.get(joint.dl+phase*4)
            if target is None:continue
            owner=joint.parent if phase==0 else node
            need(owner is not None,'Root pre DL lacks matrix owner')
            flattened.append((ALIASES.get(owner,owner),target))
    geometry,unused=MF.decode_model(own,own.details['hi']['joints'][:28],{},flattened)
    clouds(payload,own,geometry) # exact600 material/owner/VTX/ST/normal Counter, not triangle count alone
    dimensions={}
    for name,row in payload['materials'].items():
        need(sha(row['image'])==row['image_sha256'],'Selected pixels changed')
        with Image.open(row['image'])as image:dimensions[name]=np.array(image.size)
    owners=[];floats=[];packed=[];vertices=[]
    for material,indices in payload['tris']:
        for wedge in indices:
            owner=payload['joint'][wedge];inverse=np.linalg.inv(np.asarray(payload['joints'][owner]['bind_world_native']))
            point=(inverse@[*payload['pos'][wedge],1])[:3];normal=inverse[:3,:3]@payload['nrm'][wedge];normal/=np.linalg.norm(normal)or 1.
            raw=GW.vertex(point,normal,np.array(payload['uv'][wedge])*dimensions[material]);q=struct.unpack('>hhhHhhbbbB',raw)
            owners.append(owner);floats.append(point);packed.append(q[:3]);vertices.append(payload['source_vertex_indices'][wedge])
    need(len(owners)==len(floats)==len(packed)==len(vertices)==1800,'All actual600 source corners required')
    need(set(vertices)==set(range(1094)),'Every original source vertex must have actual emitted-corner evidence')
    return np.array(owners,int),np.array(floats),np.array(packed),np.array(vertices,int),len(geometry.tris)


def decode(data,head,own,order):
    array,links=FT.pointer_array(data,head);need(len(array)==len(order)==30,'Measured ordinary30 pointer contract required')
    need(set(links)=={4*i for i,p in enumerate(array)if p is not None}and
         all(f%4==t%4==0 and 120<=t<len(data)and t<=0x3FFFC for f,t in links.items()),'Exact bounded native16 header relocation chain required')
    rest=np.array([[JA.rest_values(j)[k]for k in JA.EDITABLE]for j in own.details['hi']['joints'][:28]])
    rows=np.repeat(rest[None,:,:],313,axis=0);programs=[]
    for game,start in zip(order,array):
        if game>=32:need(start is None,'Render aliases must remain trueNULL')
        if start is None:continue
        need(4<=game<32 and game-4 not in(5,14,27),'No invented control/helper program')
        info={};quarter,end=sample16(data,start,313,info=info,step=.25);integer,integer_end=FT.simulate16(data,start,79)
        need((end,integer_end)==(288,72)and not info.get('looped',False)and quarter[::4]==integer,
             'Actual integer/quarter/finite72 parser disagreement or loop')
        state=JA.rest_values(own.details['hi']['joints'][game-4])
        for tick,row in enumerate(quarter):
            need(3 not in row,'Unsupported path control track')
            state.update({JA.NAMES[k]:v for k,v in row.items()});rows[tick,game-4]=[state[k]for k in JA.EDITABLE]
        programs.append(game)
    need(np.array_equal(rows[288:],np.repeat(rows[288:289],25,axis=0)),'Post-END native reader values changed')
    return rows,array,programs


def measure(ready):
    encoding,role=prerequisite(ready);actual=ready['actual_source4_prerequisites']
    archive=np.load(ROOT/actual['transport_npz']['path'],allow_pickle=False);expected=archive['source_world'];target=archive['native_target_world']
    need(expected.shape==(578,1094,3)and target.shape==(578,28,4,4),'Actual original full578 references required')
    proof=read(ROOT/'artifacts/godzilla/actual-main-model-v1/actual-main-model.json');c=proof['candidate']
    own=MF.load(c['main'],c['character'],main_int_head=c['main_internal_head'],main_ext_head=c['main_external_head'],char_int_head=c['character_internal_head'])
    payload=read(ROOT/'artifacts/godzilla/native-source-v5/source-geometry.json');owners,points,q,indices,faces=actual_geometry(own,payload)
    anatomy=D.anatomy();foot=np.isin(indices,anatomy['foot_indices']);need(foot.any(),'Actual source foot roles required')
    fixed={0,1,5,14,27,17,22};rows=[];post_END=[];violations=[];packets=[]
    order=FT.joint_order(own,0);need(order==role['ordinary_unbound_carrier_candidate']['game_joint_order']and 1 not in order,
        'No assumed TransN or header32')
    for slot_number,slot in enumerate(('GROUND','AIR')):
        record=encoding['packets'][slot];path=ROOT/record['path'];data=path.read_bytes()
        need(sha(path)==record['sha256']and len(data)<=0x3FFFC and record['external_head']==0x3FFFC and record['flags']==0 and record['duration']==72,'Actual emitted new packet identity/cap')
        poses,array,programs=decode(data,record['internal_head'],own,order)
        stable=role['flags_groups']['0x0']['always_NULL'];need(all(array[order.index(g)]is None for g in stable),'Actual stable NULL roles changed')
        reference_fixed=np.array([[JA.rest_values(own.details['hi']['joints'][j])[k]for k in JA.EDITABLE]for j in sorted(fixed)])
        fixed_error=float(np.abs(poses[:,sorted(fixed)]-reference_fixed).max())
        need(fixed_error==0.,'Fixed root/pelvis/helpers/feet changed rather than descriptor-rest carry')
        initial=None
        for quarter in range(289):
            matrices=np.array(worlds(poses[quarter],own.details['hi']['joints'][:28]));selected=matrices[owners]
            packed=2.5*(np.einsum('nij,nj->ni',selected[:,:3,:3],q)+selected[:,:3,3])
            floating=2.5*(np.einsum('nij,nj->ni',selected[:,:3,:3],points)+selected[:,:3,3])
            source=expected[slot_number*289+quarter,indices];total=float(np.linalg.norm(packed-source,axis=1).max());motion=float(np.linalg.norm(floating-source,axis=1).max())
            if initial is None:initial=packed.copy()
            support=float(np.linalg.norm(packed[foot]-initial[foot],axis=1).max());floor=float(packed[:,1].min())
            row=dict(slot=slot,tick=quarter/4,TOTAL_world=total,float_motion_world=motion,support_world_drift=support,floor_world=floor)
            rows.append(row)
            local_failure=False
            if quarter%4==0:
                rotation=translation=scale=0.;worst={}
                for joint in payload['joints']:
                    body,parent=joint['index'],joint['parent'];at=slot_number*289+quarter
                    wanted=target[at,body]if parent is None else np.linalg.inv(target[at,parent])@target[at,body]
                    want=JA.decompose(wanted);got=poses[quarter,body]
                    r=float(np.abs(MF.rot_zyx(*got[:3])-MF.rot_zyx(*(want[k]for k in JA.ROT))).max())
                    t=float(np.abs(got[3:6]-wanted[:3,3]).max());s=float(np.abs(got[6:9]-[want[k]for k in('sx','sy','sz')]).max())
                    if r>rotation:worst['rotation_body']=body
                    if t>translation:worst['translation_body']=body
                    if s>scale:worst['scale_body']=body
                    rotation=max(rotation,r);translation=max(translation,t);scale=max(scale,s)
                row['original_V5_integer_local_packing']=dict(rotation_matrix=rotation,translation=translation,scale=scale,worst=worst)
                local_failure=rotation>.0021 or translation>.131 or scale>.00014
            if total>2 or motion>2 or support>2 or floor< -2 or local_failure:violations.append(row)
        for quarter in range(289,313):post_END.append(dict(slot=slot,tick=quarter/4,all28_TRS_exact_terminal=np.array_equal(poses[quarter],poses[288])))
        need(np.array_equal(poses[264:289],np.repeat(poses[0:1],25,axis=0)),'All authored66..72 decoded neutral hold/return differs from start')
        packets.append(dict(slot=slot,sha256=sha(path),bytes=len(data),flags=0,actual_pointer_entries=len(array),actual_nonNULL_programs=programs))
    need(len(rows)==578 and len(post_END)==48,'Source578 and separate post-END48 domains required')
    return dict(schema='godzilla-new-byte-source4-full578-audit-v2',measurements_completed=True,pass_all=not violations,
        encoding_sha256=ready['actual_codec_subjects']['encoding_report']['sha256'],packets=packets,rows=rows,post_END=post_END,violations=violations,
        actual_decoded_faces=faces,actual_corner_queries=578*1800,actual_original_source_vertices=1094,
        represented_source_vertex_count=len(set(indices)),model_NULL_alias_matrix_flattening_is_offline_semantic_only=True,
        native_LUT_draw_visibility_heap_File_firing_contact_GPU_accepted=None,source_Main_model_original156_or_packet_written=False)


def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--readiness',type=Path,required=True);ap.add_argument('--readiness-sha256',required=True);ap.add_argument('--output-dir',type=Path,required=True);a=ap.parse_args()
    need(os.getenv('BLITZ_HEAVY_LOCK_HELD')=='1'and sha(a.readiness)==a.readiness_sha256,'Exact root lease/readiness required')
    need(not a.output_dir.exists(),'Fresh actual new-byte audit output required')
    result=measure(read(a.readiness));a.output_dir.mkdir(parents=True);(a.output_dir/'new-byte-source578-audit.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    need(result['pass_all'],'Actual new-byte578 physical bounds failed; preserve all violations')


if __name__=='__main__':main()
