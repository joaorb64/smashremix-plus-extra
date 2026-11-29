"""Full actual23-File captured player; no prospective event/selector mapping."""
import struct
from scripts.rodman.crouch75_compiled import CapturedCrouch75
from scripts.rodman.crouch_native_player_av_v11 import CrouchPlayback,TiltMips
from scripts.rodman.crouch_native_lifecycle import before_resource_load
from scripts.rodman.crouch_battle_stale_v3 import initialize as initialize_stale_environment
from scripts.rodman.crouch_av_service_v11 import install as install_original_AV, report as effect_report
from scripts.rodman.kit_compiled_resources import post_compiled_hook
from scripts.rodman.kit_compiled_fixture import load_actual_body,MOTION
from scripts.rodman.kit_native_fixture import O,FP,TOP,ATTR,NODES,actor_size,map_contact_reset_arrays,body_pose
from scripts.blitz_humanoid.animation import decode_tracks
from tests.blitz_mips import word_float
from scripts.rodman import crouch_native_lookup_v10 as LOOKUP


class CapturedCrouch75Player(CrouchPlayback):
    def __init__(self,context):
        if not isinstance(context,CapturedCrouch75):raise TypeError('Actual full75/23-File context required')
        self.context=context;self.rom=context.rom;self.labels=context.labels;self.own_id=context.own_id;self.profile=context.profile
        self.rom=LOOKUP.wrap(self.rom,context.rom_path);context.rom=self.rom
        self.native_lookup_mapping_contract=LOOKUP.contract(self.rom)
        off=self.profile['engine']['attribute_offset'];self.attributes=context.main[off:off+self.profile['engine']['attribute_size']]
        self.size=struct.unpack_from('>f',self.attributes)[0]
        self.descriptor=context.model[self.profile['descriptor']['high_offset']:][:27*44]
        self.model_slot=self.rom.word(context.struct+0x34)
        self.motion=bytes(context.table[self.rom.word(context.struct+4)].extract('data'))
        self.rows={**context.binding_rows,**context.tilt_rows,**context.crouch_rows,**context.native_end_bindings}
        self.proof=context.crouch_records;self.tilt_proof=context.tilt_records
        self.tracks={r['slot']:decode_tracks(r['binary'],26)for r in self.rows.values()if r['slot']in context.manifest['animations']}
        self.source_resources=context.resource_rows

    def fixture(self, action=0xA, facing=1, factor=1.):
        c = TiltMips(self.rom)
        self.last_fixture_cpu=c
        self.last_fixture_subject=dict(action=action,facing=facing,factor=factor)
        c.map(O,bytes(0x10000));c.map(ATTR,self.attributes);c.map(NODES,bytes(0x10000))
        c.map(MOTION,self.motion)
        c.write(O,0x3E8);c.write(O+0x84,FP);c.write(O+0x74,TOP);c.write(FP+4,O);c.write(FP+8,self.own_id)
        c.write(FP+0x9C8,ATTR);c.write(FP+0x44,facing&0xFFFFFFFF);c.write(FP+0x1B4,0x8000,2)
        c.write(FP+0x8E8,TOP);c.write(TOP+4,O);c.write(TOP+0x14,1);c.write(TOP+0x84,0x8100E000);c.write(FP+0x78,TOP+0x1C)
        map_contact_reset_arrays(self,c);actor_size(self,c,factor)
        c.map(0x80046700,bytes(4));c.map(0x800466FC,struct.pack('>I',O));c.map(0x80046704,struct.pack('>I',0x6D7E8192))
        c.map(0x80130D94,struct.pack('>H',0x173));c.map(0x80130D96,struct.pack('>H',0x2A7))
        c.map(0x800A50E8,struct.pack('>I',0x81706000));c.map(0x81706000,bytes(10))
        for off,n in ((0x54,4),(0xD0,4),(0xE4,8)):c.map(0x81706000+off,bytes(n))
        initialize_stale_environment(self,c)
        c.map(0x801311A0,bytes(32));c.map(0x801311C0,bytes(4));c.map(0x801311C8,bytes(10*28))
        c.traps[0x800EB648] = lambda state: None # supplied FTParts/GPU matrix cache; no draw claim
        c.status_requests=[];c.status_lifecycle=[];c.current=self.rows[action];c.facing=facing;c.factor=factor
        install_original_AV(self,c)
        def status(state):
            row = self.rows.get(state.r[5])
            preserve=state.read(state.r[29]+0x10)
            if (state.r[4]!=O or row is None or state.read(O+0x84)!=FP or state.read(FP+4)!=O or
                    (word_float(state.r[6]),word_float(state.r[7]))!=(0.,1.) or
                    (preserve!=0 and row['action']not in self.context.native_end_bindings)):
                raise ValueError('Unsupplied native constructor/status resource ABI')
            previous=state.read(FP+0x24)
            state.status_requests.append(dict(previous=previous,action=row['action'],source_clock_before=state.float_at(O+0x78),
                                          source_pose_before=body_pose(state),actual_File=row['file'],actual_events=row['event'],flags=row['flags'],native_caller=hex(state.r[31]-8)))
            before_resource_load(self,state,row,preserve)
            load_actual_body(self,state,row,self.event_pointer(row),state.facing)
            post_compiled_hook(self.context,state,row,previous)
            if tuple(state.read(FP+off)for off in(0x9D4,0x9DC,0x9E0,0x9E4)) != row['callbacks']:
                raise ValueError('Existing Rodman hook changed ordinary new tilt/Idle callbacks')
            state.current=row
            state.status_requests[-1].update(native_loaded_first_clock=state.float_at(O+0x78),native_loaded_first_pose=body_pose(state),pending_status_lifecycle=state.status_lifecycle[-1])
        if status.__code__.co_freevars!=('self',):raise ValueError('New status service must capture immutable player context only')
        c.traps[0x800E6F24]=status
        load_actual_body(self,c,c.current,self.event_pointer(c.current),facing)
        post_compiled_hook(self.context,c,c.current,0xA)
        data=0x8101F000;c.map(data,bytes(0x68));c.write(data+0x64,self.rom.word(self.context.struct+0x64));c.write(FP+0x9C4,data)
        c.effect_context_report=effect_report(c)
        return c

