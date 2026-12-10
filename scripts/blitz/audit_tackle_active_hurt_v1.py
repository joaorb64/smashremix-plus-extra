"""Supplement the preserved V1 chart negative with actual hurt-shape FK deltas.

Uses the native actor's actual11 attached hurt records, not fitted boxes. Pure
cached geometry arithmetic only; no CPU, Blender, rendering or packet change.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys
import numpy as np

ROOT=Path(__file__).absolute().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.blitz.audit_movement_boundaries_v1 import pose
from scripts.blitz_humanoid.animation import decode_tracks


def sha(raw):return hashlib.sha256(raw).hexdigest()


def need(ok,message):
    if not ok:raise ValueError(message)


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('lifecycle','capture','rejected-study','body-audit','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();need(not a.output.exists(),'Fresh active-hurt audit output required')
    protected={}
    def read(path):
        raw=path.read_bytes();protected[str(path.absolute())]=sha(raw);return raw
    raw=read(a.lifecycle);need(sha(raw)=='71e42f32369cc9113b6455eee84e76c976dfab947223d2797cb786f96d5c2bda','Actual native lifecycle required')
    native=json.loads(raw);need(native['passed'] is True,'Completed actual lifecycle required')
    braw=read(a.body_audit);need(sha(braw)=='38d6dfa452594c2d1b2ad19e37b90b02d1968859b3707eb9edba44f9d96a4cad','Actual complete rigid-body audit required')
    body=json.loads(braw);need(body['passed'] is True,'Completed cached body audit required')
    profile=json.loads(read(a.capture/'inputs/profile.json'));joints=profile['joints']
    state=native['frames'][native['native_exit_tick']]['before'];by_game={r['game']:r for r in state['joints']}
    raw=bytes.fromhex(state['hurt_collision_RAW']);shapes=[]
    for i in range(11):
        status,game,node,placement,grabbable=struct.unpack_from('>5I',raw,i*44)
        if not status:continue
        need(game in by_game and by_game[game]['DObj']==node,'Actual hurt node/body identity differs')
        off=np.array(struct.unpack_from('>3f',raw,i*44+20));extent=np.array(struct.unpack_from('>3f',raw,i*44+32))
        corners=np.array([[*(off+extent*np.array((x,y,z))),1.] for x in (-1,1) for y in (-1,1) for z in (-1,1)])
        shapes.append((i,by_game[game]['index'],corners))
    need(len(shapes)==11,'Actual eleven active native hurt shapes required')
    fixed={}
    for name in ('main.bin','character.bin','main.asm','BlitzDSP.asm','BlitzSpecial.asm','BlitzLocomotion.asm',
                 'moves_data.asm','config.yaml','uniforms.bin','uniforms.json'):
        left=read(a.capture/'inputs'/name);right=read(a.rejected_study/'Blitz'/name)
        need(left==right,'A protected runtime/Main/model/uniform source changed: '+name);fixed[name]=sha(left)
    results={}
    for slot in ('DSP_GROUND','DSP_AIR'):
        old=decode_tracks(read(a.rejected_study/f'study/baseline-export/animations/{slot}.bin'),26)
        new=decode_tracks(read(a.rejected_study/f'study/candidate-export/animations/{slot}.bin'),26)
        rows=[];maximum=-1.;worst=None
        for n in range(36,101):
            t=n/4;w,_=pose(old,joints,t);x,_=pose(new,joints,t);high=-1.;which=None
            for i,j,v in shapes:
                a_=(v@w[j].T)[:,:3];b_=(v@x[j].T)[:,:3];e=np.linalg.norm(b_-a_,axis=1);k=int(e.argmax())
                if e[k]>high:high=float(e[k]);which=dict(tick=t,hurt_index=i,joint=joints[j]['name'],corner=k,
                    old=a_[k].tolist(),new=b_[k].tolist(),vector=(b_[k]-a_[k]).tolist())
            rows.append(dict(tick=t,maximum_hurt_corner_model_delta=high))
            if high>maximum:maximum=high;worst=which
        results[slot]=dict(actual65quarters=rows,maximum_model_delta=maximum,worst=worst,
            within_requested2_model_unit_diagnostic=maximum<=2,
            actual_ground1_05_world_magnitude_bound=maximum*1.0499999523162842,
            unchanged_hitstatus_joint_offset_extent_records=True,new_native_playback_qualified=False)
    result=dict(schema='blitz-rejectedV1-active-native-hurt-shape-supplement-v1',passed=True,
        actual_eleven_native_hurt_shapes=True,results=results,protected_runtime_physics_Main_model_uniforms_RAW=fixed,
        body_audit_sha256=sha(braw),inputs=protected,helper_sha256=sha(Path(__file__).read_bytes()),
        original_raw_gate_negative_preserved=True,source_or_packet_or_physics_changed=False,
        limits=['This compares decoded candidate motion on the actual attached native hurt definitions, not new native collision execution.',
            'The ground scale is measured from the real actor; no air carrier/facing/entry is qualified by this bound.',
            'The2-unit diagnostic is a new explicit study criterion, not a claimed pass of the old raw-code equality gate.'])
    need(all(sha(Path(n).read_bytes())==h for n,h in protected.items()),'Cached source input changed')
    a.output.mkdir(parents=True);p=a.output/'active-hurt.json';p.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=True,maxima={k:v['maximum_model_delta'] for k,v in results.items()},receipt_sha256=sha(p.read_bytes()))))


if __name__=='__main__':main()
