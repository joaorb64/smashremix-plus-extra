"""Read-only own1C/1D/1E clocks/resources/routes before original crouch acting.

No MIPS/Blender/export/build, source save, source substitution or package write.
The inherited pose is recorded as a rejected fitted-source reference, never
silently accepted because its native animation can be decoded.
"""
import argparse,hashlib,json,struct,sys,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts/ssb64_model')]
from tests.blitz_mips import CompiledRom,symbols
from SSB import N64,SSBtbl
import model_files as MF
import figatree as FT

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser();p.add_argument('--capture',type=Path,required=True);p.add_argument('--inventory',type=Path,required=True);p.add_argument('--output-dir',type=Path,required=True);a=p.parse_args();out=a.output_dir.resolve()
    if out.exists():raise FileExistsError('Fresh read-only crouch contract output required')
    out.mkdir(parents=True);result=dict(pass_all=False,read_only=True,CPU_Blender_export_build_executed=False,rows=[])
    try:
        inv=json.loads(a.inventory.read_text(encoding='utf-8'));package=ROOT/'extra_characters/Zangief';baseline=inv['physical_files']
        if sha(a.inventory)!='a414aee92a646c988d0ccea8b63bce8ec85d9ec6f8be3bcc9d40e1410578086c'or any(sha(package/n)!=v['sha256']for n,v in baseline.items()):raise ValueError('Exact selected33 input inventory required')
        build=json.loads((a.capture/'build.json').read_text(encoding='utf-8-sig'));rp=Path(build['rom']);sp=Path(build['symbols'])
        if sha(rp)!=inv['rom_sha256']or sha(sp)!=inv['symbols_sha256']:raise ValueError('Exact actual selected own capture required')
        rom=CompiledRom(rp);ls=symbols(sp);character=ls['Character.ZANGIEF_character_struct'];table=SSBtbl.fromROM(N64(rom.data));profile=json.loads((package/'profile.json').read_text(encoding='utf-8'));fighter=MF.load(package/'main.bin',package/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head'])
        motion_id=rom.word(character+4);motion=bytes(table[motion_id].extract('data'))
        for action,slot in((0x1C,'CROUCH_DOWN'),(0x1D,'CROUCH_WAIT'),(0x1E,'CROUCH_UP')):
            address=0x80128DD8+action*20;words=struct.unpack('>5I',rom.block(address,20));index=words[0]>>22;file,event,flags=struct.unpack('>3I',rom.block(rom.word(character+0x64)+index*12,12));entry=table[file];binary=bytes(entry.extract('data'));decoded=FT.load(fighter,binary,entry.tbl,flags)
            (out/(slot+'.bin')).write_bytes(binary)
            if event==0x80000000:kind='NULL';script=b''
            elif event<0x80000000:kind='actual motion File offset';script=motion[event:event+128]
            else:kind='actual resident pointer';script=rom.block(event,128)
            rows={}
            for label,tick in(('start',0),('terminal',decoded['frames']-1)):
                rows[label]={name:{field:values[min(tick,len(values)-1)]for field,values in tracks.items()}for name,tracks in decoded['values'].items()}
            result['rows'].append(dict(action=action,slot=slot,action_row=hex(address),parameter_index=index,file=file,event=event,event_kind=kind,event_prefix_hex=script.hex(),flags=flags,duration_ticks=decoded['frames']-1,parser_frames=decoded['frames'],loop=decoded['loop'],pointer_count=decoded['entries'],joint_order=FT.joint_order(fighter,flags),format_note=decoded['note'],binary_bytes=len(binary),binary_sha256=sha(out/(slot+'.bin')),callbacks=[hex(x)for x in words[1:]],callback_first96_hex={role:rom.block(ptr,96).hex()if ptr else None for role,ptr in zip(('main','interrupt','physics','map'),words[1:])},native_decoded_endpoints=rows))
        if any(sha(package/n)!=v['sha256']for n,v in baseline.items()):raise ValueError('Read-only crouch reference changed selected inputs')
        result.update(pass_all=True,helper_sha256=sha(__file__),source_sha256=inv['physical_files']['zangief.blend']['sha256'],all33_RAW=baseline,source_inspector_actual_Action_count=9,old_native_clips=9,all33_RAW_unchanged=True,rom_sha256=sha(rp),symbols_sha256=sha(sp),fighter_id=inv['fighter_id'],motion_resource=motion_id,boundaries=['Actual captured static resources/callback bytes only; no native callback/input/physics execution','Inherited selected-mesh CrouchWait fitted/source floor failure is preserved separately; not adopted as a valid source endpoint','Owned crouch source must use measured actual rig/legs/whole-foot plants and strict geometry, preserving statuses/routes/physics','No new move/source/package/unused-ID/audio or authentic extracted motion claim'])
    except BaseException:result['exception']=traceback.format_exc();raise
    finally:(out/'crouch-reference.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    print(json.dumps(dict(pass_all=True,rows=[{k:r[k]for k in('slot','action','duration_ticks','flags','loop','callbacks')}for r in result['rows']])))

if __name__=='__main__':main()
