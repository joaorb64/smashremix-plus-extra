"""Actual fresh-ROM bank/gate controls; declared PI backend is an in-memory model.

No real save files, emulator, firmware or hardware I/O. Set SRAM96_TEST_ROM and
SRAM96_TEST_SYMBOLS to ONE matching new banked96 build. Zero skips required.
"""
import os
from pathlib import Path
import struct
import unittest
from tests.blitz_mips import Mips, Rom, symbols, STACK

ROM_PATH=os.getenv('SRAM96_TEST_ROM')
SYMBOL_PATH=os.getenv('SRAM96_TEST_SYMBOLS')
BUFFER=0x80300000
CAP=0x18000
BLOCKS=['SRAM.save_info']+['Toggles.block_'+s for s in('remix','gameplay','music','stages','pokemon','tags')]+[
 'Character.'+s+'_HIGH_SCORE_TABLE_BLOCK' for s in('EXTENDED','REMIX_1P','ALLSTAR','MULTIMAN','CRUEL','BONUS3','HRC')]+[
 'Bonus.REMIX_BONUS_HIGH_SCORE_TABLE_BLOCK','Bonus.REMIX_BONUS3_HIGH_SCORE_TABLE_BLOCK']

class SramRom(Rom):
    def __init__(self,path):
        super().__init__(path);w=struct.unpack_from('>I',self.data,0x1040)[0]
        if w>>16!=0x3C04:raise ValueError('Actual custom segment header required')
        self.extra=(w&65535)<<16
    def offset(self,a):
        if 0x80400000<=a<0x80800000:return self.extra+a-0x80400000
        if 0x80000400<=a<0x80084800:return a-0x7FFFF400
        return super().offset(a)

class InterruptedInitialization(RuntimeError):pass

class Backend:
    def __init__(self,fill=0):
        self.data=bytearray([fill])*CAP;self.calls=[];self.interrupt_after_writes=None
    def dma(self,c):
        handle,physical,ram,size=c.r[4:8];direction=c.read(c.r[29]+0x10)
        if handle!=0x80045048 or direction not in(0,1):raise AssertionError('Wrong original PI ABI')
        logical=((physical>>3)&0xFFFF8000)|(physical&0x7FFF) # independent actual Project64 bank rule
        bank=logical//0x8000;offset=logical%0x8000
        if physical!=(bank<<18)|offset or logical+size>CAP or offset+size>0x8000:
            raise AssertionError('Invalid bank/request/cross-bank DMA')
        if direction and self.interrupt_after_writes is not None and sum(x[0] for x in self.calls)>=self.interrupt_after_writes:
            raise InterruptedInitialization('Declared PI interruption before the next complete DMA')
        region,at=c.region(ram,size)
        if direction:self.data[logical:logical+size]=region[at:at+size]
        else:region[at:at+size]=self.data[logical:logical+size]
        self.calls.append((direction,physical,logical,ram,size))

@unittest.skipUnless(ROM_PATH and SYMBOL_PATH,'Supply one actual fresh banked96 ROM/symbol pair')
class Sram96RuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rom=SramRom(ROM_PATH);cls.labels=symbols(SYMBOL_PATH)
        if 'SRAM.check_compatible_' not in cls.labels:raise ValueError('Old/legacy ROM is not banked96 proof')
        if cls.rom.data[0x3C:0x3E]!=b'ED' or cls.rom.data[0x3F]!=0x40:raise ValueError('Wrong candidate header')
        cls.blocks=[]
        for name in BLOCKS:
            addr=cls.labels[name];logical,ram,size=struct.unpack('>3I',cls.rom.block(addr,12))
            if logical+size>CAP:raise ValueError('Out-of-capacity actual descriptor')
            cls.blocks.append((name,logical,ram,size))
        if len(cls.blocks)!=16:raise ValueError('All16 actual blocks required')
    def fixture(self,fill=0,early=False):
        c=Mips(self.rom);c.map(0x80000400,self.rom.data[0x1000:0x81000])
        if not early:c.map(0x80400000,self.rom.block(0x80400000,self.labels['custom_heap']-0x80400000))
        if not early:
            # Exact ovl0 mapping witnessed by SinglePlayer patch50014->800D4634.
            first,last=0x800D4520,0x800D46F4
            c.map(first,self.rom.data[first-0x80084620:last-0x80084620])
            c.map(0x800A44E0,bytes(0x5F0)) # explicit original backup struct fixture
        c.map(BUFFER,bytes(0x20000));b=Backend(fill);c.traps[0x80002A90]=b.dma
        return c,b
    def call(self,c,name,a0=None,a1=None,a2=None,limit=2500000):
        if a1 is not None:c.r[5]=a1
        if a2 is not None:c.r[6]=a2
        saved=(c.r[29],c.r[16:24].copy())
        c.run(self.labels[name] if isinstance(name,str) else name,a0=a0,limit=limit)
        self.assertEqual((c.r[29],c.r[16:24]),saved)
        return c.r[2]
    def authorize(self,c,b):
        self.assertEqual(self.call(c,'SRAM.check_compatible_'),0)
        self.assertEqual(c.read(0x80002E10),self.labels['SRAM.bank_write_'])
    def bytes(self,c,at,n):
        r,k=c.region(at,n);return bytes(r[k:k+n])
    def put(self,c,at,data):
        r,k=c.region(at,len(data));r[k:k+len(data)]=data

    def test_01_pre_DMA_resident_gate_never_fetches_custom_or_writes(self):
        c,b=self.fixture(early=True)
        self.assertEqual(self.call(c,0x80002DE0,BUFFER,0,0x5EC),0xFFFFFFFF)
        self.assertEqual(b.calls,[])
        self.assertEqual(c.read(0x80002E10),0)

    def test_02_whole_96K_blank_scan_and_nonblank_tail_refusal(self):
        for fill in(0,0xAA,0xFF):
            c,b=self.fixture(fill);before=bytes(b.data);self.authorize(c,b)
            self.assertEqual(bytes(b.data),before)
            covered=set()
            for direction,physical,logical,ram,n in b.calls:
                self.assertEqual(direction,0);covered.update(range(logical,logical+n))
            self.assertEqual(len(covered),CAP)
        for at in(0,0x5EC,0x7FFF,0x8000,0x17FFF):
            c,b=self.fixture();b.data[at]=0x57;before=bytes(b.data)
            self.assertEqual(self.call(c,'SRAM.check_compatible_'),0xFFFFFFFF)
            self.assertEqual(c.read(0x80002E10),0)
            self.assertEqual(bytes(b.data),before)
            self.assertFalse(any(x[0] for x in b.calls))

    def test_03_version_layout_and_nonblank_mismatch_refuse_ALL_write_paths(self):
        expected=self.rom.block(self.labels['SRAM.mark_saved_.true'],16)
        for byte in(0,7,8,15):
            c,b=self.fixture(0x5A);b.data[0x5F0:0x600]=expected;b.data[0x5F0+byte]^=1;before=bytes(b.data)
            self.assertEqual(self.call(c,'SRAM.check_compatible_'),0xFFFFFFFF)
            self.call(c,0x80002DE0,BUFFER,0,0x5EC) # original vanilla entry
            self.call(c,'SRAM.bank_write_',BUFFER,0x8000,16)
            self.call(c,'SRAM.mark_saved_')
            self.call(c,'SRAM.initialize_')
            self.assertEqual(bytes(b.data),before)
            self.assertFalse(any(x[0] for x in b.calls))
            self.assertEqual(c.read(self.labels['SRAM.write_allowed']),0)
            self.assertEqual(c.read(self.labels['SRAM.save_mode']),0xFFFFFFFF)

    def test_04_actual_initialize_all16_blocks_Bonus3_and_native_bank0(self):
        c,b=self.fixture();self.authorize(c,b);b.calls.clear()
        self.call(c,'SRAM.initialize_')
        writes=[x for x in b.calls if x[0]]
        expected=self.rom.block(self.labels['SRAM.mark_saved_.true'],16)
        self.assertEqual(bytes(b.data[0x5F0:0x600]),expected)
        for name,logical,ram,n in self.blocks:
            if name=='SRAM.save_info':continue
            self.assertEqual(bytes(b.data[logical:logical+n]),self.bytes(c,ram,n),name)
        self.assertEqual(sum(x[4] for x in writes),sum(x[3] for x in self.blocks))
        self.assertEqual(writes[-1][2:3],(0x5F0,)) # identity is committed last
        before=bytes(b.data[0x5EC:]);native=bytes((i*37+9)&255 for i in range(0x5EC));self.put(c,BUFFER,native)
        self.assertEqual(self.call(c,0x80002DE0,BUFFER,0,0x5EC),0)
        self.assertEqual(bytes(b.data[:0x5EC]),native)
        self.assertEqual(bytes(b.data[0x5EC:]),before)
        self.call(c,0x80002DA4,0,BUFFER+0x1000,0x5EC)
        self.assertEqual(self.bytes(c,BUFFER+0x1000,0x5EC),native)
        self.assertEqual(self.call(c,'SRAM.check_compatible_'),1)
        # Interrupt after the first nonzero REAL payload, before identity.
        # Initial score blocks are zero; writing only those leaves genuinely
        # blank storage, which is intentionally safe to initialize again.
        first_nonblank=next(i+1 for i,write in enumerate(writes[:-1])
                            if any(b.data[write[2]:write[2]+write[4]]))
        interrupted,device=self.fixture();self.authorize(interrupted,device);device.calls.clear()
        device.interrupt_after_writes=first_nonblank
        with self.assertRaises(InterruptedInitialization):self.call(interrupted,'SRAM.initialize_')
        partial=bytes(device.data);self.assertEqual(partial[0x5F0:0x600],bytes(16))
        self.assertTrue(any(partial))
        restarted,retained=self.fixture();retained.data[:]=partial
        self.assertEqual(self.call(restarted,'SRAM.check_compatible_'),0xFFFFFFFF)
        self.call(restarted,0x80002DE0,BUFFER,0,0x5EC)
        self.assertEqual(bytes(retained.data),partial)
        self.assertFalse(any(x[0] for x in retained.calls))

    def test_05_byte_roundtrip_and_sentinels_across_EVERY_bank_boundary(self):
        c,b=self.fixture();self.authorize(c,b)
        for logical,n in((0x7FF0,0x40),(0xFFF0,0x40),(0,CAP)):
            payload=bytes((i*73+logical*3+17)&255 for i in range(n));before=bytes(b.data)
            self.put(c,BUFFER,payload);b.calls.clear()
            self.assertEqual(self.call(c,0x80002DE0,BUFFER,logical,n),0)
            self.assertEqual(bytes(b.data[logical:logical+n]),payload)
            self.assertEqual(bytes(b.data[:logical]),before[:logical]);self.assertEqual(bytes(b.data[logical+n:]),before[logical+n:])
            self.put(c,BUFFER,bytes(n));self.call(c,'SRAM.bank_read_',logical,BUFFER,n)
            self.assertEqual(self.bytes(c,BUFFER,n),payload)
            self.assertTrue(all((x[2]&0x7FFF)+x[4]<=0x8000 for x in b.calls))

    def test_06_complete_invalid_requests_refuse_before_any_DMA_or_prefix_write(self):
        c,b=self.fixture();self.authorize(c,b);b.calls.clear();before=bytes(b.data)
        for ram,logical,n in((BUFFER,0x17FF0,0x20),(BUFFER,0xFFFFFFF0,0x20),(0xFFFFFFF0,0,0x20),(BUFFER,1,16),(BUFFER,0,15)):
            self.assertEqual(self.call(c,0x80002DE0,ram,logical,n),0xFFFFFFFF)
            self.assertEqual(b.calls,[]);self.assertEqual(bytes(b.data),before)
        self.assertEqual(self.call(c,0x80002DE0,BUFFER,CAP,0),0)
        self.assertEqual(b.calls,[])

    def test_07_incompatible_custom_load_keeps_compiled_defaults_and_evidence(self):
        c,b=self.fixture(0x67);before=bytes(b.data)
        self.assertEqual(self.call(c,'SRAM.check_compatible_'),0xFFFFFFFF)
        defaults=[self.bytes(c,ram,n) for name,logical,ram,n in self.blocks]
        for name,logical,ram,n in self.blocks:self.call(c,'SRAM.load_',self.labels[name])
        self.assertEqual(defaults,[self.bytes(c,ram,n) for name,logical,ram,n in self.blocks])
        self.assertEqual(bytes(b.data),before)
        self.assertFalse(any(x[0] for x in b.calls))

    def test_08_real_original_checksum_and_backup_writer_obey_early_and_mismatch_gate(self):
        for compatible in(False,True):
            c,b=self.fixture(0 if compatible else 0x73)
            if compatible:self.authorize(c,b)
            else:self.assertEqual(self.call(c,'SRAM.check_compatible_'),0xFFFFFFFF)
            payload=bytes((i*11+7)&255 for i in range(0x5EC));self.put(c,0x800A44E0,payload)
            before=bytes(b.data);b.calls.clear()
            self.call(c,0x800D45F4) # real checksum + native first5EC + real extended-save hook
            expected=self.bytes(c,0x800A44E0,0x5EC)
            checksum=sum(value*(i+1) for i,value in enumerate(expected[:-4]))&0xFFFFFFFF
            self.assertEqual(int.from_bytes(expected[-4:],'big'),checksum)
            if compatible:
                self.assertEqual(bytes(b.data[:0x5EC]),expected)
                self.assertTrue(any(x[0] and x[2]==0 and x[4]==0x5EC for x in b.calls))
            else:
                self.assertEqual(bytes(b.data),before)
                self.assertFalse(any(x[0] for x in b.calls))

if __name__=='__main__':unittest.main()
