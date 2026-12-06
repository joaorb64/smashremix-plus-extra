"""Execute captured compiled sprite callbacks with declared native API boundaries.

The compiled Bomberman code executes in the existing fail-closed MIPS runner.
GC allocation/list updates, XObj allocation and GPU draw submission are explicit
fixture services. Native matrix math, full scheduling and live gameplay are
not established by these lifecycle checks. Run under the coordinator's lease.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import struct
import sys
from types import SimpleNamespace
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'tests')]
from blitz_mips import CompiledRom,Mips,STACK,symbols,float_word
from SSB import N64,SSBtbl

ROM_ENV=os.getenv('BOMBERMAN_SPRITE_ROM')
SYM_ENV=os.getenv('BOMBERMAN_SPRITE_SYMBOLS')
CONFIG=SimpleNamespace(rom=Path(ROM_ENV),symbols=Path(SYM_ENV))if ROM_ENV and SYM_ENV else None
OWNER,FP,TOP=0x81000000,0x81001000,0x81004000
OTHER,NEW_FP=0x81000200,0x81002400
RESOURCE=0x82000000
MAGIC=0x424D5350
LIVE_FIGHTERS,LIVE_SPRITES=0x800466FC,0x80046724


class SpriteRom(CompiledRom):
    @staticmethod
    def offset(address):
        if 0x80000400<=address<0x8003E000: return address-0x7FFFF400
        return CompiledRom.offset(address)


def relocated(raw,head,base):
    result=bytearray(raw); seen=set(); at=head
    while at!=0x3FFFC:
        if at in seen or not 0<=at<=len(raw)-4: raise ValueError('Captured sprite relocation chain invalid')
        seen.add(at); nxt,target=struct.unpack_from('>HH',raw,at)
        if target*4>=len(raw): raise ValueError('Captured sprite relocation target invalid')
        struct.pack_into('>I',result,at,base+target*4); at=nxt*4
    return result


@unittest.skipUnless(CONFIG,'Set matching BOMBERMAN_SPRITE_ROM and BOMBERMAN_SPRITE_SYMBOLS')
class BombermanSpriteCompiledTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rom=SpriteRom(CONFIG.rom); cls.labels=symbols(CONFIG.symbols)
        cls.fighter_struct=cls.labels['Character.BOMBERMAN_character_struct']
        cls.own_id=cls.rom.fighter_id(cls.fighter_struct)
        cls.pointer=cls.rom.word(cls.fighter_struct+0x40)
        cls.file_id=cls.rom.word(cls.fighter_struct+0x18)
        cls.table=SSBtbl.fromROM(N64(cls.rom.data))
        entry=cls.table[cls.file_id]
        cls.raw=bytes(entry.extract('data'))
        if entry.tbl!=0x14 or entry.res not in (None,0x3FFFC):
            raise AssertionError('Actual file7 relocation heads differ')
        magic,count,length,rows=struct.unpack_from('>4I',cls.raw,0)
        if (magic,count,length,rows)!=(MAGIC,3,len(cls.raw),0x10):
            raise AssertionError('Actual compiled file7 is not the matched sprite resource')
        cls.resource=relocated(cls.raw,0x14,RESOURCE)
        cls.cloak=cls.labels['Item.CloakingDevice.cloaked_players']
        # Verify each declared native service is the captured native entry.
        expected={0x80009968:0x27BDFFE0,0x800092D0:0x27BDFFE0,
                  0x80008CC0:0x27BDFFE8,0x80009A84:0x27BDFFE0,
                  0x80009DF4:0x27BDFFE0,0x80013E68:0x27BDFFE8}
        if any(cls.rom.word(a)!=w for a,w in expected.items()):
            raise AssertionError('Captured native service entry changed')

    def label(self,name,scope='BombermanSprites'):
        qualified=(scope+'.'+name).casefold()
        found=[v for k,v in self.labels.items()
               if k.casefold()==qualified or k.casefold().endswith('.'+qualified)]
        self.assertEqual(len(found),1,(scope,name));return found[0]

    def fixture(self,*,fail_gobj=None,fail_dobj=None,fail_matrix=None):
        c=Mips(self.rom)
        c.map(OWNER,bytes(0x50000))
        c.map(LIVE_FIGHTERS,OWNER.to_bytes(4,'big'))
        c.map(LIVE_SPRITES,bytes(4))
        c.map(self.pointer,RESOURCE.to_bytes(4,'big'))
        c.map(self.cloak,bytes(4))
        c.map(RESOURCE,self.resource)
        c.write(OWNER,1000);c.write(OWNER+0x84,FP);c.write(OWNER+0x74,TOP)
        c.write(OWNER+0xD,9,1)
        c.write(FP+4,OWNER);c.write(FP+8,self.own_id);c.write(FP+0xD,0,1)
        c.write(TOP+4,OWNER);c.write(TOP+0x14,1)
        c.write(FP+0x8E8,TOP)
        c.gobjects=[];c.dobjects=[];c.matrices=[];c.submissions=[];c.draws=[];c.ejected=[]
        c.active=set();c.sentinel_saves=[]
        for n in range(3):
            joint=struct.unpack_from('>I',self.raw,0x10+n*0x20)[0]
            target=0x81005000+n*0x200
            c.write(FP+0x8E8+joint*4,target);c.write(target+4,OWNER);c.write(target+0x14,TOP)
        def clobber(cpu,value=None):
            # Native services may destroy every o32 caller-saved integer reg
            # and spill all four argument home slots. Saved sN are preserved.
            for register in list(range(2,16))+[24,25]: cpu.r[register]=0xCD000000+register
            for offset in range(0,16,4):cpu.write(cpu.r[29]+offset,0xAB000000+offset)
            if value is not None:cpu.r[2]=value
        def make_gobj(cpu):
            args=tuple(cpu.r[4:8]);index=len(c.gobjects)
            self.assertEqual(args[1:],(self.label('update_'),13,0x80000000))
            if index==fail_gobj:
                c.gobjects.append(None);clobber(cpu,0);return
            address=0x81010000+index*0x100
            c.gobjects.append(address);c.active.add(address)
            cpu.write(address,args[0]);cpu.write(address+4,cpu.read(LIVE_SPRITES));cpu.write(LIVE_SPRITES,address)
            cpu.write(address+0x14,args[1]);cpu.write(address+0xC,13,1)
            clobber(cpu,address)
        def make_dobj(cpu):
            owner,dl=cpu.r[4:6];index=len(c.dobjects)
            self.assertEqual(dl,0)
            if index==fail_dobj:
                c.dobjects.append(None);clobber(cpu,0);return
            address=0x81020000+index*0x100;c.dobjects.append(address)
            cpu.write(owner+0x74,address);cpu.write(owner+0xF,1,1)
            cpu.write(address+4,owner);cpu.write(address+0x14,1)
            for offset in (0x40,0x44,0x48):cpu.write(address+offset,float_word(1))
            clobber(cpu,address)
        def make_matrix(cpu):
            node,kind,unknown=cpu.r[4:7];index=len(c.matrices)
            c.matrices.append((node,kind,unknown))
            if index==fail_matrix:clobber(cpu,0);return
            self.assertEqual(unknown,0)
            count=cpu.read(node+0x56,1);self.assertLess(count,5)
            address=0x81030000+index*0x80
            cpu.write(node+0x58+count*4,address);cpu.write(node+0x56,count+1,1)
            cpu.write(address+4,kind,1)
            # Native0x12/0x2C reset their TRS vectors during construction.
            if kind==0x12:
                for offset in (0x1C,0x20,0x24):cpu.write(node+offset,0)
            if kind==0x2C:
                for offset in (0x40,0x44,0x48):cpu.write(node+offset,float_word(1))
            clobber(cpu,address)
        def submit(cpu):
            actor,callback,link,priority=cpu.r[4:8]
            self.assertEqual((callback,link,priority,cpu.read(cpu.r[29]+0x10)),
                             (self.label('display_'),9,0x80000000,0xFFFFFFFF))
            c.submissions.append(actor);cpu.write(actor+0x2C,callback);clobber(cpu)
        def eject(cpu):
            actor=cpu.r[4];self.assertIn(actor,c.active)
            c.ejected.append(actor);c.active.remove(actor)
            current=cpu.read(LIVE_SPRITES);previous=0
            while current:
                if current==actor:
                    cpu.write(previous+4 if previous else LIVE_SPRITES,cpu.read(current+4));break
                previous=current;current=cpu.read(current+4)
            else:raise AssertionError('Ejected object was not in live native list')
            clobber(cpu)
        def draw(cpu):c.draws.append(cpu.r[4]);clobber(cpu)
        c.traps.update({0x80009968:make_gobj,0x800092D0:make_dobj,0x80008CC0:make_matrix,
                        0x80009DF4:submit,0x80009A84:eject,0x80013E68:draw})
        return c

    def ensure(self,c):
        before={r:0xA5000000+r for r in range(16,24)}
        for r,v in before.items():c.r[r]=v
        c.run(self.label('ensure_'),a0=OWNER,limit=60000)
        self.assertEqual(c.r[29],STACK)
        self.assertEqual({r:c.r[r]for r in before},before)

    def test_three_own_objects_exact_matrix_order_duplicate_free(self):
        c=self.fixture();self.ensure(c)
        self.assertEqual(len(c.active),3);self.assertEqual(len(c.submissions),3)
        self.assertEqual([kind for _,kind,_ in c.matrices],[0x4F,0x12,0x2C]*3)
        for row,actor in enumerate(c.gobjects):
            node=c.read(actor+0x74)
            self.assertEqual(c.read(node+0x7C),FP)
            self.assertEqual(c.read(actor+0x84),OWNER)
            self.assertEqual(c.read(node+0x50),struct.unpack_from('>I',self.resource,0x14+row*0x20)[0])
        self.ensure(c)
        self.assertEqual(len(c.gobjects),3);self.assertEqual(c.ejected,[])

    def test_null_resource_foreign_and_unlisted_actor_allocate_nothing(self):
        for mode in ('null_resource','foreign','unlisted'):
            with self.subTest(mode=mode):
                c=self.fixture()
                if mode=='null_resource':c.write(self.pointer,0)
                elif mode=='foreign':c.write(FP+8,self.own_id+1)
                else:c.write(LIVE_FIGHTERS,0)
                self.ensure(c);self.assertEqual(c.gobjects,[])

    def test_constructor_nulls_eject_only_the_partial_owned_object(self):
        for kind,index in [('gobj',0),('dobj',0),('matrix',0),('matrix',1),('matrix',2)]:
            with self.subTest(kind=kind,index=index):
                c=self.fixture(**{'fail_'+kind:index});self.ensure(c)
                if kind=='gobj':
                    self.assertEqual(c.active,set());self.assertEqual(c.dobjects,[])
                else:
                    self.assertEqual(c.ejected,[c.gobjects[0]])
                    self.assertNotIn(c.gobjects[0],c.submissions)
                    self.assertEqual(len(c.active),2)

    def test_owner_dead_and_same_address_new_fp_eject_without_stale_dereference(self):
        for mode in ('removed','reused'):
            with self.subTest(mode=mode):
                c=self.fixture();self.ensure(c);actors=list(c.active)
                if mode=='removed':c.write(LIVE_FIGHTERS,OTHER)
                else:
                    c.write(OWNER+0x84,NEW_FP);c.write(NEW_FP+4,OWNER);c.write(NEW_FP+8,self.own_id)
                for actor in actors:c.run(self.label('update_'),a0=actor)
                self.assertEqual(c.active,set());self.assertEqual(set(c.ejected),set(actors))

    def test_unmapped_stored_owner_never_dereferenced(self):
        c=self.fixture();self.ensure(c);actor=c.gobjects[0]
        c.write(actor+0x84,0xDEAD0000);c.reads=[]
        c.run(self.label('update_'),a0=actor)
        self.assertIn(actor,c.ejected)
        self.assertFalse(any(0xDEAD0000<=r<0xDEAE0000 for r in c.reads))

    def test_every_draw_reacquires_current_live_joint(self):
        c=self.fixture();self.ensure(c)
        for row,actor in enumerate(c.gobjects):
            index=struct.unpack_from('>I',self.raw,0x10+row*0x20)[0]
            new=0x81008000+row*0x100
            c.write(new+4,OWNER);c.write(new+0x14,TOP)
            c.write(FP+0x8E8+index*4,new)
            c.run(self.label('display_'),a0=actor)
            self.assertEqual(c.read(c.read(actor+0x74)+0x84),new)
        self.assertEqual(c.draws,c.gobjects)

    def test_missing_or_wrong_each_matrix_skips_draw_then_run_ejects(self):
        for slot in range(3):
            for missing in (False,True):
                with self.subTest(slot=slot,missing=missing):
                    c=self.fixture();self.ensure(c);actor=c.gobjects[0];node=c.read(actor+0x74)
                    if missing:c.write(node+0x58+slot*4,0)
                    else:c.write(c.read(node+0x58+slot*4)+4,0x4B,1)
                    c.run(self.label('display_'),a0=actor)
                    self.assertEqual(c.draws,[]);self.assertEqual(c.ejected,[])
                    c.run(self.label('update_'),a0=actor);self.assertEqual(c.ejected,[actor])

    def test_visibility_parent_hidden_cloak_and_restoration(self):
        for mode in ('gobj','invisible','debug','joint','parent','cloak'):
            with self.subTest(mode=mode):
                c=self.fixture();self.ensure(c);actor=c.gobjects[0];node=c.read(actor+0x74);joint=c.read(node+0x84)
                address,size,value={'gobj':(OWNER+0x7C,4,1),'invisible':(FP+0x18D,1,1),
                    'debug':(FP+0xB4C,4,3),'joint':(joint+0x54,1,2),
                    'parent':(TOP+0x54,1,2),'cloak':(self.cloak,1,1)}[mode]
                c.write(address,value,size);c.run(self.label('display_'),a0=actor)
                self.assertEqual(c.draws,[]);self.assertEqual(c.read(node+0x54,1),2)
                c.write(address,0,size);c.run(self.label('display_'),a0=actor)
                self.assertEqual(c.draws,[actor]);self.assertEqual(c.read(node+0x54,1),0)

    def test_compiled_initial_hook_preserves_internal_switch_stack(self):
        c=self.fixture();initial=self.label('actor_initial_','Bomberman')
        self.assertEqual(self.rom.word(self.labels['Character.initial_script.table']+self.own_id*4),initial)
        c.r[16]=OWNER;c.r[3]=FP;c.write(FP+0xADC,0x12345678)
        reached=[]
        def common(cpu):
            reached.append((cpu.r[29],cpu.r[16],cpu.r[3],cpu.read(FP+0xADC)))
        c.traps[0x800D7F0C]=common
        c.run(initial,a0=0,limit=60000)
        self.assertEqual(reached,[(STACK,OWNER,FP,0)])
        self.assertEqual(len(c.active),3)

    def test_compiled_action_change_adapter_receives_ftstruct(self):
        c=self.fixture();changed=self.label('action_changed_','Bomberman')
        self.assertEqual(self.rom.word(self.labels['Character.on_action_changed.table']+self.own_id*4),changed)
        c.run(changed,a0=FP,limit=60000)
        self.assertEqual(len(c.active),3)
        c.run(changed,a0=FP,limit=60000)
        self.assertEqual(len(c.gobjects),3)

    def test_resource_retirement_or_invalid_row_never_submits_stale_draw(self):
        for mode in ('null','bad_count','bad_dl','missing_joint'):
            with self.subTest(mode=mode):
                c=self.fixture();self.ensure(c);actor=c.gobjects[0]
                if mode=='null':c.write(self.pointer,0)
                elif mode=='bad_count':c.write(RESOURCE+4,4)
                elif mode=='bad_dl':c.write(RESOURCE+0x14,RESOURCE+len(self.raw)+8)
                else:c.write(FP+0x8E8+struct.unpack_from('>I',self.raw,0x10)[0]*4,0)
                c.run(self.label('display_'),a0=actor)
                self.assertEqual(c.draws,[]);self.assertEqual(c.ejected,[])
                c.run(self.label('update_'),a0=actor)
                self.assertEqual(c.ejected,[actor])


def main():
    global CONFIG
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--rom',type=Path,required=True);ap.add_argument('--symbols',type=Path,required=True)
    ap.add_argument('--out',type=Path,required=True);args=ap.parse_args()
    if os.getenv('BLITZ_HEAVY_LOCK_HELD')!='1':raise RuntimeError('Run through the coordinator existing heavy lease')
    CONFIG=args;BombermanSpriteCompiledTests.__unittest_skip__=False
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(BombermanSpriteCompiledTests)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    report=dict(schema='bomberman-compiled-sprite-lifecycle-v1',tests_run=result.testsRun,
                failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),
                passed=result.wasSuccessful()and not result.skipped,
                rom_sha256=hashlib.sha256(args.rom.read_bytes()).hexdigest(),
                symbols_sha256=hashlib.sha256(args.symbols.read_bytes()).hexdigest(),
                fixture_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                boundaries=['native allocator/list/XObj API fixture services',
                            'native GPU draw submission is recorded, not executed',
                            'full scheduling, native billboard math and live gameplay not qualified'])
    args.out.parent.mkdir(parents=True,exist_ok=True);args.out.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report));raise SystemExit(0 if report['passed']else 1)


if __name__=='__main__':main()
