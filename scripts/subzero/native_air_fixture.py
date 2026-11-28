"""Full25 native fixture for fresh captured53-clip Sub-Zero bindings.

Native loading/player/model/physics methods are carried from executed v10;
only resource resolution now uses independently checked compiled parameter
and File tables. Graphics construction/cache and audio devices stay explicit.
This mixin has no inherited test methods and never reads a shared build fallback.
"""
import argparse,hashlib,json,math,os,re,struct,sys,traceback
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT),str(ROOT/'tests'),str(ROOT/'scripts/ssb64_model')]
import model_files as MF
from tests import test_subzero_ice as ice
from tests import test_subzero_dash_runtime as dash
from tests import test_subzero_special_runtime as native
from tests.blitz_mips import float_word,word_float,signed
from scripts.subzero.probe_air_native import AirRom,Case,basic,root_actor,TRS,HNODE,HPART,XOBJ,AOBJS,SCRIPT,PARAM,MOTION
from scripts.subzero.air_data import SLOTS
from scripts.subzero.air_layout import split_body
from scripts.subzero.native_specials import local
from scripts.blitz_humanoid.animation import decode_tracks,unpack_pose
from scripts.blitz_humanoid.profile import chain,target
O,FP,TOP,ATTR=native.O,native.FP,native.TOP,native.ATTR
NODES,BODY_AOBJS,PARTS,BODY_SCRIPT,ARRAY,COMMON,DESC=(0x81030000,0x81110000,0x81118000,0x81340000,0x81360000,0x81361000,0x81362000)
PART_MAIN,PART_MODEL=0x81400000,0x81410000

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def snapshot(c):return c.r.copy(),c.f.copy(),c.hi,c.lo,c.condition
def restore(c,saved):c.r[:],c.f[:],c.hi,c.lo,c.condition=saved

# Primary objman.c function boundaries, checked against this own112639 ROM.
# https://raw.githubusercontent.com/VetriTheRetri/ssb-decomp-re/main/src/sys/objman.c
# Source SHA65827df0a5de50300e9874cb1f008bebe009732315dc1c779f53f5f3ea07faf6.
RESIDENT_TEXT=(
 (0x80007E04,0x80007F84,'832180c48c899ff1798ab0072b290ba60517788298968f3e66dbb9c3718d7018'),
 (0x80008E78,0x80009010,'998696be5bf1af4df1fdb764d3a0fe1dabed17bf62ce50efaed50fd0f3122d1e'),
 (0x800090DC,0x8000926C,'cca5fee7ed59c382a812bd56b406dd384b55a473042de13b0420371356c9f0a7'),
 (0x8000BD54,0x8000BD8C,'507b72829124956eeadf630ce79363507f9b93a5d71813708d359a56009c745b'),
 # Exact gcGetTreeDObjNext + gcSetAnimSpeed text. The actual status loader
 # calls this only when requested speed differs from the current TopN speed.
 # Primary: https://raw.githubusercontent.com/VetriTheRetri/ssb-decomp-re/main/src/sys/objanim.c
 # Source SHAeddedabd7aaffb4090e01fe0edcfac77f4262f42b91a3fe8faeddae2e3356dde.
 (0x8000BAA0,0x8000BB4C,'47f1d798902c317cbc8106b930711b6100397ce74679084c92e9d2a80b29deea'))

class FullAirRom(AirRom):
 @staticmethod
 def offset(address):
  if any(lo<=address<hi for lo,hi,unused in RESIDENT_TEXT):return address-0x7FFFF400
  if 0x8003DD64<=address<0x8003DD6C:return address-0x7FFFF400
  if 0x8003DD70<=address<0x8003DD74:return address-0x7FFFF400
  if 0x8003DDD4<=address<0x8003DDD8:return address-0x7FFFF400
  if 0x800C8CB8<=address<0x800C8DB4:return address-0x80084620
  return AirRom.offset(address)

def verify_new_resident_text(case):
 for lo,hi,pin in RESIDENT_TEXT:
  case.assertEqual(hashlib.sha256(case.rom.block(lo,hi-lo)).hexdigest(),pin)
 # Real entry/opcode witnesses cover pool get/free, AObj append/remove,
 # material construction/clearing. NO added resident BSS/data fallback.
 for address,word in ((0x80007E04,0x3C068004),(0x80007E80,0x8C8E006C),(0x80007E90,0x8C8E0090),(0x80007EB0,0x3C028004),(0x80007EDC,0x3C068004),(0x80007F58,0x3C028004),(0x80008E78,0x27BDFFE0),(0x80008EE4,0x27BDFFE0),(0x80008F44,0x27BDFFE0),(0x80008FB0,0x27BDFFE0),(0x800090DC,0x27BDFFE8),(0x800091F4,0x27BDFFD8)):
  case.assertEqual(case.rom.word(address),word)
 case.assertEqual(hashlib.sha256(case.rom.block(0x800C8CB8,0xFC)).hexdigest(),'25acedd981663f7c43dc8022a132b8423ba0fc57d790fe270157835dcacb749e')
 case.assertEqual(case.rom.word(0x800C8CB8),0x27bdffc0)
 # Actual MObj.anim_wait initialization reads the captured immutable NULL sentinel.
 for address,word in((0x800091A0,0x3C018004),(0x800091C8,0xC426DD70),(0x800091D8,0xE4A60098),(0x8003DD70,0xFF7FFFFF),(0x8000BD54,0x8C820090),(0x8000BD7C,0xC424DDD4),(0x8000BD84,0x03E00008),(0x8000BD88,0xE4840098),(0x8003DDD4,0xFEFFFFFF)):case.assertEqual(case.rom.word(address),word)
 # Complete source-justified AObj removal literals; no mutable/global fallback.
 case.assertEqual(case.rom.block(0x8003DD64,8),bytes.fromhex("ff7fffffff7fffff"))
 for address,word in((0x80008F28,0xC424DD64),(0x80008FF4,0xC424DD68)):case.assertEqual(case.rom.word(address),word)
 # The preceding body AddAnim function/constant are inherited exact mappings.
 for address,word in((0x8000BD50,0xE4840074),(0x8003DDD0,0xFEFFFFFF)):
  case.assertEqual(FullAirRom.offset(address),AirRom.offset(address));case.assertEqual(case.rom.word(address),word)
 for address,word in((0x8000BAA0,0x8C820010),(0x8000BACC,0x8C820014),(0x8000BB04,0x27BDFFD8),(0x8000BB14,0x8C900074),(0x8000BB18,0x4485A000),(0x8000BB24,0xE6140078),(0x8000BB28,0x0C002EA8),(0x8000BB44,0x03E00008),(0x8000BB48,0x27BD0028),
                     (0x800E77DC,0x8FA80090),(0x800E77E0,0xC7B0009C),(0x800E77E8,0xC5320078),(0x800E77EC,0x46128032),(0x800E77F4,0x45030005),(0x800E77FC,0x44058000),(0x800E7800,0x0C002EC1),(0x800E7804,0x01002025)):
  case.assertEqual(case.rom.word(address),word)
 speed_words=[case.rom.word(a)for a in range(0x8000BAA0,0x8000BB4C,4)]
 case.assertEqual([w for w in speed_words if w>>26==3],[0x0C002EA8])
 case.assertFalse(any(w>>26==15 for w in speed_words),'Exact speed/tree closure has no global literal loads')
 for address in (0x8000BA9C,0x8000BB4C,0x8003DD60,0x8000BD8C,0x8003DDD8,0x8003DD6C,0x8003DD74,0x80000400,0x80004980,0x80023624,0x80046A20,0x80046A24,0x80046A28,0x80046A2C,0x80046F88,0x8004FFFC):
  with case.assertRaises(ValueError):FullAirRom.offset(address)


def body_actor(case,row,spec,binary,facing):
    root=row['hidden_roots'];c=root_actor(case,row,bytes.fromhex(root[0]['program']['executed_hex']),facing)if root else basic(case,facing)
    c.map(NODES,bytes(25*0x100));c.map(BODY_AOBJS,bytes(25*10*0x24));c.map(PARTS,bytes(25*0x80));c.map(BODY_SCRIPT,binary);c.map(ARRAY,bytes(26*4));c.map(COMMON,bytes(32));model=(case.package/'character.bin').read_bytes();start=case.profile['descriptor']['high_offset'];descriptor=model[start:start+25*44]+(0x12).to_bytes(4,'big')+bytes(40);c.map(DESC,descriptor);c.map(0x80130100,case.rom.block(0x80130100,0x74));c.write(COMMON,DESC);c.write(ATTR+0x2D4,COMMON);c.write(FP+0xE,1,1)
    for i in range(4,30):c.write(FP+0x8E8+i*4,0)
    c.write(FP+0x8E8,TOP);c.write(TOP+4,O);c.write(TOP+0x14,1);c.write(TOP+0x6C,0);c.write(TOP+0x74,0xFF7FFFFF);c.float_at(TOP+0x78,1.);c.float_at(TOP+0x34,facing*math.pi/2);c.write(FP+0x24,row['action']);c.write(FP+0x28,row['index']);c.write(FP+0x198,spec['native_flags']);c.write(FP+0x9CC,ARRAY);c.write(FP+0x86C,0);c.float_at(FP+0x868,1.)
    children={}
    for j in case.profile['joints'][:25]:children.setdefault(j['parent'],[]).append(j['index'])
    parent=HNODE if root else TOP;c.write(TOP+0x10,HNODE if root else NODES);c.write(TOP+8,0)
    if root:
        # Reconstruct the attached pre-loader tree with actual25 body nodes;
        # the native TransN detacher below then reparents this real body tree.
        c.write(HNODE+0x14,TOP);c.write(HNODE+0xC,0);c.write(HNODE+8,0);c.write(HNODE+0x10,NODES)
    for i,j in enumerate(case.profile['joints'][:25]):
        node=NODES+i*0x100;first=BODY_AOBJS+i*10*0x24;cache=PARTS+i*0x80;siblings=children[j['parent']];at=siblings.index(i);c.write(FP+0x8E8+(i+4)*4,node);c.write(node+4,O);c.write(node+0x14,parent if j['parent']is None else NODES+j['parent']*0x100);c.write(node+0xC,NODES+siblings[at-1]*0x100 if at else 0);c.write(node+8,NODES+siblings[at+1]*0x100 if at+1<len(siblings)else 0);c.write(node+0x10,NODES+children[i][0]*0x100 if children.get(i)else 0);c.write(node+0x6C,first);c.float_at(node+0x78,1.);c.write(node+0x84,cache);c.write(cache+0xD,i+4,1)
        for off in TRS:c.float_at(node+off,999.+i)
        for t in range(10):a=first+t*0x24;c.write(a,a+0x24 if t<9 else 0);c.write(a+4,t+1,1);c.write(a+5,2,1);c.float_at(a+0x10,9999.)
    for i in range(26):c.write(ARRAY+i*4,BODY_SCRIPT+(int.from_bytes(binary[i*4:i*4+4],'big')&65535)*4)
    c.traps[0x800EB648]=lambda cpu:None # Graphics/FTParts cached transform refresh only.
    c.air_row=row;c.air_spec=spec;c.body_root=bool(root);c.source_binary=binary
    return c


def load_body(case,c):
    saved=(c.r.copy(),c.f.copy(),c.hi,c.lo,c.condition)
    try:
        c.r[29]-=0x100;c.r[17]=FP;c.r[16]=HNODE if c.body_root else 0;c.write(c.r[29]+0x84,ATTR);c.write(c.r[29]+0x90,O);c.write(c.r[29]+0x98,0);c.float_at(c.r[29]+0x9C,1.);case.assertEqual(case.rom.word(0x800E6F9C),0xAE2B0024);c.r[11]=c.air_row['action'];c.ordinary(0x800E6F9C);c.run(0x800E766C,stop_at=0x800E780C,limit=200000)
        case.assertEqual({c.read(BODY_AOBJS+(i*10+t)*0x24+5,1)for i in range(25)for t in range(10)},{0})
        if c.body_root:
            expected=BODY_SCRIPT+(int.from_bytes(c.source_binary[:4],'big')&65535)*4;case.assertEqual(c.read(HNODE+0x70),expected,'Actual extra-root loader must use the new mixed pointer table, not the prior root_actor script');c.loaded_root_script=expected
        if c.air_row['flags']&0x40000000:c.r[17]=FP;c.run(0x800E7808,stop_at=0x800E7844,limit=200000)
        case.assertEqual(c.read(NODES+0x14),HNODE if c.air_row['flags']&0x80000000 else TOP)
        c.traps.pop(0x800E0830,None);c.write(FP+0x86C,0);c.float_at(FP+0x868,1.);c.run(0x800E0830,a0=O,limit=300000)
    finally:c.r[:],c.f[:],c.hi,c.lo,c.condition=saved


def actual_body(case,c):
    matrices=[]
    for i,j in enumerate(case.profile['joints'][:25]):
        m=np.asarray(local(tuple(c.float_at(NODES+i*0x100+off)for off in TRS)));matrices.append(m if j['parent']is None else matrices[j['parent']]@m)
    return matrices



class AirNativeFixture:
    # This mixin deliberately inherits no old unittest test methods.
    fixture=dash.SubZeroDashCompiledTests.fixture
    actor_size=dash.SubZeroDashCompiledTests.actor_size
    label=native.SubZeroSpecialCompiledTests.label
    script=native.SubZeroSpecialCompiledTests.script
    record=native.SubZeroSpecialCompiledTests.record
    def binding(self,slot,action=None):
        if slot in SLOTS:
            row=self.ref['routes']['SHIELD_JUMP_SQUAT']if action==0x15 else self.ref['routes'][slot]
            wanted_action=row['action'];expected_flags=self.air['motion_tuning'][slot]['native_flags']
        else:
            wanted_action=0x10 if slot=='RUN'else 0xA
            row=None;expected_flags=1
        words=[self.rom.word(self.record(wanted_action)+i*4)for i in range(5)];index=words[0]>>22
        array=self.rom.word(self.struct+0x64);file,command,flags=[self.rom.word(array+index*12+i*4)for i in range(3)]
        self.assertEqual(file,self.files[slot]);self.assertEqual(flags,expected_flags)
        if row:
            self.assertEqual(index,row['index']);self.assertEqual(command,row['command']);self.assertEqual(words[1:],row['callbacks'])
        binary=bytes(self.table[file].extract('data'));self.assertEqual(binary,(self.package/'animations'/(slot+'.bin')).read_bytes());self.assertEqual((self.table[file].tbl,self.table[file].res),(0,None))
        if slot in SLOTS:self.assertEqual(hashlib.sha256(binary).hexdigest(),self.air['actions'][slot]['sha256'])
        self.binding_rows.append(dict(slot=slot,action=wanted_action,index=index,file=file,command=command,flags=flags,callbacks=words[1:],actual_captured_File_definition=True))
        return dict(slot=slot,action=wanted_action,index=index,file=file,command=command,flags=flags,binary=binary,actual_compiled_resource_only=True)

    def body_tracks(self,slot):
        return self.data[slot]['tracks']if slot in SLOTS else decode_tracks(self.binding(slot)['binary'],26)


    def relocate_parts(self,c):
        main=bytearray(self.main);model=bytearray(self.model);internal=chain(self.main,self.profile['donor']['main']['table_head']);external=set(chain(self.main,self.profile['donor']['main']['resource_head']))
        for field in internal:
            destination=target(self.main,field);self.assertLess(destination,len(main));struct.pack_into('>I',main,field,PART_MAIN+destination)
        for field in chain(self.model,self.profile['donor']['character']['table_head']):
            destination=target(self.model,field);self.assertLess(destination,len(model));struct.pack_into('>I',model,field,PART_MODEL+destination)
        for variant in self.profile['visuals']['model_variants']:
            for key in('field','material_field','costume_animation_field','animation_field'):
                field=variant[key]
                if field in external:
                    destination=target(self.main,field);self.assertLess(destination,len(model));struct.pack_into('>I',main,field,PART_MODEL+destination)
                else:self.assertEqual(int.from_bytes(self.main[field:field+4],'big'),0)
        field=self.attrs+0x328;self.assertIn(field,internal);container=target(self.main,field);self.assertEqual(container,self.profile['visuals']['model_parts_offset']);c.map(PART_MAIN,main);c.map(PART_MODEL,model);c.write(ATTR+0x328,PART_MAIN+container)
        # Actual fighter constructor kind and Costumes hook bookkeeping.
        self.assertEqual([self.rom.word(a)for a in(0x800D7F64,0x800D7F68,0x800D7F6C,0x800D7F70,0x800D7F74)],[0x240403E8,0x00002825,0x24060003,0x0C00265A,0x3C078000]);c.write(O,0x3E8)
        scratch=self.labels['Costumes.check_for_custom_costume_.image_index'];self.assertEqual(self.labels['Costumes.check_for_custom_costume_.special_part_index'],scratch+2);self.assertEqual(self.rom.word(scratch),0x0000FFFF);c.map(scratch,self.rom.block(scratch,4))
        self.assertEqual([self.rom.word(a)for a in(0x80007E08,0x80007E1C,0x80007E58,0x80007EB4,0x80007EC0,0x80007EE0,0x80007EF4,0x80007F30,0x80007F5C,0x80007F68)],[0x24C66A20,0x24040024,0x24A56A24,0x24426A20,0x24636A24,0x24C66A28,0x240400A8,0x24A56A2C,0x24426A28,0x24636A2C])
        for address,count,stride in((0x81500000,64,0xA8),(0x81510000,512,0x24)):
            pool=bytearray(count*stride)
            for i in range(count-1):struct.pack_into('>I',pool,i*stride,address+(i+1)*stride)
            c.map(address,pool)
        c.map(0x80046A20,struct.pack('>4I',0x81510000,260,0x81500000,0));ordinary=c.ordinary
        def observe(pc):
            if pc==0x800E8C70:self.material_rows.append(dict(event='actual_native_SetModelPartID',action=c.read(FP+0x24),clock=c.float_at(O+0x78),engine_joint=c.r[5],variant=signed(c.r[6])))
            if pc==0x800090DC:
                self.assertEqual(c.r[31],0x800C8D0C);self.assertIn(c.r[4],[NODES+i*0x100 for i in range(25)]);self.assertGreaterEqual(c.r[5],PART_MODEL);self.assertLessEqual(c.r[5]+0x78,PART_MODEL+len(self.model));self.material_rows.append(dict(event='actual_native_MObj_allocation',engine_joint=4+(c.r[4]-NODES)//0x100,captured_model_source_offset=c.r[5]-PART_MODEL))
            if pc in(0x80007E04,0x80007EDC):self.assertNotEqual(c.read(0x80046A20 if pc==0x80007E04 else 0x80046A28),0,'Bounded actual GC pool exhausted')
            return ordinary(pc)
        c.ordinary=observe
        for i,display in self.selected_displays.items():c.write(NODES+i*0x100+0x50,display)


    def actor(self,slot,facing=1,action=None):
        # Construct a full25 carrier-capable tree once at the explicit GC
        # boundary. Every requested initial pose then runs the actual native
        # selector/eject/add/reset/load path from this prior TransN state.
        row=self.ref['routes']['RUN_TURN'];binding=self.binding('RUN_TURN');c=body_actor(self,row,self.air['motion_tuning']['RUN_TURN'],binding['binary'],facing);load_body(self,c);c.air_slot='RUN_TURN';c.native_requests=[]
        # Native bit31 creates Root2 BEFORE bit30 ejects old TransN. Keep
        # two bounded DObj/FTParts/XObj/AObj slots distinct while both live.
        c.root_pool={HNODE:(HPART,XOBJ,AOBJS),0x81024000:(0x81024400,0x81024800,0x81205000)}
        for node,(parts,xobj,aobjs)in c.root_pool.items():
            if node==HNODE:continue
            c.map(parts,bytes(0x100));c.map(xobj,bytes(0x100));c.map(aobjs,bytes(10*0x24))
            for track in range(10):
                entry=aobjs+track*0x24;c.write(entry,entry+0x24 if track<9 else 0);c.write(entry+4,track+1,1)
        def allocate(cpu):
            self.assertEqual((cpu.r[4],cpu.r[5]),(O,0));live={cpu.read(FP+0x8E8+engine*4)for engine in(1,2,3)}-{0};free=[node for node in cpu.root_pool if node not in live];self.assertTrue(free,'Bounded two-root constructor pool exhausted');node=free[0];cpu.map(node,bytes(0x100));cpu.write(node+4,O);cpu.write(node+0xC,TOP);cpu.write(TOP+8,node);cpu.write(node+0x14,1);cpu.write(node+0x74,0xFF7FFFFF);cpu.float_at(node+0x78,1.)
            for off in(0x40,0x44,0x48):cpu.float_at(node+off,1.)
            cpu.last_created_root=node;cpu.r[2]=node;cpu.root_events.append(('create',node));self.root_allocation_rows.append(dict(allocated=node,distinct_live_roots_before=sorted(live)))
        def parts(cpu):
            node=cpu.last_created_root;self.assertIn(node,{cpu.read(FP+0x8E8+engine*4)for engine in(1,2,3)});address=cpu.root_pool[node][0];cpu.map(address,bytes(0x80));cpu.r[2]=address
        def matrix(cpu):
            node=cpu.r[4];self.assertIn(node,cpu.root_pool);self.assertEqual((cpu.r[5],cpu.r[6]),(0x4B,cpu.read(FP+0x149,1)));address=cpu.root_pool[node][1];cpu.map(address,bytes(0x100));cpu.write(node+0x58,address);cpu.write(address+4,0x4B,1);cpu.r[2]=address;cpu.matrix_allocations.append(dict(node=node,kind=0x4B,constructor_argument=cpu.r[6]))
        c.traps[0x800092D0]=allocate;c.traps[0x800D7604]=parts;c.traps[0x80008CC0]=matrix
        def graphic(cpu):
            self.assertEqual(cpu.r[4],O);cpu.r[2]=0 # Noncontact graphics constructor/output only.
        c.traps[0x800EABDC]=graphic;c.map(MOTION,self.motion);self.relocate_parts(c)
        self.install_sound_boundary(c)
        def status(cpu):
            action=cpu.r[5];slot=next((s for s in SLOTS if action in self.air['motion_tuning'][s]['native_actions']),None)
            if slot is None:slot={0x10:'RUN',0xA:'IDLE'}[action]
            start=word_float(cpu.r[6]);rate=word_float(cpu.r[7]);preserve=cpu.read(cpu.r[29]+0x10);self.assertEqual(cpu.r[4],O);cpu.native_requests.append(dict(action=action,slot=slot,start=start,rate=rate,preserve=preserve));self.load(cpu,slot,action,start,rate)
        c.traps[0x800E6F24]=status
        for i in range(25):
            for off in TRS:c.float_at(NODES+i*0x100+off,777.+i)
        self.load(c,slot,action)
        return c


    def install_sound_boundary(self,c):
        # Observed native opcode38 FGM hook only. This is device I/O; the
        # actual caller never consumes V0 and returns directly to dispatch end.
        caller=self.labels['Sonic.classic_fgm_patch_1_._end']
        self.assertEqual(caller,0x8056D5DC)
        for address,word in((caller,0x0C009A70),(caller+4,0),(caller+8,0x08037E1F),(caller+12,0),(0x800DF878,0x3084FFFF),(0x800DF87C,0x10000286),(0x800DF880,0x8FBF002C)):
            self.assertEqual(self.rom.word(address),word)
        def sound_io(cpu):
            self.assertEqual((cpu.pc,cpu.r[31]),(0x800269C0,caller+8),'Unsupported sound-device caller must fail closed')
            self.assertEqual(cpu.r[17],FP);self.assertEqual(cpu.read(O+0x84),FP)
            self.assertEqual(cpu.read(FP+8),self.own_id)
            action=cpu.read(FP+0x24);self.assertIn(action,{r['action']for r in self.ref['routes'].values()})
            cursor=cpu.read(FP+0x86C);offset=cursor-MOTION
            self.assertGreaterEqual(offset,4);self.assertLessEqual(offset,len(self.motion))
            raw=int.from_bytes(self.motion[offset-4:offset],'big')
            self.assertEqual(raw&0xFFFF0000,0x38000000,'Only traced native opcode38 FGM path is a device boundary')
            self.assertEqual(cpu.read(cursor-4),raw);self.assertEqual(cpu.r[4],raw&0xFFFF)
            self.sound_rows.append(dict(event='opcode38_device_IO_only',action=action,clock=cpu.float_at(O+0x78),caller_RA=cpu.r[31],raw_event=raw,raw_motion_offset=offset-4,actual_FGM=cpu.r[4],returned_unused_result=0,unconditional_native_dispatch_end=True,audible_playback_or_voice_handle_not_claimed=True))
            cpu.r[2]=0
        # Separately observed VOICE request. Unlike opcode38, native code
        # owns the returned pointer; exercise its documented unavailable path.
        for address,word in((0x800E8104,0x0C009A70),(0x800E8108,0x30A4FFFF),(0x800E810C,0x8FA60018),(0x800E8110,0x10400004),(0x800E8114,0xACC20A18),(0x800E8118,0x944F0026),(0x800E8124,0xA4C00A1C)):
            self.assertEqual(self.rom.word(address),word)
        pending_voice=[None];ordinary=c.ordinary
        def observe_voice_return(pc):
            if pc in(0x800E8114,0x800E8124):
                row=pending_voice[0];self.assertIsNotNone(row,'Native VOICE return must follow the bounded NULL service')
                self.assertEqual(c.r[6],FP);self.assertEqual(c.r[2],0)
                value=ordinary(pc)
                if pc==0x800E8114:
                    self.assertEqual(c.read(FP+0xA18),0);row['native_pointer_store_executed']=True
                else:
                    self.assertTrue(row.get('native_pointer_store_executed'));self.assertEqual(c.read(FP+0xA1C,2),0);row['native_NULL_branch_and_ID_clear_executed']=True;pending_voice[0]=None
                return value
            return ordinary(pc)
        c.ordinary=observe_voice_return
        def voice_unavailable(cpu):
            self.assertEqual((cpu.pc,cpu.r[31]),(0x800269C0,0x800E810C))
            self.assertEqual((cpu.r[17],cpu.r[6],cpu.read(O+0x84),cpu.read(FP+8)),(FP,FP,FP,self.own_id))
            cursor=cpu.read(FP+0x86C);offset=cursor-MOTION
            self.assertGreaterEqual(offset,4);self.assertLessEqual(offset,len(self.motion));raw=int.from_bytes(self.motion[offset-4:offset],'big')
            self.assertEqual(raw,0x44000161);self.assertEqual(cpu.read(cursor-4),raw);self.assertEqual((cpu.r[4],cpu.r[5]),(0x161,0x161));self.assertIn(cpu.read(FP+0x24),(0x18,0x19))
            self.assertIsNone(pending_voice[0]);row=dict(event='opcode44_voice_unavailable_NULL_device_boundary',action=cpu.read(FP+0x24),clock=cpu.float_at(O+0x78),caller_RA=cpu.r[31],raw_event=raw,raw_motion_offset=offset-4,actual_FGM=cpu.r[4],voice_pointer_before=cpu.read(FP+0xA18),voice_ID_before=cpu.read(FP+0xA1C,2),returned_unavailable_voice_pointer=0,native_pointer_store_executed=False,native_NULL_branch_and_ID_clear_executed=False,audible_playback_or_positive_voice_handle_not_claimed=True)
            pending_voice[0]=row;self.sound_rows.append(row);cpu.r[2]=0
        def device_io(cpu):
            if cpu.r[31]==0x800E810C:return voice_unavailable(cpu)
            return sound_io(cpu) # Every unsupported caller still fails here.
        self.assertNotIn(0x800269C0,c.traps);c.traps[0x800269C0]=device_io


    def selected_root(self,c):
        flags=c.read(FP+0x198);engine=2 if flags&0x80000000 else 1 if flags&0x40000000 else None
        if engine is None:return 0
        node=c.read(FP+0x8E8+engine*4);self.assertIn(node,c.root_pool);return node


    def load(self,c,slot,action=None,start=0.,rate=1.):
        binding=self.binding(slot,action);binary=binding['binary'];saved=snapshot(c)
        try:
            c.map(BODY_SCRIPT,binary)
            for i in range(26):c.write(ARRAY+i*4,BODY_SCRIPT+(int.from_bytes(binary[i*4:i*4+4],'big')&65535)*4)
            c.write(FP+0x9CC,ARRAY);c.write(FP+0x28,binding['index']);c.write(PARAM+8,binding['flags']);c.r[29]-=0x100;c.r[17]=FP;c.r[11]=binding['action'];self.assertEqual(self.rom.word(0x800E6F9C),0xAE2B0024);c.ordinary(0x800E6F9C);c.run(0x800E7178,stop_at=0x800E719C)
            c.write(c.r[29]+0x24,PARAM);c.run(0x800E75A8,stop_at=0x800E766C,limit=200000)
            if binding['flags']&0xC0000000:
                root=self.selected_root(c);c.write(root+0x6C,c.root_pool[root][2])
            # Preserve the actual selector's S0; ordinary/Root2 BGEZL skips
            # 7844 and converges at7848. TransN performs real detachment.
            self.assertEqual([self.rom.word(a)for a in(0x800E7810,0x800E7848)],[0x0543000D,0x30820001]);c.write(c.r[29]+0x84,ATTR);c.write(c.r[29]+0x90,O);c.float_at(c.r[29]+0x98,start);c.float_at(c.r[29]+0x9C,rate);c.run(0x800E766C,stop_at=0x800E7848,limit=300000)
            if binding['flags']&0xC0000000:
                c.loaded_root_script=c.read(self.selected_root(c)+0x70);self.assertEqual(c.loaded_root_script,BODY_SCRIPT+(int.from_bytes(binary[:4],'big')&65535)*4)
            c.write(FP+0x86C,0 if binding['command']==0x80000000 else MOTION+binding['command']);c.float_at(FP+0x868,rate);c.run(0x800E0830,a0=O,limit=300000);c.air_slot=slot
        finally:restore(c,saved)


    def advance(self,c):c.run(0x800E0830,a0=O,limit=300000)


    def verify_pose(self,c,slot,tick):
        tracks=self.body_tracks(slot);maximum=max(abs(c.float_at(NODES+i*0x100+off)-v)for i in range(25)for off,v in zip(TRS,unpack_pose(tracks[i].sample(tick))))
        self.assertLessEqual(maximum,.0001,(slot,tick,'actual25 native body TRS'));self.clock_rows.append(dict(slot=slot,resource_tick=tick,native_clock=c.float_at(O+0x78),maximum_local_TRS_error=maximum))
        for i in self.clouds:
            self.assertEqual(c.read(NODES+i*0x100+0x50),self.selected_displays[i],(slot,tick,i,'Actual model-part event must retain selected selected blue MK4 DL/textures'))
            self.assertEqual(c.read(NODES+i*0x100+0x54,1)&6,0,(slot,tick,i,'Selected741 surfaces must not become hidden or untextured'))
        if slot in('RUN_TURN','JUMP_B','AIR_JUMP_B'):
            expected=self.root_oracle[slot,int(tick),1]['actual_root_trs'];actual=[c.float_at(self.selected_root(c)+off)for off in TRS];error=max(abs(a-b)for a,b in zip(actual,expected));self.assertLessEqual(error,.003);self.root_rows.append(dict(slot=slot,tick=tick,actual_hidden_TRS=actual,maximum_error=error,actual_root_node=self.selected_root(c)))


    def world(self,c):
        body=actual_body(self,c);top=np.asarray(local(tuple(c.float_at(TOP+off)for off in TRS)));root=np.asarray(local(tuple(c.float_at(self.selected_root(c)+off)for off in TRS)))if c.read(FP+0x198)&0x80000000 else np.eye(4)
        return {i:points@(top@root@body[i])[:3,:3].T+(top@root@body[i])[:3,3]for i,points in self.clouds.items()}




def configure_air(cls,capture):
    """Configure only from one immutable fresh own53-clip captured ROM."""
    from scripts.subzero.air_stage import outer_guard,record_json
    from SSB import N64,SSBtbl
    capture=Path(capture).resolve();build=json.loads((capture/'build.json').read_text(encoding='utf-8-sig'));rom=Path(build['captured_rom']);symbols=Path(build['symbols'])
    if rom.parent.resolve()!=capture or symbols.parent.resolve()!=capture or sha(rom)!=build['rom_sha256'].lower()or sha(symbols)!=build['symbols_sha256'].lower():raise ValueError('Actual fresh captured ROM/symbol identities required')
    ice.ROM,ice.SYMBOLS=str(rom),str(symbols)
    dash.SubZeroDashCompiledTests.setUpClass.__func__(cls)
    cls.rom=FullAirRom(rom);cls.struct=cls.labels['Character.SUBZERO_character_struct']
    expected_clips=53
    if cls.manifest.get('own_original_menus'):
        from scripts.subzero.menu_contract import outer_guard as menu_guard
        menu_guard(cls.package)
        expected_clips=59
    elif cls.manifest.get('own_taunt'):
        from scripts.subzero.taunt_stage import outer_guard as taunt_guard
        taunt_guard(cls.package)
        expected_clips=54
    if not cls.manifest.get('own_air_motions')or len(cls.manifest['animations'])!=expected_clips:raise ValueError('Requires fresh compiled air source inputs with an explicitly validated inventory, never an old ROM substitute')
    cls.proof,cls.prior72=outer_guard(cls.package)
    cls.air=record_json(cls.proof,'authoring');cls.ref=record_json(cls.proof,'reference');cls.phase=record_json(cls.proof,'native_phase');cls.audit=record_json(cls.proof,'audit')
    if not cls.manifest.get('own_air_motions')or len(cls.manifest['animations'])!=expected_clips or cls.own_id!=int(build['fighter_id'],16):raise ValueError('Fresh own air capture and validated current inventory required')
    cls.files={n:int(v,16)for n,v in re.findall(r'constant SUBZERO_ANIM_([A-Z0-9_]+)\(0x([0-9A-Fa-f]+)\)',(capture/'File.asm').read_text(encoding='utf-8'))}
    cls.table=SSBtbl.fromROM(N64(cls.rom.data));cls.motion=bytes(cls.table[cls.rom.word(cls.struct+4)].extract('data'));cls.model=(cls.package/'character.bin').read_bytes();cls.root_oracle={(r['slot'],r['tick'],r['initial_facing']):r for r in cls.phase['root_rows']}
    cls.data={}
    for slot in SLOTS:
        body=bytes.fromhex(cls.proof['strict_body_hex'][slot]);binary=(cls.package/'animations'/(slot+'.bin')).read_bytes();cls.data[slot]=dict(binary=binary,tracks=split_body(slot,binary,body,cls.ref))
    fighter=MF.load(cls.package/'main.bin',cls.package/'character.bin',main_int_head=cls.profile['donor']['main']['table_head'],main_ext_head=cls.profile['donor']['main']['resource_head'],char_int_head=cls.profile['donor']['character']['table_head']);detail=fighter.details['hi'];geometry,unused=MF.decode_model(fighter,detail['joints'],detail['mobjs'],[(j.index,j.dl)for j in detail['joints']])
    if len(geometry.tris)!=741:raise ValueError('Fresh selected741-face native model required')
    clouds={}
    for tri in geometry.tris:
        for corner in tri.corners:clouds.setdefault(corner[0],set()).add(tuple(corner[1]))
    cls.clouds={i:np.asarray(sorted(v),float)for i,v in clouds.items()};fields=set(chain(cls.model,cls.profile['donor']['character']['table_head']));start=cls.profile['descriptor']['high_offset'];stride=cls.profile['descriptor']['stride_bytes']
    cls.selected_displays={i:PART_MODEL+target(cls.model,start+i*stride+4)if start+i*stride+4 in fields else 0 for i in range(25)}
    cls.binding_rows=[];cls.clock_rows=[];cls.root_rows=[];cls.material_rows=[];cls.root_allocation_rows=[];cls.sound_rows=[];cls.phase_rows=[];cls.runturn_rows=[];cls.ejection_rows=[];cls.interrupt_rows=[];cls.case_marks=[]
