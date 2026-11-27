"""Owned entry-probe additions for actual caller-context preservation opcodes."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tests'))
from skellington_mips import Mips


class EntryMips(Mips):
    def __init__(self,rom):super().__init__(rom);self.fcsr=0
    def ordinary(self,pc):
        ins=self.read(pc,instruction=True);op=ins>>26;rs=ins>>21&31;rt=ins>>16&31;rd=ins>>11&31;fn=ins&63
        if op==0 and fn in (17,19):
            self.pc=pc
            if fn==17:self.hi=self.r[rs]
            else:self.lo=self.r[rs]
            return
        if op==17 and rs in (2,6):
            if rd!=31:raise AssertionError('Only actual FCSR context register31 is supported')
            self.pc=pc
            if rs==2:self.r[rt]=(self.fcsr&~0x800000)|(int(self.condition)<<23)
            else:self.fcsr=self.r[rt];self.condition=bool(self.fcsr&0x800000)
            self.r[0]=0;return
        return super().ordinary(pc)
