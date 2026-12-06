"""Held fresh-capture entry binding adapter around the measured native fixture.

It reads the compiled own begin/events/File bytes at the dynamic fighter ID.
Initial ordinary Idle DObjs, resource selection, GC pools and cache refresh
remain the explicitly declared services. This is not a full actor/GPU claim.
"""
import math
from pathlib import Path
import struct
from types import SimpleNamespace

from scripts.drmundo import arrival_entry_fixture_v2 as N
from scripts.drmundo import arrival_package_v1 as K
from tests.blitz_mips import STOP

F,M=N.F,N.M


class Case(N.Case):
    def prepare_capture(self,capture,expected_dir):
        capture=Path(capture).resolve();build=K.read(capture/'build.json')
        rom,labels=Path(build['rom']),Path(build['symbols'])
        self.assertEqual(rom.parent.resolve(),capture);self.assertEqual(labels.parent.resolve(),capture)
        M.CONFIG=SimpleNamespace(rom=rom,symbols=labels)
        M.MundoMotionsCompiledTests.setUpClass.__func__(type(self))
        self.rom=N.EntryRom(rom);F.code_guard(self.rom);self.fault=None
        self.assertEqual(self.package.resolve(),(capture/'source-inputs').resolve())
        records,prior,exported=K.outer_guard(self.package,self.manifest)
        self.capture_before=K.inventory(self.package)
        self.assertEqual(self.own_id,int(build['fighter_id'],16))
        self.assertEqual((len(self.files),len(self.manifest['animations'])),(219,60))
        self.assertEqual(F.FT.joint_order(F.MF.load(self.package/'main.bin',self.package/'character.bin',
            self.profile['donor']['main']['table_head'],self.profile['donor']['main']['resource_head'],
            self.profile['donor']['character']['table_head']),0x40000001),[1,*range(4,29)])
        self.carriers={};self.entry_original={};self.decoded={}
        params=self.rom.word(self.struct+0x64)
        for slot,actions in K.B.SLOTS.items():
            raw=(self.package/'animations'/(slot+'.bin')).read_bytes();self.carriers[slot]=raw
            self.assertEqual(K.sha(self.package/'animations'/(slot+'.bin')),exported['actual60_source_exports'][slot])
            tracks=F.decode_tracks(raw,26);self.decoded[slot]=tracks[1:]
            for action in actions:
                row=[self.rom.word(self.record(action)+4*i)for i in range(5)]
                index=row[0]>>22;self.assertEqual(index,199+action-0xE0)
                self.assertEqual(tuple(row[1:]),N.CALLBACKS[action])
                file,event,flags=[self.rom.word(params+index*12+4*i)for i in range(3)]
                expected_event=self.labels['DrMundoArrival.'+('start_moves' if action<0xE2 else 'end_moves')]
                self.assertEqual((file,event,flags),(self.files[slot],expected_event,K.B.FLAGS))
                entry=self.table[file];self.assertEqual((entry.tbl,entry.res),(0,None))
                self.assertEqual(bytes(entry.extract('data')),raw)
                self.entry_original[action]=dict(index=index,actual_parameters=[file,event,flags],callbacks=row[1:])
        self.idle=self.binding('IDLE');self.decoded['IDLE']=F.decode_tracks(self.idle['binary'],26)
        self.entry_cell=self.labels['Character.entry_script.table']+self.own_id*4
        self.compiled_begin=self.labels['DrMundoArrival.begin_']
        self.assertEqual(self.rom.word(self.entry_cell),self.compiled_begin)
        self.start_event,self.end_event=(self.labels['DrMundoArrival.'+name]for name in ('start_moves','end_moves'))
        self.assertEqual(self.rom.block(self.start_event,len(N.V.START_EVENTS)),N.V.START_EVENTS)
        self.assertEqual(self.rom.block(self.end_event,len(N.V.END_EVENTS)),N.V.END_EVENTS)
        # Reassemble the existing source generator solely to verify code bytes.
        # Its temporary CODE range is NEVER executed or mapped by this adapter.
        expected_dir=Path(expected_dir);expected_dir.mkdir(parents=True,exist_ok=False)
        assembled,start,end=N.assemble(expected_dir,self.own_id)
        self.begin_bytes=assembled[:start-N.CODE]
        self.assertEqual(self.rom.block(self.compiled_begin,len(self.begin_bytes)),self.begin_bytes)
        self.tuning={**self.tuning,'ENTRANCE_ARRIVE':dict(action=0xA),'ENTRANCE_SETTLE':dict(action=0xA),'IDLE':dict(action=0xA)}
        self.retained_event_base=0x81404000
        return dict(fighter_id=self.own_id,rom_sha256=K.sha(rom),symbols_sha256=K.sha(labels),
            source_manifest_sha256=K.sha(self.package/'source-manifest.json'),entry_script_cell=self.entry_cell,
            actual_compiled_begin=self.compiled_begin,actual219_registered_files=True,
            actual_File_bytes_verified_native_File_DMA_service=True,complete_SetStatus_actor_cache_GPU_accepted=False)

    def binding(self,slot):
        # The existing initial-body construction service MUST load ordinary
        # Idle before native entry creates TransN. It never loads an entry
        # carrier under ordinary25 flags or claims a real actor constructor.
        self.assertIn(slot,('IDLE','ENTRANCE_ARRIVE'))
        row=[self.rom.word(self.record(0xA)+4*i)for i in range(5)];index=row[0]>>22
        file,command,flags=[self.rom.word(self.rom.word(self.struct+0x64)+12*index+4*i)for i in range(3)]
        self.assertEqual((index,file,command,flags),(4,self.files['IDLE'],0x6C,1))
        binary=bytes(self.table[file].extract('data'))
        self.assertEqual(binary,(self.package/'animations/IDLE.bin').read_bytes())
        return dict(index=index,file=file,command=command,flags=flags,binary=binary)

    def fixture(self,facing):
        c=super().fixture(facing,b'',self.start_event,self.end_event)
        removed=[(at,len(data))for at,data in c.regions if at in(N.CODE,self.entry_cell)]
        self.assertEqual(removed,[(N.CODE,0),(self.entry_cell,4)])
        c.regions[:]=[(at,data)for at,data in c.regions if at not in(N.CODE,self.entry_cell)]
        # The native initializer now reads the REAL compiled table cell, not
        # the unbound fixture's CODE override; only that obsolete override is removed.
        self.assertEqual(c.read(self.entry_cell),self.compiled_begin)
        read=c.read;last=None
        def observed(address,size=4,*,instruction=False):
            nonlocal last
            value=read(address,size,instruction=instruction)
            if instruction:
                if address!=last and address==self.compiled_begin:c.entry_native_counts['owned_begin']+=1
                last=address
            return value
        c.read=observed
        return c

    def status_service(self,c):
        super().status_service(c)
        request=c.entry_requests[-1]
        # All bytes were extracted and compared from this fresh capture above.
        # The native File/DMA lookup itself remains a declared service boundary.
        request['actual_compiled_File']=True
        request['native_File_DMA_lookup_executed']=False

    def map_retained_Idle(self,c):
        file=self.rom.word(self.struct+4);entry=self.table[file];raw=bytes(entry.extract('data'))
        self.assertEqual((file,len(raw),F.hashlib.sha256(raw).hexdigest()),
            (0xEB,7600,'38a29fd8db206e674c68c1ce1cf122703d185b6d6b67a10d264926d4d2534fda'))
        self.assertEqual(raw[0x6C:0x74],bytes.fromhex('BC00000300000000'))
        fields=list(F.MF.chain(raw,entry.tbl))+list(F.MF.chain(raw,entry.res))
        self.assertFalse(any(0x6C<=field<0x74 for field in fields))
        c.map(self.retained_event_base+0x6C,raw[0x6C:0x74])


def pose(case,c,slot,tick,facing,anchor,heap):
    # Same scalar/root/NULL and actual terminal parser predicates as the
    # accepted unbound protocol, consuming this capture's actual new Files.
    case.assertEqual((c.read(M.FP+8),c.read(M.FP+4),c.read(M.O+0x84)),(case.own_id,M.O,M.FP))
    case.assertEqual((c.read(M.FP+0x9D0),c.read(M.FP+0xA0C)),(heap,0))
    case.assertEqual([c.float_at(M.TOP+off)for off in(0x1C,0x20,0x24)],list(anchor))
    case.assertEqual((c.read(M.TOP+0x74),c.read(M.O+0x80)),(0xFF7FFFFF,0))
    case.assertEqual(N.signed(c.read(M.FP+0x44)),facing)
    case.assertAlmostEqual(c.float_at(M.TOP+0x34),facing*math.pi/2,delta=1e-6)
    case.assertEqual(c.read(M.FP+0xB24),0)
    terminal=slot!='IDLE' and tick==K.B.MENU[slot]['duration_ticks']
    maximum=0.
    for i in range(25):
        node=c.read(M.FP+0x8E8+(i+4)*4);case.assertEqual(node,M.NODES+i*0x100)
        actual=[c.float_at(node+off)for off in M.TRS]
        expected=list(F.unpack_pose(case.decoded[slot][i].sample(tick)))
        maximum=max(maximum,max(abs(a-b)for a,b in zip(actual,expected)))
        case.assertEqual(c.read(node+0x78),0x3F800000)
        case.assertEqual(c.float_at(node+0x7C),0 if terminal else tick)
        if terminal:
            case.assertEqual(c.read(node+0x74),0xFF7FFFFF);case.assertEqual(c.read(c.read(node+0x70),2),0)
    case.assertLessEqual(maximum,1e-4)
    trans=c.read(M.FP+0x8EC)
    if slot!='IDLE':
        case.assertEqual(trans,N.HNODE)
        case.assertEqual([c.float_at(trans+off)for off in M.TRS],[0.,0.,0.,0.,0.,0.,1.,1.,1.])
        case.assertEqual((c.read(trans+0x10),c.read(trans+0x14)),(0,M.TOP))
        case.assertEqual(c.float_at(trans+0x7C),0 if terminal else tick)
        if terminal:case.assertEqual(c.read(trans+0x74),0xFF7FFFFF)
        case.assertEqual(c.read(M.FP+0x198),K.B.FLAGS)
    else:
        case.assertEqual(trans,0);case.assertEqual(c.read(M.FP+0x198),1)
        case.assertEqual((c.read(M.FP+0x14C),c.read(M.FP+0xEC)),(0,73))
        case.assertEqual(c.read(M.NODES+8),0)
        case.assertEqual(c.read(M.FP+0x191,1)&0x4F,0);case.assertEqual(c.read(M.FP+0x18E,1)&0x90,0)
    case.assertEqual((c.read(M.NODES+0x14),c.read(M.TOP+0x10)),(M.TOP,M.NODES))
    return dict(slot=slot,tick=tick,status=c.read(M.FP+0x24),maximum_body_scalar_error=maximum,
        role_count=25,native_GObj_clock_word=c.read(M.O+0x78),TransN=trans)
