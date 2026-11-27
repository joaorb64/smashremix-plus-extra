"""Own112639 read-only blue741 source and native air-route inspection.

The candidate IDs are a search set. No clock, hidden tree or source anchor is
borrowed from another fighter; native execution is a separate next gate.
"""
import argparse,hashlib,json,os,struct,sys,traceback
from pathlib import Path
import bpy
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts/ssb64_model')]
from SSB import N64,SSBtbl
import model_files as MF
import figatree as FT
from tests.blitz_mips import CompiledRom,symbols
from scripts.blitz_humanoid.profile import load_profile
from scripts.blitz_humanoid.export_animation import export_action
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.subzero.source_contract import snapshot,compare
from scripts.subzero.dash_data import native_clip
from scripts.subzero.native_specials import local
PACKAGE=ROOT/'extra_characters/SubZero'
PINS=dict(rom='e2809811543a596f7ed87f0214a376391eae1f1f152a2942e75d510363019435',symbols='99f60c3a5bd72e6d10c3c06079b0ecb0629f362c5f186223ed029c653db45066',manifest='126d9dc957536d126b1c1fe9af403b62929c19a3fd372e9d8e5c7f694b2cc31c',source='e59176bb2298733c825d0036b0c232209dd0b150f7a5d6c804d9651f3213c153',model='1d65f72cfbb5a0528544bc51eb2f12956f865e7c9d786e75d9bbd4f584dac303',profile='7694217a865aec564706d706de8b01bd9b87c3ef52c59ae7ee03d803b23a8eb5',idle='e4d398a0bcb07600c83cd66eb2888940a0b102e37b7e9b3ccf95511207e36e24')
SEARCH={0x13:'RUN_TURN',0x14:'JUMP_SQUAT',0x15:'SHIELD_JUMP_SQUAT',0x16:'JUMP_F',0x17:'JUMP_B',0x18:'AIR_JUMP_F',0x19:'AIR_JUMP_B',0x1A:'FALL',0x1B:'FALL_AERIAL',0x1F:'LANDING_LIGHT',0x20:'LANDING_HEAVY'}
CHANNELS=('rx','ry','rz','tx','ty','tz','sx','sy','sz')
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def root_program(data,start,limit):
 cursor=start;commands=[]
 for unused in range(2048):
  begin=cursor
  if cursor+2>limit:raise ValueError('Actual hidden program exceeds its pointer span')
  word=struct.unpack_from('>H',data,cursor)[0];cursor+=2;op=word>>11;mask=word>>1&1023;duration=None
  if op>14:raise ValueError('Unknown native hidden opcode '+str((begin,op)))
  if op in(1,2,3,4,5,6,7,8,9,10,11,14)and word&1:
   if cursor+2>limit:raise ValueError('Truncated actual hidden duration')
   duration=struct.unpack_from('>H',data,cursor)[0];cursor+=2
  if op in(2,3,4,5,6,7,8,9,10):cursor+=mask.bit_count()*(4 if op in(4,5)else 2)
  elif op==12:cursor+=4
  elif op==13:cursor+=2
  if cursor>limit:raise ValueError('Actual hidden operands exceed bounded span')
  row=dict(offset=begin-start,opcode=op,track_flags=mask,duration=duration,bytes=cursor-begin)
  if op==13:row['signed_loop_displacement']=struct.unpack_from('>h',data,cursor-2)[0]
  commands.append(row)
  if op in(0,12,13):return dict(executed_bytes=cursor-start,executed_hex=data[start:cursor].hex(),commands=commands,terminal_kind={0:'END',12:'EXTERNAL_CONTROL',13:'LOOP'}[op],actual_native_playback_pending=True)
 raise ValueError('Actual hidden program exceeded2048 commands')
def fk(profile,values):
 out=[]
 for joint,trs in zip(profile['joints'],values):
  matrix=np.asarray(local(trs));out.append(matrix if joint['parent']is None else out[joint['parent']]@matrix)
 return out
def vertex_delta(clouds,left,right,size):
 maximum=0.;squared=[]
 for i,points in clouds.items():
  delta=np.linalg.norm(points@left[i][:3,:3].T+left[i][:3,3]-(points@right[i][:3,:3].T+right[i][:3,3]),axis=1)*size;maximum=max(maximum,float(delta.max()));squared.extend(np.square(delta).tolist())
 return dict(maximum_actual_vertex_native=maximum,rms_actual_vertex_native=float(np.sqrt(np.mean(squared))))
def main():
 if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Coordinator existing lease only')
 parser=argparse.ArgumentParser();parser.add_argument('--capture',type=Path,required=True);parser.add_argument('--output-dir',type=Path,required=True);args=parser.parse_args(sys.argv[sys.argv.index('--')+1:]);capture=args.capture.resolve();folder=args.output_dir.resolve()
 if folder.exists():raise FileExistsError('Preserve every first reference attempt')
 folder.mkdir(parents=True);result=dict(pass_all=False,routes={},source_saved=False,native_execution_pending=True)
 def save():(folder/'reference.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
 save()
 try:
  build=read(capture/'build.json');rom_path=Path(build['captured_rom']);symbol_path=Path(build['symbols']);manifest=read(PACKAGE/'export-manifest.json');names=set(manifest['files'])|{'export-manifest.json'};baseline={n:sha(PACKAGE/n)for n in names}
  if rom_path.parent.resolve()!=capture or symbol_path.parent.resolve()!=capture or sha(rom_path)!=PINS['rom']or sha(rom_path)!=build['rom_sha256'].lower()or sha(symbol_path)!=PINS['symbols']or sha(symbol_path)!=build['symbols_sha256'].lower():raise ValueError('Exact own112639 ROM/symbol capture required')
  if len(baseline)!=72 or len(manifest['animations'])!=43 or not manifest.get('own_motions')or baseline['export-manifest.json']!=PINS['manifest']or any(sha(capture/'source-inputs'/n)!=h for n,h in baseline.items()):raise ValueError('Current72 RAW/43 native clips must equal own qualified source snapshot')
  for name,key in(('subzero.blend','source'),('character.bin','model'),('profile.json','profile'),('animations/IDLE.bin','idle')):
   if baseline[name]!=PINS[key]:raise ValueError('Selected old input differs: '+name)
  profile=load_profile(PACKAGE/'profile.json');rom=CompiledRom(rom_path);labels=symbols(symbol_path);own=labels['Character.SUBZERO_character_struct'];fighter_id=rom.fighter_id(own)
  if fighter_id!=int(build['fighter_id'],16):raise ValueError('Actual own fighter ID differs')
  table=SSBtbl.fromROM(N64(rom.data));main=bytes(table[rom.word(own)].extract('data'));attrs=rom.word(own+0x60);size=struct.unpack_from('>f',main,attrs)[0];motion=bytes(table[rom.word(own+4)].extract('data'));(folder/'original-mainmotion.bin').write_bytes(motion)
  fighter=MF.load(PACKAGE/'main.bin',PACKAGE/'character.bin',main_int_head=profile['donor']['main']['table_head'],main_ext_head=profile['donor']['main']['resource_head'],char_int_head=profile['donor']['character']['table_head']);detail=fighter.details['hi'];geometry,unused=MF.decode_model(fighter,detail['joints'],detail['mobjs'],[(j.index,j.dl)for j in detail['joints']])
  if len(geometry.tris)!=741:raise ValueError('Selected actual blue741-face body required')
  groups={}
  for triangle in geometry.tris:
   for corner in triangle.corners:groups.setdefault(corner[0],set()).add(tuple(corner[1]))
  clouds={i:np.asarray(sorted(points),float)for i,points in groups.items()}
  bpy.ops.wm.open_mainfile(filepath=str(PACKAGE/'subzero.blend'),load_ui=False);rig=bpy.data.objects['HumanoidRig'];before=snapshot();markers={a.name:[[m.name,m.frame]for m in a.pose_markers]for a in bpy.data.actions};bindings={slot:row for slot,row in read(PACKAGE/'animation_sources.json').items()if isinstance(row,dict)and'action'in row};exports={}
  if len(before['actions'])!=43 or len(bindings)!=43:raise ValueError('Actual43 editable Actions/43 flat bindings, with status metadata excluded, required')
  for slot,binding in bindings.items():
   payload,report=export_action(profile,rig,bpy.data.actions[binding['action']],loop=binding['loop'])
   if slot=='DASH_ATTACK':
    old=manifest['dash_authoring'];payload=native_clip(payload,bytes.fromhex(old['original_root_script_hex']),old['native_reference'])
   if payload!=(PACKAGE/'animations'/f'{slot}.bin').read_bytes():raise ValueError('Old saved source/native RAW differs: '+slot)
   exports[slot]=dict(sha256=hashlib.sha256(payload).hexdigest(),report=report,action=binding['action'])
  anchors={};anchor_slots={}
  for label,slot,tick in(('owned_idle','IDLE',0),('owned_RUN0','RUN',0),('owned_RUN_end','RUN',manifest['animations']['RUN']['report']['duration_ticks']),('owned_NAIR0','NAIR',0),('owned_NAIR_end','NAIR',manifest['animations']['NAIR']['report']['duration_ticks']),('owned_ice_air0','ICE_SHOT_AIR',0),('owned_ice_air_end','ICE_SHOT_AIR',manifest['animations']['ICE_SHOT_AIR']['report']['duration_ticks']),('owned_recovery_air0','USP_AIR',0),('owned_helpless0','FALL_SPECIAL',0)):
   tracks=decode_tracks((PACKAGE/'animations'/f'{slot}.bin').read_bytes(),26);anchors[label]=fk(profile,[unpack_pose(tracks[i].sample(tick))for i in range(26)]);anchor_slots[label]=dict(slot=slot,tick=tick)
  result.update(schema='subzero-mk4-air-source-reference-v1',capture=str(capture),fighter_id=hex(fighter_id),rom_sha256=sha(rom_path),symbols_sha256=sha(symbol_path),canonical72_files=baseline,source_sha256=PINS['source'],model_sha256=PINS['model'],profile_sha256=PINS['profile'],owned_idle_sha256=PINS['idle'],actual_native_faces=741,actual_attribute_size=size,actual_attribute_floats={hex(i):struct.unpack_from('>f',main,attrs+i)[0]for i in range(0,0x84,4)},all43_action_curves=before['actions'],all43_pose_markers=markers,all43_native_reexports=exports,anchor_clips=anchor_slots,anchor_body_fk={label:[v.tolist()for v in values]for label,values in anchors.items()},actual_rest_leg_lengths_m={s:[(rig.data.bones[a+'.'+s].head_local-rig.data.bones[b+'.'+s].head_local).length for a,b in(('thigh','shin'),('shin','foot'))]for s in'LR'},old_ground_representation_exception=manifest['motion_authoring'].get('pelvis_grid_refinement',{}))
  result['full_mesh_anchor_comparisons']={a:{b:vertex_delta(clouds,wa,wb,size)for b,wb in anchors.items()}for a,wa in anchors.items()}
  for action,slot in SEARCH.items():
   result['active']=dict(slot=slot,action=action);save();record=[rom.word(0x80128DD8+action*20+i*4)for i in range(5)];index=record[0]>>22;parameter=rom.word(own+0x64)+index*12;file_id,command,flags=[rom.word(parameter+i*4)for i in range(3)];resource=table[file_id];binary=bytes(resource.extract('data'));order=FT.joint_order(fighter,flags);pointers,unused=FT.pointer_array(binary,resource.tbl);decoded=FT.load(fighter,binary,resource.tbl,flags)
   if len(order)!=len(pointers)or decoded['frames']<1:raise ValueError('Measured native tree/frame differs: '+slot)
   (folder/(slot+'.bin')).write_bytes(binary);hidden=[];samples=[]
   for engine in(1,2,3):
    if engine not in order:continue
    offset=pointers[order.index(engine)]
    if offset is None:hidden.append(dict(engine_joint=engine,null_script=True));continue
    stop=min([v for v in pointers if v is not None and v>offset]or[len(binary)]);span=binary[offset:stop];hidden.append(dict(engine_joint=engine,slot=order.index(engine),original_span_bytes=len(span),original_span_hex=span.hex(),original_span_sha256=hashlib.sha256(span).hexdigest(),program=root_program(binary,offset,stop)))
   for tick in sorted({0,decoded['frames']-1}):
    values=[]
    for i,joint in enumerate(profile['joints']):
     bind=joint['bind_local'];rest=(*bind['rotation_radians'],*bind['translation'],*bind['scale']);track=decoded['values'].get(f'joint_{i:02d}',{});locked=bool(profile['engine']['animation_lock_words'][i//32]>>(31-i%32)&1)and not flags&1;values.append(rest if locked else tuple(track.get(k,[rest[n]])[min(tick,len(track.get(k,[rest[n]]))-1)]for n,k in enumerate(CHANNELS)))
    world=fk(profile,values);samples.append(dict(frame=tick,body_local_TRS=values,body_fk=[v.tolist()for v in world],versus_owned_body_anchors={name:vertex_delta(clouds,world,w,size)for name,w in anchors.items()},hidden_root_and_world_carrier_not_composed=True))
   result['routes'][slot]=dict(action=action,index=index,file_id=file_id,command=command,flags=flags,callbacks=record[1:],bytes=len(binary),sha256=hashlib.sha256(binary).hexdigest(),pointer_count=len(pointers),native_joint_order=order,resource_table_head=resource.tbl,resource_resource_head=resource.res,resource_parser_frames=decoded['frames'],duration_ticks=decoded['frames']-1,loop=decoded['loop'],decoder_note=decoded['note'],hidden_roots=hidden,body_only_samples=samples,original_command_preview_hex=motion[command:min(len(motion),command+80)].hex()if command<len(motion)else None);save()
  normal=result['routes']['JUMP_SQUAT'];shield=result['routes']['SHIELD_JUMP_SQUAT'];result['shared_squat_resource_exact']=all(normal[k]==shield[k]for k in('file_id','flags','sha256','native_joint_order','duration_ticks'))
  differences=compare(before,snapshot())
  if differences or markers!={a.name:[[m.name,m.frame]for m in a.pose_markers]for a in bpy.data.actions}or any(sha(PACKAGE/n)!=h or sha(capture/'source-inputs'/n)!=h for n,h in baseline.items()):raise ValueError('Read-only source/old43/export inventory changed protected inputs: '+str(differences[:2]))
  result.update(pass_all=True,active=None,canonical72_RAW_unchanged=True,all43_actions_and_native_clips_exact=True,no_source_saved=True,actual_phase_rate_hidden_topology_and_world_proof_pending=True);save();print(json.dumps(dict(pass_all=True,routes=len(result['routes']),actual_source_actions=len(before['actions']),native_clips=len(exports),actual_faces=741,source_sha256=PINS['source'])),flush=True)
 except BaseException as error:result['error']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc());save();raise
if __name__=='__main__':main()
