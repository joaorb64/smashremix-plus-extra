"""Source-surface partition for the unchanged-profile classic rigid proposal.

Only actual source triangles are clipped. No cap or replacement body is made.
"""
from __future__ import annotations
import math


def area(poly):
    total=0
    for i in range(1,len(poly)-1):
        a,b,c=(p[0] for p in (poly[0],poly[i],poly[i+1]))
        u=[b[k]-a[k] for k in range(3)];v=[c[k]-a[k] for k in range(3)]
        cross=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
        total+=math.sqrt(sum(x*x for x in cross))/2
    return total


def half(poly,axis,bound,above):
    result=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        value=lambda p:sum(x*y for x,y in zip(p,axis)) if isinstance(axis,tuple) else p[axis]
        da=value(a[0])-bound;db=value(b[0])-bound
        inside_a=da>=-1e-9 if above else da<=1e-9
        inside_b=db>=-1e-9 if above else db<=1e-9
        if inside_a:result.append(a)
        if inside_a!=inside_b:
            t=da/(da-db)
            result.append(tuple(tuple(x+(y-x)*t for x,y in zip(av,bv)) for av,bv in zip(a,b)))
    return result


def partition(poly,planes):
    pieces=[poly]
    for axis,bound in planes:
        next_pieces=[]
        for part in pieces:
            value=lambda p:sum(x*y for x,y in zip(p,axis)) if isinstance(axis,tuple) else p[axis]
            low=min(value(v[0]) for v in part);high=max(value(v[0]) for v in part)
            if low>=bound-1e-9 or high<=bound+1e-9:next_pieces.append(part);continue
            for above in (False,True):
                cut=half(part,axis,bound,above)
                if len(cut)>=3 and area(cut)>1e-10:next_pieces.append(cut)
        pieces=next_pieces
    return pieces


def pieces(poly,original_owner,recipe='v4'):
    """Return owner/source polygons, accounting for the complete original area."""
    if original_owner in ('head','neck'):return [(original_owner,poly)]
    if recipe in ('calibrated','calibrated-v3','calibrated-v4'):
        if original_owner in ('pelvis','spine'):return [(original_owner,poly)]
        if original_owner.startswith(('thigh.','shin.','foot.')):
            side=original_owner[-1]
            if recipe=='calibrated-v4':
                return [(('foot' if sum(v[0][1] for v in cut)/len(cut)<32 else
                          'shin' if sum(v[0][1] for v in cut)/len(cut)<35 else 'thigh')+'.'+side,cut)
                        for cut in partition(poly,((1,32),(1,35)))]
            if recipe=='calibrated-v3':
                if original_owner.startswith('foot.'):return [(original_owner,poly)]
                return [(('shin' if sum(v[0][1] for v in cut)/len(cut)<35 else 'thigh')+'.'+side,cut)
                        for cut in partition(poly,((1,35),))]
            return [(('foot' if sum(v[0][1] for v in cut)/len(cut)<12 else
                      'shin' if sum(v[0][1] for v in cut)/len(cut)<35 else 'thigh')+'.'+side,cut)
                    for cut in partition(poly,((1,12),(1,35)))]
        side=original_owner[-1];sign=1 if side=='L' else -1
        upper=(sign*27,-45,0);lower=(sign*19,-44,0)
        shoulder=53*27-153*45;elbow=80*27-108*45;wrist=99*19-64*44;result=[]
        for cut in partition(poly,((upper,shoulder),(upper,elbow),(lower,wrist))):
            center=[sum(v[0][k] for v in cut)/len(cut) for k in range(3)]
            a=sum(x*y for x,y in zip(center,upper));b=sum(x*y for x,y in zip(center,lower))
            name='spine' if a<shoulder else ('upper_arm' if a<elbow else 'forearm' if b<wrist else 'hand')+'.'+side
            result.append((name,cut))
        if len({name for name,cut in result})==1:return [(result[0][0],poly)]
        return result
    if original_owner=='pelvis':
        result=[]
        planes=((0,-10),(0,10),(1,82)) if recipe=='v5' else ((0,0),(1,82))
        for cut in partition(poly,planes):
            x,y,z=(sum(v[0][k] for v in cut)/len(cut) for k in range(3))
            central=recipe=='v5' and abs(x)<=10
            result.append(('pelvis' if y>=82 or central else 'thigh.'+('L' if x>=0 else 'R'),cut))
        return result
    if original_owner.startswith(('thigh.','shin.','foot.')):
        side=original_owner[-1]
        if original_owner.startswith('foot.'):
            return [('foot.'+side if sum(v[0][1] for v in cut)/len(cut)<12 else 'shin.'+side,cut)
                    for cut in partition(poly,((1,12),))]
        return [('shin.'+side,poly)]
    if recipe=='v5':
        # Never classify chest/waist triangles as forearm simply because the
        # classic arms hang beside the torso. Preserve the source anatomical
        # branch before recutting its own elbow/wrist cross sections.
        if original_owner=='spine':
            return [('spine' if sum(v[0][1] for v in cut)/len(cut)>=133.4 else 'pelvis',cut)
                    for cut in partition(poly,((1,133.4),))]
        result=[]
        for cut in partition(poly,((0,-40),(0,40),(1,64),(1,108))):
            x,y,z=(sum(v[0][k] for v in cut)/len(cut) for k in range(3))
            if abs(x)<40:name='spine'
            else:name=('upper_arm' if y>=108 else 'forearm' if y>=64 else 'hand')+'.'+('L' if x>=0 else 'R')
            result.append((name,cut))
        if len({name for name,cut in result})==1:return [(result[0][0],poly)]
        return result
    result=[]
    planes=((0,-60),(0,-40),(0,40),(0,60),(1,64),(1,95),(1,108),(1,133.4),(1,173))
    for cut in partition(poly,planes):
        x,y,z=(sum(v[0][k] for v in cut)/len(cut) for k in range(3));ax=abs(x)
        arm=ax>60 or (ax>=40 and 95<=y<=173)
        if arm:
            base='upper_arm' if y>=108 else 'forearm' if y>=64 else 'hand'
            name=base+'.'+('L' if x>=0 else 'R')
        else:name='spine' if y>=133.4 else 'pelvis'
        result.append((name,cut))
    if len({name for name,cut in result})==1:return [(result[0][0],poly)]
    return result
