"""Read-only pinned Hero player-overlay words; no cue semantics inferred."""
import argparse,bisect,hashlib,json,re,struct
from pathlib import Path
REG='zero at v0 v1 a0 a1 a2 a3 t0 t1 t2 t3 t4 t5 t6 t7 s0 s1 s2 s3 s4 s5 s6 s7 t8 t9 k0 k1 gp sp fp ra'.split()
ROM_SHA='e021ec484a88c528256dbff80617e599768b074b0918dcec081ecbf365386542'
TARGETS={0x800175F0,0x80017664,0x800176F4,0x80017758,0x800177D8,0x80017848,0x800178D4,0x80017934}

def decode(w,pc):
    op,rs,rt,rd,fn,im=w>>26,(w>>21)&31,(w>>16)&31,(w>>11)&31,w&63,w&65535
    si=im-65536 if im&32768 else im
    d=dict(pc=f'{pc:08X}',word=f'{w:08X}',mnemonic='unknown',asm=f'.word 0x{w:08X}',flow='unknown',target=None,gpr_defs=[])
    def put(name,args='',flow='next',target=None,defs=()):
        d.update(mnemonic=name,asm=name+(' '+args if args else ''),flow=flow,target=target,gpr_defs=[x for x in defs if x]);return d
    if not w:return put('nop')
    if op in(8,9,10,11,12,13,14):
        name={8:'addi',9:'addiu',10:'slti',11:'sltiu',12:'andi',13:'ori',14:'xori'}[op]
        return put(name,f'{REG[rt]},{REG[rs]},{si if op<12 else hex(im)}',defs=(rt,))
    if op==15:return put('lui',f'{REG[rt]},0x{im:04X}',defs=(rt,))
    mem={32:'lb',33:'lh',35:'lw',36:'lbu',37:'lhu',40:'sb',41:'sh',43:'sw',49:'lwc1',57:'swc1'}
    if op in mem:return put(mem[op],f'{REG[rt] if op<49 else "f"+str(rt)},{si}({REG[rs]})',defs=(rt,)if op in(32,33,35,36,37)else())
    if op==0:
        if fn in(0,2,3):return put({0:'sll',2:'srl',3:'sra'}[fn],f'{REG[rd]},{REG[rt]},{(w>>6)&31}',defs=(rd,))
        if fn in(4,6,7):return put({4:'sllv',6:'srlv',7:'srav'}[fn],f'{REG[rd]},{REG[rt]},{REG[rs]}',defs=(rd,))
        if fn in(32,33,34,35,36,37,38,39,42,43):return put({32:'add',33:'addu',34:'sub',35:'subu',36:'and',37:'or',38:'xor',39:'nor',42:'slt',43:'sltu'}[fn],f'{REG[rd]},{REG[rs]},{REG[rt]}',defs=(rd,))
        if fn in(8,9):return put('jr'if fn==8 else'jalr',REG[rs],flow='indirect',defs=()if fn==8 else(rd,))
        if fn in(16,18):return put('mfhi'if fn==16 else'mflo',REG[rd],defs=(rd,))
        if fn in(24,25,26,27):return put({24:'mult',25:'multu',26:'div',27:'divu'}[fn],f'{REG[rs]},{REG[rt]}')
    if op in(2,3):
        target=((pc+4)&0xF0000000)|((w&0x3FFFFFF)<<2)
        return put('j'if op==2 else'jal',f'0x{target:08X}',flow='jump'if op==2 else'call',target=target,defs=()if op==2 else(31,))
    if op in(4,5,6,7,20,21,22,23)or op==1:
        if op==1:name={0:'bltz',1:'bgez',16:'bltzal',17:'bgezal'}.get(rt,'regimm?');args=REG[rs]
        else:name={4:'beq',5:'bne',6:'blez',7:'bgtz',20:'beql',21:'bnel',22:'blezl',23:'bgtzl'}[op];args=REG[rs]+(','+REG[rt]if op in(4,5,20,21)else'')
        target=(pc+4+si*4)&0xFFFFFFFF;return put(name,args+f',0x{target:08X}',flow='branch',target=target)
    if op==17:
        fs,ft,fd=(w>>11)&31,(w>>16)&31,(w>>6)&31
        if rs in(0,2,4,6):return put({0:'mfc1',2:'cfc1',4:'mtc1',6:'ctc1'}[rs],f'{REG[rt]},f{fs}',defs=(rt,)if rs in(0,2)else())
        if rs==8:
            target=(pc+4+si*4)&0xFFFFFFFF;return put(['bc1f','bc1t','bc1fl','bc1tl'][rt&3],f'0x{target:08X}',flow='branch',target=target)
        if rs in(16,17,20):
            fmt={16:'s',17:'d',20:'w'}[rs];name={0:'add',1:'sub',2:'mul',3:'div',4:'sqrt',5:'abs',6:'mov',7:'neg',13:'trunc.w',32:'cvt.s',36:'cvt.w',50:'c.eq',60:'c.lt',62:'c.le'}.get(fn)
            if name:
                args=f'f{fs},f{ft}'if fn>=48 else(f'f{fd},f{fs},f{ft}'if fn<4 else f'f{fd},f{fs}')
                return put(name+'.'+fmt,args)
    return d

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--rom',type=Path,required=True);p.add_argument('--primary-functions',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    raw=a.rom.read_bytes();sha=lambda b:hashlib.sha256(b).hexdigest()
    if sha(raw)!=ROM_SHA or a.output.exists():raise ValueError('Pinned ROM and fresh output required')
    boundaries=sorted(set(int(x,16)for x in re.findall(r'func_([0-9A-F]{8})_code_extra_0',a.primary_functions.read_text())))
    if len(boundaries)!=182 or boundaries[0]!=0x80280000:raise ValueError('Exact primary overlay0 function list required')
    words=[decode(struct.unpack_from('>I',raw,o)[0],0x80280000+o-0x128D20)for o in range(0x128D20,0x133DA0,4)]
    calls=[]
    for i,d in enumerate(words):
        if d['flow']!='call'or d['target']not in TARGETS:continue
        pc=int(d['pc'],16);n=bisect.bisect_right(boundaries,pc)-1;start=boundaries[n];end=boundaries[n+1]if n+1<len(boundaries)else 0x8028B080
        window=words[max((start-0x80280000)//4,i-12):i+13]
        calls.append(dict(call=d,ROM_offset=pc-0x80280000+0x128D20,function_start=start,function_end=end,delay_slot=words[i+1],window=window,semantic_assignment=False))
    a.output.mkdir(parents=True)
    report=dict(schema='Hero-source-overlay0-word-scan-v1',ROM_sha256=ROM_SHA,primary_functions_sha256=sha(a.primary_functions.read_bytes()),ROM_range=[0x128D20,0x133DA0],VRAM_start=0x80280000,words=words,direct_sound_calls=calls,indirect_call_completeness_or_cue_semantics_accepted=False)
    (a.output/'scan.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    (a.output/'overlay0.txt').write_text('\n'.join(d['pc']+' '+d['word']+'  '+d['asm']for d in words)+'\n',encoding='utf-8')
    print(json.dumps(dict(direct_sound_calls=len(calls),source_functions=len(boundaries),semantic_assignment=False)))

if __name__=='__main__':main()
