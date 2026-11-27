"""Assembled anchor feasibility against immutable native ROM, never an install.

Original29 matrix construction is an explicit boundary derived from its real
decoded source pose. Real classic left10 measured-palm point, auxiliary native matrix/Euler,
victim RotateScale/world-position and owner/cache restoration execute. This
separately assembled helper is not evidence of a full candidate ROM/binding.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import traceback
from types import SimpleNamespace
import numpy as np

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from tests.blitz_mips import CompiledRom,Mips,word_float
from scripts.drmundo.grab_data import PALM_LOCAL_NATIVE
from scripts.drmundo.native_recovery import local,worlds as source_worlds

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def matrix(values):return np.asarray(local(values),float)
def transform(points,world):return np.asarray(points)@world[:3,:3].T+world[:3,3]

CODE=0x80700000
V,VFP,VTOP,CHILD=0x81100000,0x81101000,0x81102000,0x81103000
LEFT,HEAVY,RPARTS=0x81011000,0x81010000,0x81012000
O,FP,TOP,HAND=0x81000000,0x81001000,0x8100B000,0x81011000
RIGHT=0x81011200


class AnchorMips(Mips):
    def ordinary(self,pc):
        word=self.read(pc,instruction=True)
        if word>>26==0 and word&63==27:
            a,b=self.r[word>>21&31],self.r[word>>16&31]
            if not b:raise AssertionError('Native unsigned division by zero')
            self.lo,self.hi=a//b,a%b;self.pc=pc;return
        if word>>26==17 and word>>21&31==16 and word&63 in (5,36):
            self.pc=pc;value=self.f[word>>11&31];self.f[word>>6&31]=value&0x7fffffff if word&63==5 else round(word_float(value))&0xffffffff;return
        super().ordinary(pc)


class AnchorRom(CompiledRom):
    @staticmethod
    def offset(address):
        # Pinned native ovl0 matrix builder and resident ArcTan2/ArcSin called
        # by actual800EDA0C, not broad mutable work-RAM fallback mapping.
        if 0x800C9A38<=address<0x800C9F30:return address-0x80084620
        if 0x80018514<=address<0x800188C0:return address-0x7FFFF400
        return CompiledRom.offset(address)


def assemble(runtime,folder,own):
    text=runtime.read_text();body=text[text.index('scope DrMundoGrabs {'):text.index('// Fourth native hidden flag')]
    names=dict(Grab=0xA6,GrabPull=0xA7,GrabWait=0xA8,ThrowF=0xA9,ThrowB=0xAA,CapturePulled=0xAB,Thrown1=0xB9)
    if set(re.findall(r'Action\.(\w+)',body))-names.keys():raise ValueError('Unspecified native Action constant')
    include=Path(os.path.relpath(ROOT/'smashremix/assembler/N64.inc',folder)).as_posix()
    prelude=f'arch n64.cpu\nendian msb\ninclude "{include}"\nscope Character {{\n scope id {{\n constant DRMUNDO({own})\n }}\n}}\n'
    prelude+='scope Action {\n'+''.join(f' constant {n}({v})\n'for n,v in names.items())+'}\nscope OS {\n macro align(size) {\n while (pc() % {size}) {\n db 0\n }\n }\n}\n'
    source=folder/'anchor-fixture.asm';source.write_text(prelude+f'origin 0\nbase {CODE}\n'+body+'\ndw DrMundoGrabs.anchor_cache,DrMundoGrabs.prepare_anchor_,DrMundoGrabs.victim_physics_\n')
    output=folder/'anchor-fixture.bin';result=subprocess.run([str(ROOT/'smashremix/assembler/bass.exe'),'-o',str(output),str(source)],capture_output=True,text=True,timeout=15)
    (folder/'bass.stdout.log').write_text(result.stdout);(folder/'bass.stderr.log').write_text(result.stderr)
    if result.returncode:raise RuntimeError('Anchor prototype assembly failed')
    data=output.read_bytes();return data,dict(zip(('cache','prepare','physics'),struct.unpack('>3I',data[-12:])))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--capture',type=Path,required=True);p.add_argument('--study-dir',type=Path,required=True);p.add_argument('--runtime',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);p.add_argument('--quick',action='store_true');a=p.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use the existing shared lease')
    folder=a.output_dir.resolve();folder.mkdir(parents=True,exist_ok=True)
    if (folder/'anchor-probe.json').exists():raise FileExistsError('Preserve prior prototype evidence')
    build=json.loads((a.capture/'build.json').read_text());rom_path=a.capture/'DrMundo-bonesaw-dosage.z64';symbols_path=a.capture/'symbols.log'
    if sha(rom_path)!=build['rom_sha256']or sha(symbols_path)!=build['symbols_sha256']:raise ValueError('Immutable own classic capture identity differs')
    from tests.blitz_mips import symbols
    named=symbols(symbols_path);rom=AnchorRom(rom_path);own=rom.fighter_id(named['Character.DRMUNDO_character_struct'])
    profile=json.loads((ROOT/'extra_characters/DrMundo/profile.json').read_text());case=SimpleNamespace(rom=rom,labels=named,own_id=own,profile=profile)
    attr_offset=rom.word(named['Character.DRMUNDO_character_struct']+0x60)
    original_main=(a.capture/'source-inputs/main.bin').read_bytes();actor_attributes=original_main[attr_offset:attr_offset+profile['engine']['attribute_size']]
    if attr_offset!=profile['engine']['attribute_offset']or struct.unpack_from('>I',actor_attributes,0x334)[0]!=29:raise ValueError('Actual classic captor attributes must select genuine29')
    payload,labels=assemble(a.runtime,folder,case.own_id)
    if case.rom.word(0x8001865C)!=0x0C006145 or case.rom.word(0x80018514)!=0x44801000:raise ValueError('Pinned native ArcTan2→ArcTan text differs')
    author=json.loads((a.study_dir/'authoring.json').read_text());proof=json.loads((a.study_dir/'packed-grab-evidence.json').read_text());source=a.study_dir.with_suffix('.blend')
    if sha(source)!=author['candidate_sha256']or not proof['pass_all']:raise ValueError('Selected source/strictproof changed')
    slot=case.labels['Character.on_action_changed.table']+case.own_id*4
    if case.rom.word(slot)!=0:raise ValueError('Existing nonzero DrMundo action hook requires chaining; refuse blind overwrite')
    samples=[('GRAB_PULL',18),('THROW_F',0),('THROW_F',20),('THROW_B',0),('THROW_B',22)]
    rows=[]
    for slot,tick in samples:
        pose=[np.asarray(m,float)for m in source_worlds(case.profile,(a.study_dir/'animations'/f'{slot}.bin').read_bytes(),tick)]
        for facing in (-1,1):
            for size in ((1.,)if a.quick else (.5,1.,2.)):
                for victim_size in ((1.,)if a.quick else (.7,1.3)):
                    c=AnchorMips(case.rom);c.map(O,bytes(0x10000));c.map(CODE,payload);c.write(O+0x84,FP);c.write(O+0x74,TOP);c.write(FP+4,O);c.write(FP+8,case.own_id);c.write(FP+0x8E8,TOP);c.map(0x8100C000,actor_attributes);c.write(FP+0x9C8,0x8100C000);c.map(V,bytes(0x5000));c.map(HEAVY,bytes(0x4000));c.map(0x800466FC,struct.pack('>I',O));c.write(V+4,0);c.write(FP+0x24,0xAA if slot=='THROW_B'else 0xA9 if slot=='THROW_F'else 0xA7);c.write(FP+0x44,facing&0xffffffff)
                    # The older fixture zeroes a mixed global work region.
                    # Actual MatrixToEuler loads its immutable +/-pi/2 literals
                    # from this region, so restore those exact captured8 bytes.
                    if (case.rom.word(0x80130240),case.rom.word(0x80130244))!=(0x3FC90FDB,0xBFC90FDB):raise ValueError('Native MatrixToEuler angle constants differ')
                    c.map(0x80130240,case.rom.block(0x80130240,8))
                    actual=[proof['geometry']['default_actor_size']*size]*3
                    for i,value in enumerate(actual):c.float_at(TOP+0x40+i*4,value)
                    prefix=matrix((0,facing*math.pi/2,0,700,300,20,*actual));hand=prefix@pose[6];right=prefix@pose[12];grip=transform(np.asarray([PALM_LOCAL_NATIVE]),hand)[0];genuine=prefix@pose[25]
                    genuine[:3,:3]/=np.linalg.norm(genuine[:3,:3],axis=0)[None,:]
                    c.write(O,0x3E8);c.write(O+4,V);c.write(V,0x3E8);c.write(V+0x84,VFP);c.write(V+0x74,VTOP);c.write(VFP+4,V);c.write(VFP+8,1)
                    c.write(FP+0x840,V);c.write(VFP+0x844,O);c.write(VFP+0x24,0xB9);c.write(FP+0x910,HAND);c.write(FP+0x928,RIGHT);c.write(FP+0x95C,HEAVY)
                    c.write(HAND+4,O);c.write(HAND+0x84,RPARTS);c.write(RPARTS+5,1,1)
                    c.write(RIGHT+4,O);c.write(RIGHT+0x84,RPARTS+0x400);c.write(RPARTS+0x405,1,1)
                    c.write(VFP+0x8E8,VTOP)
                    for r in range(4):
                        for column in range(4):
                            c.float_at(RPARTS+0x50+(column*4+r)*4,float(hand[r,column]))
                            c.float_at(RPARTS+0x450+(column*4+r)*4,float(right[r,column]))
                    c.write(VTOP+0x10,CHILD);child=np.array((18.,395.,-12.))
                    for i in range(3):c.float_at(CHILD+0x1C+i*4,float(child[i]));c.float_at(VTOP+0x40+i*4,victim_size)
                    nodes=[];native_matrices=[]
                    def matrix_service(cpu):
                        node=cpu.r[5];nodes.append(node)
                        if node==HEAVY:
                            for r in range(4):
                                for col in range(4):cpu.float_at(cpu.r[4]+(col*4+r)*4,float(genuine[r,col]))
                        elif labels['cache']<=node<labels['cache']+0x600:
                            # Execute the actual native auxiliary cached-matrix
                            # and normalization code, not a synthetic result.
                            output_matrix=cpu.r[4];service=cpu.traps.pop(0x800C9A38)
                            try:cpu.run(0x800C9A38)
                            finally:cpu.traps[0x800C9A38]=service
                            native_matrices.append([[cpu.float_at(output_matrix+(col*4+r)*4)for col in range(4)]for r in range(4)])
                        else:raise AssertionError('Unexpected/left-hand matrix request: '+hex(node))
                    c.traps[0x800C9A38]=matrix_service
                    (folder/'progress.json').write_text(json.dumps(dict(slot=slot,frame=tick,facing=facing,actor_size=size,victim_scale=victim_size,phase='native physics'),indent=2)+'\n')
                    try:c.run(labels['physics'],a0=V,limit=30000)
                    except Exception:
                        (folder/'cpu-failure.json').write_text(json.dumps(dict(pc=hex(c.pc),gpr=list(map(hex,c.r)),last_reads=list(map(hex,c.reads[-30:])),matrix_nodes=list(map(hex,nodes))),indent=2)+'\n')
                        raise
                    angles=[c.float_at(VTOP+0x30+i*4)for i in range(3)];location=[c.float_at(VTOP+0x1C+i*4)for i in range(3)]
                    victim_world=matrix((*angles,*location,victim_size,victim_size,victim_size));point=transform(child[None,:],victim_world)[0]
                    error=float(np.linalg.norm(point-grip));upright=float(victim_world[1,1]/victim_size)
                    (folder/'sample-diagnostic.json').write_text(json.dumps(dict(slot=slot,frame=tick,facing=facing,actor_size=size,victim_scale=victim_size,
                        actor_left_world=hand.tolist(),actual_right_world=right.tolist(),unscaled_palm_local=list(PALM_LOCAL_NATIVE),original29_world=genuine.tolist(),aux_cached_world=[[c.float_at(labels['cache']+0xE0+(col*4+r)*4)for col in range(4)]for r in range(4)],
                        actual_aux_native_matrix_results=native_matrices,victim_angles=angles,victim_location=location,victim_scale_fields=[c.float_at(VTOP+0x40+i*4)for i in range(3)],
                        child_native_translation=[c.float_at(CHILD+0x1C+i*4)for i in range(3)],predicted_victim_anchor=point.tolist(),expected_hand_point=grip.tolist(),point_error=error),indent=2)+'\n')
                    if error>.02 or upright<.99999 or c.read(FP+0x95C)!=HEAVY or c.read(labels['cache']+0x170)!=0:raise AssertionError('Native calibrated anchor point/basis/restore failed: '+str((slot,tick,facing,size,victim_size,error,upright,nodes)))
                    if np.linalg.norm(grip-hand[:3,3])<20 or np.linalg.norm(grip-right[:3,3])<20:raise AssertionError('Actual palm-offset/wrong-right negative controls are not distinct')
                    rows.append(dict(slot=slot,frame=tick,facing=facing,actor_optional_size=size,victim_scale=victim_size,native_grip_point_error=error,native_up_axis_y=upright,
                        blind_wrist_up_axis_y=float(hand[1,1]/actual[1]),native_matrix_requests=list(map(hex,nodes)),left10_real_world_palm_point=grip.tolist(),wrong_zero_local_distance=float(np.linalg.norm(grip-hand[:3,3])),wrong_right_origin_distance=float(np.linalg.norm(grip-right[:3,3]))))
    result=dict(schema='drmundo-classic-left-palm-native-anchor-prototype-v1',prototype_not_candidate_rom=True,installed=False,source_sha256=author['candidate_sha256'],runtime_sha256=sha(a.runtime),
        immutable_native_rom_sha256=sha(rom_path),fixture_binary_sha256=sha(folder/'anchor-fixture.bin'),source_helper_sha256=sha(Path(__file__)),
        original29_matrix_construction_boundary=True,actual_captor_attribute_offset=attr_offset,actual_captor_grip_joint=29,auxiliary_native_matrix_Euler_and_victim_physics_executed=True,left10_measured_native_palm_point_executed=True,
        private_cache_bytes=0x600,maximum_native_grip_point_error=max(r['native_grip_point_error']for r in rows),minimum_native_up_axis_y=min(r['native_up_axis_y']for r in rows),
        pass_all=True,rows=rows)
    (folder/'anchor-probe.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({n:v for n,v in result.items()if n!='rows'}))


if __name__=='__main__':
    try:main()
    except Exception:
        # The shared Windows runner can lose a child's console traceback.
        # Persist it beside this attempt without replacing earlier evidence.
        if '--output-dir'in sys.argv:
            failure_folder=Path(sys.argv[sys.argv.index('--output-dir')+1]).resolve();failure_folder.mkdir(parents=True,exist_ok=True)
            (failure_folder/'exception.txt').write_text(traceback.format_exc())
        raise
