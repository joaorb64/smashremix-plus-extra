"""Diagnostic native scalar expression; no shared reader/writer replacement."""
import math,struct

def word(value):return struct.unpack('>I',struct.pack('>f',float(value)))[0]
def value(bits):return struct.unpack('>f',struct.pack('>I',bits))[0]
def f32(number):return value(word(number))


def evaluate(kind,operands):
    """Actual AObj words +8..+1C: li,length,base,target,ratebase,ratetarget.

    Round every actual ADD.S/SUB.S/MUL.S. The PC-tagged operations follow
    captured gcPlayDObjAnimJoint, including strength-reduced2*x and the
    left-associated weighted sums. This is not a byte-program parser.
    """
    if len(operands)!=6:raise ValueError('Exact six native AObj operand words required')
    li,length,base,target,rb,rt=map(value,operands)
    if not all(math.isfinite(x)for x in(li,length,base,target,rb,rt)):raise ValueError('Finite native scalar operands required')
    operations=[]
    def op(pc,name,a,b):
        result=f32(a+b if name=='ADD.S'else a-b if name=='SUB.S'else a*b)
        operations.append(dict(pc=hex(pc),operation=name,operand_words=[word(a),word(b)],result_word=word(result)))
        return result
    if kind==1:answer=target if li<=length else base
    elif kind==2:
        product=op(0x8000CD9C,'MUL.S',length,rb);answer=op(0x8000CDA4,'ADD.S',base,product)
    elif kind==3:
        a=op(0x8000CDB4,'MUL.S',li,li);b=op(0x8000CDBC,'MUL.S',length,length)
        c=op(0x8000CDC4,'MUL.S',li,b);d=op(0x8000CDCC,'MUL.S',length,b)
        e=op(0x8000CDD4,'MUL.S',d,a);twice=op(0x8000CDDC,'ADD.S',e,e)
        h=op(0x8000CDE0,'SUB.S',e,c);i=op(0x8000CDE4,'MUL.S',twice,li)
        j=op(0x8000CDEC,'MUL.S',3.,b);k=op(0x8000CDF4,'MUL.S',j,a)
        l=op(0x8000CDF8,'SUB.S',i,k);m=op(0x8000CDFC,'ADD.S',l,1.)
        n=op(0x8000CE04,'MUL.S',base,m);o=op(0x8000CE08,'SUB.S',k,i)
        p=op(0x8000CE0C,'MUL.S',target,o);q=op(0x8000CE14,'ADD.S',n,p)
        r=op(0x8000CE18,'SUB.S',h,c);s=op(0x8000CE1C,'ADD.S',r,length)
        t=op(0x8000CE20,'MUL.S',rb,s);u=op(0x8000CE28,'ADD.S',q,t)
        v=op(0x8000CE2C,'MUL.S',rt,h);answer=op(0x8000CE34,'ADD.S',u,v)
    else:raise ValueError('Only actual active STEP/LINEAR/CUBIC kinds1/2/3 supported')
    return dict(kind=kind,operand_words=list(operands),value=answer,value_word=word(answer),operations=operations)
