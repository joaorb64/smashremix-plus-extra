"""Native shield interpolation with actual packed GuardOn NULL-track baseline."""
import json
from pathlib import Path
import struct
import sys
import copy
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts/ssb64_model'))
import model_files as MF
import figatree as FT
import jointanim as JA
import shieldpose as SP
import jointattrs as JATTR
from scripts.blitz_humanoid.profile import chain,target
from scripts.drmundo.retarget_inherited_bank import CHANNELS,values

TRACKS=(0,1,2,4,5,6,7,8,9)


def load_actual(stage,profile):
    f=MF.load(stage/'main.bin',stage/'character.bin',main_int_head=profile['donor']['main']['table_head'],
        main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head'])
    if JATTR.joint_attrs(f)['translate_scales'] is not None:raise ValueError('Shield translate-scale table requires explicit native replay')
    report=json.loads((stage/'shield-retarget.json').read_text());guard=SP.load(f,(stage/'shield_pose.bin').read_bytes(),report['table_head'])
    bank=json.loads((stage/'native-bank-report.json').read_text())
    with (ROOT/'smashremix/roms/original.z64').open('rb') as source:
        source.seek(0xa45d8+0x98*20);parameter=struct.unpack('>H',source.read(2))[0]>>6
    route=next(r for r in bank['routes'] if r['kind']=='motion' and r['index']==parameter);stem=f'NATIVE_{route["resource"]:04X}'
    asset=bank['assets'][stem];data=(stage/'animations'/f'{stem}.bin').read_bytes();pointers={f:target(data,f) for f in chain(data,asset['table_head'])}
    order=FT.joint_order(f,route['flags']);base={};errors=dict(rotation_matrix=0,translation=0,scale=0);null_joints=[]
    for slot,joint in enumerate(order):
        rest=values(profile['joints'][joint-4]['bind_local']) if 4<=joint<30 else dict(zip(CHANNELS,(0,0,0,0,0,0,1,1,1)))
        script=pointers.get(slot*4)
        if script is None:base[joint]=rest;continue
        playback=FT.play(data,pointers,script,rest,anim_joint=bool(route['flags']&8),max_frames=400)
        if playback['frames']>100:raise ValueError('GuardOn is not the expected bounded startup animation')
        base[joint]={k:v[-1] for k,v in playback['samples'].items()}
    for index,joint in enumerate(guard['order']):
        baseline=base[joint];lookup=dict(zip(CHANNELS,(*guard['lookup'][index]['r'],*guard['lookup'][index]['t'],*guard['lookup'][index]['s'])))
        if all(s['scripts'][index] is None for s in guard['sectors']):
            null_joints.append(joint)
            errors['rotation_matrix']=max(errors['rotation_matrix'],float(abs(MF.rot_zyx(*(baseline[k] for k in CHANNELS[:3]))-MF.rot_zyx(*(lookup[k] for k in CHANNELS[:3]))).max()))
            errors['translation']=max(errors['translation'],max(abs(baseline[k]-lookup[k]) for k in ('tx','ty','tz')))
            errors['scale']=max(errors['scale'],max(abs(baseline[k]-lookup[k]) for k in ('sx','sy','sz')))
        for sector in range(8):
            if guard['sectors'][sector]['scripts'][index] is None:
                guard['poses'][sector][index]=[dict(zip(TRACKS,(baseline[k] for k in CHANNELS)))]*46
    guard['native_null_baseline']=dict(source_animation=stem,packed_sha256=asset['sha256'],null_joints=null_joints,
        difference_from_lookup=errors,contract='NULL shield scripts retain final packedGuardOn pose; animated joints interpolate lookup→sector for rotations/translations only; scales are not stick-interpolated',
        translate_scales_table_absent=True)
    return f,guard


def frame_pose(guard,sector,frame,strength=1):
    result={}
    for index,joint in enumerate(guard['order']):
        full={k:guard['poses'][sector][index][frame][t] for k,t in zip(CHANNELS,TRACKS)}
        if guard['sectors'][sector]['scripts'][index] is None:result[joint]=full;continue
        neutral=dict(zip(CHANNELS,(*guard['lookup'][index]['r'],*guard['lookup'][index]['t'],*guard['lookup'][index]['s'])))
        result[joint]={k:float(neutral[k]+strength*(full[k]-neutral[k])) if k not in ('sx','sy','sz') else full[k] for k in CHANNELS}
    return result
