"""Dragonite-local saved-source sampling and ordinary30 codec support."""
import hashlib
import json
import math
import struct
import numpy as np
from scripts.dragonite.motion_data import matrix,traversal

FIT='31e2ece6b9d962ed3930f54cda898f7d24e7aef4ff7c7afa191b4159b6a75b7d'
NEUTRAL='ba11537ef5798fbb8aa794a5b396ce2b6a8e5484074b1cbc24e286c55d3f25f9'
REVIEW='6870176e847b2d268638bb727774620d767476e3406f1734aa123dc7d592a5a6'


def sha(path):
    from pathlib import Path
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def encode(value):return(json.dumps(value,indent=2)+'\n').encode()
def digest(value):return hashlib.sha256((json.dumps(value,sort_keys=True,separators=(',',':'))+'\n').encode()).hexdigest()


def actions_record(bpy):
    result={}
    for action in bpy.data.actions:
        curves=list(action.fcurves)if action.is_action_legacy else[c for layer in action.layers for strip in layer.strips for bag in strip.channelbags for c in bag.fcurves]
        result[action.name]=digest(dict(name=action.name,fake_user=action.use_fake_user,frame_range=list(action.frame_range),properties={k:action[k]for k in action.keys()},
                                       markers=[(m.name,m.frame)for m in action.pose_markers],curves=[[c.data_path,c.array_index,c.extrapolation,[[list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation,k.handle_left_type,k.handle_right_type]for k in c.keyframe_points]]for c in curves]))
    return result


def frames(bpy,rig,fit,action,tick):
    rig.animation_data.action=action
    if action.slots:rig.animation_data.action_slot=action.slots[0]
    bpy.context.scene.frame_set(math.floor(tick),subframe=tick%1);bpy.context.view_layer.update()
    conversion=np.asarray(fit['authoring_to_runtime']);scale=fit['uniform_native_units_per_source_unit'];world=[]
    for row in fit['joints']:
        source=np.asarray(rig.matrix_world@rig.pose.bones[row['name']].matrix)
        native=np.eye(4);native[:3,:3]=conversion[:3,:3]/scale@source[:3,:3];native[:3,3]=(conversion@np.r_[source[:3,3],1])[:3];world.append(native)
    return world


def write_clip(bpy,rig,fit,action,duration):
    import figatree as FT
    import jointanim as JA
    from scripts.blitz_humanoid.animation import encode_track,pack_pose
    order=traversal(fit);rest=[dict(r['bind_local_values'])for r in fit['joints']];values=[{k:[]for k in JA.EDITABLE}for _ in rest]
    previous=[dict(v)for v in rest]
    for tick in range(duration+1):
        world=frames(bpy,rig,fit,action,tick)
        for row in fit['joints']:
            i,parent=row['index'],row['parent'];local=world[i]if parent is None else np.linalg.inv(world[parent])@world[i]
            value=JA.decompose(local,previous[i]);previous[i]=value
            pack_pose([value[k]for k in JA.EDITABLE]) # guard native16 range before the existing writer's quantizer
            for k in JA.EDITABLE:values[i][k].append(value[k])
    scripts=[];null=[]
    for slot,i in enumerate(order):
        row=fit['joints'][i]
        if row['original_carrier_index']in(5,14,27):scripts.append(None);null.append(i);continue
        if i==0:
            scripts.append(encode_track([pack_pose([rest[i][k]for k in JA.EDITABLE])]*(duration+1),loop=True));continue
        tracks={JA.NAMES.index(k):seq for k,seq in values[i].items()if max(abs(v-rest[i][k])for v in seq)>JA.tol(k,rest[i][k])}
        if not tracks:scripts.append(None);null.append(i)
        else:scripts.append(FT.encode_linear(tracks,list(range(duration+1)),loop=True))
    binary=FT.write_file(scripts);binary+=bytes((-len(binary))%4)
    decode_clip(binary,len(order))
    return binary,dict(pointer_count=len(order),native_frame_order=order,static_NULL_runtime_frames=null,duration_ticks=duration,loop=True,
                       native_flags=0,source_fps=60,source_evaluated_matrices_only=True,native_carrier_helper_local_contract_unchanged=True,
                       original_native_script_two_periods_scalar_exact=True,
                       codec='Existing figatree.encode_linear/write_file; selective tracks, no donor motion/no new spline exporter')


def decoded_worlds(fit,tracks,tick):
    from scripts.blitz_humanoid.animation import CHANNELS
    order=traversal(fit);by_joint={joint:slot for slot,joint in enumerate(order)};world=[]
    for row in fit['joints']:
        i,parent=row['index'],row['parent'];values={k:float(np.float32(v))for k,v in row['bind_local_values'].items()};slot=by_joint.get(i)
        if slot in tracks:
            raw=tracks[slot].sample(tick)
            for k,v in zip(CHANNELS,raw):
                if v is not None:values[k]=v
        local=matrix(values);world.append(local if parent is None else world[parent]@local)
    return world


def decode_clip(binary,pointer_count=30):
    """Verify native first-linear loops with the existing native simulator.

    The stored BIN is untouched. A control-only analysis copy lets the strict
    linear decoder represent the equivalent initial-STEP loop after proving
    both native periods contain exactly the same scalar samples.
    """
    import figatree as FT
    from scripts.blitz_humanoid.animation import decode_track,BITS,FACTORS
    array,_=FT.pointer_array(binary,0)
    if len(array)!=pointer_count or array[0]!=pointer_count*4:raise ValueError('Actual ordinary30 pointer array required')
    slots=[i for i,p in enumerate(array)if p is not None];starts=[array[i]for i in slots]
    tracks={}
    for slot,start,end in zip(slots,starts,starts[1:]+[len(binary)]):
        data=binary[start:end];cursor=0;initial_end=None;loop_at=None
        while cursor+2<=len(data):
            command=struct.unpack_from('>H',data,cursor)[0];at=cursor;cursor+=2
            opcode,flags,toggle=command>>11,command>>1&0x3FF,command&1
            if opcode==13:
                if flags or toggle or cursor+2>len(data):raise ValueError('Invalid actual linear-loop terminal')
                displacement=struct.unpack_from('>h',data,cursor)[0];target=cursor+displacement
                if target not in(0,initial_end)or displacement%2 or any(data[cursor+2:]):raise ValueError('Only actual initial-STEP/first-linear loops with zero padding are supported')
                loop_at=cursor;break
            if opcode not in(1,2,9,10):raise ValueError('Unsupported actual source-study opcode; no fallback')
            if toggle:cursor+=2
            if opcode!=1:cursor+=2*flags.bit_count()
            if at==0:
                if opcode!=10 or toggle:raise ValueError('Actual first complete selective STEP required')
                initial_end=cursor
        if loop_at is None:raise ValueError('Actual looping source study required')
        analysis=bytearray(data);struct.pack_into('>h',analysis,loop_at,-loop_at)
        track=decode_track(bytes(analysis));actual,_=FT.simulate16(data,0,2*track.duration+1)
        for tick,values in enumerate(actual):
            expected=track.sample(tick)
            for channel,bit in enumerate(BITS):
                if expected[channel]is None:
                    if bit in values:raise ValueError('Native actual script unexpectedly initializes a constant rest channel')
                elif abs(values.get(bit,float('inf'))-expected[channel]/FACTORS[channel])>1e-6:
                    raise ValueError('Actual native first-linear loop differs from strict scalar timeline')
        if len(actual)!=2*track.duration+1:raise ValueError('Actual two native loop periods incomplete')
        tracks[slot]=track
    if len({(t.duration,t.loop)for t in tracks.values()})!=1:raise ValueError('Actual native loops disagree on duration/mode')
    return tracks
