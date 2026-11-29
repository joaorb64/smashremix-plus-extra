"""Actual captured punch31 native loops, no prospective ASM/resource overlay.

Body/input/PauseScript/hand/Size/victim math is retained from the frozen source
probes; only the resource provider is a complete actual captured51 context.
"""
import math,struct,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
import numpy as np
from SSB import N64,SSBtbl
import model_files as MF
from scripts.zangief.punch_data import PUNCHES
from scripts.zangief.probe_punch_playback_v2 import CONSTRUCTORS,body_pose,unpack_pose,O,FP
from scripts.zangief.probe_punch_contacts_v2 import point,victim_case,actor_size,construct_for_contact


def playback(x,result,save):
    cpu=None;active=None
    for facing in(-1,1):
        for slot,row in PUNCHES.items():
            active=dict(group='constructor',slot=slot,facing=facing);cpu=x.fixture(0xA,facing);cpu.run(CONSTRUCTORS[slot],a0=O,limit=240000)
            if [r['action']for r in cpu.status_requests]!=[row['native_action']]or cpu.current['action']!=row['native_action']:raise ValueError('Actual six-route native constructor selected unexpected action')
            result['constructors'].append(dict(**active,statuses=cpu.status_requests,actual_clock=cpu.float_at(O+0x78),actual_ready=cpu.read(FP+0x180),actual_buffer=cpu.read(FP+0xB18),audio=cpu.audio))
            active=dict(group='full_body_events',slot=slot,facing=facing);cpu=x.fixture(row['native_action'],facing)
            for tick in range(row['duration']+1):
                if tick:x.advance(cpu,callbacks=False)
                sample=tick%row['duration']if row['loop']else tick;expected=np.asarray([unpack_pose(x.tracks[slot][i].sample(sample))for i in range(25)]);error=float(np.abs(np.asarray(body_pose(cpu))-expected).max())
                if error>1e-4:raise ValueError('Actual full new25-node body playback differs from saved source BIN')
                on=next((i for i,(a_,b_)in enumerate(row['windows'])if a_<=sample<b_),None);hits=[cpu.read(FP+0x294+i*0xC4)for i in range(4)]
                if [bool(v)for v in hits]!=[on is not None,False,False,False]:raise ValueError('Actual native source-hand windows differ')
                result['body_rows'].append(dict(**active,tick=tick,source_sample=sample,actual25_TRS_error=error,actual_ready=cpu.read(FP+0x180),actual_native_clock=cpu.float_at(O+0x78),active_hit_count=sum(bool(v)for v in hits)))
            result['audio_rows'].append(dict(**active,actual_original_device_calls=cpu.audio))
        for slot in('JAB_1','JAB_2'):
            for control in('fresh_A','held_A_only','wrong_fresh_mask','none'):
                active=dict(group='actual_event_input',slot=slot,facing=facing,control=control);cpu=x.fixture(0xA,facing);cpu.run(CONSTRUCTORS[slot],a0=O,limit=240000);cpu.status_requests.clear()
                for frame in range(1,PUNCHES[slot]['duration']+4):
                    x.advance(cpu,tap=0x8000 if control=='fresh_A'and frame==1 else 0x4000 if control=='wrong_fresh_mask'and frame==1 else 0,held=0x8000 if control=='held_A_only'else 0)
                    if cpu.status_requests:break
                expected=(0xBF if slot=='JAB_1'else 0xDC)if control=='fresh_A'else 0xA
                if [r['action']for r in cpu.status_requests]!=[expected]:raise ValueError('Real ready/event/tap/held/wrong-mask jab route differs')
                if control=='fresh_A'and not cpu.status_requests[0]['actual_ready_before']:raise ValueError('Native jab advanced without its actual parsed ready flag')
                result['input_rows'].append(dict(**active,statuses=cpu.status_requests,native_flags_not_supplied=True,actual_original_device_calls=cpu.audio));save()
        for control in('tap_release_rapid_threshold','none'):
            active=dict(group='actual_jab3_rapid_entry',slot='JAB_3',facing=facing,control=control);cpu=x.fixture(0xA,facing);cpu.run(CONSTRUCTORS['JAB_3'],a0=O,limit=240000);cpu.status_requests.clear();trace=[]
            for frame in range(1,37):
                tap=0x8000 if control!='none'and frame%2==1 else 0;release=0x8000 if control!='none'and frame%2==0 else 0;x.advance(cpu,tap=tap,release=release);trace.append(dict(frame=frame,tap=tap,release=release,actual_motion_count=cpu.read(FP+0x158),actual_ready=cpu.read(FP+0x180),actual_timer=cpu.float_at(FP+0x150)))
                if cpu.status_requests:break
            expected=0xDD if control!='none'else 0xA
            if[r['action']for r in cpu.status_requests]!=[expected]:raise ValueError('Actual Jab3 native tap/release rapid threshold or finite recovery differs')
            if control!='none'and not cpu.status_requests[0]['actual_ready_before']:raise ValueError('Actual rapid entry preceded source/native ready16')
            result['input_rows'].append(dict(**active,statuses=cpu.status_requests,whole_trace=trace,rapid_counter_ready_timer_bits_never_fabricated=True,actual_original_device_calls=cpu.audio));save()
        active=dict(group='sustained_rapid_then_native_release',facing=facing);cpu=x.fixture(0xA,facing);cpu.run(CONSTRUCTORS['RAPID_START'],a0=O,limit=240000);cpu.status_requests.clear();wraps=0;last=None;trace=[]
        for frame in range(210):
            before=cpu.current['action'];clock=cpu.float_at(O+0x78);sustain=wraps<2;tap=0x8000 if sustain and frame%4==0 else 0;release=0x8000 if sustain and frame%4==1 else 0;x.advance(cpu,tap=tap,release=release);after=cpu.current['action'];new_clock=cpu.float_at(O+0x78)
            if before==after==0xDE and new_clock<clock:wraps+=1
            trace.append(dict(frame=frame,action=after,native_clock=new_clock,parsed_ready=cpu.read(FP+0x180),tap=tap,release=release,wraps=wraps))
            if after==0xA:break
        actions=[r['action']for r in cpu.status_requests]
        if wraps<2 or actions!=[0xDE,0xDF,0xA]:raise ValueError('Real rapid Start/at least two loops/PauseScript release/End/Idle route differs')
        result['rapid_rows'].append(dict(**active,actual_native_wraps=wraps,statuses=cpu.status_requests,whole_trace=trace,actual_PauseScript_event_source_retained=True,ready_timer_queue_bits_never_fabricated=True,actual_original_device_calls=cpu.audio));save()
    if(len(result['constructors']),len(result['body_rows']),len(result['input_rows']),len(result['rapid_rows']))!=(12,270,20,2):raise ValueError('All actual12/270/20/2 playback records required')
    result['pass_all']=True
    return result


def contacts(x,result,save):
    cpu=None;active=None
    fighter=x.fighter;h=fighter.details['hi'];g,_=MF.decode_model(fighter,h['joints'],h['mobjs'],[(j.index,j.dl)for j in h['joints']]);clouds={}
    for t in g.tris:
        for c in t.corners:clouds.setdefault(c[0],set()).add(tuple(c[1]))
    clouds={i:np.asarray(sorted(v),float)for i,v in clouds.items()};table=SSBtbl.fromROM(N64(x.rom.data));stock=struct.unpack_from('>I',x.rom.data,0x92610)[0];stock_main=bytes(table[x.rom.word(stock)].extract('data'));off=x.rom.word(stock+0x60);stock_attrs=stock_main[off:off+0x348]
    if len(g.tris)!=4093 or len(stock_attrs)!=0x348:raise ValueError('Actual acquired4093 source body and native stock0 victim required')
    for facing in(-1,1):
        for factor in(.5,1.,2.):
            for slot,row in PUNCHES.items():
                if not row['windows']:continue
                active=dict(group='actual_hand_Size_point',slot=slot,facing=facing,Size=factor);cpu,initial=construct_for_contact(x,slot,facing,factor)
                for tick in range(row['duration']+1):
                    if tick<initial:continue
                    if tick>initial:x.advance(cpu,callbacks=False)
                    selected=[s for s in x.proof['new_hand_contacts'][slot]['source_hand_spheres']if s['on']<=tick<s['off']]
                    if not selected:continue
                    sphere=selected[0];center,radius,outside=point(x,cpu,slot,tick,sphere,clouds[sphere['joint']-4]);coefficient=1. if factor==1 else struct.unpack('>f',struct.pack('>I',0x3F330000 if factor<1 else 0x3FA60000))[0];source_damage=3 if slot in('JAB_1','JAB_2')else 4 if slot=='JAB_3'else 1;expected=round(float(np.float32(source_damage)*np.float32(coefficient)))
                    if cpu.read(FP+0x2A0)!=expected or abs(radius-math.trunc(sphere['radius']*2*factor)/2)>1e-4:raise ValueError('Actual native Size damage/radius coefficients differ')
                    result['contact_rows'].append(dict(**active,tick=tick,side=sphere['side'],actual_engine_joint=sphere['joint'],actual_point=center.tolist(),actual_radius=radius,actual_parsed_damage=expected,actual_native_hand_maximum_outside=outside,actual_constructor=cpu.contact_constructor_request));save()
    for facing in(-1,1):
        for slot,row in PUNCHES.items():
            for pulse,(on,off)in enumerate(row['windows']):
                sphere=x.proof['new_hand_contacts'][slot]['source_hand_spheres'][pulse]
                for control in('hit','miss','sweep'):
                    active=dict(group='real_victim_search_damage_group',slot=slot,pulse=pulse,tick=on,facing=facing,control=control);cpu,initial=construct_for_contact(x,slot,facing)
                    for _ in range(on-initial):x.advance(cpu,callbacks=False)
                    if cpu.float_at(O+0x78)!=on:raise ValueError('Actual captured contact clock differs; no clock assignment')
                    center,radius,_=point(x,cpu,slot,on,sphere,clouds[sphere['joint']-4]);record=victim_case(x,cpu,center,radius,control,stock_attrs);result['victim_rows'].append(dict(**active,**record));save()
    if(len(result['contact_rows']),len(result['victim_rows']))!=(138,48):raise ValueError('All138 actual captured hand/Size and48 victim controls required')
    result['pass_all']=True
    return result
