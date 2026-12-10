"""Host-only continuity envelope and one explicit half-carry counterfactual.

No new Action/packet/scene is written. The half carry is an unqualified FK pose,
not an approved support solution. Native words and recorded actual handoffs
anchor the input-window policy; no new native/controller execution occurs.
"""
import argparse
import json
import math
from pathlib import Path
import struct
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
import numpy as np
from scripts.boris.inspect_current_pose_joins_v1 import local,sha,inventory
from scripts.humanoid.animation import decode_tracks,unpack_pose
from scripts.boris.native_jab_man_v1 import ManRom
from tests.blitz_mips import symbols


def need(ok,message):
    if not ok:raise ValueError(message)


def quat(matrix):
    m=matrix[:3,:3];trace=float(np.trace(m))
    if trace>0:
        s=math.sqrt(trace+1)*2;q=np.array([s/4,(m[2,1]-m[1,2])/s,(m[0,2]-m[2,0])/s,(m[1,0]-m[0,1])/s])
    else:
        i=int(np.argmax(np.diag(m)));j,k=(i+1)%3,(i+2)%3
        s=math.sqrt(1+m[i,i]-m[j,j]-m[k,k])*2;q=np.zeros(4)
        q[0]=(m[k,j]-m[j,k])/s;q[i+1]=s/4;q[j+1]=(m[j,i]+m[i,j])/s;q[k+1]=(m[k,i]+m[i,k])/s
    return q/np.linalg.norm(q)


def half(a,b):
    x,y=quat(a),quat(b)
    if float(x@y)<0:y=-y
    q=x+y;need(np.linalg.norm(q)>1e-8,'Degenerate half-carry quaternion')
    w,x,y,z=q/np.linalg.norm(q)
    out=np.eye(4);out[:3,:3]=[[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
        [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
        [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]
    out[:3,3]=(a[:3,3]+b[:3,3])/2
    return out


def points(matrices,profile):
    world=[]
    for i,m in enumerate(matrices):
        parent=profile['joints'][i]['parent'];world.append(m if parent is None else world[parent]@m)
    return np.array([m[:3,3] for m in world])


def delta(incoming,target,profile):
    d=points(target,profile)-points(incoming,profile);n=np.linalg.norm(d,axis=1);worst=int(np.argmax(n))
    return dict(maximum_joint_origin_delta=float(n[worst]),maximum_joint=profile['joints'][worst]['name'],
        pelvis_vertical_delta=float(d[1,1]),hand_L=float(n[6]),hand_R=float(n[12]),
        foot_L=float(n[19]),foot_R=float(n[24]))


def main():
    ap=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for name in ('package','native-report','capture','output'):ap.add_argument('--'+name,type=Path,required=True)
    a=ap.parse_args();before=inventory(a.package);r=json.loads(a.native_report.read_bytes());need(r['passed'] is True and r['source129_RAW']==before,'Actual matched full trace/source129 required')
    p=json.loads((a.package/'profile.json').read_bytes());rom=ManRom(a.capture/'EXTRA29-FINISHING-R2-SRAM96.z64');s=symbols(a.capture/'symbols.log')
    need(sha(a.capture/'EXTRA29-FINISHING-R2-SRAM96.z64')==r['ROM_sha256'] and sha(a.capture/'symbols.log')==r['symbols_sha256'],'Matching compiled subject required')
    raw=(a.capture/'processed-Boris/main.bin').read_bytes();timer=struct.unpack_from('>f',raw,p['engine']['attribute_offset']+0x6C)[0]
    need(timer==22. and rom.word(0x8014EABC)==0xC524006C and rom.word(0x8014EAC0)==0xE6040150,'Actual first-jab timer producer differs')
    reset_table=(rom.word(0x8014EB40)&65535)<<16 | (rom.word(0x8014EB48)&65535)
    need(reset_table==s['Character.jab_2_followup.table'] if 'Character.jab_2_followup.table'in s else reset_table==0x804A6240,'Actual reset table changed')
    # Table points to native Captain's24-frame reset for this actual derived kind.
    need(rom.word(reset_table+4*r['fighter_id'])==0x8014EB74 and rom.word(0x8014EB74)==0x3C0141C0 and rom.word(0x8014EB80)==0xE4680150,'Actual Boris second-jab timer reset differs')
    words={0x8014EF60:0xC4400150,0x8014EF78:0x8C8E0074,0x8014EF84:0xC5C60078,
        0x8014EF8C:0x46060201,0x8014EF94:0xE4480150,0x8014EFAC:0x240C0001,
        0x8014EFBC:0,0x8014F054:0xC4600150,0x8014F07C:0xC5C60078,
        0x8014F084:0x46060201,0x8014F08C:0xE4680150}
    need(all(rom.word(at)==w for at,w in words.items()),'Actual timer decrement/followup code changed')
    tracks={slot:decode_tracks((a.package/'animations'/f'{slot}.bin').read_bytes(),26) for slot in ('IDLE','JAB1','JAB2','JAB3')}
    pose=lambda slot,t:[local(unpack_pose(tracks[slot][i].sample(t))) for i in range(25)]
    moves={};c=r['contexts'][1]
    for old,new,first,last,observed in [('JAB1','JAB2',9,21,10),('JAB2','JAB3',11,19,12)]:
        event=next(e for e in c['events'] if e['kind']=='SetStatus' and e['after_packet_comparison'].get('slot')==new)
        early=[local(row['TRS'])for row in event['before']['body']];current=pose(new,0)
        candidates={'unchanged_start':current,'observed_early_carry':early,'one_half_carry':[half(x,y)for x,y in zip(current,early)]}
        domain=[(old,t)for t in range(first,last+1)]
        if old=='JAB1':domain += [('IDLE',0),('IDLE',1)]
        rows=[]
        for slot,tick in domain:
            incoming=pose(slot,tick);row=dict(incoming_slot=slot,incoming_source_tick=tick)
            row['candidates']={name:delta(incoming,target,p) for name,target in candidates.items()};rows.append(row)
        summaries={}
        for name in candidates:
            summaries[name]={key:max(row['candidates'][name][key] for row in rows) for key in ('maximum_joint_origin_delta','hand_L','hand_R','foot_L','foot_R')}
            summaries[name]['maximum_absolute_pelvis_delta']=max(abs(row['candidates'][name]['pelvis_vertical_delta'])for row in rows)
            if name!='unchanged_start':
                summaries[name]['rows_worse_than_current_hand_or_pelvis']=[dict(slot=row['incoming_slot'],tick=row['incoming_source_tick']) for row in rows
                    if any(row['candidates'][name][key]>row['candidates']['unchanged_start'][key]+1e-8 for key in ('hand_L','hand_R'))
                    or abs(row['candidates'][name]['pelvis_vertical_delta'])>abs(row['candidates']['unchanged_start']['pelvis_vertical_delta'])+1e-8]
        moves[new]=dict(predecessor=old,script_flag_open=first,actual_observed_handoff=observed,
            in_status_legal_pose_clocks=list(range(first,last+1)),after_Jab1_Wait_followup_pose_domain=([0,1]if old=='JAB1'else []),
            actual_timer=(22 if old=='JAB1'else 24),rows=rows,summaries=summaries)
    need(inventory(a.package)==before,'Source input changed')
    result=dict(schema='boris-native-legal-jab-start-pose-envelope-v1',passed_host_inspection=True,
        source129_RAW=before,native_report_sha256=sha(a.native_report),helper_sha256=sha(Path(__file__)),
        primary_source='https://raw.githubusercontent.com/VetriTheRetri/ssb-decomp-re/master/src/ft/ftcommon/ftcommonattack1.c',
        actual_compiled_timer_words={hex(k):hex(v)for k,v in words.items()},moves=moves,
        boundaries=['Neutral/no-item/default-rateA continuation only; no rapid/item/grab variant claim',
            '9/11 are script-open/buffered pose possibilities;10/12 are the actually executed raw-input handoffs',
            'Jab1 retains22-frame timer and can follow from native Wait afterEOF; Jab2 Wait->Jab3 hardcoded kind gate excludes Boris80',
            'Ideal unscaled actor-local FK origins, not actual F32 world-point queries or pixel visibility'],
        half_carry_fixed_link_rotation_interpolation_only=True,source_support_or_mesh_or_scene_or_new_packet_accepted=False,
        new_native_execution_or_source_saved=False)
    need(not a.output.exists(),'Fresh report required');a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'output':str(a.output),'SHA':sha(a.output),'summaries':{k:v['summaries']for k,v in moves.items()}},indent=2))


if __name__=='__main__':main()
