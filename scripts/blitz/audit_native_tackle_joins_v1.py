"""Cached native ground joins and rejected V1 active-quarter geometry audit.

No CPU, Blender, fresh model decode, rendering or source/packet change. Native
world deltas use actual TopN translation and the measured unchanged root linear
basis. Stale Parts translation is reported rather than presented as current.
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
from scripts.blitz.audit_movement_boundaries_v1 import rotation,pose
from scripts.blitz_humanoid.animation import decode_tracks


def need(ok,message):
    if not ok:raise ValueError(message)


def sha(raw):return hashlib.sha256(raw).hexdigest()


def values(words):return np.asarray(words,dtype='>u4').view('>f4').astype(float)


def local(v):
    m=np.eye(4);m[:3,:3]=rotation(*v[:3])*v[6:];m[:3,3]=v[3:6];return m


def main():
    p=argparse.ArgumentParser(description=__doc__,allow_abbrev=False)
    for n in ('lifecycle','capture','samples','rejected-study','output'):p.add_argument('--'+n,type=Path,required=True)
    a=p.parse_args();out=a.output.absolute()
    need(not out.exists(),'Fresh audit output required')
    protected={}
    def read(path):
        raw=path.read_bytes();protected[str(path.absolute())]=sha(raw);return raw
    raw=read(a.lifecycle);need(sha(raw)=='71e42f32369cc9113b6455eee84e76c976dfab947223d2797cb786f96d5c2bda',
                             'Exact actual GC lifecycle required')
    native=json.loads(raw);need(native['passed'] is True and native['native_GC_returned_calls']==118,
                              'Completed real native lifecycle required')
    sraw=read(a.samples);need(sha(sraw)=='32b26c20987ada3cd1a3cc1f871ea47b3b178dc5c096a3e19c16158a1d53e64a',
                            'Exact matched source26/packed geometry required')
    data=json.loads(sraw);profile=data['profile'];joints=profile['joints']
    source_profile=json.loads(read(a.capture/'inputs/profile.json'))
    need(profile==source_profile and len(joints)==26,'Exact actual26 profile required')
    build=json.loads(read(a.capture/'build.json'))
    need(native['ROM_sha256']==build['rom_sha256']=='043b6562f562003d4d4e001028181feb6e53aab2578bef34a343a1f6f4e7ad62',
         'Matching actual compiled source capture required')
    geometry=[]
    for ti,tr in enumerate(data['geometry']):
        if tr.get('role'):continue
        geometry.append((ti,tr['joint'],np.column_stack([tr['native_vertices'],np.ones(3)])))
    need(geometry and all(joints[j]['setup'] for _,j,_ in geometry),'Actual setup rigid geometry required')
    boot_ids={j['index'] for j in joints if j['name'] in ('ankle.L','foot.L','ankle.R','foot.R')}

    def native_pose(state):
        rows={r['index']:r for r in state['joints']};worlds=[];linears=[]
        for j in joints:
            r=rows[j['index']]
            if 'TRS_words' not in r:
                need(not j['setup'],'Actual required native pose missing')
                b=j['bind_local'];v=np.array([*b['rotation_radians'],*b['translation'],*b['scale']],float)
            else:v=values(r['TRS_words'])
            m=local(v);parent=j['parent'];worlds.append(m if parent is None else worlds[parent]@m)
        root=rows[0];cache=np.frombuffer(bytes.fromhex(root['Parts_RAW']),dtype='>f4',offset=0x50).reshape(4,4).astype(float)
        basis=cache[:3,:3].T@np.linalg.inv(worlds[0][:3,:3])
        top=values(state['TopN_TRS_words']);frame=np.eye(4);frame[:3,:3]=basis;frame[:3,3]=top[3:6]
        need(np.max(np.abs(basis.T@basis-np.eye(3)*top[6]**2))<1e-6
             and np.max(np.abs(top[6:]-top[6]))==0,'Actual uniform orthogonal native root basis required')
        expected_root=frame@worlds[0]
        debt=cache[3,:3]-expected_root[:3,3]
        need(abs(debt[1])<.001 and abs(debt[2])<.001,'Unexpected vertical/side common-prefix offset')
        return np.asarray(worlds),frame,dict(native_TopN_TRS=top.tolist(),
            cached_root_origin=cache[3,:3].tolist(),current_root_origin_reconstructed=expected_root[:3,3].tolist(),
            cached_origin_minus_current=debt.tolist(),linear_basis=basis.tolist(),
            translation_cache_used_as_current=False)

    def surface(worlds,frame):
        points=[];boots=[];provenance=[]
        for ti,j,v in geometry:
            p=(v@worlds[j].T@frame.T)[:,:3];points.extend(p)
            provenance.extend((ti,j,k) for k in range(3))
            if j in boot_ids:boots.extend(p)
        return np.array(points),np.array(boots),provenance

    def hurt(state,worlds,frame):
        raw=bytes.fromhex(state['hurt_collision_RAW']);result=[]
        rows={r['game']:r for r in state['joints']}
        for i in range(11):
            status,game,node,placement,grabbable=struct.unpack_from('>5I',raw,i*44)
            if not status:continue
            need(game in rows and rows[game]['DObj']==node,'Actual hurt-DObj/body mapping differs')
            index=rows[game]['index'];offset=np.array(struct.unpack_from('>3f',raw,i*44+0x14));size=np.array(struct.unpack_from('>3f',raw,i*44+0x20))
            corners=np.array([[*(offset+size*np.array(sign)),1.] for sign in
                ((x,y,z) for x in (-1,1) for y in (-1,1) for z in (-1,1))])
            p=(corners@worlds[index].T@frame.T)[:,:3]
            result.append(dict(index=i,game=game,joint_index=index,status=status,placement=placement,
                grabbable=grabbable,offset=offset.tolist(),extent=size.tolist(),corners=p.tolist(),
                minimum_Y=float(p[:,1].min()),maximum_Y=float(p[:,1].max())))
        return result

    def compare(before,after):
        w,f,meta=native_pose(before);x,g,meta2=native_pose(after)
        p,boots,prov=surface(w,f);q,boots2,_=surface(x,g);dist=np.linalg.norm(q-p,axis=1);k=int(dist.argmax())
        h=hurt(before,w,f);h2=hurt(after,x,g);need([r['index'] for r in h]==[r['index'] for r in h2],'Hurt domain changed')
        hd=[dict(index=a_['index'],game=a_['game'],maximum_corner_delta=float(np.linalg.norm(np.array(b_['corners'])-a_['corners'],axis=1).max())) for a_,b_ in zip(h,h2)]
        return dict(before_clock=before['clock'],after_clock=after['clock'],before_status=before['status'],after_status=after['status'],
            native_root_delta=(values(after['TopN_TRS_words'])[3:6]-values(before['TopN_TRS_words'])[3:6]).tolist(),
            body_packed_vertex_maximum_world_delta=float(dist[k]),worst=dict(triangle=prov[k][0],joint=joints[prov[k][1]]['name'],corner=prov[k][2],
                before=p[k].tolist(),after=q[k].tolist(),vector=(q[k]-p[k]).tolist()),
            lowest_boot_world_Y_before=float(boots[:,1].min()),lowest_boot_world_Y_after=float(boots2[:,1].min()),
            lowest_hurt_world_Y_before=min(r['minimum_Y'] for r in h),lowest_hurt_world_Y_after=min(r['minimum_Y'] for r in h2),
            hurt_boxes_before=h,hurt_boxes_after=h2,hurt_corner_deltas=hd,
            basis_and_cache_before=meta,basis_and_cache_after=meta2,
            space='CPU FK from actual native localTRS + measured native root linear basis + actual currentTopN translation; not GPU')

    exit_=native['native_exit_tick'];last=native['frames'][exit_]['before'];wait=native['frames'][exit_]['after']
    joins=dict(ground_entry=compare(native['initializer']['before'],native['initializer']['after']),
               last_visible_E6_to_Wait=compare(last,wait))
    negative=json.loads(read(a.rejected_study/'movement-study.json'))
    study=json.loads(read(a.rejected_study/'study/study.json'))
    need(negative['passed'] is False and all(negative['protections'].values()) and
         study['error']['message']=='Active native tackle quarter values changed' and
         study['original_assets_sha256']=='96f0c716f89a0290b0e184175d9d4daab41b37ac00b6783f09b66f775c04238b',
         'Preserved original V1 chart negative and unchanged geometry required')
    active={}
    for slot in ('DSP_GROUND','DSP_AIR'):
        old_raw=read(a.rejected_study/f'study/baseline-export/animations/{slot}.bin')
        new_raw=read(a.rejected_study/f'study/candidate-export/animations/{slot}.bin')
        current=read(a.capture/f'inputs/animations/{slot}.bin')
        need(old_raw==current,'The successful original tackle packet changed')
        old,new=decode_tracks(old_raw,26),decode_tracks(new_raw,26);rows=[];maximum=-1.;worst=None
        for n in range(36,101):
            t=n/4;w,_=pose(old,joints,t);x,_=pose(new,joints,t);maxerr=0.;info=None
            for ti,j,v in geometry:
                a_=(v@w[j].T)[:,:3];b_=(v@x[j].T)[:,:3];err=np.linalg.norm(b_-a_,axis=1);k=int(err.argmax())
                if err[k]>maxerr:maxerr=float(err[k]);info=dict(tick=t,triangle=ti,joint=joints[j]['name'],corner=k,
                    old=a_[k].tolist(),new=b_[k].tolist(),vector=(b_[k]-a_[k]).tolist())
            rows.append(dict(tick=t,maximum_packed_vertex_model_delta=maxerr))
            if maxerr>maximum:maximum=maxerr;worst=info
        active[slot]=dict(actual65_quarters=rows,maximum_model_delta=maximum,worst=worst,
            within_requested2_model_unit_diagnostic=maximum<=2.,
            actual_ground_uniform_scale=values(last['TopN_TRS_words'])[6],
            ground_basis_world_magnitude_bound=maximum*values(last['TopN_TRS_words'])[6],
            original_raw_quarter_equality_pass=False,source_active_quarters_preserved=study['active_tackle_source'][slot],
            actual_new_native_playback_proved=False)
    report=dict(schema='blitz-real-native-tackle-joins-and-V1-active-surface-reassessment-v1',passed=True,
        lifecycle_sha256=sha(raw),native_joins=joins,rejectedV1_active_geometry=active,
        original_negative_reclassified_as_pass=False,source_or_packet_or_physics_changed=False,
        limits=['World coordinates are derived CPU geometry, not fresh C9 calls, display publication or GPU.',
            'Parts cached translation is not current at lateE6; its debt is retained explicitly.',
            'Y values are relative to the actual grounded TopN origin; a new map-floor query was not run.',
            'The2-unit active geometry criterion is an explicit requested diagnostic, not a relaxation of the preserved V1 raw-word gate.',
            'Air entry/return are not native-qualified; the old V1 FALL target is obsolete and must not be reused.'],
        inputs=protected,helper_sha256=sha(Path(__file__).read_bytes()))
    need(all(sha(Path(n).read_bytes())==h for n,h in protected.items()),'Cached input changed')
    out.mkdir(parents=True);(out/'analysis.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(passed=True,joins={n:r['body_packed_vertex_maximum_world_delta'] for n,r in joins.items()},
        active_maxima={n:r['maximum_model_delta'] for n,r in active.items()},receipt_sha256=sha((out/'analysis.json').read_bytes()))))


if __name__=='__main__':main()
