"""Native File relocation/cache/malloc; ROM I/O and VPK decoder are boundaries.

No File lookup, recursive relocation, FTData publication or heap allocation is
trapped. This fixture does not create graphics objects or run a GPU/emulator.
"""
import struct
from SSB import N64,SSBtbl,VPK,fetch,NALE,NALEnum
from tests.blitz_mips import Mips


def compiled_file_table(rom):
    """Use the matching compiled native table metadata for the opt-in ED40 ROM.

    SSB's normal revision autodetection remains unchanged. Only this explicit
    full-roster test inventory accepts the separately identified SRAM96 image.
    """
    image = N64(rom.data)
    if rom.data[0x3F] == 0:
        return SSBtbl.fromROM(image)
    if not (rom.data[:4] == bytes.fromhex('80371240') and
            rom.data[0x20:0x34].rstrip(b' ') == b'REMIX EXTRA SRAM96' and
            rom.data[0x3C:0x40] == b'EDE\x40'):
        raise ValueError('Unknown File inventory ROM identity')
    start = fetch(image, NALE[0][1][0])
    count = image.getASMvalue(*NALEnum[0])
    if not (0 < count < 0x10000 and 0 < start < len(rom.data) - (count + 1) * 12):
        raise ValueError('Invalid compiled File table extent')
    return SSBtbl.fromROM(image, pos=start, num=count)


def compiled_fighter_count(labels):
    """Read the matching compiled roster extent; every sizing row is 3 words."""
    try:
        begin=labels['Character.SEGMENT_SIZE_TABLE']
        end=labels['Character.SEGMENT_SIZE_TABLE_END']
    except KeyError as error:
        raise ValueError('Matching compiled roster metadata is required') from error
    if not (isinstance(begin,int) and isinstance(end,int) and
            0x80000000<=begin<end<=0x80800000):
        raise ValueError('Invalid compiled roster sizing extent')
    count,remainder=divmod(end-begin,12)
    if remainder or not 0<count<0x100:
        raise ValueError('Invalid compiled roster sizing rows')
    return count


class NativePreviewFiles:
    def __init__(self,rom,labels,screen=0x10,*,real_particles=False,status_count=128,force_count=128):
        self.rom,self.labels=rom,labels
        q=self.cpu=Mips(rom)
        q.map(0x80000000,bytes(0x800000))
        q.map(0x80000400,rom.data[0x1000:0x81000])
        begin,end=0x800CD620,0x800CE050
        q.map(begin,rom.data[begin-0x80084620:end-0x80084620])
        begin,end=0x800D6FE0,0x800D78B4
        q.map(begin,rom.data[begin-0x80084800:end-0x80084800])
        q.map(0x80116000,rom.block(0x80116000,0x20000))
        q.map(0x80400000,rom.block(0x80400000,labels['custom_heap']-0x80400000))
        q.write(0x800A4AD0,screen,1)
        q.write(labels['VsRemixMenu.vs_mode_flag'],0)
        self.fighter_count=compiled_fighter_count(labels)
        for fighter in range(self.fighter_count):
            data=q.read(0x80116E10+fighter*4)
            for field in(0x28,0x2C,0x30,0x34,0x3C,0x40,0x44,0x48):
                cell=q.read(data+field)
                if cell:q.write(cell,0)
        for off,value in[(0,0x10000),(4,0x8013C4C0),(8,0x803903E0),(12,0x802459D0)]:q.write(0x800465E8+off,value)
        image=N64(rom.data);self.table=compiled_file_table(rom)
        self.table_start=fetch(image,NALE[0][1][0])
        self.table_count=image.getASMvalue(*NALEnum[0])
        self.data_start=self.table_start+(self.table_count+1)*12
        self.payloads={}
        for i,entry in enumerate(self.table):
            offset=struct.unpack_from('>I',rom.data,self.table_start+i*12)[0]&0x7FFFFFFF
            self.payloads[self.data_start+offset]=entry.data
        self.dma_reads=[];self.decompressions=[]
        def store(address,data):
            region=q.region(address,len(data))
            if region is None:raise AssertionError(f'Native File DMA outside fixture: {address:#x}')
            memory,offset=region;memory[offset:offset+len(data)]=data
        def dma(cpu):
            offset=cpu.r[4]&0x0FFFFFFF;length=cpu.r[6]
            assert offset+length<=len(rom.data)
            self.dma_reads.append((offset,cpu.r[5],length))
            store(cpu.r[5],rom.data[offset:offset+length])
        def compressed(cpu):
            offset=cpu.r[4]&0x0FFFFFFF
            payload=self.payloads[offset]
            assert payload[:4]==b'vpk0'
            data=VPK.dec_file(payload)
            assert len(data)==int.from_bytes(payload[4:8],'big')
            self.decompressions.append((offset,cpu.r[5],len(data)))
            store(cpu.r[5],data)
        q.traps[0x80002CA0]=dma
        q.traps[0x80003690]=compressed
        if real_particles:
            # Actual ovl0 particle relocation and ovl2 bank registration. The
            # broad FTData mapping above contains ROM bytes at these BSS
            # addresses; initialize them as efParticleInitAll does, not as code.
            q.map(0x800C7840,rom.data[0x800C7840-0x80084620:0x800D62E0-0x80084620])
            q.map(0x800D6FE0,rom.data[0x800D6FE0-0x80084800:0x80116000-0x80084800])
            q.map(0x80131A10,bytes(0x30))
        else:
            # Explicitly outside the older File-only proof. Tests of scene
            # allocations must use real_particles=True instead.
            q.traps[0x801159F8]=lambda cpu:cpu.r.__setitem__(2,0)
            q.traps[0x801159B0]=lambda cpu:cpu.r.__setitem__(2,0)
        q.traps[0x80009968]=lambda cpu:cpu.r.__setitem__(2,0x803B8000)
        setup=0x803A0000
        for i,value in enumerate([self.table_start,self.table_count,0,0,0x803A1000,status_count,0x803A2000,force_count]):q.write(setup+i*4,value)
        q.run(0x800CDF78,a0=setup,limit=20000)
        assert q.read(0x800D62F8)==0

    def initialize(self):
        self.cpu.run(self.labels['CharacterSelect.initialize_dynamic_css_'],limit=1000000)

    def main(self,fighter):
        q=self.cpu;data=q.read(0x80116E10+fighter*4)
        return q.read(q.read(data+0x28))

    def load(self,fighter,port):
        q=self.cpu
        fp=0x803B0000+port*0x1000;desc=0x803C0000+port*0x100
        q.write(fp+8,fighter);q.write(fp+0xD,port,1);q.write(desc,fighter)
        data=q.read(0x80116E10+fighter*4)
        q.r[2]=fp;q.r[12]=q.read(data+0x28);q.r[13]=q.read(q.r[12]);q.r[14]=q.read(data+0x60);q.r[22]=desc
        q.run(self.labels['CharacterSelect.dynamically_load_character_'],limit=1000000)
        obj=0x803C1000+port*0x100
        q.write(obj+0x84,fp);q.write(0x8013BA88+port*0xBC+8,obj)
        return self.main(fighter)
