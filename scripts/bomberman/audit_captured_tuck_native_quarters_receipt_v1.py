"""Independent scalar routing/clock and actual211-generation teardown replay.

No native, geometry rendering or GPU execution. Source-distance metrics are
read from the sealed native receipt, while every observed scalar word is joined
to the actual4920-byte typed script and declared ordinary .25 API clock.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT=Path(__file__).absolute().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from scripts.bomberman import study_captured_cubic16_feasibility_v2 as CODEC
from scripts.bomberman import audit_captured_tuck_teardown_receipt_v1 as TEARDOWN
from scripts.bomberman.prepare import load_folder

QUARTER_SHA='6223aa80e22c99eff9dc379571eb406c23399e1d398f44999730b8a56c65e6e0'
TEARDOWN_SHA='aff6dc6777a4b1e9a0303c4b981e0d1bdae56a0a784eb66f52563e4ee377fc99'
PACKET_SHA='a4fa0a487b58d3d1716e3a3c549e3f68e04964af60154cc6a2bac938568becab'


def need(value,text):
    if not value:raise ValueError(text)


def sha(raw):return hashlib.sha256(raw).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('quarter','teardown','source-package','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();raw=a.quarter.read_bytes();destroy_raw=a.teardown.read_bytes()
    need(sha(raw)==QUARTER_SHA and sha(destroy_raw)==TEARDOWN_SHA,'Exact fresh native quarter/destructor receipts required')
    r=json.loads(raw);t=json.loads(destroy_raw)
    need(r['passed']is True and r['no_GC_or_capture_physics']is True
        and r['host_pose_or_clock_or_speed_field_write']is False,'Actual native tree API scope differs')
    f=load_folder(a.source_package);packet=(a.source_package/'animations/ZZ_CAPTURE_TORSO_TUCK_V1.bin').read_bytes()
    need(len(packet)==4920 and sha(packet)==PACKET_SHA,'Exact actual source packet required')
    array,_=CODEC.B.FT.pointer_array(packet,CODEC.B.FT.first_pointer_head(packet))
    decoded=CODEC.B.FT.load(f,packet,flags=0x80000001);games=[2,*range(4,28)]
    need(CODEC.B.FT.joint_order(f,0x80000001)==games and len(array)==25,'Actual25 script domain differs')
    clocks=[i/4 for i in range(13)]+[4,5,8]
    need([x['declared_animation_time']for x in r['rows']]==clocks,'All13 plus held4/5/8 rows required')
    samples={name:CODEC.G.sample16(packet,script,33,step=.25)[0]
        for name,script in zip(decoded['names'],array)}
    scalar_count=0;rows=[]
    for row,clock in zip(r['rows'],clocks):
        at=int(clock*4);observed=row['native_joints']
        need(row['native_tree_updates']==at and [x['game']for x in observed]==games,'Native update count/publication order differs')
        need(len({x['DObj']for x in observed})==25,'Native25 publication aliases a DObj')
        for joint,name in zip(observed,decoded['names']):
            need(joint['anim_speed_word']==0x3E800000,'Actual native speed is not declared .25')
            if clock<3:need(joint['anim_frame_word']==struct.unpack('>I',struct.pack('>f',clock))[0],
                'Actual native frame did not advance with the declared API clock')
            values=CODEC.B.rest_for(f,name)
            for index in range(at+1):
                values.update({key:float(samples[name][index].get(CODEC.B.JA.NAMES.index(key),values[key]))
                    for key in CODEC.B.JA.EDITABLE})
            expected={key:struct.pack('>f',values[key]).hex()for key in CODEC.B.JA.EDITABLE}
            need(expected==joint['local_TRS_words'],'Actual native scalar words differ: '+str(clock)+'/'+name)
            scalar_count+=len(expected)
        need(row['typed_to_native']['maximum_native_game_unit_distance']==0.,'Recorded typed/native geometry distance differs')
        need(row['source_to_native']['maximum_native_game_unit_distance']<=2.,'Recorded source/native geometry exceeds2')
        rows.append(dict(clock=clock,native_updates=at,actual25_scalar_words_exact=True,
            recorded_source_maximum=row['source_to_native']['maximum_native_game_unit_distance']))
    identity=t['identity'];need((identity['FP'],identity['GObj'],identity['player_num'])==(r['FP'],r['GObj'],r['player_num']),
        'Destructor belongs to a different live API generation')
    retirement=TEARDOWN.audit(t)
    need(retirement['sealed_AObj_generations']==211 and retirement['native_Returns']==211
        and retirement['initial_checked_out']==253 and retirement['final_checked_out']==42,
        'Actual fresh211 cohort/count return differs')
    result=dict(schema='bomberman-native-quarter-scalar-and211-destructor-independent-replay-v1',passed=True,
        quarter_sha256=QUARTER_SHA,destructor_sha256=TEARDOWN_SHA,packet_sha256=PACKET_SHA,
        rows=rows,actual_scalar_words_joined=scalar_count,typed_to_native_recorded_maximum=0.,
        source_to_native_recorded_maximum=max(x['recorded_source_maximum']for x in rows),
        actual_native_destructor=retirement,independent_surface_or_geometry_reexecution=False,
        native_or_scheduler_or_GPU_reexecution=False,helper_sha256=sha(Path(__file__).read_bytes()))
    need(not a.output.exists(),'Fresh audit output required');a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('x',encoding='utf-8')as stream:json.dump(result,stream,indent=2);stream.write('\n')
    print(json.dumps(dict(passed=True,scalar_words=scalar_count,returned=211,output=str(a.output))))


if __name__=='__main__':main()
