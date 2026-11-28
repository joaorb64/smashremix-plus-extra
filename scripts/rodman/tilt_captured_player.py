"""Actual captured19 File player for new finite tilts and retained old states.

No private event payload, synthetic action row or selector/hook cell is mapped.
Only resource/DObj construction and declared independent cache/stale services
are supplied. Native constructors/player/parser/callbacks execute from capture.
"""
import struct
from scripts.rodman.tilt_compiled import CapturedTilts
from scripts.rodman.tilt_native_player import TiltMips,TiltPlayback
from scripts.rodman.kit_compiled_resources import post_compiled_hook
from scripts.rodman.kit_compiled_fixture import load_actual_body,MOTION
from scripts.rodman.kit_native_fixture import O,FP,TOP,ATTR,NODES,actor_size,map_contact_reset_arrays,body_pose
from scripts.blitz_humanoid.animation import decode_tracks
from tests.blitz_mips import word_float


class CapturedTiltPlayer(TiltPlayback):
    def __init__(self,context):
        if not isinstance(context,CapturedTilts):raise TypeError('Actual complete69/File19 capture required')
        self.context=context;self.rom=context.rom;self.labels=context.labels;self.own_id=context.own_id;self.profile=context.profile
        off=self.profile['engine']['attribute_offset'];self.attributes=context.main[off:off+self.profile['engine']['attribute_size']]
        self.size=struct.unpack_from('>f',self.attributes)[0]
        self.descriptor=context.model[self.profile['descriptor']['high_offset']:][:27*44]
        self.model_slot=self.rom.word(context.struct+0x34)
        self.motion=bytes(context.table[self.rom.word(context.struct+4)].extract('data'))
        self.rows={**context.binding_rows,**context.tilt_rows,**context.native_end_bindings};self.proof=context.tilt_records
        self.tracks={r['slot']:decode_tracks(r['binary'],26)for r in self.rows.values()if r['slot']in context.manifest['animations']}

    def fixture(self,action=0xA,facing=1,factor=1.):
        c=TiltMips(self.rom);c.map(O,bytes(0x10000));c.map(ATTR,self.attributes);c.map(NODES,bytes(0x10000));c.map(MOTION,self.motion)
        c.write(O,0x3E8);c.write(O+0x84,FP);c.write(O+0x74,TOP);c.write(FP+4,O);c.write(FP+8,self.own_id);c.write(FP+0x9C8,ATTR)
        c.write(FP+0x44,facing&0xFFFFFFFF);c.write(FP+0x1B4,0x8000,2);c.write(FP+0x8E8,TOP)
        c.write(TOP+4,O);c.write(TOP+0x14,1);c.write(TOP+0x84,0x8100E000);c.write(FP+0x78,TOP+0x1C)
        map_contact_reset_arrays(self,c);actor_size(self,c,factor)
        c.map(0x80046700,bytes(4));c.map(0x800466FC,struct.pack('>I',O));c.map(0x80046704,struct.pack('>I',0x6D7E8192))
        c.map(0x80130D94,struct.pack('>H',0x173));c.map(0x80130D96,struct.pack('>H',0x2A7))
        c.map(0x800A50E8,struct.pack('>I',0x81700000));c.map(0x81700000,b'\0')
        c.traps[0x800EB648]=lambda state:None # supplied FTParts/GPU world-cache construction
        c.traps[0x800EA54C]=lambda state:state.r.__setitem__(2,state.r[5]) # supplied fresh unstaled attack input
        c.status_requests=[];c.current=self.rows[action];c.facing=facing;c.factor=factor
        def status(state):
            row=self.rows.get(state.r[5]);start,speed=word_float(state.r[6]),word_float(state.r[7]);preserve=state.read(state.r[29]+0x10)
            if state.r[4]!=O or row is None or(start,speed)!=(0.,1.):raise ValueError('Unsupplied captured native constructor/resource ABI')
            if row['action']not in self.context.native_end_bindings and preserve!=0:raise ValueError('Actual finite tilt/Idle constructor changed preserve flags')
            if row['action']in self.context.native_end_bindings and self.rom.word(state.r[31]-8)!=0x0C039BC9:raise ValueError('Native Fall must come from actual captured constructor')
            previous=state.read(FP+0x24)
            c.status_requests.append(dict(previous=previous,action=row['action'],actual_File=row['file'],actual_events=row['event'],flags=row['flags'],
                                          preserve=preserve,source_clock_before=state.float_at(O+0x78),source_pose_before=body_pose(state),native_caller=hex(state.r[31]-8)))
            load_actual_body(self,state,row,self.event_pointer(row),facing);post_compiled_hook(self.context,state,row,previous);c.current=row
        c.traps[0x800E6F24]=status
        load_actual_body(self,c,c.current,self.event_pointer(c.current),facing);post_compiled_hook(self.context,c,c.current,0xA)
        data=0x8101F000;c.map(data,bytes(0x68));c.write(data+0x64,self.rom.word(self.context.struct+0x64));c.write(FP+0x9C4,data)
        return c
