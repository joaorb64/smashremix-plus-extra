"""Private unbound Mundo entry resource/GC services around real native code.

Existing own25-body DObj/FTParts/AObj construction is a declared service. Native
status reset, hidden selector/create topology/reparent/eject, body parser/player,
entry initializers/physics/main and Wait execute. Full SetStatus resource lookup,
GC pools/display IO, graphics-cache tail and terrain are not qualified here.
"""
import os
from pathlib import Path
import struct
import subprocess

from scripts.drmundo import arrival_entry_carrier_v1 as C
from scripts.drmundo import arrival_entry_runtime_v1 as V
from scripts.drmundo import probe_arrival_resources_v1 as Q
from scripts.blitz_humanoid.profile import target
from tests.blitz_mips import float_word, signed, word_float

F, M = C.F, C.F.M
HNODE, HPART, HIDDEN, PARAM = 0x81401000, 0x81401200, 0x81400000, 0x81402000
CODE, MATCH = 0x81760000, 0x81403000
ROOT_AOBJS = M.AOBJS + 250 * 0x24
CALLBACKS = {0xE0:(0x8013DF7C,0,0x8013DB2C,0x800DE348),
             0xE1:(0x8013DF7C,0,0x8013DB2C,0x800DE348),
             0xE2:(0x8013DA94,0,0x8013DB2C,0x800DE348),
             0xE3:(0x8013DA94,0,0x8013DB2C,0x800DE348)}


class EntryRom(F.ArrivalRom):
    @staticmethod
    def offset(address):
        # Same own captured ovl0 initializer/three readonly defaults already
        # used by Mundo probe_air_native.py. No new RAM/code-result fallback.
        if 0x800C8A58 <= address < 0x800C8B28:
            return address - 0x80084620
        if any(start <= address < start + 12 for start in (0x8003B8E0,0x8003B908,0x8003B918)):
            return address - 0x7FFFF400
        return F.ArrivalRom.offset(address)


def assemble(folder, own_id):
    include = Path(os.path.relpath(F.ROOT/'smashremix/assembler/N64.inc',folder)).as_posix()
    asm = folder/'unbound-entry.asm'
    asm.write_text('arch n64.cpu\nendian msb\ninclude "'+include+'"\norigin 0\nbase '+str(CODE)+
        '\nscope Begin {\n'+V.begin_body(own_id)+'}\nstart_events:\n'+
        'dw 0x08000001,0x5C000001,0\nend_events:\ndw 0\ndw start_events,end_events\n',encoding='ascii')
    binary = folder/'unbound-entry.bin'
    child = subprocess.run([str(F.ROOT/'smashremix/assembler/bass.exe'),'-o',str(binary),str(asm)],
        cwd=F.ROOT,capture_output=True,text=True,timeout=15,
        creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    (folder/'bass.stdout.log').write_text(child.stdout,encoding='utf-8')
    (folder/'bass.stderr.log').write_text(child.stderr,encoding='utf-8')
    F.need(child.returncode == 0, 'Unbound own begin assembly failed; preserve actual logs')
    data = binary.read_bytes(); start,end = struct.unpack('>2I',data[-8:])
    F.need(data[start-CODE:start-CODE+12] == V.START_EVENTS and
           data[end-CODE:end-CODE+4] == V.END_EVENTS, 'Actual assembler quiet event bytes')
    return data,start,end


class Case(Q.Case):
    def prepare(self, carrier):
        mapping = Q.prepare(self)
        self.rom = EntryRom(F.S.CURRENT/'DrMundo-bonesaw-dosage.z64')
        self.carriers = {slot:Path(row['path']).read_bytes() for slot,row in carrier['resources'].items()}
        self.idle = self.binding('IDLE')
        self.decoded['IDLE'] = F.decode_tracks(self.idle['binary'],26)
        self.entry_original = {}
        params = self.rom.word(self.struct+0x64)
        for action, callbacks in CALLBACKS.items():
            row = [self.rom.word(self.record(action)+i*4) for i in range(5)]
            self.assertEqual(tuple(row[1:]),callbacks)
            index = row[0] >> 22
            self.assertEqual(index,199+action-0xE0)
            original = [self.rom.word(params+index*12+i*4) for i in range(3)]
            self.assertEqual(original[2],0x40000008)
            self.entry_original[action] = dict(index=index,original_parameters=original,callbacks=list(callbacks))
        self.assertEqual([self.rom.word(self.labels['Character.entry_action.table']+self.own_id*8+i*4)
                          for i in range(2)],[0xE0,0xE1])
        self.entry_cell = self.labels['Character.entry_script.table']+self.own_id*4
        self.assertEqual(self.rom.word(self.entry_cell),0x8013DD14)
        return mapping

    def fixture(self, facing, code, start_event, end_event):
        c = M.ordinary(self,'ENTRANCE_ARRIVE',facing)
        self.fault = None; self.observe(c)
        c.map(CODE,code); c.map(self.entry_cell,struct.pack('>I',CODE))
        c.map(PARAM,bytes(12)); c.map(HNODE,bytes(0x100)); c.map(HPART,bytes(0x80))
        c.map(ROOT_AOBJS,bytes(10*0x24))
        hidden = target(self.main,self.attrs+0x2D0)
        common = target(self.main,self.attrs+0x2D4)
        self.assertLessEqual(hidden+0x100,len(self.main))
        self.assertLessEqual(common+32,len(self.main))
        c.map(HIDDEN,self.main[hidden:hidden+0x100]); c.write(M.ATTR+0x2D0,HIDDEN)
        c.map(M.COMMON-4,self.main[common-4:common+32])
        c.write(M.COMMON,M.DESC); c.write(M.ATTR+0x2D4,M.COMMON)
        # Actual constructed TopN cache/XObj fields from Mundo's existing
        # root fixture. They are GC setup services, not matrix/pose results.
        top_parts = M.D.TOP_PARTS
        c.write(M.TOP+0x84,top_parts); c.write(top_parts,3)
        c.write(M.TOP+0x58,top_parts+0x200); c.write(top_parts+0x205,1,1)
        c.map(0x800A4AD0,b'\x16'); c.map(0x800A50E8,struct.pack('>I',MATCH)); c.map(MATCH,bytes(0x40))
        self.assertEqual(self.rom.word(0x800D7EEC),0xA3200016)
        self.assertEqual(c.read(M.FP+0xA0C),0)
        c.write(M.FP+0x16,0,1); c.write(M.FP+0x84C,0)
        c.entry_requests=[]; c.entry_topology=[]; c.entry_display=[]; c.entry_resource_resets=[]
        c.entry_events=[]; c.entry_stage=None
        c.start_event,c.end_event = start_event,end_event
        original_read = c.read
        last_instruction = None
        watched = {'initializer':0x8013DBE0,'owned_begin':CODE,'common_begin':0x8013DD68,
                   'hidden_create':0x800E69C4,'hidden_reparent':0x800E6CE0,'hidden_eject':0x800E6E00,
                   'Start_main':0x8013DF7C,'End_setter':0x8013E008,'End_main':0x8013DA94,
                   'Wait':0x8013E1C8,'body_and_events':0x800E0830,'event_consumer':0x800E02A8}
        c.entry_native_counts = {name:0 for name in watched}
        def observed_read(address,size=4,*,instruction=False):
            nonlocal last_instruction
            value=original_read(address,size,instruction=instruction)
            if instruction:
                if address!=last_instruction:
                    for name,pc in watched.items():
                        if address==pc:c.entry_native_counts[name]+=1
                    if address==0x800DF0F0:
                        self.assertIn(c.r[7],(0,2,23,47),'Only exact quiet AFTER/flag2/END and retained slope events')
                        self.assertEqual((c.r[4],c.r[5],c.r[6]),(M.O,M.FP,M.FP+0x868))
                        c.entry_events.append(dict(opcode=c.r[7],cursor=original_read(c.r[6]+4),
                            status=original_read(M.FP+0x24),clock=word_float(original_read(M.O+0x78))))
                last_instruction=address
            return value
        c.read=observed_read

        def denied(address):
            def reject(cpu):
                raise AssertionError('Undeclared native entry callback '+hex(address)+
                                     ' caller='+hex(cpu.r[31]-8))
            return reject
        for address in set(c.traps)|{0x8010356C,0x800269C0,0x80115530,0x800EABDC}:
            c.traps[address] = denied(address)
        c.traps[0x800EB648] = lambda cpu:None  # Existing omitted graphics-cache refresh only.

        def unique_jal(target_pc,lo,hi):
            word = 0x0C000000 | ((target_pc >> 2) & 0x3FFFFFF)
            matches = [pc for pc in range(lo,hi,4) if self.rom.word(pc)==word]
            self.assertEqual(len(matches),1)
            return matches[0]
        allocation_caller = unique_jal(0x800092D0,0x800E69C4,0x800E6CE0)
        parts_caller = unique_jal(0x800D7604,0x800E69C4,0x800E6CE0)
        free_caller = unique_jal(0x800D767C,0x800E6E00,0x800E6F24)
        eject_caller = unique_jal(0x8000948C,0x800E6E00,0x800E6F24)
        c.entry_service_callers = dict(allocate=allocation_caller,parts=parts_caller,free=free_caller,eject=eject_caller)

        def allocate(cpu):
            self.assertEqual((cpu.r[4],cpu.r[5],cpu.r[31]-8),(M.O,0,allocation_caller))
            self.assertEqual(cpu.read(M.FP+0x8EC),0)
            cpu.write(HNODE+4,M.O); cpu.write(HNODE+0xC,M.TOP); cpu.write(M.TOP+8,HNODE)
            cpu.write(HNODE+0x14,1); cpu.write(HNODE+0x74,0xFF7FFFFF); cpu.float_at(HNODE+0x78,1.)
            for off in (0x40,0x44,0x48):cpu.float_at(HNODE+off,1.)
            cpu.write(HNODE+0x6C,ROOT_AOBJS)
            for i in range(10):
                at=ROOT_AOBJS+i*0x24
                cpu.write(at,at+0x24 if i<9 else 0); cpu.write(at+4,i+1,1); cpu.write(at+5,2,1)
            cpu.r[2]=HNODE; cpu.entry_topology.append(dict(kind='GC_DObj_allocate_service',node=HNODE))
        def parts(cpu):
            self.assertEqual(cpu.r[31]-8,parts_caller); cpu.r[2]=HPART
        def free(cpu):
            self.assertEqual((cpu.r[4],cpu.r[31]-8),(HPART,free_caller))
            cpu.entry_topology.append(dict(kind='FTParts_free_service',node=HNODE))
        def eject(cpu):
            self.assertEqual((cpu.r[4],cpu.r[31]-8),(HNODE,eject_caller))
            self.assertEqual(cpu.read(M.FP+0x8EC),0)
            self.assertEqual([cpu.read(HNODE+off) for off in (8,0xC,0x10)],[0,0,0])
            cpu.entry_topology.append(dict(kind='GC_DObj_free_service_after_native_eject',node=HNODE))
        def display(cpu):
            self.assertEqual((cpu.r[4],cpu.r[5],cpu.r[31]),(M.O,9,0x800E829C))
            cpu.entry_display.append(dict(link=9,native_FP_link=cpu.read(M.FP+0x16,1)))
        c.traps.update({0x800092D0:allocate,0x800D7604:parts,0x800D767C:free,
                        0x8000948C:eject,0x8000A0D0:display,0x800E6F24:self.status_service})
        # Hammer check and real body/event/Wait functions must execute, not old fixture sinks.
        for address in (0x800F3794,0x800E0830,0x800E02A8,0x8013E1C8,0x800DEE98):c.traps.pop(address,None)
        return c

    def status_service(self,c):
        action,caller = c.r[5],c.r[31]-8
        allowed = {0x8013DD80:(0xE0,0xE1),0x8013E040:(0xE2,0xE3),0x8013E224:(0xA,)}
        self.assertIn(caller,allowed); self.assertIn(action,allowed[caller])
        self.assertEqual((c.r[4],c.r[6],c.r[7],c.read(c.r[29]+0x10)),(M.O,0,0x3F800000,0))
        self.assertEqual((c.read(M.O+0x84),c.read(M.FP+4),c.read(M.FP+8)),(M.FP,M.O,self.own_id))
        self.assertEqual(c.read(M.FP+0xA0C),0)
        if action == 0xA:
            binary,index,flags = self.idle['binary'],self.idle['index'],1
            events = self.retained_event_base+0x6C
        else:
            slot = 'ENTRANCE_ARRIVE' if action<0xE2 else 'ENTRANCE_SETTLE'
            binary,index,flags = self.carriers[slot],self.entry_original[action]['index'],C.ENTRY_FLAGS
            events = c.start_event if action<0xE2 else c.end_event
        pointers,unused = F.FT.pointer_array(binary,0)
        self.assertEqual(len(pointers),26)
        c.entry_requests.append(dict(action=action,caller=caller,frame=0,speed=1,preserve=0,
                                     index=index,flags=flags,actual_compiled_File=False))
        c.map(M.SCRIPT,binary)
        for i,offset in enumerate(pointers):c.write(M.ARRAY+i*4,0 if offset is None else M.SCRIPT+offset)
        saved = c.r.copy(),c.f.copy(),c.hi,c.lo,c.condition
        old_read=c.read; array_indices=set()
        def resource_read(address,size=4,*,instruction=False):
            value=old_read(address,size,instruction=instruction)
            if not instruction and M.ARRAY<=address<M.ARRAY+26*4:
                array_indices.add((address-M.ARRAY)//4)
            return value
        try:
            c.read=resource_read
            c.r[29]-=0x100; c.r[17]=M.FP; c.r[16]=M.O; c.r[11]=action
            c.ordinary(0x800E6F9C)
            c.r[16]=0; c.run(0x800E7110,stop_at=0x800E714C,limit=160000)
            c.r[24]=c.read(M.FP+0x191,1); c.r[1]=0
            c.run(0x800E7240,stop_at=0x800E72C8,limit=160000)
            c.r[17]=M.FP; c.run(0x800E7178,stop_at=0x800E719C,limit=160000)
            c.write(M.FP+0x28,index); c.write(M.FP+0x9CC,M.ARRAY); c.write(PARAM+8,flags)
            c.write(c.r[29]+0x24,PARAM); c.r[17]=M.FP
            c.run(0x800E75A8,stop_at=0x800E766C,limit=200000)
            c.write(c.r[29]+0x84,M.ATTR); c.write(c.r[29]+0x90,M.O)
            c.write(c.r[29]+0x98,0); c.float_at(c.r[29]+0x9C,1.)
            c.run(0x800E766C,stop_at=0x800E7848,limit=200000)
            count = 260 if action!=0xA else 250
            self.assertEqual(array_indices,set(range(26 if action!=0xA else 25)))
            self.assertEqual({c.read(M.AOBJS+i*0x24+5,1) for i in range(count)},{0})
            c.write(M.FP+0x86C,events); c.float_at(M.FP+0x868,1.)
            c.run(0x800E0830,a0=M.O,limit=160000)
            c.entry_resource_resets.append(dict(action=action,AObjs_reset=count,flags=flags,
                TransN=c.read(M.FP+0x8EC),TopN_child=c.read(M.TOP+0x10),
                first_body_parent=c.read(M.NODES+0x14),native_GObj_clock_word=c.read(M.O+0x78),
                actual_native_array_indices=sorted(array_indices)))
        except BaseException:
            if self.fault is None:
                self.fault=F.fault_context(c,'Unbound Mundo entry resource failure BEFORE caller register/read restore')
            raise
        finally:
            c.read=old_read
            c.r[:],c.f[:],c.hi,c.lo,c.condition = saved

