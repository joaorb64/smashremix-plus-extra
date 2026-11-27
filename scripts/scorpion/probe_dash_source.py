"""Read-only original TransN/layout and inherited-versus-owned endpoint inventory."""
import argparse
import hashlib
import json
import os
import struct
from pathlib import Path
import sys
import bpy
from mathutils import Matrix,Euler,Vector
import numpy as np

ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'scripts/ssb64_model'),str(ROOT/'.venv/Lib/site-packages')]
import model_files as MF
import figatree as FT
from SSB import N64,SSBtbl
from scripts.scorpion.source_contract import PACKAGE,sha,scene_fingerprint,action_fingerprint
from scripts.scorpion.verify_specials import verify
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.blitz_humanoid.export_animation import export_action


CHANNELS=('rx','ry','rz','tx','ty','tz','sx','sy','sz')


def local(values):return Matrix.LocRotScale(Vector(values[3:6]),Euler(values[:3],'XYZ').to_quaternion(),Vector(values[6:9]))


def main():
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Use shared heavy lease')
    ap=argparse.ArgumentParser();ap.add_argument('--capture',type=Path,required=True);ap.add_argument('--output-dir',type=Path,required=True);args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    out=args.output_dir.resolve()
    if out.exists():raise FileExistsError('Preserve prior probes')
    manifest=verify(PACKAGE);source=PACKAGE/'scorpion.blend';source_hash=sha(source);package_hashes={p.relative_to(PACKAGE).as_posix():sha(p)for p in PACKAGE.rglob('*')if p.is_file()}
    if len(manifest['animations'])!=32:raise ValueError('Exact accepted32clip package required')
    build=json.loads((args.capture/'build.json').read_text(encoding='utf-8-sig'));rom=Path(build['rom']);symbols=Path(build['symbols'])
    if any(p.resolve().parent!=args.capture.resolve()for p in (rom,symbols))or sha(rom)!=build['rom_sha256']or sha(symbols)!=build['symbols_sha256']:raise ValueError('Explicit captured ROM/symbol identity differs')
    profile=json.loads((PACKAGE/'profile.json').read_text());rom_data=rom.read_bytes();table=SSBtbl.fromROM(N64(rom_data));entry=table[0x659];raw=bytes(entry.extract('data'))
    labels={line.split()[1]:int(line.split()[0],16)for line in symbols.read_text().splitlines()if len(line.split())==2}
    def word(address):return struct.unpack_from('>I',rom_data,0x2C00000+address-0x80400000 if address>=0x80400000 else address-0x80084800)[0]
    action=0x80128DD8+0xC0*20;callbacks=[word(action+i*4)for i in range(1,5)];parameter=labels['Character.SCORPION_param_array']+(word(action)>>22)*12
    if callbacks!=[0x800D94C4,0,0x800D8C14,0x800DDF44]or word(parameter)!=0x659 or word(parameter+8)!=0x40000000:raise ValueError('Original capturedC0 callbacks/physics/TransN parameters differ')
    if len(raw)!=3040 or hashlib.sha256(raw).hexdigest()!='e1d8c1a9b240810c611a675808972773ef7ff9c9be3a803470194ab313703b19':raise ValueError('Pinned original native659 differs')
    fighter=MF.load(PACKAGE/'main.bin',PACKAGE/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head'])
    desc=fighter.details['hi'];geometry,unused=MF.decode_model(fighter,desc['joints'],desc['mobjs'],[(j.index,j.dl)for j in desc['joints']]);clouds={}
    for tri in geometry.tris:
        for corner in tri.corners:clouds.setdefault(corner[0],set()).add(tuple(corner[1]))
    if len(geometry.tris)!=741:raise ValueError('Actual selected741face body required')
    flags=0x40000000;original=FT.load(fighter,raw,entry.tbl,flags);order=FT.joint_order(fighter,flags);array,unused=FT.pointer_array(raw,entry.tbl);start=array[0];end=min(p for p in array if p is not None and p>start);root_script=raw[start:end]
    if order!=[1,*range(4,29)]or len(array)!=26 or len(root_script)!=48 or hashlib.sha256(root_script).hexdigest()!='6c0cc2f462e4782ea97987a3e261b4e47aad0f4a7ac8c214f9a350bc89cb4b8c':raise ValueError('Exact native TransN/tree correspondence differs')
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);rig=bpy.data.objects['HumanoidRig'];before=scene_fingerprint();actions={a.name:action_fingerprint(a)for a in bpy.data.actions};old_native={}
    if len(actions)!=33:raise ValueError('Expected33old editable Actions')
    bindings=json.loads((PACKAGE/'animation_sources.json').read_text())['bindings']
    for slot,binding in bindings.items():
        data,unused=export_action(profile,rig,bpy.data.actions[binding['action']],loop=binding['loop'])
        if data!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Accepted source/native differs: '+slot)
        old_native[slot]=hashlib.sha256(data).hexdigest()
    def body_world(values):
        world=[]
        for j,v in zip(profile['joints'],values):
            m=local(v);world.append(m if j['parent']is None else world[j['parent']]@m)
        return world
    baseline={}
    for name,slot in [('owned_stance','NSP_GROUND'),('owned_special_fall','FALL_SPECIAL')]:
        tracks=decode_tracks((PACKAGE/'animations'/f'{slot}.bin').read_bytes(),26);baseline[name]=body_world([unpack_pose(tracks[i].sample(0))for i in range(26)])
    def cloud_error(a,b):
        values=[]
        for i,points in clouds.items():
            p=np.asarray(sorted(points));x=np.asarray(a[i]);y=np.asarray(b[i]);values.extend(np.linalg.norm(p@x[:3,:3].T+x[:3,3]-p@y[:3,:3].T-y[:3,3],axis=1).tolist())
        return dict(maximum_native=float(max(values)),rms_native=float(np.sqrt(np.mean(np.square(values)))))
    def sample(decoded,tick,flags):
        values=[]
        for j in profile['joints']:
            bind=j['bind_local'];rest=(*bind['rotation_radians'],*bind['translation'],*bind['scale']);name=f"joint_{j['index']:02d}";tracks=decoded['values'].get(name,{})
            locked=bool((profile['engine']['animation_lock_words'][j['index']//32]>>(31-j['index']%32))&1)and not flags&1
            values.append(rest if locked else tuple(tracks.get(k,[rest[i]])[min(tick,len(tracks.get(k,[rest[i]]))-1)]for i,k in enumerate(CHANNELS)))
        world=body_world(values)
        # TransN is detached from the rendered body after native loading;
        # carrier is recorded separately and is never doubled into body FK.
        if 'XRotN'in decoded['values']:
            v=decoded['values']['XRotN'];prefix=local(tuple(v.get(k,[0 if i<6 else 1])[min(tick,len(v.get(k,[0 if i<6 else 1]))-1)]for i,k in enumerate(CHANNELS)));world=[prefix@m for m in world]
        return world,values
    inventory=json.loads((ROOT/'artifacts/scorpion/next-pass-20261126/inventory.json').read_text());endpoints=[]
    for route in inventory['routes']:
        action=int(route['action'],16)
        if action>0x20 and action not in (0xBD,0xC0,0xE0,0xE1):continue
        resource=table[int(route['file_id'],16)];payload=bytes(resource.extract('data'));motion_flags=int(route['flags'],16);decoded=FT.load(fighter,payload,resource.tbl,motion_flags)
        samples=[]
        for tick in sorted({0,max(0,decoded['frames']-1)}):
            world,values=sample(decoded,tick,motion_flags);samples.append(dict(tick=tick,descriptor_local_trs=values,versus_owned={n:cloud_error(world,w)for n,w in baseline.items()}))
        endpoints.append(dict(action=route['action'],name=route['name'],file_id=route['file_id'],flags=route['flags'],tree_order=FT.joint_order(fighter,motion_flags),native_frames=decoded['frames'],loop=decoded['loop'],note=decoded['note'],samples=samples))
    source_locked=[]
    tracks=decode_tracks((PACKAGE/'animations/NSP_GROUND.bin').read_bytes(),26)
    for j in profile['joints']:
        i=j['index']
        t=tracks[i]
        if not(profile['engine']['animation_lock_words'][i//32]>>(31-i%32))&1:continue
        source_locked.append(dict(index=i,name=j['name'],owned_stance_local=list(unpack_pose(t.sample(0))),native_bind=j['bind_local']))
    if scene_fingerprint()!=before or any(action_fingerprint(bpy.data.actions[n])!=h for n,h in actions.items())or sha(source)!=source_hash or any(sha(PACKAGE/n)!=h for n,h in package_hashes.items()):raise ValueError('Read-only inventory changed accepted source/package')
    out.mkdir(parents=True);(out/'original-659.bin').write_bytes(raw);(out/'original-transn-script.bin').write_bytes(root_script)
    result=dict(source_sha256=source_hash,canonical_package_sha256=package_hashes,original32native_exact=old_native,original33actions_exact=actions,source_saved=False,actual_native_faces=741,
        original_native_dash=dict(duration_ticks=40,flags=flags,raw_resource_sha256=hashlib.sha256(raw).hexdigest(),callbacks=callbacks,joint_order=order,raw_root_script_sha256=hashlib.sha256(root_script).hexdigest(),root_source_byte_range=[start,end],root_keys=original['keys']['TransN'],root_values=original['values']['TransN']),
        owned_flags_convention=0x40000001,owned_tree_order=FT.joint_order(fighter,0x40000001),native_animation_locked_source_baseline=source_locked,inherited_endpoint_inventory=endpoints,
        limitations='Decoded original endpoint inventory, not a visual-quality finding; TransN carries native world motion once and is omitted from body-FK comparisons. No source-game motion recovered; native constructor/parser/physics capture remains future.')
    (out/'probe.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(old_actions=33,old_clips=32,root_bytes=len(root_script),endpoint_routes=len(endpoints),source_saved=False)))


if __name__=='__main__':main()
