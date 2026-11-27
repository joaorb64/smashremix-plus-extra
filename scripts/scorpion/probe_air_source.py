"""Read-only current41-clip source and actual native turn/jump/fall/landing contracts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import sys
import bpy
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model')]
from SSB import N64,SSBtbl
import model_files as MF
import figatree as FT
import shieldpose as SP
from scripts.scorpion.verify_specials import verify
from scripts.scorpion.source_contract import PACKAGE,sha,scene_fingerprint,action_fingerprint
from scripts.scorpion.dash_layout import native_clip
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action

ROUTES={0x13:'RUN_TURN',0x14:'JUMP_SQUAT',0x15:'SHIELD_JUMP_SQUAT',0x16:'JUMP_F',0x17:'JUMP_B',0x18:'AIR_JUMP_F',0x19:'AIR_JUMP_B',0x1A:'FALL_START',0x1B:'FALL_LOOP',0x1F:'LANDING_LIGHT',0x20:'LANDING_HEAVY'}


def root_program(data,start,limit):
    """Bound actual command bytes through first real END/LOOP, not next-pointer guess.

    This diagnostic never rewrites a program. TRAI and a loop targeting bytes
    outside the traced root span are explicitly non-self-contained candidates.
    Native parse/physics will still be a later independent captured boundary.
    """
    ptr=start;commands=[];self_contained=True
    for unused in range(2048):
        begin=ptr
        if ptr+2>limit:raise ValueError('Native root has no real END/LOOP before conservative source span')
        word=struct.unpack_from('>H',data,ptr)[0];ptr+=2;op=word>>11;flags=word>>1&1023;toggle=word&1;duration=None
        if op>14:raise ValueError('Unknown native root opcode: '+str((hex(begin),op)))
        if op in(1,2,3,4,5,6,7,8,9,10,11,14)and toggle:
            if ptr+2>limit:raise ValueError('Truncated native root duration')
            duration=struct.unpack_from('>H',data,ptr)[0];ptr+=2
        if op in(2,3,4,5,6,7,8,9,10):ptr+=flags.bit_count()*(4 if op in(4,5)else 2)
        elif op==12:ptr+=4;self_contained=False
        elif op==13:
            if ptr+2>limit:raise ValueError('Truncated native root loop')
            displacement=struct.unpack_from('>h',data,ptr)[0];target=ptr+int(displacement/2)*2;ptr+=2
            if not start<=target<ptr:self_contained=False
        if ptr>limit:raise ValueError('Native root values exceed conservative source span')
        row=dict(offset=begin-start,opcode=op,track_flags=flags,duration=duration,bytes=ptr-begin)
        if op==13:row.update(relative_bytes=displacement,target_offset=target-start)
        commands.append(row)
        if op in(0,13):return dict(executed_start=start,executed_end=ptr,executed_bytes=ptr-start,commands=commands,self_contained=self_contained,terminated_by='END'if op==0 else'LOOP')
    raise ValueError('Native root command trace exceeded bounded2048commands')


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use parent existing lease')
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);args=p.parse_args(sys.argv[sys.argv.index('--')+1:]);folder=args.output_dir.resolve()
    if folder.exists():raise FileExistsError('Preserve prior preflight evidence')
    manifest=verify(PACKAGE);snapshot={p.relative_to(PACKAGE).as_posix():sha(p)for p in PACKAGE.rglob('*')if p.is_file()};source=PACKAGE/'scorpion.blend'
    if len(snapshot)!=149 or len(manifest['animations'])!=41 or not manifest.get('own_major_motions'):raise ValueError('Requires accepted149-file/41clip ground-motion baseline')
    build=json.loads((args.capture/'build.json').read_text(encoding='utf-8'));rom=Path(build['rom']);symbols=Path(build['symbols'])
    if rom.resolve().parent!=args.capture.resolve()or symbols.resolve().parent!=args.capture.resolve()or sha(rom)!=build['rom_sha256']or sha(symbols)!=build['symbols_sha256']or snapshot['source-manifest.json']!=build['source_manifest_sha256']:raise ValueError('Explicit qualified current ROM/source identity differs')
    raw_inputs=json.loads((args.capture/'source-inputs.json').read_text(encoding='utf-8'))
    if snapshot!=raw_inputs:raise ValueError('Qualified raw149 captured inputs differ from canonical')
    rom_data=rom.read_bytes();table=SSBtbl.fromROM(N64(rom_data));labels={line.split()[1]:int(line.split()[0],16)for line in symbols.read_text().splitlines()if len(line.split())==2}
    def word(address):return struct.unpack_from('>I',rom_data,0x2C00000+address-0x80400000 if address>=0x80400000 else address-0x80084800)[0]
    own=labels['Character.SCORPION_character_struct'];params=word(own+0x64);mainmotion=word(own+4);motion=bytes(table[mainmotion].extract('data'));profile=load_profile(PACKAGE/'profile.json');fighter=MF.load(PACKAGE/'main.bin',PACKAGE/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head'])
    desc=fighter.details['hi'];geometry,unused=MF.decode_model(fighter,desc['joints'],desc['mobjs'],[(j.index,j.dl)for j in desc['joints']])
    if len(geometry.tris)!=741:raise ValueError('Actual selected native741-face body differs')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];before=scene_fingerprint();actions={a.name:action_fingerprint(a)for a in bpy.data.actions};bindings=json.loads((PACKAGE/'animation_sources.json').read_text())['bindings'];root=bytes.fromhex(json.loads((PACKAGE/'dash-source.json').read_text())['root_script_hex']);old_native={}
    if len(actions)!=42 or len(bindings)!=41:raise ValueError('All42 source Actions/41 native bindings required')
    for slot,binding in bindings.items():
        data,unused=export_action(profile,rig,bpy.data.actions[binding['action']],loop=binding['loop']);data=native_clip(data,root)if slot=='DASH_ATTACK'else data
        if data!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Current accepted source/native differs: '+slot)
        old_native[slot]=hashlib.sha256(data).hexdigest()
    folder.mkdir(parents=True);rows=[]
    try:
        for action,slot in ROUTES.items():
            record=[word(0x80128DD8+action*20+i*4)for i in range(5)];index=record[0]>>22;row=dict(slot=slot,action=action,motion_index=index,callbacks=record[1:]);rows.append(row)
            if index>=0x3FE:row['native_parameter_sentinel']=hex(index);continue
            file,command,flags=[word(params+index*12+i*4)for i in range(3)];resource=table[file];binary=bytes(resource.extract('data'));decoded=FT.load(fighter,binary,resource.tbl,flags);array,unused=FT.pointer_array(binary,resource.tbl);order=FT.joint_order(fighter,flags);own_order=FT.joint_order(fighter,flags|1)
            row.update(file_id=file,moveset=command,native_flags=flags,proposed_own_flags=flags|1,resource_sha256=hashlib.sha256(binary).hexdigest(),resource_bytes=len(binary),native_frames=decoded['frames'],duration_ticks=decoded['frames']-1,loop=decoded['loop'],tree_order=order,own_tree_order=own_order,pointer_count=len(array),decode_note=decoded['note'],actual_hidden_tree=SP.guard_tree(fighter,flags&FT.HIDDEN_MASK),native_move_event_prefix=motion[command:command+32].hex()if command<len(motion)else None)
            (folder/(slot.lower()+'-original.bin')).write_bytes(binary)
            if own_order!=order:raise ValueError('Owned low1 changes actual hidden tree: '+slot)
            if order and order[0]in(1,2,3):
                name={1:'TransN',2:'XRotN',3:'YRotN'}[order[0]];start=array[0]
                if start is None:row['hidden_root']=dict(name=name,script_is_null=True);continue
                greater=[p for p in array if p is not None and p>start];end=min(greater)if greater else len(binary);span=binary[start:end];trace=root_program(binary,start,end);program=binary[start:trace['executed_end']]
                original,end_frame=FT.simulate16(binary,start,decoded['frames']+1);copy_values,copy_end=FT.simulate16(program,0,decoded['frames']+1)
                if trace['self_contained']and(original!=copy_values or end_frame!=copy_end):raise ValueError('Raw executed root copy changes semantic values/clocks: '+slot)
                (folder/(slot.lower()+'-root-span.bin')).write_bytes(span);(folder/(slot.lower()+'-root-program.bin')).write_bytes(program)
                row['hidden_root']=dict(name=name,engine_joint=order[0],script_is_null=False,conservative_source_range=[start,end],root_script_is_last=not bool(greater),conservative_bytes=len(span),conservative_sha256=hashlib.sha256(span).hexdigest(),executed_program_sha256=hashlib.sha256(program).hexdigest(),trace=trace,copy_values_and_clock_exact=original==copy_values and end_frame==copy_end,first_end_or_loop_tick=end_frame,keys=decoded['keys'].get(name),values=decoded['values'].get(name),detached_from_body_after_native_loading=name=='TransN',source_body_must_not_bake_hidden_transform=True)
        result=dict(pass_all=True,canonical_package_sha256=snapshot,source_sha256=sha(source),preserved_assets=before,all42_action_fingerprints=actions,all41_native_clip_hashes=old_native,capture_rom_sha256=sha(rom),capture_symbols_sha256=sha(symbols),actual_native_body_faces=741,inherited_mainmotion_file_id=mainmotion,inherited_mainmotion_sha256=hashlib.sha256(motion).hexdigest(),routes=rows,actual_source_game_motion_in_selected_obj=False,source_saved=False,animation_physics_inputs_unchanged=True,root_copy_native_parser_and_physics_capture_pending=True,source_visual_review_pending=True,live_gameplay_verified=False)
    except Exception:
        (folder/'probe-failed.json').write_text(json.dumps(dict(pass_all=False,routes=rows),indent=2)+'\n',encoding='utf-8');raise
    if scene_fingerprint()!=before or any(action_fingerprint(bpy.data.actions[n])!=h for n,h in actions.items())or any(sha(PACKAGE/n)!=h for n,h in snapshot.items()):raise ValueError('Read-only native/source preflight modified baseline')
    (folder/'probe.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(pass_all=True,old_files=149,old_actions=42,old_clips=41,routes=len(rows),hidden_roots=[r['slot']for r in rows if 'hidden_root'in r],source_saved=False)))


if __name__=='__main__':main()
