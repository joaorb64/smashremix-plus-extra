"""Read the actual qualified blue MK4 fighter's seven ground routes and native speeds.

No source or package is written. Status/resource loading, terrain after the
flat-plane position stores and audiovisual output are explicit boundaries.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT/'tests'), str(ROOT/'scripts/ssb64_model')]
from tests import test_subzero_ice as ice
from tests import test_subzero_special_runtime as native
from tests import test_subzero_dash_runtime as dash
from tests.blitz_mips import signed, STOP, word_float
from scripts.subzero.native_specials import local, multiply
from SSB import N64, SSBtbl
import model_files as MF
import figatree as FT

PACKAGE = ROOT/'extra_characters/SubZero'
SLOTS = dict(WALK_SLOW=0xB, WALK_MEDIUM=0xC, WALK_FAST=0xD,
             DASH=0xF, RUN=0x10, RUN_BRAKE=0x11, TURN=0x12)
O, FP, TOP, ATTR = native.O, native.FP, native.TOP, native.ATTR


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class MotionRom(dash.DashRom):
    @staticmethod
    def offset(address):
        # Exact resident Add/Diff Vec3 text; native flat-plane movement calls
        # this resident region, rather than the battle overlay numeric alias.
        if 0x80018FBC <= address < 0x80019070:
            return address-0x7FFFF400
        return dash.DashRom.offset(address)


def probe(capture, output):
    if os.getenv('BLITZ_HEAVY_LOCK_HELD') != '1':
        raise RuntimeError('Run under the coordinator existing heavy lease')
    if output.exists():
        raise FileExistsError('Keep earlier reference attempts')
    output.mkdir(parents=True)
    result = dict(pass_all=False, routes={}, native_speed_rows=[], walk_phase_rows=[], turn_rows=[])
    def save():
        (output/'reference.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    try:
        build = json.loads((capture/'build.json').read_text(encoding='utf-8-sig'))
        rom_path, symbols = Path(build['captured_rom']), Path(build['symbols'])
        if rom_path.parent.resolve() != capture or symbols.parent.resolve() != capture:
            raise ValueError('Use one immutable own capture')
        if sha(rom_path) != build['rom_sha256'].lower() or sha(symbols) != build['symbols_sha256'].lower():
            raise ValueError('Captured identity changed')
        manifest = json.loads((PACKAGE/'export-manifest.json').read_text(encoding='utf-8'))
        names = set(manifest['files']) | {'export-manifest.json'}
        baseline = {name: sha(PACKAGE/name) for name in names}
        if len(baseline) != 64 or len(manifest['animations']) != 36 or not manifest.get('own_dash'):
            raise ValueError('Start from the accepted64file/36clip blue MK4 dash package')
        if any(sha(capture/'source-inputs'/name) != value for name, value in baseline.items()):
            raise ValueError('Current matched inputs differ from their own capture')
        ice.ROM, ice.SYMBOLS = str(rom_path), str(symbols)
        dash.SubZeroDashCompiledTests.setUpClass()
        case = dash.SubZeroDashCompiledTests(); case.rom = MotionRom(rom_path)
        rom, labels, profile = case.rom, case.labels, case.profile
        table = SSBtbl.fromROM(N64(rom.data))
        fighter = MF.load(PACKAGE/'main.bin', PACKAGE/'character.bin',
            main_int_head=profile['donor']['main']['table_head'],
            main_ext_head=profile['donor']['main']['resource_head'],
            char_int_head=profile['donor']['character']['table_head'])
        main_id = rom.word(labels['Character.SUBZERO_character_struct']+4)
        moves = bytes(table[main_id].extract('data'))
        result.update(schema='subzero-mk4-ground-motion-reference-v1', capture=str(capture),
            rom_sha256=sha(rom_path), symbols_sha256=sha(symbols), canonical64_files=baseline,
            source_sha256=sha(PACKAGE/'subzero.blend'), profile_sha256=sha(PACKAGE/'profile.json'),
            model_sha256=sha(PACKAGE/'character.bin'), owned_idle_sha256=sha(PACKAGE/'animations/IDLE.bin'),
            mainmotion_file_id=main_id, no_source_saved=True, no_physics_or_callbacks_changed=True)
        (output/'original-mainmotion.bin').write_bytes(moves)
        attrs = case.main[case.attrs:case.attrs+840]
        import struct
        result['actual_attribute_floats'] = {hex(off): struct.unpack_from('>f', attrs, off)[0]
                                            for off in range(0, 0x84, 4)}
        for slot, action in SLOTS.items():
            record = 0x80128DD8+action*20
            index = rom.word(record) >> 22
            pointer = labels['Character.SUBZERO_param_array']+index*12
            file_id, command, flags = [rom.word(pointer+i*4) for i in range(3)]
            resource = table[file_id]; binary = bytes(resource.extract('data'))
            decoded = FT.load(fighter, binary, resource.tbl, flags)
            pointers, unused = FT.pointer_array(binary, resource.tbl)
            if decoded['note']:
                raise ValueError('Actual ordinary route mismatch: '+slot+': '+decoded['note'])
            (output/(slot+'.bin')).write_bytes(binary)
            row = dict(action=action, index=index, file_id=file_id, command=command,
                flags=flags, callbacks=[rom.word(record+i*4) for i in range(1, 5)],
                duration_ticks=decoded['frames']-1, loop=decoded['loop'], pointer_count=len(pointers),
                native_joint_order=FT.joint_order(fighter, flags), bytes=len(binary),
                sha256=hashlib.sha256(binary).hexdigest(),
                command_preview_hex=moves[command:min(len(moves), command+64)].hex()
                    if command < len(moves) else None)
            result['routes'][slot] = row
            save()
        worlds = []
        for joint in profile['joints']:
            b=joint['bind_local']; matrix=local((*b['rotation_radians'], *b['translation'], *b['scale']))
            worlds.append(matrix if joint['parent'] is None else multiply(worlds[joint['parent']],matrix))
        result['actual_rest_joint_heads_native'] = {j['name']: [worlds[i][a][3] for a in range(3)]
                                                  for i,j in enumerate(profile['joints'])}
        # Derive this exact profile's anatomical lengths before choosing
        # stride/plant windows. No other fighter's leg or cadence is assumed.
        result['actual_leg_segment_lengths_native'] = {}
        for side in 'LR':
            heads = [result['actual_rest_joint_heads_native'][name+'.'+side] for name in ('thigh','shin','foot')]
            result['actual_leg_segment_lengths_native'][side] = [math.dist(a,b) for a,b in zip(heads,heads[1:])]
        def fixture(action, facing=1):
            c = case.fixture(facing, 1.); c.rom=rom
            c.actual_top_scale = case.actor_size(c, 1.)
            c.write(FP+0x24,action)
            c.float_at(FP+0xF8,0.);c.float_at(FP+0xFC,1.);c.write(FP+0x9E0,0x800D8B94)
            c.float_at(TOP+0x34,facing*math.pi/2)
            c.status_requests=[]
            def status(cpu):
                c.status_requests.append(dict(actor=cpu.r[4],action=cpu.r[5],
                    start=word_float(cpu.r[6]),rate=word_float(cpu.r[7]),preserve=cpu.read(cpu.r[29]+0x10)))
                cpu.write(FP+0x24,cpu.r[5]);cpu.write(O+0x78,cpu.r[6])
            c.traps[0x800E6F24]=status
            # Animation/resource load/play is separately inventoried above;
            # no prospective source animation is installed by this reference.
            c.traps[0x800E0830]=lambda cpu:None
            return c
        for facing in (-1,1):
            for action, stick in ((0xB,10),(0xC,40),(0xD,70),(0x10,80),(0xF,80),(0x11,0)):
                c=fixture(action,facing);c.write(FP+0x1C2,stick*facing,1)
                if action == 0x10:c.run(0x8013EEE8,a0=O)
                elif action == 0xF:c.r[5]=1;c.run(0x8013ED00,a0=O)
                else:c.float_at(FP+0x60,75. if action==0x11 else 0.)
                callback=result['routes'][next(s for s,a in SLOTS.items()if a==action)]['callbacks'][2]
                trace=[]
                for tick in range(21):
                    result['active'] = dict(phase='native-speed',action=action,facing=facing,frame=tick,callback=hex(callback));save()
                    c.float_at(O+0x78,tick)
                    if callback:c.run(callback,a0=O)
                    trace.append(dict(frame=tick,ground_speed=c.float_at(FP+0x60),
                        air_velocity_x=c.float_at(FP+0x48)))
                result['native_speed_rows'].append(dict(action=action,stick=stick,facing=facing,
                    actual_top_scale=list(c.actual_top_scale),status_requests=c.status_requests,frames=trace));save()
            for old in (0xB,0xC,0xD):
                for new,stick in ((0xB,10),(0xC,40),(0xD,70)):
                    for fraction in (0.,.25,.5,.75):
                        c=fixture(old,facing);lengths={}
                        for state in (0xB,0xC,0xD):
                            c.r[5]=state;c.run(0x8013E2E0,a0=FP);lengths[state]=word_float(c.f[0])
                        frame=lengths[old]*fraction;c.float_at(O+0x78,frame);c.write(FP+0x1C2,stick*facing,1)
                        c.r[16]=O;c.write(c.r[29]+0x2C,FP);c.write(c.r[29]+0x1C,STOP);changes=[]
                        c.traps[0x8013E580]=lambda cpu:changes.append(word_float(cpu.r[5]))
                        c.run(0x8013E4B0,stop_at=0x8013E538)
                        expected=[]if new==old else [float(int(frame/lengths[old]*lengths[new]))]
                        case.assertEqual(changes,expected)
                        result['walk_phase_rows'].append(dict(old=old,new=new,facing=facing,
                            old_frame=frame,old_length=lengths[old],new_length=lengths[new],native_requests=changes))
            turn=result['routes']['TURN'];command=turn['command']
            c=fixture(0x12,facing);base=0x81200000;c.map(base,moves);c.write(FP+0x86C,base+command)
            c.float_at(FP+0x868,1.);c.float_at(FP+0x60,20.);finishes=[]
            c.traps[0x8013E1C8]=lambda cpu:finishes.append('wait')
            for tick in range(turn['duration_ticks']+1):
                c.float_at(O+0x78,tick if tick<turn['duration_ticks']else 0.)
                c.run(0x800E02A8,a0=O);before=c.read(FP+0x180)
                if tick:c.run(0x8013E690,a0=O)
                result['turn_rows'].append(dict(frame=tick,initial_facing=facing,
                    native_flag_before_update=before,actual_facing=signed(c.read(FP+0x44)),
                    ground_speed=c.float_at(FP+0x60),finish_count=len(finishes)))
        result.pop('active',None)
        result.update(pass_all=True,explicit_boundaries=['status/resource loading','native animation playback not needed for speed measurement',
            'unrelated input interrupt chain before native phase fragment','terrain and GPU output'],
            live_gameplay_verified=False,physics_and_input_unchanged=True)
        save();print(json.dumps(dict(pass_all=True,routes=result['routes'],native_speed_rows=len(result['native_speed_rows']),walk_phase_rows=len(result['walk_phase_rows']))))
    except Exception:
        save();(output/'exception.txt').write_text(traceback.format_exc(),encoding='utf-8');raise


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--capture',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True)
    a=p.parse_args();probe(a.capture.resolve(),a.output_dir.resolve())
