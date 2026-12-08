"""Join the actual first25 native parser operands to the4920-byte header.

Existing completed native records only; no CPU, scene, packet or geometry run.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).absolute().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import figatree as FT

CONTROL_SHA='9d5ebb5692b8686c4f49d23337e33d9f354fcbf5eec591a496f3d9e7ed160bdd'
PACKET_SHA='a4fa0a487b58d3d1716e3a3c549e3f68e04964af60154cc6a2bac938568becab'


def need(value,text):
    if not value:raise ValueError(text)


def audit(raw,control,actor):
    need(len(raw)==4920 and hashlib.sha256(raw).hexdigest()==PACKET_SHA,'Actual reviewed4920-byte packet required')
    need(control['passed'] is True and actor['passed'] is True,'Completed genuine native prefix required')
    c=control['actual_captured_tuck_consumer'];need(c['passed'] is True,'Actual new CUBIC consumer failed')
    events=actor.get('events')or actor['native_capture_hold']['events'];base_events={e['id']:e for e in events}
    load=base_events[c['selected_File_load_event']]
    parents=[base_events[i]for i in load['ancestry']if base_events[i]['kind']=='SetStatus'and base_events[i]['args'][1]==171]
    need(len(parents)==1 and load['args'][0]==5658 and load['result']==c['actual_native_File_base'],
         'Actual171 File-load lineage differs')
    setter=parents[0];target=setter['args'][0];domain=[2,*range(4,28)]
    arr,ptr=FT.pointer_array(raw,FT.first_pointer_head(raw))
    need(len(arr)==len(ptr)==25 and all(isinstance(p,int)and 100<=p<len(raw)for p in arr),
         'Actual finite25-entry header differs')
    ledger=c['native_pool_and_AObj_ledger'];own={e['id']:e for e in ledger['events']};first={}
    for event_id in c['actual_native16_selected_parser_events']:
        e=own[event_id];game=e['DObj_before']['game'];first.setdefault(game,e)
    need(sorted(first)==domain,'Every actual selected game-index must have a first native parser entry')
    rows=[];nodes=[]
    for i,game in enumerate(domain):
        e=first[game];d=e['DObj_before'];nodes.append(d['DObj'])
        need(e['returned'] is True and d['GObj']==target and d['status']==171 and d['motion']==205,
             'First native parser belongs to a different actor/status/motion')
        need(any(p['id']==setter['id']and p['kind']=='SetStatus'for p in e['native_event_ancestry']),
             'First native script publication is outside the actual171 setter ancestry')
        need(d['anim_joint']==c['actual_native_File_base']+arr[i]
            and d['anim_frame_word']==0 and d['anim_speed_word']==0x3F800000,
            'Actual first DObj script address/frame/speed differs from its own header entry')
        rows.append(dict(header_entry=i,game=game,DObj=d['DObj'],native_event_id=e['id'],
            actual_script=d['anim_joint'],expected_script_offset=arr[i],
            actual_anim_wait_word=d['anim_wait_word'],actual_anim_frame_word=d['anim_frame_word'],
            actual_anim_speed_word=d['anim_speed_word'],native_SetStatus_event=setter['id']))
    need(len(set(nodes))==25,'Two header entries alias one actual native DObj')
    return dict(passed=True,actual25_initial_pointer_publication=True,rows=rows,
        exact_game_order=domain,selected_File_id=5658,actual_FP_status=171,actual_motion=205,
        original_native_execution_reused=True,additional_native_or_geometry_execution=False,
        native_quarter_pose_or_swept_contact_or_GPU_qualified=False,
        scope='Each first native parser operand equals its correct relocated header pointer under the actual171 setter; no extra motion/joint is substituted.')


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('control','packet','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();control_raw=a.control.read_bytes();need(hashlib.sha256(control_raw).hexdigest()==CONTROL_SHA,'Exact first922e control required')
    control=json.loads(control_raw);actor_raw=(a.control.parent/'actor.json').read_bytes()
    need(hashlib.sha256(actor_raw).hexdigest()==control['actor_sha256'],'Actual actor receipt changed')
    result=audit(a.packet.read_bytes(),control,json.loads(actor_raw))
    result.update(schema='bomberman-actual922e-first25-pointer-publication-v1',control_sha256=CONTROL_SHA,
        packet_sha256=PACKET_SHA,helper_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    need(not a.output.exists(),'Fresh independent publication receipt required')
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('x',encoding='utf-8')as f:json.dump(result,f,indent=2);f.write('\n')
    print(json.dumps(dict(passed=True,actual25_initial_pointer_publication=True,rows=len(result['rows']))))


if __name__=='__main__':main()
