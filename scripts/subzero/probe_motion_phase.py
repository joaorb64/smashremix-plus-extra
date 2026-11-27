"""Actual inherited25-node walk/run playback, clock/rate and real boot beats."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import traceback
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts/ssb64_model')]
from tests import test_subzero_ice as ice
from tests import test_subzero_special_runtime as native
from tests import test_subzero_dash_runtime as dash
from scripts.subzero.probe_motion_reference import MotionRom,sha
from scripts.subzero.native_specials import local
import model_files as MF
import figatree as FT

O,FP,TOP,ATTR=native.O,native.FP,native.TOP,native.ATTR
NODES,AOBJS,SCRIPT=0x81008000,0x81100000,0x81200000
TRS=(0x30,0x34,0x38,0x1C,0x20,0x24,0x40,0x44,0x48)


def turning_points(values,threshold=2.):
    """Directional extrema with a stated native-unit hysteresis, not beat guesses."""
    if not values:return []
    direction=0;anchor=values[0];candidate=anchor;at=0;found=[]
    for i,value in enumerate(values[1:],1):
        if direction==0:
            if abs(value-anchor)>=threshold:direction=1 if value>anchor else -1;candidate=value;at=i
        elif direction*(value-candidate)>=0:candidate=value;at=i
        elif direction*(candidate-value)>=threshold:
            found.append(dict(frame=at,value=candidate,kind='maximum'if direction>0 else'minimum'))
            direction=-direction;candidate=value;at=i
    return found


def probe(capture,reference,output):
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing lease required')
    if output.exists():raise FileExistsError('Keep prior attempts')
    output.mkdir(parents=True);result=dict(pass_all=False,clips={})
    def save():(output/'phase.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    try:
        ref=json.loads((reference/'reference.json').read_text(encoding='utf-8'));build=json.loads((capture/'build.json').read_text(encoding='utf-8-sig'))
        rompath=Path(build['captured_rom']);sympath=Path(build['symbols'])
        if not ref['pass_all']or sha(rompath)!=ref['rom_sha256']or sha(sympath)!=ref['symbols_sha256']:raise ValueError('Own immutable reference identity differs')
        ice.ROM,ice.SYMBOLS=str(rompath),str(sympath)
        dash.SubZeroDashCompiledTests.setUpClass();case=dash.SubZeroDashCompiledTests();case.rom=MotionRom(rompath)
        profile=case.profile;package=case.package
        if any(sha(package/n)!=h for n,h in ref['canonical64_files'].items()):raise ValueError('Own captured source package changed')
        fighter=MF.load(package/'main.bin',package/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head'])
        detail=fighter.details['hi'];model,unused=MF.decode_model(fighter,detail['joints'],detail['mobjs'],[(j.index,j.dl)for j in detail['joints']])
        if len(model.tris)!=741:raise ValueError('Actual selected MK4 blue741tri body required')
        clouds={i:np.asarray(sorted({tuple(c[1])for t in model.tris for c in t.corners if c[0]==i}),float)for i in (19,24)}
        result.update(rom_sha256=sha(rompath),reference_sha256=sha(reference/'reference.json'),
            actual_native_faces=len(model.tris),actual_boot_points={str(i):len(p)for i,p in clouds.items()})
        for slot in ('WALK_SLOW','WALK_MEDIUM','WALK_FAST','RUN'):
            row=ref['routes'][slot];action=row['action'];binary=(reference/(slot+'.bin')).read_bytes();pointers,unused=FT.pointer_array(binary,0)
            if len(pointers)!=25 or row['flags']!=0:raise ValueError('Expected measured ordinary25 original tree')
            c=case.fixture(1,1.);c.rom=case.rom;c.write(FP+0x24,action)
            speedrow=next(r for r in ref['native_speed_rows']if r['action']==action and r['facing']==1)
            c.write(FP+0x1C2,speedrow['stick'],1);c.float_at(TOP+0x34,math.pi/2)
            c.write(FP+0x28,row['index']);c.write(FP+0x198,row['flags']);c.write(FP+0x14C,0)
            c.map(AOBJS,bytes(25*10*0x24));c.map(SCRIPT,binary);c.map(0x80130100,case.rom.block(0x80130100,0x74))
            for i in range(30):c.write(FP+0x8E8+i*4,0)
            c.write(FP+0x8E8,TOP);c.write(TOP+4,O);c.write(TOP+0x6C,0);c.write(TOP+0x74,0xFF7FFFFF);c.float_at(TOP+0x78,1.)
            for i,offset in enumerate(pointers):
                node=NODES+i*0x100;first=AOBJS+i*10*0x24
                c.write(FP+0x8E8+(i+4)*4,node);c.write(node+4,O);c.write(node+0x6C,first)
                c.write(node+0x70,0 if offset is None else SCRIPT+offset);c.write(node+0x74,0xFF7FFFFF if offset is None else 0xFEFFFFFF);c.float_at(node+0x78,1.)
                bind=profile['joints'][i]['bind_local']
                for off,v in zip(TRS,(*bind['rotation_radians'],*bind['translation'],*bind['scale'])):c.float_at(node+off,v)
                for track in range(10):a=first+track*0x24;c.write(a,a+0x24 if track<9 else 0);c.write(a+4,track+1,1)
            c.traps[0x800EB648]=lambda cpu:None # FTParts graphics cache refresh only
            frames=[];result['clips'][slot]=dict(reference=row,representative_stick=speedrow['stick'],frames=frames)
            for tick in range(row['duration_ticks']+1):
                result['active']=dict(slot=slot,tick=tick);save()
                c.run(0x800E07D4,a0=O,limit=120000)
                clock=c.float_at(O+0x78);rate=c.float_at(TOP+0x78)
                case.assertAlmostEqual(clock,float(tick%row['duration_ticks']),delta=1e-5)
                case.assertAlmostEqual(rate,1.,delta=1e-6)
                matrices=[]
                for i,j in enumerate(profile['joints'][:25]):
                    m=np.asarray(local(tuple(c.float_at(NODES+i*0x100+off)for off in TRS)))
                    matrices.append(m if j['parent']is None else matrices[j['parent']]@m)
                boots={}
                for i,points in clouds.items():
                    m=matrices[i];posed=points@m[:3,:3].T+m[:3,3]
                    boots['L'if i==19 else'R']=dict(sole_y_native=float(posed[:,1].min()),
                        forward_head_relative_pelvis_native=float(m[2,3]-matrices[1][2,3]),
                        fore_aft_center_relative_pelvis_native=float(posed[:,2].mean()-matrices[1][2,3]))
                frames.append(dict(frame=tick,actual_native_clock=clock,actual_topn_rate=rate,
                    actual_body_rates=[c.float_at(NODES+i*0x100+0x78)for i in range(25)],boots=boots))
            summary={}
            for side in 'LR':
                values=[f['boots'][side]['fore_aft_center_relative_pelvis_native']for f in frames]
                soles=[f['boots'][side]['sole_y_native']for f in frames]
                summary[side]=dict(forward_center_range_native=[min(values),max(values)],sole_range_native=[min(soles),max(soles)],
                    fore_aft_extrema=turning_points(values),hysteresis_native=2.)
            result['clips'][slot]['inherited_boot_beats']=summary;save()
        result.pop('active',None);result.update(pass_all=True,
            native_functions=['0x800E07D4','0x800E82B8','0x800EC238','gcPlayDObjAnimJoint'],
            explicit_boundaries=['DObj/AObj construction using actual profile and original pointers','FTParts graphics cache refresh','TopN world position not integrated in this relative-boot/clock proof'],
            prospective_motions_installed=False,source_saved=False,source_world_carry_baked=False)
        save();print(json.dumps(dict(pass_all=True,summary={s:r['inherited_boot_beats']for s,r in result['clips'].items()})))
    except Exception:
        save();(output/'exception.txt').write_text(traceback.format_exc(),encoding='utf-8');raise


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--capture',type=Path,required=True);p.add_argument('--reference-dir',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True)
    a=p.parse_args();probe(a.capture.resolve(),a.reference_dir.resolve(),a.output_dir.resolve())
