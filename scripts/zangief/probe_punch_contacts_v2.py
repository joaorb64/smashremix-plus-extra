"""Gated actual hand/Size/point/sweep/victim/group proof after playback PASS.

Supplies decoded world matrix caches and a stock-kind0 single1-unit hurtbox.
Native point API, rectangle/sweep collision, fighter search, damage queue,
hitlog, group records and player stats execute. No fitted pose or damage sink.
"""
import argparse
import json
import math
import os
from pathlib import Path
import struct
import sys
import traceback

import numpy as np

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts/ssb64_model')]
from SSB import N64,SSBtbl
import model_files as MF
from scripts.zangief import punch_contract as C
from scripts.zangief import probe_punch_playback_v2 as P
from scripts.zangief.punch_battle_stale_v2 import STALE_BYTES,STALE_OFFSET
from scripts.zangief.punch_status_lifecycle_v2 import require_record
from scripts.zangief.punch_data import PUNCHES
from scripts.zangief.pose_coverage import worlds
from scripts.rodman.kit_native_fixture import O,FP,TOP,ATTR,NODES,actor_size,fault_context

V,VFP,VT,VCACHE,VATTR=(0x81701000+i*0x1000 for i in range(5));BATTLE=0x81706000;ACACHE=0x81707000


def construct_for_contact(x,slot,facing,factor=1.):
    """Actual Idle→selected constructor; never supply a pending initializer."""
    c=x.fixture(0xA,facing);actor_size(x,c,factor)
    c.run(P.CONSTRUCTORS[slot],a0=O,limit=300000)
    row=PUNCHES[slot]
    if [r['action']for r in c.status_requests]!=[row['native_action']]or c.current['action']!=row['native_action']:
        raise ValueError('Actual contact constructor selected another state')
    require_record(c.status_requests[0])
    initial=c.float_at(O+0x78);expected=0 if slot in('RAPID_LOOP','RAPID_END')else 1
    if initial!=expected:raise ValueError('Actual original constructor0/1 post-clock differs; do not rewind it')
    c.contact_constructor_request=c.status_requests[0]
    return c,int(initial)


def cache(c,node,address,matrix):
    c.write(node+0x84,address);inverse=np.linalg.inv(matrix)
    for offset in(5,6,7):c.write(address+offset,1,1)
    for r in range(4):
        for k in range(4):c.float_at(address+0x50+r*16+k*4,float(matrix[k,r]));c.float_at(address+0x9C+r*16+k*4,float(inverse[k,r]))
    for i in range(3):c.float_at(address+0x90+i*4,float(np.linalg.norm(matrix[:3,i])))


def point(x,c,slot,tick,sphere,cloud):
    hit=FP+0x294;engine=sphere['joint'];node=c.read(hit+0x14)
    if(c.read(hit+4),c.read(hit+8),c.read(hit+0x10))!=(0,engine,0)or node!=c.read(FP+0x8E8+engine*4):raise ValueError('Actual native hand/index0/NONE/group0 ownership differs')
    scale=np.asarray([c.float_at(TOP+0x40+i*4)for i in range(3)]);angle=c.facing*math.pi/2;prefix=np.eye(4);prefix[:3,:3]=MF.rot_zyx(0,angle,0)@np.diag(scale);prefix[:3,3]=(700,300,20);matrix=prefix@np.asarray(worlds(x.profile,x.tracks[slot],tick)[engine-4]);c.map(ACACHE,bytes(0x200));cache(c,node,ACACHE,matrix)
    for i in range(3):c.write(hit+0x44+i*4,c.read(hit+0x18+i*4))
    c.r[5]=hit+0x44;c.run(0x800EDF24,a0=node,limit=180000);center=np.asarray([c.float_at(hit+0x44+i*4)for i in range(3)]);vertices=cloud@matrix[:3,:3].T+matrix[:3,3];radius=c.float_at(hit+0x24);outside=float(np.linalg.norm(vertices-center,axis=1).max()-radius)
    if outside>1e-4:raise ValueError('Actual native Size/point API hand surface escapes parsed radius')
    return center,radius,outside


def victim_case(x,c,center,radius,control,stock_attrs):
    hit=FP+0x294;expected=c.read(hit+0xC);endpoint_distance=4*radius+20
    if control=='sweep':
        current=center+np.asarray([endpoint_distance,0,0]);previous=center-np.asarray([endpoint_distance,0,0]);point_=center;state=3
    else:current=previous=center;point_=center if control=='hit'else center+np.asarray([0,0,10000]);state=2
    c.write(hit,state)
    for i in range(3):c.float_at(hit+0x44+i*4,float(current[i]));c.float_at(hit+0x50+i*4,float(previous[i]))
    c.map(V,bytes(0x100));c.map(VFP,bytes(0xC00));c.map(VT,bytes(0x100));c.map(VCACHE,bytes(0x200));c.map(VATTR,stock_attrs);c.write(V+0x84,VFP);c.write(V+0x74,VT);c.write(VFP+4,V);c.write(VFP+8,0);c.write(VFP+0xC,1,1);c.write(VFP+0xD,1,1);c.write(VFP+0x9C8,VATTR);c.float_at(VFP+0x81C,1.);c.write(VFP+0x8E8,VT);c.write(VT+4,V)
    for off in(0x5AC,0x5B4,0x5B8,0x5BC):c.write(VFP+off,1)
    c.write(VFP+0x5C0,4);c.write(VFP+0x5C4,VT)
    for i in range(3):c.float_at(VT+0x1C+i*4,float(point_[i]));c.float_at(VFP+0x5DC+i*4,1.)
    matrix=np.eye(4);matrix[:3,3]=point_;cache(c,VT,VCACHE,matrix);c.write(O+4,V);c.write(V+4,0);c.map(0x800466FC,struct.pack('>I',O))
    if c.read(0x800A50E8)!=BATTLE or c.battle_stale_environment['region']!=[hex(BATTLE+STALE_OFFSET),STALE_BYTES]:
        raise ValueError('Actual source/captured native-initialized typed24 stale environment required')
    if any(c.read(BATTLE+off)for off in(0x54,0xD0,0xE4,0xE8)):
        raise ValueError('Each hit/miss/sweep needs its own fresh actor/stat history')
    if any(pc in c.traps for pc in(0x800EA470,0x800EA54C,0x800EA614)):
        raise ValueError('Actual point/contact victim cannot trap native stale/get/damage/update')
    c.map(0x801311A0,bytes(32));c.map(0x801311C0,bytes(4));c.map(0x801311C8,bytes(10*28));av=[];ann=x.labels['PokemonAnnouncer.toggle_announcer_'];clang=x.labels['PokemonAnnouncer.clang_announcement_'];original=x.labels['Command.set_hitbox_fgm_.apply_fgm_._original']
    def announcer(s):
        if s.r[31]!=clang+0x10:raise ValueError('Unexpected native announcer device caller')
        s.r[2]=1
    def impact(s):
        flags=s.read(hit+0x3C,2);kind,level=(flags>>9)&15,(flags>>13)&7
        if s.r[31]!=original+8 or kind>=8 or level>=3:raise ValueError('Unexpected actual native original-impact descriptor/caller')
        wanted=struct.unpack('>H',x.rom.block(0x80128D00+kind*6+level*2,2))[0]
        if s.r[4]!=wanted:raise ValueError('Native impact resource identity differs')
        av.append(dict(caller_return=hex(s.r[31]),actual_original_resource=wanted));s.r[2]=0
    c.traps[ann]=announcer;c.traps[0x800C8654]=impact;c.r[5]=VFP+0x5BC;c.run(0x800EFBA4,a0=hit,limit=200000);collision=bool(c.r[2])
    if collision!=(control!='miss'):raise ValueError('Actual native point/swept rectangle collision control differs')
    if control=='sweep':
        endpoint_hits=[];c.write(hit,2)
        for endpoint in(current,previous):
            for i in range(3):c.float_at(hit+0x44+i*4,float(endpoint[i]))
            c.r[5]=VFP+0x5BC;c.run(0x800EFBA4,a0=hit,limit=200000);endpoint_hits.append(bool(c.r[2]))
        if any(endpoint_hits):raise ValueError('Swept control must miss at both actual endpoint spheres')
        c.write(hit,3)
        for i in range(3):c.float_at(hit+0x44+i*4,float(current[i]));c.float_at(hit+0x50+i*4,float(previous[i]))
    else:endpoint_hits=None
    queues=[]
    for _ in range(2):c.run(0x800E4870,a0=V,limit=300000);queues.append(c.read(VFP+0x7F0))
    damage=expected if collision else 0
    if queues!=[damage,damage]or c.read(FP+0x7B0)!=damage or c.read(0x801311C0)!=int(collision):raise ValueError('Actual native victim queue/owner credit/group-once differs')
    if[c.read(BATTLE+off)for off in(0x54,0xD0,0xE4,0xE8)]!=[damage,damage,damage,int(collision)]or len(av)!=int(collision):raise ValueError('Actual native player damage/combo/AV count differs')
    if collision and c.read(0x801311C8+4)!=hit:raise ValueError('Actual native hit log attribution differs')
    return dict(control=control,parsed_damage=expected,actual_collision=collision,actual_endpoint_collision_controls=endpoint_hits,actual_victim_queue=queues,actual_owner_damage=c.read(FP+0x7B0),actual_hitlog_count=c.read(0x801311C0),actual_native_player_stats_and_stale_queue=True,actual_group0_nonstacking=True,native_empty_stale_environment=c.battle_stale_environment,actual_post_case_stale_record=bytes(c.read(BATTLE+STALE_OFFSET+i,1)for i in range(STALE_BYTES)).hex(),AV_device_calls=av,supplied_attack_position_semantics='controlled interpolation endpoints'if control=='sweep'else'fresh transfer with current=previous')


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--export',dest='export_dir',type=Path,required=True);p.add_argument('--source-export-sha256',required=True);p.add_argument('--playback',type=Path,required=True);p.add_argument('--playback-sha256',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);result=dict(schema='zangief-native-punch-A0C-stale24-contacts-v2',pass_all=False,prospective_only=True,contact_rows=[],victim_rows=[],complete_native_gate=False,physical_victim_contact_complete=False);cpu=None;active=None
    def save():(out/'native-punch-contacts.json').write_bytes(C.encode(result))
    try:
        export=a.export_dir.resolve();receipt=C.read(export/'punch-export.json');proof=C.read(export/'punch-proof-base.json');playback=C.read(a.playback);C.validate_base(proof)
        if C.sha(export/'punch-export.json')!=a.source_export_sha256 or C.sha(a.playback)!=a.playback_sha256 or not receipt['pass_all']or not playback['pass_all']or playback['source_sha256']!=C.SOURCE or playback['source_export_sha256']!=a.source_export_sha256 or playback['helper_sha256']!=C.sha(Path(P.__file__))or playback.get('schema')!='zangief-native-punch-A0C-stale24-playback-v2'or not playback.get('actual_native_staling_functions_untrapped')or tuple(len(playback[k])for k in('constructors','body_rows','input_rows','rapid_rows'))!=(12,270,20,2):raise ValueError('Actually passed same-source full native body/input/rapid-loop gate required')
        if any(C.sha(export/n)!=r['sha256']for n,r in receipt['files'].items())or C.inventory(ROOT/'extra_characters/Zangief')!=proof['predecessor43_RAW']:raise ValueError('Actual exports or unchanged43 differ')
        x=P.Playback(a.capture.resolve(),export,receipt,proof,out)
        if x.assembled_sha256!=playback['assembled_sha256']:raise ValueError('Actual passed event payload changed')
        fighter=MF.load(export/'main.bin',export/'character.bin',main_int_head=x.profile['donor']['main']['table_head'],main_ext_head=x.profile['donor']['main']['resource_head'],char_int_head=x.profile['donor']['character']['table_head']);h=fighter.details['hi'];g,_=MF.decode_model(fighter,h['joints'],h['mobjs'],[(j.index,j.dl)for j in h['joints']]);clouds={}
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
                        selected=[s for s in proof['new_hand_contacts'][slot]['source_hand_spheres']if s['on']<=tick<s['off']]
                        if not selected:continue
                        sphere=selected[0];center,radius,outside=point(x,cpu,slot,tick,sphere,clouds[sphere['joint']-4]);coefficient=1. if factor==1 else struct.unpack('>f',struct.pack('>I',0x3F330000 if factor<1 else 0x3FA60000))[0];source_damage=3 if slot in('JAB_1','JAB_2')else 4 if slot=='JAB_3'else 1;expected=round(float(np.float32(source_damage)*np.float32(coefficient)))
                        if cpu.read(FP+0x2A0)!=expected or abs(radius-math.trunc(sphere['radius']*2*factor)/2)>1e-4:raise ValueError('Actual native Size damage/radius coefficients differ')
                        result['contact_rows'].append(dict(**active,tick=tick,side=sphere['side'],actual_engine_joint=sphere['joint'],actual_point=center.tolist(),actual_radius=radius,actual_parsed_damage=expected,actual_native_hand_maximum_outside=outside,actual_constructor=cpu.contact_constructor_request));save()
        for facing in(-1,1):
            for slot,row in PUNCHES.items():
                for pulse,(on,off)in enumerate(row['windows']):
                    sphere=proof['new_hand_contacts'][slot]['source_hand_spheres'][pulse]
                    for control in('hit','miss','sweep'):
                        active=dict(group='real_victim_search_damage_group',slot=slot,pulse=pulse,tick=on,facing=facing,control=control);cpu,initial=construct_for_contact(x,slot,facing)
                        for _ in range(on-initial):x.advance(cpu,callbacks=False)
                        if cpu.float_at(O+0x78)!=on:raise ValueError('Native first-contact clock differs; no clock assignment')
                        center,radius,_=point(x,cpu,slot,on,sphere,clouds[sphere['joint']-4]);record=victim_case(x,cpu,center,radius,control,stock_attrs);result['victim_rows'].append(dict(**active,**record));save()
        if(len(result['contact_rows']),len(result['victim_rows']))!=(138,48)or C.inventory(ROOT/'extra_characters/Zangief')!=proof['predecessor43_RAW']:raise ValueError('All138 hand/Size and48 real victim controls/current43 exact required')
        result.update(pass_all=True,complete_native_gate=True,physical_victim_contact_complete=True,source_sha256=C.SOURCE,source_export_sha256=a.source_export_sha256,actual_playback_RAW=a.playback.read_bytes().decode(),actual_playback_sha256=a.playback_sha256,helper_sha256=C.sha(__file__),model_sha256=C.sha(export/'character.bin'),stock0_victim_attributes_sha256=C.digest(stock_attrs),all43_unchanged=True,
            boundaries=['Prospective body/input/loop plus actual hand/Size/point/search/collision/damage queue/hitlog/stats/stale/group gates only; no new compiled51 resource loader or game frame',
                'Actual decoded current hand world matrices/caches and stock0 one-unit hurtbox are supplied; transfer and controlled swept endpoints are explicit inputs',
                'No native point/collision/search/damage/owner/stat/group/staling function is trapped; only original AV and independent catch-item availability are services',
                'Victim damage queue/credit is tested twice for nonstacking; knockback/status response, live input feel, terrain, heap/GPU/manual gameplay remain separate'])
        save();print(json.dumps(dict(pass_all=True,contact_frames=138,real_victim_controls=48,complete_prospective_native_gate=True)))
    except BaseException:result.update(exception=traceback.format_exc(),active_case=active,native_context=None if cpu is None else fault_context(cpu,'Z actual hand/Size/victim/sweep/group failure'));save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
