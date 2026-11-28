"""Actual hand/Size/point/sweep/victim/group checks after playback PASS.

Supplies decoded matrix caches, controlled collision positions, a stock-kind0
one-unit hurtbox and fresh stale input. Native point/collision/search/damage,
group records, hit log and player statistics execute; no damage sink is used.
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
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts/ssb64_model')]
from SSB import N64,SSBtbl
import model_files as MF
from scripts.rodman import tilt_contract as C
from scripts.rodman.tilt_data import TILTS
from scripts.rodman.tilt_native_player import TiltPlayback
from scripts.rodman import probe_tilt_playback as P
from scripts.rodman.kit_native_fixture import O,FP,TOP,ATTR,NODES,actor_size,fault_context
from scripts.blitz_humanoid.animation import unpack_pose

V,VFP,VT,VCACHE,VATTR=(0x81701000+i*0x1000 for i in range(5))
BATTLE,ACACHE=0x81706000,0x81707000


def worlds(profile,tracks,tick):
    matrices=[]
    for joint in profile['joints']:
        x,y,z,tx,ty,tz,sx,sy,sz=unpack_pose(tracks[joint['index']].sample(tick))
        cx,cy,cz=math.cos(x),math.cos(y),math.cos(z);ix,iy,iz=math.sin(x),math.sin(y),math.sin(z)
        m=np.asarray([[cz*cy*sx,(cz*iy*ix-iz*cx)*sy,(cz*iy*cx+iz*ix)*sz,tx],
                      [iz*cy*sx,(iz*iy*ix+cz*cx)*sy,(iz*iy*cx-cz*ix)*sz,ty],
                      [-iy*sx,cy*ix*sy,cy*cx*sz,tz],[0.,0.,0.,1.]])
        matrices.append(m if joint['parent'] is None else matrices[joint['parent']]@m)
    return matrices


def cache(c,node,address,matrix):
    c.write(node+0x84,address);inverse=np.linalg.inv(matrix)
    for offset in(5,6,7):c.write(address+offset,1,1)
    for r in range(4):
        for k in range(4):
            c.float_at(address+0x50+r*16+k*4,float(matrix[k,r]))
            c.float_at(address+0x9C+r*16+k*4,float(inverse[k,r]))
    for i in range(3):c.float_at(address+0x90+i*4,float(np.linalg.norm(matrix[:3,i])))


def point(x,c,slot,tick,sphere,cloud):
    hit=FP+0x294+sphere['index']*0xC4;engine=sphere['joint'];node=c.read(hit+0x14)
    if ((c.read(hit+4),c.read(hit+8),c.read(hit+0x10))!=(0,engine,0)
            or node!=c.read(FP+0x8E8+engine*4)):
        raise ValueError('Actual hand joint/NONE0/group0 parsed ownership differs')
    scale=np.asarray([c.float_at(TOP+0x40+i*4)for i in range(3)])
    prefix=np.eye(4);prefix[:3,:3]=MF.rot_zyx(0,c.facing*math.pi/2,0)@np.diag(scale);prefix[:3,3]=(700,300,20)
    for i in range(3):c.float_at(TOP+0x1C+i*4,float(prefix[i,3]))
    matrix=prefix@worlds(x.profile,x.tracks[slot],tick)[engine-4]
    address=ACACHE+sphere['index']*0x200;c.map(address,bytes(0x200));cache(c,node,address,matrix)
    for i in range(3):c.write(hit+0x44+i*4,c.read(hit+0x18+i*4))
    c.r[5]=hit+0x44;c.run(0x800EDF24,a0=node,limit=180000)
    center=np.asarray([c.float_at(hit+0x44+i*4)for i in range(3)])
    vertices=cloud@matrix[:3,:3].T+matrix[:3,3];radius=c.float_at(hit+0x24)
    outside=float(np.linalg.norm(vertices-center,axis=1).max()-radius)
    if outside>1e-4:raise ValueError('Actual native Size/point API hand surface escapes fitted radius')
    return center,radius,outside


def victim_case(x,c,centers,radii,control,stock_attrs):
    hit=FP+0x294;expected=c.read(hit+0xC);center=centers[0];radius=radii[0]
    point_=center if control!='miss'else center+np.asarray([0,0,10000])
    endpoints=[]
    for index,(position,r)in enumerate(zip(centers,radii)):
        entry=FP+0x294+index*0xC4
        if control=='sweep' and index==0:
            distance=4*r+20;current=center+np.asarray([distance,0,0]);previous=center-np.asarray([distance,0,0]);state=3
        else:
            current=previous=center if control=='group_overlap'else position;state=2
        c.write(entry,state)
        for i in range(3):c.float_at(entry+0x44+i*4,float(current[i]));c.float_at(entry+0x50+i*4,float(previous[i]))
        endpoints.append((current,previous))
    c.map(V,bytes(0x100));c.map(VFP,bytes(0xC00));c.map(VT,bytes(0x100));c.map(VCACHE,bytes(0x200));c.map(VATTR,stock_attrs)
    c.write(V+0x84,VFP);c.write(V+0x74,VT);c.write(VFP+4,V);c.write(VFP+8,0);c.write(VFP+0xC,1,1);c.write(VFP+0xD,1,1)
    c.write(VFP+0x9C8,VATTR);c.float_at(VFP+0x81C,1.);c.write(VFP+0x8E8,VT);c.write(VT+4,V)
    for off in(0x5AC,0x5B4,0x5B8,0x5BC):c.write(VFP+off,1)
    c.write(VFP+0x5C0,4);c.write(VFP+0x5C4,VT)
    for i in range(3):c.float_at(VT+0x1C+i*4,float(point_[i]));c.float_at(VFP+0x5DC+i*4,1.)
    matrix=np.eye(4);matrix[:3,3]=point_;cache(c,VT,VCACHE,matrix)
    c.write(O+4,V);c.write(V+4,0);c.map(0x800466FC,struct.pack('>I',O));c.map(0x800A50E8,struct.pack('>I',BATTLE));c.map(BATTLE,bytes(10))
    for off,n in((0x54,4),(0x7C,20),(0xD0,4),(0xE4,8)):c.map(BATTLE+off,bytes(n))
    c.map(0x801311A0,bytes(32));c.map(0x801311C0,bytes(4));c.map(0x801311C8,bytes(10*28))
    av=[];ann=x.labels['PokemonAnnouncer.toggle_announcer_'];clang=x.labels['PokemonAnnouncer.clang_announcement_']
    original=x.labels['Command.set_hitbox_fgm_.apply_fgm_._original']
    def announcer(state):
        if state.r[31]!=clang+0x10:raise ValueError('Unexpected native announcer device caller')
        state.r[2]=1
    def impact(state):
        flags=state.read(hit+0x3C,2);kind,level=(flags>>9)&15,(flags>>13)&7
        if state.r[31]!=original+8 or kind>=8 or level>=3:raise ValueError('Unexpected native original-impact descriptor/caller')
        wanted=struct.unpack('>H',x.rom.block(0x80128D00+kind*6+level*2,2))[0]
        if state.r[4]!=wanted:raise ValueError('Actual original impact resource differs')
        av.append(dict(caller_return=hex(state.r[31]),actual_original_resource=wanted));state.r[2]=0
    c.traps[ann]=announcer;c.traps[0x800C8654]=impact
    collisions=[]
    for index in range(len(centers)):
        c.r[5]=VFP+0x5BC;c.run(0x800EFBA4,a0=FP+0x294+index*0xC4,limit=200000);collisions.append(bool(c.r[2]))
    collision=any(collisions)
    if collision!=(control!='miss') or(control=='group_overlap'and not all(collisions)):
        raise ValueError('Actual native point/swept/overlapping-pair collision control differs')
    if control=='sweep':
        endpoint_hits=[];c.write(hit,2)
        for endpoint in endpoints[0]:
            for i in range(3):c.float_at(hit+0x44+i*4,float(endpoint[i]))
            c.r[5]=VFP+0x5BC;c.run(0x800EFBA4,a0=hit,limit=200000);endpoint_hits.append(bool(c.r[2]))
        if any(endpoint_hits):raise ValueError('Actual sweep must miss at both endpoint spheres')
        c.write(hit,3)
        for i in range(3):c.float_at(hit+0x44+i*4,float(endpoints[0][0][i]));c.float_at(hit+0x50+i*4,float(endpoints[0][1][i]))
    else:endpoint_hits=None
    queues=[]
    for _ in range(2):c.run(0x800E4870,a0=V,limit=300000);queues.append(c.read(VFP+0x7F0))
    damage=expected if collision else 0
    if queues!=[damage,damage]or c.read(FP+0x7B0)!=damage or c.read(0x801311C0)!=int(collision):
        raise ValueError('Actual native victim damage/owner/group-once differs')
    if [c.read(BATTLE+off)for off in(0x54,0xD0,0xE4,0xE8)]!=[damage,damage,damage,int(collision)]or len(av)!=int(collision):
        raise ValueError('Actual native player statistics/AV count differs')
    if collision and c.read(0x801311C8+4)!=hit:raise ValueError('Actual native first-hand priority/hit log attribution differs')
    return dict(control=control,actual_per_hand_collision=collisions,actual_endpoint_sphere_controls=endpoint_hits,
                actual_victim_queue=queues,actual_owner_damage=c.read(FP+0x7B0),actual_hitlog_count=c.read(0x801311C0),
                native_group0_once=True,native_stats_stale_damage_queue=True,AV_device_calls=av,
                supplied_attack_positions='controlled coincident active hand pair'if control=='group_overlap'else'controlled sweep endpoints'if control=='sweep'else'actual current hand points with current=previous')


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing sole outer lease required')
    p=argparse.ArgumentParser(description=__doc__)
    for name in('capture','export','reference','playback','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--source-export-sha256',required=True);p.add_argument('--playback-sha256',required=True)
    a=p.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    result=dict(pass_all=False,prospective_only=True,contact_rows=[],victim_rows=[],complete_native_gate=False,physical_victim_contact_complete=False)
    cpu=None;active=None
    def save():(out/'native-tilt-contacts.json').write_bytes(C.encode(result))
    try:
        exported=a.export.resolve();receipt=C.read(exported/'tilt-export.json');proof=C.read(exported/'tilt-proof-base.json');playback=C.read(a.playback)
        C.validate_base(proof)
        if (C.sha(exported/'tilt-export.json')!=a.source_export_sha256 or C.sha(a.playback)!=a.playback_sha256
                or not receipt['pass_all'] or not playback['pass_all']or playback['source_sha256']!=C.SOURCE
                or playback['source_export_sha256']!=a.source_export_sha256 or playback['helper_sha256']!=C.sha(Path(P.__file__))
                or tuple(len(playback[k])for k in('constructors','input_rows','body_rows','end_rows'))!=(12,48,392,36)):
            raise ValueError('Actual completed same-source body/input/finite recovery proof required')
        before=C.inventory(ROOT/'extra_characters/Rodman')
        if any(C.sha(exported/n)!=r['sha256']for n,r in receipt['files'].items())or before!=proof['predecessor63_RAW']:
            raise ValueError('Actual same-source exported files or canonical63 changed')
        x=TiltPlayback(a.capture.resolve(),exported,proof,a.reference.resolve(),out)
        if x.assembled_sha256!=playback['assembled_sha256']or C.sha(ROOT/'scripts/rodman/tilt_native_player.py')!=playback['player_helper_sha256']:
            raise ValueError('Actual passed native event/player fixture changed')
        f=MF.load(exported/'main.bin',exported/'character.bin',main_int_head=x.profile['donor']['main']['table_head'],
                  main_ext_head=x.profile['donor']['main']['resource_head'],char_int_head=x.profile['donor']['character']['table_head'])
        hi=f.details['hi'];geometry,_=MF.decode_model(f,hi['joints'],hi['mobjs'],[(j.index,j.dl)for j in hi['joints']])
        clouds={}
        for triangle in geometry.tris:
            for corner in triangle.corners:clouds.setdefault(corner[0],set()).add(tuple(corner[1]))
        clouds={j:np.asarray(sorted(v),float)for j,v in clouds.items()}
        table=SSBtbl.fromROM(N64(x.rom.data));stock=struct.unpack_from('>I',x.rom.data,0x92610)[0]
        stock_main=bytes(table[x.rom.word(stock)].extract('data'));offset=x.rom.word(stock+0x60);stock_attrs=stock_main[offset:offset+0x348]
        if len(geometry.tris)!=1992 or len(stock_attrs)!=0x348:raise ValueError('Actual photographed1992-body and stock0 victim required')
        for facing in(-1,1):
            for factor in(.5,1.,2.):
                for slot,row in TILTS.items():
                    action=row['native_actions'][0];active=dict(group='actual_hand_Size_point',slot=slot,facing=facing,Size=factor)
                    cpu=x.fixture(action,facing,factor)
                    for tick in range(row['markers']['HIT_OFF']):
                        if tick:x.advance(cpu,callbacks=False)
                        if tick<row['markers']['HIT_ON']:continue
                        for sphere in proof['new_hand_contacts'][slot]:
                            center,radius,outside=point(x,cpu,slot,tick,sphere,clouds[sphere['joint']-4])
                            coefficient=1. if factor==1 else struct.unpack('>f',struct.pack('>I',0x3F330000 if factor<1 else 0x3FA60000))[0]
                            damage=round(float(np.float32(sphere['damage'])*np.float32(coefficient)))
                            hit=FP+0x294+sphere['index']*0xC4
                            if cpu.read(hit+0xC)!=damage or abs(radius-math.trunc(sphere['radius']*2*factor)/2)>1e-4:
                                raise ValueError('Actual native Size damage/radius coefficients differ')
                            result['contact_rows'].append(dict(**active,tick=tick,hand=sphere['side'],actual_point=center.tolist(),actual_radius=radius,
                                                               actual_damage=damage,actual_native_hand_maximum_outside=outside))
                    for control in('hit','miss','sweep',*(['group_overlap']if len(row['sides'])==2 else [])):
                        active=dict(group='actual_victim_damage_group',slot=slot,facing=facing,Size=factor,control=control)
                        cpu=x.fixture(action,facing,factor)
                        for _ in range(row['markers']['HIT_ON']):x.advance(cpu,callbacks=False)
                        fitted=[point(x,cpu,slot,row['markers']['HIT_ON'],s,clouds[s['joint']-4])for s in proof['new_hand_contacts'][slot]]
                        record=victim_case(x,cpu,[r[0]for r in fitted],[r[1]for r in fitted],control,stock_attrs)
                        result['victim_rows'].append(dict(**active,**record));save()
        if (len(result['contact_rows']),len(result['victim_rows']))!=(144,78)or C.inventory(ROOT/'extra_characters/Rodman')!=before:
            raise ValueError('All144 actual hand/Size and78 victim/group controls/current63 exact required')
        result.update(pass_all=True,complete_native_gate=True,physical_victim_contact_complete=True,source_sha256=C.SOURCE,
                      source_export_sha256=a.source_export_sha256,actual_playback_RAW=a.playback.read_bytes().decode(),actual_playback_sha256=a.playback_sha256,
                      helper_sha256=C.sha(__file__),model_sha256=C.sha(exported/'character.bin'),stock0_victim_attributes_sha256=C.digest(stock_attrs),
                      boundaries=['Prospective actual own engine body/input/constructor/finite endpoints plus hand/Size/point/search/rectangle-sweep/damage/stale/group/hitlog/stat proof',
                                  'Decoded actual source-native hand matrices/cache and stock0 one-unit hurtbox are supplied; coincident pair/sweep endpoints are declared controlled inputs',
                                  'No native input, point, collision, owner, search, damage, stat or group function is trapped; FTParts/cache/fresh-stale/verified original AV devices are declared services',
                                  'No new compiled69 File19/resource loader/heap/boot/GPU/knockback/manual gameplay acceptance'],live_gameplay_verified=False)
        save();print(json.dumps(dict(pass_all=True,hand_Size=144,victims=78)))
    except BaseException:
        result.update(exception=traceback.format_exc(),active_case=active,error_context=None if cpu is None else fault_context(cpu,'Rodman tilt contact/victim failure'))
        save();(out/'exception.txt').write_text(result['exception'],encoding='utf-8',newline='\n');raise


if __name__=='__main__':main()
